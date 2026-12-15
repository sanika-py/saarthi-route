# Live Step 06 reception tests (requests, acks, revoke, stale, phone verification, restrictions, ambulance status) with REAL Clerk tokens.
import time
import uuid

import pytest

from test_live_clerk_rbac import DB, call, clerk_user, set_role, token_for

EMAILS = {"dispatcher": "dispatcher+clerk_test@example.com", "admin": "admin+clerk_test@example.com",
          "coordinator": "coordinator+clerk_test@example.com", "medcontrol": "medcontrol+clerk_test@example.com"}
AMB = "AMB-41"
INC_BODY = {"scenario": "TEST_ reception live", "priority": "UNKNOWN", "ambulance_id": AMB,
            "location": {"lat": 19.1, "lng": 72.9, "locality": "TEST_ locality", "data_source": "SYNTHETIC",
                         "location_reference": "TEST_ ref"}}


def eid():
    return "tst-" + uuid.uuid4().hex[:20]


@pytest.fixture(scope="module")
def U():
    ids = {k: clerk_user(e) for k, e in EMAILS.items()}
    toks = {k: token_for(v) for k, v in ids.items()}
    set_role(ids["coordinator"], "HOSPITAL_COORDINATOR", "H-01")
    return {"ids": ids, "tok": toks}


@pytest.fixture(scope="module")
def inc(U):
    r = call("POST", "/incidents", U["tok"]["dispatcher"], json=INC_BODY)
    assert r.status_code in (200, 201), r.text
    i = r.json()["incident_id"]
    yield i
    DB.incidents.delete_one({"incident_id": i})
    for c in ("incident_events", "acknowledgements", "verification_requests", "processed_events"):
        DB[c].delete_many({"incident_id": i})


def ack(tok, inc, rtype="ACK", based=0, hospital="H-01", **kw):
    body = {"event_id": eid(), "incident_id": inc, "hospital_id": hospital, "response_type": rtype, "based_on_version": based, **kw}
    return call("POST", "/acknowledgements", tok, json=body)


def latest(tok, inc):
    return next(r for r in call("GET", "/hospital/requests", tok).json()["requests"] if r["incident_id"] == inc)


def test_request_create_and_duplicate(U, inc):
    d = U["tok"]["dispatcher"]
    r = call("POST", f"/incidents/{inc}/reception-requests", d, json={"hospital_id": "H-01"})
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "SENT" and r.json()["arrival_window"]["eta_min_low"] <= r.json()["arrival_window"]["eta_min_high"]
    r2 = call("POST", f"/incidents/{inc}/reception-requests", d, json={"hospital_id": "H-01"})
    assert r2.status_code == 409
    r3 = call("POST", f"/incidents/{inc}/reception-requests", d, json={"hospital_id": "H-05"})
    assert r3.status_code == 422
    assert call("POST", f"/incidents/{inc}/reception-requests", U["tok"]["coordinator"], json={"hospital_id": "H-01"}).status_code == 403


def test_coordinator_sees_own_only(U, inc):
    d = call("GET", "/hospital/requests", U["tok"]["coordinator"]).json()
    assert d["hospital_id"] == "H-01"
    assert all(r["hospital_id"] == "H-01" for r in d["requests"])
    card = latest(U["tok"]["coordinator"], inc)
    assert card["response_version"] == 0 and card["latest_response"] is None
    assert call("GET", "/hospital/requests", U["tok"]["dispatcher"]).status_code == 403


def test_rbac_and_validation(U, inc):
    c = U["tok"]["coordinator"]
    assert ack(c, inc, hospital="H-02").status_code == 403
    for role in ("dispatcher", "admin", "medcontrol"):
        assert ack(U["tok"][role], inc).status_code == 403, role
    assert ack(c, inc, confirmed_at="2026-01-01T00:00:00Z").status_code == 422
    assert ack(c, inc, version=5).status_code == 422
    assert ack(c, inc, "ACK_LIMITED", limitations=["  "]).status_code == 422
    assert ack(c, inc, "ACK", limitations=["x"]).status_code == 422
    assert ack(c, "INC-9999").status_code in (404,)


def test_ack_flow_revoke_stale(U, inc):
    c = U["tok"]["coordinator"]
    body = {"event_id": eid(), "incident_id": inc, "hospital_id": "H-01", "response_type": "ACK", "based_on_version": 0}
    r = call("POST", "/acknowledgements", c, json=body)
    assert r.status_code == 200, r.text
    a = r.json()["acknowledgement"]
    assert a["state"] == "ACKNOWLEDGED" and a["evidence_source"] == "PORTAL" and a["version"] >= 1
    dup = call("POST", "/acknowledgements", c, json=body).json()
    assert dup["duplicate"] is True
    # stale: based_on 0 again
    s = ack(c, inc, based=0)
    assert s.status_code == 409 and "newer" in s.text
    v = latest(c, inc)["response_version"]
    r = ack(c, inc, "ACK_LIMITED", based=v, limitations=["TEST_ no CT after 22:00"])
    assert r.status_code == 200, r.text
    a2 = r.json()["acknowledgement"]
    assert a2["limitations"] == ["TEST_ no CT after 22:00"] and a2["version"] > a["version"]
    # old ack is superseded -> cannot revoke
    rv_old = call("POST", f"/acknowledgements/{a['ack_id']}/revoke", c, json={"event_id": eid(), "based_on_version": a2["version"]})
    assert rv_old.status_code == 409
    rv = call("POST", f"/acknowledgements/{a2['ack_id']}/revoke", c, json={"event_id": eid(), "based_on_version": a2["version"]})
    assert rv.status_code == 200, rv.text
    card = latest(c, inc)
    assert card["latest_response"]["state"] == "REVOKED" and card["response_version"] == rv.json()["revoked_at_version"]
    # stale tab acting on pre-revoke version
    assert ack(c, inc, based=a2["version"]).status_code == 409
    # revoked ack not revocable again
    assert call("POST", f"/acknowledgements/{a2['ack_id']}/revoke", c, json={"event_id": eid(), "based_on_version": card["response_version"]}).status_code == 409
    # timeline
    tl = call("GET", f"/incidents/{inc}/timeline", U["tok"]["dispatcher"]).json()
    assert "RECEPTION_REVOKED" in [x["action"] for x in tl["changes"]]
    # console candidate latest_response
    cands = call("GET", f"/incidents/{inc}/candidates", U["tok"]["dispatcher"]).json()["candidates"]
    h1 = [x for x in cands if x["hospital_id"] == "H-01"]
    if h1:
        assert h1[0]["latest_response"]["state"] == "REVOKED"
    # unable to confirm after revoke
    r = ack(c, inc, "UNABLE_TO_CONFIRM", based=card["response_version"])
    assert r.status_code == 200 and r.json()["acknowledgement"]["note"] == "Hospital unable to confirm"


def test_revoke_other_hospital_404(U):
    other = DB.acknowledgements.find_one({"hospital_id": {"$ne": "H-01"}}, {"ack_id": 1})
    ack_id = other["ack_id"] if other else "ACK-doesnotexist"
    r = call("POST", f"/acknowledgements/{ack_id}/revoke", U["tok"]["coordinator"], json={"event_id": eid(), "based_on_version": 1})
    assert r.status_code == 404


def test_phone_verification(U, inc):
    d = U["tok"]["dispatcher"]
    body = {"event_id": eid(), "incident_id": inc, "hospital_id": "H-05", "response_type": "ACK", "based_on_version": 0, "responder_ref": "TEST_ ED desk"}
    r = call("POST", "/phone-verifications", d, json=body)
    assert r.status_code == 200, r.text
    assert r.json()["acknowledgement"]["evidence_source"] == "PHONE_RECORDED"
    assert DB.acknowledgements.find_one({"ack_id": r.json()["acknowledgement"]["ack_id"]})["recorded_by"] == U["ids"]["dispatcher"]
    assert call("POST", "/phone-verifications", U["tok"]["coordinator"], json={**body, "event_id": eid()}).status_code == 403
    nb = {k: v for k, v in body.items() if k != "responder_ref"}
    assert call("POST", "/phone-verifications", d, json={**nb, "event_id": eid(), "based_on_version": 1}).status_code == 422


def test_ambulance_status(U, inc):
    r = call("GET", f"/ambulance/{AMB}/status", U["tok"]["dispatcher"])
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["incident"]["incident_id"] == inc and d["destination"] is None
    texts = [u["text"] for u in d["updates"]]
    assert "Hospital revoked its acknowledgement" in texts
    assert "observations" not in str(d)
    assert call("GET", f"/ambulance/{AMB}/status", U["tok"]["coordinator"]).status_code == 403
    assert call("GET", "/ambulance/XYZ/status", U["tok"]["dispatcher"]).status_code == 404
    assert call("GET", f"/ambulance/{AMB}/status").status_code == 401
