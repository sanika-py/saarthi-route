"""Step 05: unknown-condition incident flows into the console endpoints."""
from tests.api.conftest import as_user

LOC = {"lat": 19.0652797, "lng": 72.8793805, "locality": "Kurla", "data_source": "PUBLIC", "location_reference": "OSM test"}


def test_unknown_incident_created_and_listed_with_candidates(client):
    r = client.post("/api/incidents", json={"scenario": "TEST_ console unknown", "ambulance_id": "AMB-10", "location": LOC}, headers=as_user("u_dispatch"))
    assert r.status_code == 201
    iid = r.json()["incident_id"]
    listed = client.get("/api/incidents", headers=as_user("u_dispatch")).json()
    match = [i for i in listed if i["incident_id"] == iid]
    assert match and all(o["status"] == "UNKNOWN" for o in match[0]["observations"].values())
    c = client.get(f"/api/incidents/{iid}/candidates", headers=as_user("u_dispatch")).json()
    assert c["broad_set"] is True and c["abstain"] is None
    assert len(c["candidates"]) == 12
    etas = [x["route"]["eta_min_low"] for x in c["candidates"]]
    assert etas == sorted(etas)
    first = c["candidates"][0]
    assert first["evidence"]["state"] == "UNKNOWN" and first["route"]["method"] == "STORED_STRAIGHT_LINE_ESTIMATE"
    assert "readiness" not in str(c).lower()


def test_policy_filter_and_abstain(client):
    cardiac = client.get("/api/incidents/INC-0002/candidates", headers=as_user("u_dispatch")).json()
    assert {x["hospital_id"] for x in cardiac["candidates"]} == {"H-01", "H-02", "H-03", "H-09"}
    burns = client.get("/api/incidents/INC-0004/candidates", headers=as_user("u_dispatch")).json()
    assert [(x["hospital_id"], x["participating"]) for x in burns["candidates"]] == [("H-05", False)]
    none = client.get("/api/incidents/INC-0005/candidates", headers=as_user("u_dispatch")).json()
    assert none["candidates"] == [] and none["abstain"]["rule_id"] == "R0"


def test_timeline_and_summary(client):
    t = client.get("/api/incidents/INC-0001/timeline", headers=as_user("u_medctl")).json()
    assert set(t) == {"incident_id", "events", "verification_requests", "decisions", "changes"}
    s = client.get("/api/console/summary", headers=as_user("u_dispatch")).json()
    assert s["active_incidents"] >= 8
    assert client.get("/api/console/summary", headers=as_user("u_coord1")).status_code == 403
    assert client.get("/api/incidents/INC-0001/candidates", headers=as_user("u_amb")).status_code == 403


def test_incident_ids_never_reused_and_history_scoped(client):
    from core.db import db
    body = {"scenario": "TEST_ id reuse", "ambulance_id": "AMB-11", "location": LOC}
    first = client.post("/api/incidents", json=body, headers=as_user("u_dispatch")).json()["incident_id"]
    client.patch(f"/api/incidents/{first}", json={"version": 1, "priority": "P2"}, headers=as_user("u_dispatch"))

    async def remove():
        await db.incidents.delete_one({"incident_id": first})
    client.portal.call(remove)
    second = client.post("/api/incidents", json=body, headers=as_user("u_dispatch")).json()["incident_id"]
    assert int(second.split("-")[1]) == int(first.split("-")[1]) + 1
    changes = client.get(f"/api/incidents/{second}/timeline", headers=as_user("u_dispatch")).json()["changes"]
    assert [c["action"] for c in changes] == ["INCIDENT_CREATED"]
