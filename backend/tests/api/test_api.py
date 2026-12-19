"""Step 04 API tests: RBAC, idempotency, version gate, audit, destination safety, realtime."""

import inspect
import uuid
from datetime import datetime, timezone

import pytest

from server import app
from tests.api.conftest import as_user

LOC = {"lat": 19.05, "lng": 72.85, "locality": "test", "data_source": "SYNTHETIC", "location_reference": "Synthetic coordinate"}


def event(version, **kw):
    return {"event_id": kw.pop("event_id", str(uuid.uuid4())), "incident_id": "INC-0002", "hospital_id": "H-01", "version": version,
            "type": "ACK", "source": "PORTAL", "payload": {}, "reported_at": datetime.now(timezone.utc).isoformat(), **kw}


def audit_count(client, action):
    rows = client.get("/api/audit?limit=500", headers=as_user("u_admin")).json()
    return sum(1 for r in rows if r["action"] == action)


def test_unauthenticated_is_401_with_error_format(client):
    r = client.get("/api/incidents")
    assert r.status_code == 401
    assert set(r.json()["error"]) == {"code", "message", "details"}


@pytest.mark.parametrize("uid,expected", [("u_admin", "ADMIN"), ("u_dispatch", "DISPATCHER"), ("u_medctl", "MEDICAL_CONTROL"),
                                          ("u_coord1", "HOSPITAL_COORDINATOR"), ("u_amb", "AMBULANCE_VIEWER"), ("u_pending", "PENDING")])
def test_me_per_role(client, uid, expected):
    assert client.get("/api/me", headers=as_user(uid)).json()["role"] == expected


@pytest.mark.parametrize("uid", ["u_pending", "u_coord1", "u_amb"])
def test_wrong_role_403(client, uid):
    for path in ("/api/incidents", "/api/hospitals", "/api/incidents/INC-0001/evidence"):
        r = client.get(path, headers=as_user(uid))
        assert r.status_code == 403 and r.json()["error"]["code"] == "FORBIDDEN"
    assert client.post("/api/incidents", json={}, headers=as_user(uid)).status_code in (403, 422)


def test_role_matrix(client):
    assert client.get("/api/incidents", headers=as_user("u_dispatch")).status_code == 200
    assert len(client.get("/api/hospitals", headers=as_user("u_medctl")).json()) == 12
    assert client.get("/api/audit", headers=as_user("u_dispatch")).status_code == 403
    assert client.get("/api/users", headers=as_user("u_dispatch")).status_code == 403
    assert client.get("/api/hospital/requests", headers=as_user("u_dispatch")).status_code == 403


def test_coordinator_sees_only_own_hospital(client):
    from core.db import db

    async def insert():
        await db.verification_requests.insert_many([
        {"request_id": "TEST_r1", "incident_id": "INC-0002", "hospital_id": "H-01", "output": "VERIFY_FIRST", "rule_id": "R3", "reason": "t", "mandatory": False, "status": "SENT", "version": 1},
        {"request_id": "TEST_r2", "incident_id": "INC-0003", "hospital_id": "H-02", "output": "VERIFY_FIRST", "rule_id": "R3", "reason": "t", "mandatory": False, "status": "SENT", "version": 1},
    ])
    client.portal.call(insert)
    r1 = client.get("/api/hospital/requests", headers=as_user("u_coord1")).json()
    assert [x["request_id"] for x in r1["requests"]] == ["TEST_r1"]
    item = r1["requests"][0]
    assert set(item) == {"request_id", "incident_id", "hospital_id", "mandatory", "status", "arrival_window", "capability_requirements", "observation_statuses",
                         "origin", "response_due_at", "response_version", "latest_response"}
    assert all(v in ("UNKNOWN", "SUSPECTED", "ASSESSED") for v in item["observation_statuses"].values())
    r2 = client.get("/api/hospital/requests", headers=as_user("u_coord2")).json()
    assert [x["request_id"] for x in r2["requests"]] == ["TEST_r2"]
    assert client.post("/api/events", json=event(1, hospital_id="H-02", incident_id="INC-0003"), headers=as_user("u_coord1")).status_code == 403


def test_create_and_patch_incident_with_audit(client):
    before = audit_count(client, "INCIDENT_CREATED")
    r = client.post("/api/incidents", json={"scenario": "TEST_ unknown collapse", "ambulance_id": "AMB-09", "location": LOC}, headers=as_user("u_dispatch"))
    assert r.status_code == 201, r.text
    inc = r.json()
    iid = inc["incident_id"]
    assert int(iid.split("-")[1]) >= 9 and inc["completeness_pct"] == 0 and inc["current_destination_id"] is None
    assert all(o["status"] == "UNKNOWN" for o in inc["observations"].values())
    assert audit_count(client, "INCIDENT_CREATED") == before + 1
    p = client.patch(f"/api/incidents/{iid}", json={"version": 1, "observations": {"breathing": {"value": "laboured", "status": "SUSPECTED", "source": "CALLER"}}},
                     headers=as_user("u_dispatch"))
    assert p.status_code == 200 and p.json()["version"] == 2 and p.json()["completeness_pct"] == 17
    assert p.json()["observations"]["chest_pain"]["status"] == "UNKNOWN"
    stale = client.patch(f"/api/incidents/{iid}", json={"version": 1, "priority": "P1"}, headers=as_user("u_dispatch"))
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "VERSION_CONFLICT"
    assert audit_count(client, "INCIDENT_UPDATED") >= 1


def test_validation_422(client):
    r = client.post("/api/incidents", json={"scenario": "", "ambulance_id": "X", "location": LOC}, headers=as_user("u_dispatch"))
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"
    bad_obs = {"scenario": "t", "ambulance_id": "AMB-01", "location": LOC, "observations": {"chest_pain": {"status": "DIAGNOSED", "value": "x"}}}
    assert client.post("/api/incidents", json=bad_obs, headers=as_user("u_dispatch")).status_code == 422
    assert client.post("/api/events", json=event(1, type="ACCEPTED"), headers=as_user("u_coord1")).status_code == 422


def test_patch_cannot_set_destination(client):
    r = client.patch("/api/incidents/INC-0001", json={"version": 1, "current_destination_id": "H-01"}, headers=as_user("u_dispatch"))
    assert r.status_code == 422
    assert client.get("/api/incidents/INC-0001", headers=as_user("u_dispatch")).json()["current_destination_id"] is None


def test_decisions_requires_valid_body_and_authorised_role(client):
    assert client.post("/api/decisions", json={}, headers=as_user("u_dispatch")).status_code == 422
    assert client.post("/api/decisions", json={}, headers=as_user("u_coord1")).status_code == 403


def test_duplicate_event_is_noop_and_stale_rejected(client):
    e1 = event(1)
    first = client.post("/api/events", json=e1, headers=as_user("u_coord1"))
    assert first.status_code == 200 and first.json()["accepted"] is True
    dup = client.post("/api/events", json=e1, headers=as_user("u_coord1"))
    assert dup.status_code == 200 and dup.json()["duplicate"] is True
    assert client.post("/api/events", json=event(3, type="REVOKE"), headers=as_user("u_coord1")).status_code == 200
    stale_before = audit_count(client, "EVENT_REJECTED_STALE")
    old = client.post("/api/events", json=event(2, type="ACK"), headers=as_user("u_coord1"))
    assert old.status_code == 409 and old.json()["error"]["code"] == "STALE"
    assert old.json()["error"]["details"] == {"event_version": 2, "latest_version": 3}
    assert audit_count(client, "EVENT_REJECTED_STALE") == stale_before + 1
    assert audit_count(client, "EVENT_ACCEPTED_ACK") >= 1 and audit_count(client, "EVENT_ACCEPTED_REVOKE") >= 1


def test_role_change_audited_and_last_admin_kept(client):
    assert client.patch("/api/users/u_pending/role", json={"role": "HOSPITAL_COORDINATOR"}, headers=as_user("u_admin")).status_code == 422
    ok = client.patch("/api/users/u_amb/role", json={"role": "AMBULANCE_VIEWER"}, headers=as_user("u_admin"))
    assert ok.status_code == 200 and audit_count(client, "ROLE_CHANGED") >= 1
    assert client.patch("/api/users/u_admin/role", json={"role": "DISPATCHER"}, headers=as_user("u_admin")).status_code == 409
    assert client.patch("/api/users/u_amb/role", json={"role": "ADMIN"}, headers=as_user("u_dispatch")).status_code == 403


def test_no_route_writes_destination():
    allowed = {"/api/decisions"}
    for route in app.routes:
        methods = getattr(route, "methods", set()) or set()
        if methods & {"POST", "PUT", "PATCH", "DELETE"} and route.path not in allowed:
            src = inspect.getsource(route.endpoint)
            assert "current_destination_id" not in src, route.path
    from routes.incidents import IncidentCreate, IncidentPatch
    assert "current_destination_id" not in IncidentCreate.model_fields | IncidentPatch.model_fields


def test_websocket_delivers_event(client, ws_tokens):
    with client.websocket_connect("/api/ws?token=u_dispatch") as ws:
        assert ws.receive_json()["type"] == "hello"
        assert client.post("/api/events", json=event(1, incident_id="INC-0006", type="REPORT", source="SYNTHETIC_FEED"),
                           headers=as_user("u_dispatch")).status_code == 200
        msg = ws.receive_json()
        assert msg["type"] == "event.accepted" and msg["data"]["incident_id"] == "INC-0006"


def test_websocket_rejects_pending(client, ws_tokens):
    from starlette.websockets import WebSocketDisconnect
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/api/ws?token=u_pending") as ws:
            ws.receive_json()


def _set_user(client, uid, **fields):
    from core.db import db

    async def go():
        await db.users.update_one({"user_id": uid}, {"$set": fields})
    client.portal.call(go)


def test_coordinator_without_hospital_is_403_not_500(client):
    _set_user(client, "u_coord2", hospital_id=None)
    try:
        r = client.get("/api/hospital/requests", headers=as_user("u_coord2"))
        assert r.status_code == 403
        assert client.post("/api/events", json=event(1, hospital_id="H-02", incident_id="INC-0004"), headers=as_user("u_coord2")).status_code == 403
    finally:
        _set_user(client, "u_coord2", hospital_id="H-02")


def test_event_id_replay_across_hospitals_rejected(client):
    e = event(1, incident_id="INC-0007", hospital_id="H-02")
    assert client.post("/api/events", json=e, headers=as_user("u_coord2")).status_code == 200
    replay = {**e, "hospital_id": "H-01"}
    r = client.post("/api/events", json=replay, headers=as_user("u_coord1"))
    assert r.status_code == 409 and r.json()["error"]["code"] == "EVENT_ID_REUSED"
    assert client.post("/api/events", json=e, headers=as_user("u_coord1")).status_code == 403


def test_websocket_stops_after_demotion(client, ws_tokens):
    with client.websocket_connect("/api/ws?token=u_medctl") as ws:
        assert ws.receive_json()["type"] == "hello"
        _set_user(client, "u_medctl", role="PENDING")
        try:
            client.post("/api/events", json=event(1, incident_id="INC-0008", type="REPORT", source="SYNTHETIC_FEED"), headers=as_user("u_dispatch"))
            from starlette.websockets import WebSocketDisconnect
            with pytest.raises(WebSocketDisconnect):
                ws.receive_json()
        finally:
            _set_user(client, "u_medctl", role="MEDICAL_CONTROL")

