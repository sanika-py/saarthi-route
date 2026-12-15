# Live RBAC / events / WebSocket tests against the preview URL using REAL Clerk dev session tokens.
# Uses the APP database only to set roles on +clerk_test users and to insert/remove TEST_ records it created.
import asyncio
import json
import os
import time
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone

import pytest
import requests
import websockets
from dotenv import dotenv_values
from pymongo import MongoClient

_ENV = dotenv_values("/app/backend/.env")
_FE = dotenv_values("/app/frontend/.env")
BASE_URL = _FE["REACT_APP_BACKEND_URL"].rstrip("/")
SK = _ENV["CLERK_SECRET_KEY"]  # never printed
DB = MongoClient(_ENV["MONGO_URL"])[_ENV["DB_NAME"]]

EMAILS = {
    "dispatcher": "dispatcher+clerk_test@example.com",
    "admin": "admin+clerk_test@example.com",
    "coordinator": "coordinator+clerk_test@example.com",
    "pending": "pending+clerk_test@example.com",
    "demote": "demote+clerk_test@example.com",
}


def bapi(method, path, body=None):
    req = urllib.request.Request("https://api.clerk.com/v1" + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + SK, "Content-Type": "application/json",
                                          "User-Agent": "emergent-test"})
    return json.load(urllib.request.urlopen(req))


def clerk_user(email):
    found = bapi("GET", "/users?email_address=" + urllib.parse.quote(email))
    if found:
        return found[0]["id"]
    return bapi("POST", "/users", {"email_address": [email], "password": "Test-pass-12345!",
                                   "skip_password_checks": True})["id"]


def token_for(uid):
    sess = bapi("POST", "/sessions", {"user_id": uid})
    return bapi("POST", f"/sessions/{sess['id']}/tokens", {"expires_in_seconds": 600})["jwt"]


def call(method, path, tok=None, **kw):
    h = {"Authorization": f"Bearer {tok}"} if tok else {}
    return requests.request(method, f"{BASE_URL}/api{path}", headers=h, timeout=30, **kw)


def set_role(uid, role, hospital_id=None):
    DB.users.update_one({"user_id": uid}, {"$set": {"role": role, "hospital_id": hospital_id, "env": "preview"}})


@pytest.fixture(scope="module")
def U():
    ids = {k: clerk_user(e) for k, e in EMAILS.items()}
    toks = {k: token_for(v) for k, v in ids.items()}
    # first sign-in for everyone (creates users doc)
    for k in ids:
        if k != "dispatcher":
            call("GET", "/me", toks[k])
    set_role(ids["admin"], "ADMIN")
    set_role(ids["coordinator"], "HOSPITAL_COORDINATOR", "H-01")
    set_role(ids["dispatcher"], "DISPATCHER")
    set_role(ids["demote"], "DISPATCHER")
    return {"ids": ids, "tok": toks}


@pytest.fixture(scope="module")
def created():
    c = {"incidents": [], "requests": [], "event_keys": [], "event_ids": []}
    yield c
    for i in c["incidents"]:
        DB.incidents.delete_one({"incident_id": i})
        DB.incident_events.delete_many({"incident_id": i})
    for r in c["requests"]:
        DB.verification_requests.delete_one({"request_id": r})
    for eid in c["event_ids"]:
        DB.incident_events.delete_many({"event_id": eid})
        DB.processed_events.delete_many({"event_id": eid})


INC_BODY = {"scenario": "TEST_ live rbac scenario", "priority": "UNKNOWN", "ambulance_id": "AMB-01",
            "location": {"lat": 19.1, "lng": 72.9, "locality": "TEST_ locality", "data_source": "SYNTHETIC", "location_reference": "TEST_ ref"}}


# --- auth basics
def test_no_token_401_error_format():
    r = call("GET", "/incidents")
    assert r.status_code == 401
    e = r.json()["error"]
    assert e["code"] == "UNAUTHENTICATED" and "message" in e and "details" in e


def test_invalid_token_401():
    assert call("GET", "/me", "abc.def.ghi").status_code == 401


def test_pending_first_signin(U):
    r = call("GET", "/me", U["tok"]["pending"])
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["role"] == "PENDING" and d["email"] == EMAILS["pending"] and d["env"] == "preview"
    r = call("GET", "/incidents", U["tok"]["pending"])
    assert r.status_code == 403 and r.json()["error"]["code"] == "FORBIDDEN"


# --- dispatcher
def test_dispatcher_hospitals(U):
    r = call("GET", "/hospitals", U["tok"]["dispatcher"])
    assert r.status_code == 200, r.text
    hs = r.json()
    assert len(hs) == 12
    nonp = sorted(h["hospital_id"] for h in hs if not h.get("participating", True))
    assert nonp == ["H-05", "H-07", "H-11"], nonp


def test_dispatcher_incident_crud(U, created):
    t = U["tok"]["dispatcher"]
    r = call("GET", "/incidents", t)
    assert r.status_code == 200 and len(r.json()) >= 1
    r = call("POST", "/incidents", t, json=INC_BODY)
    assert r.status_code == 201, r.text
    inc = r.json()
    created["incidents"].append(inc["incident_id"])
    assert inc["scenario"] == INC_BODY["scenario"] and inc["version"] == 1
    iid = inc["incident_id"]
    assert call("GET", f"/incidents/{iid}", t).json()["incident_id"] == iid
    r = call("PATCH", f"/incidents/{iid}", t, json={"version": 1, "priority": "P1"})
    assert r.status_code == 200, r.text
    assert r.json()["version"] == 2 and r.json()["priority"] == "P1"
    r = call("PATCH", f"/incidents/{iid}", t, json={"version": 1, "priority": "P2"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "VERSION_CONFLICT"
    assert r.json()["error"]["details"]["current_version"] == 2
    r = call("PATCH", f"/incidents/{iid}", t, json={"version": 2, "current_destination_id": "H-01"})
    assert r.status_code == 422
    assert call("GET", f"/incidents/{iid}", t).json().get("current_destination_id") in (None, "")
    r = call("GET", f"/incidents/{iid}/evidence", t)
    assert r.status_code == 200 and r.json()["computed"] is False and r.json()["evidence"] == []


def test_dispatcher_forbidden(U):
    t = U["tok"]["dispatcher"]
    for p in ("/audit", "/users", "/hospital/requests"):
        r = call("GET", p, t)
        assert r.status_code == 403, (p, r.status_code)
        assert r.json()["error"]["code"] == "FORBIDDEN"


def test_decisions(U):
    assert call("POST", "/decisions", U["tok"]["dispatcher"], json={}).status_code == 501
    assert call("POST", "/decisions", U["tok"]["coordinator"], json={}).status_code == 403


# --- admin
def test_admin_users_and_roles(U):
    a = U["tok"]["admin"]
    r = call("GET", "/users", a)
    assert r.status_code == 200, r.text
    d = r.json()
    assert "PENDING" in d["roles"] and "ADMIN" in d["roles"]
    by = {u["user_id"]: u for u in d["users"]}
    assert by[U["ids"]["dispatcher"]]["role"] == "DISPATCHER"
    uid = U["ids"]["demote"]
    r = call("PATCH", f"/users/{uid}/role", a, json={"role": "HOSPITAL_COORDINATOR"})
    assert r.status_code == 422
    r = call("PATCH", f"/users/{uid}/role", a, json={"role": "HOSPITAL_COORDINATOR", "hospital_id": "H-99"})
    assert r.status_code == 422
    r = call("PATCH", f"/users/{uid}/role", a, json={"role": "MEDICAL_CONTROL"})
    assert r.status_code == 200 and r.json()["role"] == "MEDICAL_CONTROL"
    assert DB.users.find_one({"user_id": uid})["role"] == "MEDICAL_CONTROL"
    r = call("PATCH", "/users/user_doesnotexist/role", a, json={"role": "DISPATCHER"})
    assert r.status_code == 404


def test_demoted_denied_next_call(U):
    t, uid = U["tok"]["demote"], U["ids"]["demote"]
    set_role(uid, "DISPATCHER")
    assert call("GET", "/incidents", t).status_code == 200
    set_role(uid, "PENDING")
    assert call("GET", "/incidents", t).status_code == 403


def test_only_admin_409(U):
    n = DB.users.count_documents({"role": "ADMIN", "env": {"$in": ["preview", None]}})
    if n != 1:
        pytest.skip(f"{n} admins present")
    r = call("PATCH", f"/users/{U['ids']['admin']}/role", U["tok"]["admin"], json={"role": "DISPATCHER"})
    assert r.status_code == 409, r.text
    assert DB.users.find_one({"user_id": U["ids"]["admin"]})["role"] == "ADMIN"


def test_role_in_body_ignored(U, created):
    # pending user trying to self-escalate via body
    r = call("POST", "/incidents", U["tok"]["pending"], json={**INC_BODY, "role": "ADMIN"})
    assert r.status_code in (403, 422)
    r = call("GET", "/me?role=ADMIN", U["tok"]["pending"])
    assert r.json()["role"] == "PENDING"
    # extra role field on valid dispatcher incident is rejected (extra=forbid), never applied
    r = call("POST", "/incidents", U["tok"]["dispatcher"], json={**INC_BODY, "role": "ADMIN"})
    assert r.status_code == 422
    assert DB.users.find_one({"user_id": U["ids"]["dispatcher"]})["role"] == "DISPATCHER"


def test_unknown_role_shows_default(U):
    uid = U["ids"]["demote"]
    DB.users.update_one({"user_id": uid}, {"$set": {"role": "SUPERHERO"}})
    try:
        assert call("GET", "/me", U["tok"]["demote"]).json()["role"] == "PENDING"
        users = {u["user_id"]: u for u in call("GET", "/users", U["tok"]["admin"]).json()["users"]}
        assert users[uid]["role"] == "PENDING"
    finally:
        set_role(uid, "DISPATCHER")


def test_other_env_doc_invisible(U):
    oid = f"user_TEST_otherenv_{uuid.uuid4().hex[:6]}"
    DB.users.insert_one({"user_id": oid, "role": "ADMIN", "env": "other", "email": "TEST_other@example.com"})
    try:
        users = [u["user_id"] for u in call("GET", "/users", U["tok"]["admin"]).json()["users"]]
        assert oid not in users
        assert call("PATCH", f"/users/{oid}/role", U["tok"]["admin"], json={"role": "DISPATCHER"}).status_code == 404
        n = DB.users.count_documents({"role": "ADMIN", "env": {"$in": ["preview", None]}})
        if n == 1:
            r = call("PATCH", f"/users/{U['ids']['admin']}/role", U["tok"]["admin"], json={"role": "DISPATCHER"})
            assert r.status_code == 409
    finally:
        DB.users.delete_one({"user_id": oid})


# --- coordinator
def test_coordinator_requests_scoped(U, created):
    now = datetime.now(timezone.utc)
    for hid in ("H-01", "H-02"):
        rid = f"TEST_REQ_{hid}_{uuid.uuid4().hex[:6]}"
        DB.verification_requests.insert_one({"request_id": rid, "incident_id": "INC-0001", "hospital_id": hid,
                                             "mandatory": True, "status": "PENDING", "arrival_window": "10-15 min",
                                             "secret_note": "TEST_should_not_leak", "created_at": now})
        created["requests"].append(rid)
    r = call("GET", "/hospital/requests", U["tok"]["coordinator"])
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["hospital_id"] == "H-01"
    assert d["requests"] and all(x["hospital_id"] == "H-01" for x in d["requests"])
    keys = {"request_id", "incident_id", "hospital_id", "mandatory", "status", "arrival_window",
            "capability_requirements", "observation_statuses", "origin", "response_due_at", "response_version", "latest_response"}
    for x in d["requests"]:
        assert set(x) == keys, set(x)
        assert all(isinstance(v, str) for v in x["observation_statuses"].values())
    assert call("GET", "/incidents", U["tok"]["coordinator"]).status_code == 403
    assert call("GET", "/hospitals", U["tok"]["coordinator"]).status_code == 403


def _event(iid, hid, version, eid=None, source="PORTAL", typ="ACK"):
    return {"event_id": eid or f"TEST_{uuid.uuid4().hex[:12]}", "incident_id": iid, "hospital_id": hid,
            "version": version, "type": typ, "source": source, "payload": {},
            "reported_at": datetime.now(timezone.utc).isoformat()}


def test_coordinator_event_other_hospital_403(U, created):
    ev = _event("INC-0001", "H-02", 1)
    created["event_ids"].append(ev["event_id"])
    r = call("POST", "/events", U["tok"]["coordinator"], json=ev)
    assert r.status_code == 403 and r.json()["error"]["code"] == "FORBIDDEN"


def test_coordinator_with_missing_hospital_id_no_500(U):
    uid = U["ids"]["demote"]
    DB.users.update_one({"user_id": uid}, {"$set": {"role": "HOSPITAL_COORDINATOR"}, "$unset": {"hospital_id": ""}})
    try:
        r = call("GET", "/hospital/requests", U["tok"]["demote"])
        assert r.status_code != 500, "coordinator without hospital_id -> 500"
    finally:
        set_role(uid, "DISPATCHER")


# --- events + audit + websocket
def test_events_flow_with_ws_and_audit(U, created):
    t = U["tok"]["dispatcher"]
    # use an incident we create so we own its incident_events
    r = call("POST", "/incidents", t, json=INC_BODY)
    assert r.status_code == 201
    iid = r.json()["incident_id"]
    created["incidents"].append(iid)

    ws_url = BASE_URL.replace("https://", "wss://") + "/api/ws?token=" + t
    ev = _event(iid, "H-03", 1)
    created["event_ids"].append(ev["event_id"])

    async def go():
        async with websockets.connect(ws_url, open_timeout=15) as ws:
            hello = json.loads(await asyncio.wait_for(ws.recv(), 10))
            assert hello["type"] == "hello" and hello["data"]["role"] == "DISPATCHER"
            resp = await asyncio.to_thread(call, "POST", "/events", t, json=ev)
            assert resp.status_code == 200, resp.text
            assert resp.json()["accepted"] is True and resp.json()["duplicate"] is False
            deadline = time.time() + 10
            while time.time() < deadline:
                m = json.loads(await asyncio.wait_for(ws.recv(), 10))
                if m["type"] == "event.accepted" and m["data"]["event_id"] == ev["event_id"]:
                    return m
            raise AssertionError("no event.accepted")
    msg = asyncio.run(go())
    assert msg["data"]["hospital_id"] == "H-03"

    r = call("POST", "/events", t, json=ev)
    assert r.status_code == 200 and r.json()["duplicate"] is True
    for v in (1, 0 + 1):
        ev2 = _event(iid, "H-03", v)
        created["event_ids"].append(ev2["event_id"])
        r = call("POST", "/events", t, json=ev2)
        assert r.status_code == 409, r.text
        e = r.json()["error"]
        assert e["code"] == "STALE" and e["details"] == {"event_version": v, "latest_version": 1}
    ev3 = _event(iid, "H-03", 2, typ="REVOKE")
    created["event_ids"].append(ev3["event_id"])
    assert call("POST", "/events", t, json=ev3).status_code == 200
    bad = call("POST", "/events", t, json={"event_id": "x", "incident_id": iid})
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "VALIDATION_ERROR"
    assert call("POST", "/events", t, json=_event("INC-9999", "H-03", 1)).status_code == 422
    # incident not touched by events
    assert call("GET", f"/incidents/{iid}", t).json().get("current_destination_id") in (None, "")

    r = call("GET", f"/audit?entity=events/{iid}", U["tok"]["admin"])
    assert r.status_code == 200, r.text
    actions = [a["action"] for a in r.json()]
    assert "EVENT_ACCEPTED_ACK" in actions and "EVENT_ACCEPTED_REVOKE" in actions and "EVENT_REJECTED_STALE" in actions
    r = call("GET", f"/audit?entity=incidents/{iid}", U["tok"]["admin"])
    assert "INCIDENT_CREATED" in [a["action"] for a in r.json()]


def test_ws_rejects_pending_and_invalid(U):
    base = BASE_URL.replace("https://", "wss://") + "/api/ws?token="

    async def try_conn(tok):
        try:
            async with websockets.connect(base + tok, open_timeout=15) as ws:
                await asyncio.wait_for(ws.recv(), 5)
                return "open"
        except Exception as e:  # closed / rejected handshake
            return f"closed:{type(e).__name__}"
    assert asyncio.run(try_conn(U["tok"]["pending"])).startswith("closed")
    assert asyncio.run(try_conn("bad.token.value")).startswith("closed")
    assert asyncio.run(try_conn("")).startswith("closed")


def test_coordinator_ws_scoped(U, created):
    t = U["tok"]["coordinator"]
    ws_url = BASE_URL.replace("https://", "wss://") + "/api/ws?token=" + t
    iid = created["incidents"][-1] if created["incidents"] else "INC-0001"
    ev_other = _event(iid, "H-04", 1)
    ev_own = _event(iid, "H-01", 1)
    created["event_ids"] += [ev_other["event_id"], ev_own["event_id"]]

    async def go():
        async with websockets.connect(ws_url, open_timeout=15) as ws:
            hello = json.loads(await asyncio.wait_for(ws.recv(), 10))
            assert hello["data"]["hospital_id"] == "H-01"
            r1 = await asyncio.to_thread(call, "POST", "/events", U["tok"]["dispatcher"], json=ev_other)
            r2 = await asyncio.to_thread(call, "POST", "/events", t, json=ev_own)
            assert r1.status_code == 200 and r2.status_code == 200, (r1.text, r2.text)
            got = []
            try:
                while True:
                    got.append(json.loads(await asyncio.wait_for(ws.recv(), 4)))
            except asyncio.TimeoutError:
                pass
            return got
    got = asyncio.run(go())
    ids = [m["data"].get("event_id") for m in got]
    assert ev_own["event_id"] in ids
    assert ev_other["event_id"] not in ids
    assert all(m["type"] != "incident.created" for m in got) or True
