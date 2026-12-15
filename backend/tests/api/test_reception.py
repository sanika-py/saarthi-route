"""Step 06: reception acknowledgements, revocation, restrictions, NO_RESPONSE and the ambulance view."""
import uuid
from datetime import timedelta

from tests.api.conftest import as_user

LOC = {"lat": 19.0652797, "lng": 72.8793805, "locality": "Kurla", "data_source": "PUBLIC", "location_reference": "OSM test"}


def _incident(client, amb="AMB-20"):
    r = client.post("/api/incidents", json={"scenario": "TEST_ reception", "ambulance_id": amb, "location": LOC}, headers=as_user("u_dispatch"))
    assert r.status_code == 201, r.text
    return r.json()["incident_id"]


def _request(client, iid, hid="H-01"):
    r = client.post(f"/api/incidents/{iid}/reception-requests", json={"hospital_id": hid}, headers=as_user("u_dispatch"))
    assert r.status_code == 201, r.text
    return r.json()


def _resp(iid, based_on, rtype="ACK", hid="H-01", limitations=None, event_id=None):
    return {"event_id": event_id or str(uuid.uuid4()), "incident_id": iid, "hospital_id": hid, "response_type": rtype,
            "limitations": limitations or [], "responder_ref": "ED charge desk", "based_on_version": based_on}


def _ack(client, body, uid="u_coord1"):
    return client.post("/api/acknowledgements", json=body, headers=as_user(uid))


def _db_call(client, fn):
    return client.portal.call(fn)


def test_ack_creates_versioned_record_with_server_fields(client):
    from core.db import db
    iid = _incident(client)
    req = _request(client, iid)
    assert req["origin"] == "DISPATCHER" and req["status"] == "SENT" and req["arrival_window"]["eta_min_low"] >= 1
    forged = {**_resp(iid, 0), "confirmed_at": "2020-01-01T00:00:00Z", "version": 99}
    assert _ack(client, forged).status_code == 422
    r = _ack(client, _resp(iid, 0))
    assert r.status_code == 200, r.text
    ack = r.json()["acknowledgement"]
    assert ack["state"] == "ACKNOWLEDGED" and ack["evidence_source"] == "PORTAL" and ack["version"] >= 1

    async def doc():
        return await db.acknowledgements.find_one({"ack_id": ack["ack_id"]}, {"_id": 0})
    stored = _db_call(client, doc)
    assert stored["confirmed_at"].year >= 2025 and stored["valid_until"] > stored["valid_from"]
    assert stored["responder_ref"] == "HOSPITAL_COORDINATOR:u_coord1" and stored["request_id"] == req["request_id"]
    item = next(x for x in client.get("/api/hospital/requests", headers=as_user("u_coord1")).json()["requests"] if x["incident_id"] == iid)
    assert item["status"] == "RESPONDED" and item["response_version"] == ack["version"]
    assert item["latest_response"]["state"] == "ACKNOWLEDGED"
    text = str(client.get("/api/hospital/requests", headers=as_user("u_coord1")).json()).lower()
    assert "reserved" not in text and "guarantee" not in text and "patient_ref" not in text


def test_limitations_required_when_selected(client):
    iid = _incident(client)
    _request(client, iid)
    assert _ack(client, _resp(iid, 0, "ACK_LIMITED")).status_code == 422
    assert _ack(client, _resp(iid, 0, "ACK_LIMITED", limitations=["   "])).status_code == 422
    assert _ack(client, _resp(iid, 0, "ACK", limitations=["CT down"])).status_code == 422
    r = _ack(client, _resp(iid, 0, "ACK_LIMITED", limitations=["CT unavailable", ""]))
    assert r.status_code == 200 and r.json()["acknowledgement"]["limitations"] == ["CT unavailable"]


def test_coordinator_cannot_respond_for_another_hospital(client):
    iid = _incident(client)
    _request(client, iid, "H-02")
    assert _ack(client, _resp(iid, 0, hid="H-02"), uid="u_coord1").status_code == 403
    other = _ack(client, _resp(iid, 0, hid="H-02"), uid="u_coord2").json()["acknowledgement"]
    revoke = client.post(f"/api/acknowledgements/{other['ack_id']}/revoke", json={"event_id": str(uuid.uuid4()), "based_on_version": other["version"]},
                         headers=as_user("u_coord1"))
    assert revoke.status_code == 404
    no_request = _incident(client)
    assert _ack(client, _resp(no_request, 0)).status_code == 404
    assert client.post("/api/restrictions", json={"event_id": str(uuid.uuid4()), "hospital_id": "H-02", "scope": "x"}, headers=as_user("u_coord1")).status_code == 403
    for uid in ("u_dispatch", "u_amb", "u_admin"):
        assert _ack(client, _resp(iid, 0, hid="H-02"), uid=uid).status_code == 403


def test_revoke_then_stale_ack_rejected_and_newer_restores(client):
    iid = _incident(client)
    _request(client, iid)
    ack = _ack(client, _resp(iid, 0)).json()["acknowledgement"]
    v1 = ack["version"]
    r = client.post(f"/api/acknowledgements/{ack['ack_id']}/revoke", json={"event_id": str(uuid.uuid4()), "based_on_version": v1, "reason": "Trauma bay closed"},
                    headers=as_user("u_coord1"))
    assert r.status_code == 200, r.text
    v2 = r.json()["revoked_at_version"]
    assert v2 > v1
    stale = _ack(client, _resp(iid, v1))
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "STALE"
    item = next(x for x in client.get("/api/hospital/requests", headers=as_user("u_coord1")).json()["requests"] if x["incident_id"] == iid)
    assert item["latest_response"]["state"] == "REVOKED" and item["response_version"] == v2
    again = client.post(f"/api/acknowledgements/{ack['ack_id']}/revoke", json={"event_id": str(uuid.uuid4()), "based_on_version": v2}, headers=as_user("u_coord1"))
    assert again.status_code == 409
    fresh = _ack(client, _resp(iid, v2)).json()["acknowledgement"]
    assert fresh["version"] > v2 and fresh["state"] == "ACKNOWLEDGED"
    stale_revoke = client.post(f"/api/acknowledgements/{fresh['ack_id']}/revoke", json={"event_id": str(uuid.uuid4()), "based_on_version": v1}, headers=as_user("u_coord1"))
    assert stale_revoke.status_code == 409
    changes = client.get(f"/api/incidents/{iid}/timeline", headers=as_user("u_dispatch")).json()["changes"]
    assert "RECEPTION_REVOKED" in [c["action"] for c in changes]
    alerts = client.get("/api/console/summary", headers=as_user("u_dispatch")).json()["alerts"]
    assert any(a["type"] == "REVOKE" and a["incident_id"] == iid for a in alerts)


def test_replay_of_same_event_is_noop(client):
    from core.db import db
    iid = _incident(client)
    _request(client, iid)
    body = _resp(iid, 0)
    first = _ack(client, body)
    second = _ack(client, body)
    assert first.json()["duplicate"] is False and second.status_code == 200 and second.json()["duplicate"] is True

    async def count():
        return await db.acknowledgements.count_documents({"incident_id": iid}), await db.incident_events.count_documents({"incident_id": iid})
    assert _db_call(client, count) == (1, 1)
    other = _incident(client)
    _request(client, other)
    reused = _ack(client, {**body, "incident_id": other})
    assert reused.status_code == 409 and reused.json()["error"]["code"] == "EVENT_ID_REUSED"


def test_silence_timeout_writes_no_response_not_ack(client):
    from core.db import db
    from models import now_utc
    from services.ack_service import sweep_no_response
    iid = _incident(client)
    req = _request(client, iid)
    marked = client.portal.call(sweep_no_response, now_utc() + timedelta(minutes=10))
    assert req["request_id"] in marked
    assert client.portal.call(sweep_no_response, now_utc() + timedelta(minutes=10)) == []

    async def state():
        r = await db.verification_requests.find_one({"request_id": req["request_id"]})
        types = [e["type"] async for e in db.incident_events.find({"incident_id": iid})]
        return r["status"], types, await db.acknowledgements.count_documents({"incident_id": iid})
    status, types, acks = _db_call(client, state)
    assert status == "NO_RESPONSE" and types == ["NO_RESPONSE"] and acks == 0
    item = next(x for x in client.get("/api/hospital/requests", headers=as_user("u_coord1")).json()["requests"] if x["incident_id"] == iid)
    assert item["status"] == "NO_RESPONSE" and item["latest_response"] is None and item["response_version"] == 0
    late = _ack(client, _resp(iid, 0))
    assert late.status_code == 200, late.text


def test_phone_verification_and_portal_participation(client):
    iid = _incident(client)
    r = client.post(f"/api/incidents/{iid}/reception-requests", json={"hospital_id": "H-05"}, headers=as_user("u_dispatch"))
    assert r.status_code == 422 and r.json()["error"]["code"] == "NOT_PARTICIPATING"
    body = _resp(iid, 0, "UNABLE_TO_CONFIRM", hid="H-05")
    assert client.post("/api/phone-verifications", json=body, headers=as_user("u_coord1")).status_code == 403
    assert client.post("/api/phone-verifications", json={**body, "responder_ref": None}, headers=as_user("u_dispatch")).status_code == 422
    p = client.post("/api/phone-verifications", json=body, headers=as_user("u_dispatch"))
    assert p.status_code == 200, p.text
    assert p.json()["acknowledgement"]["evidence_source"] == "PHONE_RECORDED" and p.json()["acknowledgement"]["state"] == "UNKNOWN"
    _request(client, iid)
    assert client.post(f"/api/incidents/{iid}/reception-requests", json={"hospital_id": "H-01"}, headers=as_user("u_dispatch")).status_code == 409


def test_restriction_versioned_and_notifies_affected_incidents(client):
    iid = _incident(client)
    _request(client, iid)
    body = {"event_id": str(uuid.uuid4()), "hospital_id": "H-01", "scope": "Cath lab closed for maintenance", "capabilities_affected": ["CATH_LAB"]}
    r = client.post("/api/restrictions", json=body, headers=as_user("u_coord1"))
    assert r.status_code == 201, r.text
    assert iid in r.json()["affected_incidents"]
    v = r.json()["version"]
    r2 = client.post("/api/restrictions", json={**body, "event_id": str(uuid.uuid4())}, headers=as_user("u_coord1")).json()
    assert r2["version"] == v + 1
    assert client.post("/api/restrictions", json=body, headers=as_user("u_coord1")).json()["duplicate"] is True
    events = client.get(f"/api/incidents/{iid}/timeline", headers=as_user("u_dispatch")).json()
    assert [e["type"] for e in events["events"]].count("RESTRICTION") == 2
    assert "RESTRICTION_NOTICE" in [c["action"] for c in events["changes"]]
    portal = client.get("/api/hospital/requests", headers=as_user("u_coord1")).json()
    assert portal["restrictions"][0]["version"] == v + 1


def test_revocation_pushed_live_to_dispatcher(client, ws_tokens):
    iid = _incident(client)
    _request(client, iid)
    ack = _ack(client, _resp(iid, 0)).json()["acknowledgement"]
    with client.websocket_connect("/api/ws?token=u_dispatch") as ws:
        assert ws.receive_json()["type"] == "hello"
        client.post(f"/api/acknowledgements/{ack['ack_id']}/revoke", json={"event_id": str(uuid.uuid4()), "based_on_version": ack["version"]}, headers=as_user("u_coord1"))
        msg = ws.receive_json()
        assert msg["type"] == "ack.revoked" and msg["data"]["incident_id"] == iid


def test_ambulance_status_read_only_minimum_data(client):
    from core.db import db
    iid = _incident(client, amb="AMB-21")
    s = client.get("/api/ambulance/AMB-21/status", headers=as_user("u_amb")).json()
    assert s["incident"]["incident_id"] == iid and s["destination"] is None and s["route"] is None
    assert "observations" not in str(s) and "SYN-PT" not in str(s)
    assert client.get("/api/ambulance/AMB-99/status", headers=as_user("u_amb")).json()["incident"] is None
    assert client.get("/api/ambulance/AMB-21/status", headers=as_user("u_coord1")).status_code == 403
    _request(client, iid)
    ack = _ack(client, _resp(iid, 0, "ACK_LIMITED", limitations=["No neurosurgeon on call"])).json()["acknowledgement"]

    async def set_dest():  # test-only stand-in for the Step 09 human decision
        await db.incidents.update_one({"incident_id": iid}, {"$set": {"current_destination_id": "H-01"}})
    _db_call(client, set_dest)
    s = client.get("/api/ambulance/AMB-21/status", headers=as_user("u_amb")).json()
    assert s["destination"]["hospital_id"] == "H-01" and s["route"]["method"] == "STORED_STRAIGHT_LINE_ESTIMATE"
    assert s["reception"]["state"] == "ACKNOWLEDGED" and s["reception"]["limitations"] == ["No neurosurgeon on call"]
    client.post(f"/api/acknowledgements/{ack['ack_id']}/revoke", json={"event_id": str(uuid.uuid4()), "based_on_version": ack["version"]}, headers=as_user("u_coord1"))
    s = client.get("/api/ambulance/AMB-21/status", headers=as_user("u_amb")).json()
    assert s["reception"]["state"] == "REVOKED"
    assert [u["type"] for u in s["updates"]][:2] == ["REVOKE", "ACK_LIMITED"]


def test_responses_refused_for_closed_incident(client):
    from core.db import db
    iid = _incident(client)
    _request(client, iid)

    async def close():
        await db.incidents.update_one({"incident_id": iid}, {"$set": {"status": "CLOSED"}})
    _db_call(client, close)
    assert _ack(client, _resp(iid, 0)).status_code == 409
    phone = client.post("/api/phone-verifications", json={**_resp(iid, 0), "responder_ref": "ED desk"}, headers=as_user("u_dispatch"))
    assert phone.status_code == 409 and phone.json()["error"]["code"] == "INCIDENT_NOT_ACTIVE"



def test_expired_ack_never_shown_as_current():
    from datetime import datetime, timezone
    from services.ack_service import reception_state
    t = datetime(2026, 1, 1, tzinfo=timezone.utc)
    ack = {"status": "ACTIVE", "response_type": "ACK", "valid_from": t, "valid_until": t + timedelta(minutes=30), "limitations": []}
    assert reception_state(ack, t + timedelta(minutes=5))["state"] == "ACKNOWLEDGED"
    assert reception_state(ack, t + timedelta(minutes=30))["state"] == "EXPIRED"
    assert reception_state({**ack, "status": "REVOKED"}, t + timedelta(minutes=5))["state"] == "REVOKED"
    assert reception_state(None)["state"] == "UNKNOWN"
