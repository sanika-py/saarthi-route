"""Step 09: Decision Stability, Routing, and SI-1 Safety Tests."""
import uuid
from pathlib import Path

from tests.api.conftest import as_user


def test_only_decision_service_writes_current_destination_id():
    """SI-1 route & service scan: ONLY backend/services/decision_service.py may write current_destination_id."""
    import ast
    backend_root = Path(__file__).resolve().parents[2]
    writers = []
    for folder in ("routes", "services", "core", "uerp", "routing"):
        for py in (backend_root / folder).glob("*.py"):
            tree = ast.parse(py.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    if node.func.attr in ("update_one", "update_many", "find_one_and_update", "replace_one"):
                        seg = ast.unparse(node)
                        if "current_destination_id" in seg:
                            writers.append(f"{folder}/{py.name}")
                            break
    assert writers == ["services/decision_service.py"], f"Unexpected destination writers: {writers}"


def test_evidence_event_storm_produces_zero_destination_changes(client):
    """50 evidence events on INC-0002 must produce ZERO destination changes (SI-1)."""
    # Authorise initial destination H-02
    d = client.post(
        "/api/decisions",
        json={"incident_id": "INC-0002", "to_hospital_id": "H-02", "rationale": "Initial cath-lab destination"},
        headers=as_user("u_dispatch"),
    )
    assert d.status_code == 201, d.text
    assert client.get("/api/incidents/INC-0002", headers=as_user("u_dispatch")).json()["current_destination_id"] == "H-02"

    # Fire 50 versioned evidence events
    for v in range(1, 51):
        ev = client.post(
            "/api/events",
            json={
                "event_id": f"storm-{uuid.uuid4().hex}",
                "incident_id": "INC-0002",
                "hospital_id": "H-02",
                "version": v,
                "type": "REPORT",
                "source": "SYNTHETIC_FEED",
                "payload": {"dimension": "reception", "claim": "UNAVAILABLE" if v % 2 else "AVAILABLE"},
                "reported_at": "2026-01-01T10:00:00Z",
            },
            headers=as_user("u_dispatch"),
        )
        assert ev.status_code == 200, ev.text

    # Destination MUST remain H-02
    inc = client.get("/api/incidents/INC-0002", headers=as_user("u_dispatch")).json()
    assert inc["current_destination_id"] == "H-02"


def test_unauthorised_roles_get_403_on_decisions(client):
    body = {"incident_id": "INC-0002", "to_hospital_id": "H-02", "rationale": "Test"}
    for role_uid in ("u_coord1", "u_amb", "u_admin", "u_pending"):
        assert client.post("/api/decisions", json=body, headers=as_user(role_uid)).status_code == 403


def test_disruption_produces_proposal_and_accept_updates_destination_and_ambulance(client):
    # 1. Medical control authorises H-02
    init = client.post(
        "/api/decisions",
        json={"incident_id": "INC-0002", "to_hospital_id": "H-02", "rationale": "Nearest cath lab"},
        headers=as_user("u_medctl"),
    )
    assert init.status_code == 201, init.text
    assert init.json()["pre_alert"]["mandatory"] is True
    assert init.json()["pre_alert"]["rule_id"] == "R1"

    # Ambulance view shows H-02
    inc = client.get("/api/incidents/INC-0002", headers=as_user("u_dispatch")).json()
    amb_id = inc["ambulance_id"]
    amb1 = client.get(f"/api/ambulance/{amb_id}/status", headers=as_user("u_amb")).json()
    assert amb1["destination"]["hospital_id"] == "H-02"

    # 2. Simulate traffic disruption (+15 min on H-02) -> creates proposal, does NOT change destination!
    dis = client.post(
        "/api/incidents/INC-0002/disruptions",
        json={"hospital_id": "H-02", "delay_multiplier": 1.6, "delay_minutes": 15, "reason": "Monsoon waterlogging"},
        headers=as_user("u_dispatch"),
    )
    assert dis.status_code == 201, dis.text
    assert dis.json()["stability"]["state"] == "REASSESSMENT_PROPOSED"
    pending = [p for p in dis.json()["proposals"] if p["status"] == "PENDING"]
    assert len(pending) == 1
    prop = pending[0]
    assert prop["candidate_hospital_id"] != "H-02"

    # Destination is STILL H-02 before human acceptance (SI-1)
    assert client.get("/api/incidents/INC-0002", headers=as_user("u_dispatch")).json()["current_destination_id"] == "H-02"
    assert client.get(f"/api/ambulance/{amb_id}/status", headers=as_user("u_amb")).json()["destination"]["hospital_id"] == "H-02"

    # Routing endpoint reflects simulated disruption
    rt = client.get("/api/routing/INC-0002", headers=as_user("u_dispatch")).json()
    assert rt["route"]["disruption_applied"] is True
    assert "simulated disruption" in rt["route"]["disruption_label"]

    # 3. Dispatcher accepts proposal -> destination + ambulance + audit + new R1 pre-alert update!
    acc = client.post(
        "/api/decisions",
        json={
            "incident_id": "INC-0002",
            "to_hospital_id": prop["candidate_hospital_id"],
            "proposal_id": prop["proposal_id"],
        },
        headers=as_user("u_dispatch"),
    )
    assert acc.status_code == 201, acc.text
    assert acc.json()["decision"]["to_hospital_id"] == prop["candidate_hospital_id"]
    assert acc.json()["pre_alert"]["hospital_id"] == prop["candidate_hospital_id"]
    assert acc.json()["pre_alert"]["mandatory"] is True

    # Now ambulance view reflects the new authorised destination
    amb2 = client.get(f"/api/ambulance/{amb_id}/status", headers=as_user("u_amb")).json()
    assert amb2["destination"]["hospital_id"] == prop["candidate_hospital_id"]

    # Audit trail records DESTINATION_DECISION_AUTHORISED
    aud = client.get("/api/audit?entity=incidents/INC-0002", headers=as_user("u_admin")).json()
    assert any(a["action"] == "DESTINATION_DECISION_AUTHORISED" for a in aud)


def test_no_alternates_yields_abstained_and_escalate_path(client):
    # INC-0004 requires BURNS_UNIT -> only H-05 is permissible (zero alternates)
    d = client.post(
        "/api/decisions",
        json={"incident_id": "INC-0004", "to_hospital_id": "H-05", "rationale": "Only burns unit"},
        headers=as_user("u_dispatch"),
    )
    assert d.status_code == 201
    dis = client.post(
        "/api/incidents/INC-0004/disruptions",
        json={"hospital_id": "H-05", "delay_multiplier": 1.8, "delay_minutes": 15, "reason": "Bridge closed"},
        headers=as_user("u_dispatch"),
    )
    assert dis.status_code == 201
    assert dis.json()["stability"]["state"] == "ABSTAINED"
    assert dis.json()["stability"]["proposal"] is None

    # Escalate path notifies medical control without changing destination
    esc = client.post(
        "/api/incidents/INC-0004/escalate",
        json={"reason": "No alternate burns unit available"},
        headers=as_user("u_dispatch"),
    )
    assert esc.status_code == 201
    assert esc.json()["state"] == "ESCALATED"
    assert client.get("/api/incidents/INC-0004", headers=as_user("u_dispatch")).json()["current_destination_id"] == "H-05"
