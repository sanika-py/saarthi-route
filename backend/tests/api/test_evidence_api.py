"""Step 07: GET /api/incidents/{id}/evidence with an injected server clock."""
import uuid
from datetime import timedelta

from tests.api.conftest import as_user
from tests.api.test_reception import _ack, _incident, _request, _resp


def _evidence(client, iid, hid="H-01"):
    r = client.get(f"/api/incidents/{iid}/evidence", headers=as_user("u_dispatch"))
    assert r.status_code == 200, r.text
    return next(h for h in r.json()["hospitals"] if h["hospital_id"] == hid)


def test_expiry_computed_at_read_time_with_injected_clock(client, monkeypatch):
    from core import clock
    from models import now_utc
    iid = _incident(client)
    _request(client, iid)
    assert _evidence(client, iid)["display_state"] == "UNKNOWN"
    _ack(client, {**_resp(iid, 0), "valid_minutes": 2})
    e = _evidence(client, iid)
    assert e["display_state"] == "ACKNOWLEDGED" and e["arrival_window_covered"] is False and e["decision_state"] == "REPORTED"
    later = now_utc() + timedelta(minutes=3)
    monkeypatch.setattr(clock, "now", lambda: later)
    e = _evidence(client, iid)
    assert e["display_state"] == "EXPIRED" and e["expired"] is True
    cand = next(c for c in client.get(f"/api/incidents/{iid}/candidates", headers=as_user("u_dispatch")).json()["candidates"] if c["hospital_id"] == "H-01")
    assert cand["evidence"]["state"] == "EXPIRED" and cand["evidence"]["computed"] is True


def test_revocation_and_conflict_through_api(client):
    iid = _incident(client)
    _request(client, iid)
    ack = _ack(client, _resp(iid, 0)).json()["acknowledgement"]
    assert _evidence(client, iid)["display_state"] == "ACKNOWLEDGED"
    client.post("/api/restrictions", json={"event_id": str(uuid.uuid4()), "hospital_id": "H-01", "scope": "TEST_ ED diversion"}, headers=as_user("u_coord1"))
    e = _evidence(client, iid)
    assert e["display_state"] == "CONFLICTING" and e["dimensions"]["reception"]["rule_id"] == "E-REC-6" and e["conflicts"]
    client.post(f"/api/acknowledgements/{ack['ack_id']}/revoke", json={"event_id": str(uuid.uuid4()), "based_on_version": ack["version"]}, headers=as_user("u_coord1"))
    e = _evidence(client, iid)
    assert e["display_state"] == "REVOKED" and e["revoked"]["at_version"] > ack["version"]
    assert set(e["dimensions"]) == {"capability", "reception", "temporal", "integrity"}


def test_evidence_rbac(client):
    assert client.get("/api/incidents/INC-0001/evidence", headers=as_user("u_coord1")).status_code == 403
    assert client.get("/api/incidents/INC-0001/evidence", headers=as_user("u_admin")).status_code == 200
    assert client.get("/api/incidents/INC-9999/evidence", headers=as_user("u_dispatch")).status_code == 404
