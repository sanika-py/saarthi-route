# Live Step 05 console tests (candidates, timeline, summary, RBAC, WS live refresh) with REAL Clerk tokens.
import asyncio
import json

import pytest
import websockets

from test_live_clerk_rbac import BASE_URL, DB, call, clerk_user, set_role, token_for

EMAILS = {"dispatcher": "dispatcher+clerk_test@example.com", "admin": "admin+clerk_test@example.com",
          "coordinator": "coordinator+clerk_test@example.com", "pending": "pending+clerk_test@example.com",
          "medcontrol": "medcontrol+clerk_test@example.com"}

INC_BODY = {"scenario": "TEST_ console live", "priority": "UNKNOWN", "ambulance_id": "AMB-12",
            "location": {"lat": 19.1, "lng": 72.9, "locality": "TEST_ locality", "data_source": "SYNTHETIC",
                         "location_reference": "TEST_ ref"}}


@pytest.fixture(scope="module")
def U():
    ids = {k: clerk_user(e) for k, e in EMAILS.items()}
    toks = {k: token_for(v) for k, v in ids.items()}
    call("GET", "/me", toks["medcontrol"])
    set_role(ids["medcontrol"], "MEDICAL_CONTROL")
    set_role(ids["dispatcher"], "DISPATCHER")
    set_role(ids["admin"], "ADMIN")
    set_role(ids["coordinator"], "HOSPITAL_COORDINATOR", "H-01")
    return {"ids": ids, "tok": toks}


@pytest.fixture(scope="module")
def created():
    c = []
    yield c
    for i in c:
        DB.incidents.delete_one({"incident_id": i})
        DB.incident_events.delete_many({"incident_id": i})


def test_summary_rbac(U):
    for role in ("dispatcher", "medcontrol", "admin"):
        r = call("GET", "/console/summary", U["tok"][role])
        assert r.status_code == 200, (role, r.text)
        d = r.json()
        assert isinstance(d["active_incidents"], int) and d["active_incidents"] >= 8
        assert isinstance(d["alerts"], list)
    assert call("GET", "/console/summary", U["tok"]["coordinator"]).status_code == 403
    assert call("GET", "/console/summary", U["tok"]["pending"]).status_code == 403
    assert call("GET", "/console/summary").status_code == 401


def test_seeded_incidents_listed(U):
    ids = [i["incident_id"] for i in call("GET", "/incidents", U["tok"]["dispatcher"]).json()]
    for n in range(1, 9):
        assert f"INC-000{n}" in ids


def test_candidates_inc0002_cardiac(U):
    d = call("GET", "/incidents/INC-0002/candidates", U["tok"]["dispatcher"]).json()
    assert sorted(c["hospital_id"] for c in d["candidates"]) == ["H-01", "H-02", "H-03", "H-09"]
    assert d["abstain"] is None
    etas = [c["route"]["eta_min_low"] for c in d["candidates"]]
    assert etas == sorted(etas)
    for c in d["candidates"]:
        assert c["evidence"]["state"] == "UNKNOWN" and c["evidence"]["age_min"] is None
        assert c["route"]["method"] == "STORED_STRAIGHT_LINE_ESTIMATE"
        assert c["route"]["eta_min_low"] <= c["route"]["eta_min_high"]
        assert "readiness" not in json.dumps(c).lower()


def test_candidates_inc0004_and_0005(U):
    d4 = call("GET", "/incidents/INC-0004/candidates", U["tok"]["dispatcher"]).json()
    assert [c["hospital_id"] for c in d4["candidates"]] == ["H-05"]
    assert d4["candidates"][0]["participating"] is False
    d5 = call("GET", "/incidents/INC-0005/candidates", U["tok"]["dispatcher"]).json()
    assert d5["candidates"] == [] and d5["abstain"]["rule_id"] == "R0"


def test_candidates_404_and_rbac(U):
    assert call("GET", "/incidents/INC-9999/candidates", U["tok"]["dispatcher"]).status_code == 404
    assert call("GET", "/incidents/INC-0002/candidates", U["tok"]["coordinator"]).status_code == 403
    assert call("GET", "/incidents/INC-0002/timeline", U["tok"]["coordinator"]).status_code == 403


def test_create_unknown_patch_requirements_timeline(U, created):
    t = U["tok"]["dispatcher"]
    r = call("POST", "/incidents", t, json=INC_BODY)
    assert r.status_code in (200, 201), r.text
    inc = r.json()
    created.append(inc["incident_id"])
    assert inc["completeness_pct"] == 0
    # broad set
    d = call("GET", f"/incidents/{inc['incident_id']}/candidates", t).json()
    assert d["broad_set"] is True and len(d["candidates"]) > 4
    # medical control patches requirements
    m = U["tok"]["medcontrol"]
    r = call("PATCH", f"/incidents/{inc['incident_id']}", m, json={"version": inc["version"], "capability_requirements": ["CATH_LAB"]})
    assert r.status_code == 200, r.text
    d = call("GET", f"/incidents/{inc['incident_id']}/candidates", t).json()
    assert d["requirements"] == ["CATH_LAB"]
    assert all("CATH_LAB" in c["declared_capabilities"] for c in d["candidates"])
    tl = call("GET", f"/incidents/{inc['incident_id']}/timeline", t).json()
    actions = [a["action"] for a in tl["changes"]]
    assert "INCIDENT_CREATED" in actions and "INCIDENT_UPDATED" in actions
    assert any(a["actor"].startswith("MEDICAL_CONTROL") or "MEDICAL_CONTROL" in a["actor"] for a in tl["changes"]), tl["changes"]
    # admin cannot patch requirements
    v = call("GET", f"/incidents/{inc['incident_id']}", t).json()["version"]
    r = call("PATCH", f"/incidents/{inc['incident_id']}", U["tok"]["admin"], json={"version": v, "capability_requirements": []})
    assert r.status_code == 403, r.text


def test_ws_pushes_incident_change(U, created):
    t = U["tok"]["dispatcher"]
    url = BASE_URL.replace("https://", "wss://") + "/api/ws?token=" + t

    async def go():
        async with websockets.connect(url) as ws:
            hello = json.loads(await asyncio.wait_for(ws.recv(), 10))
            assert hello["type"] == "hello"
            r = call("POST", "/incidents", t, json={**INC_BODY, "scenario": "TEST_ ws push"})
            created.append(r.json()["incident_id"])
            msg = json.loads(await asyncio.wait_for(ws.recv(), 10))
            return msg

    msg = asyncio.run(go())
    assert msg["type"] not in ("hello", "pong"), msg
