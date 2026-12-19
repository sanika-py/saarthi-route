"""Step 10: Outcomes and Simulation API tests."""
from tests.api.conftest import as_user


def test_outcomes_record_list_duplicate_and_rbac(client):
    body = {
        "incident_id": "INC-0001",
        "arrival_at": "2026-06-15T10:20:00Z",
        "handover_at": "2026-06-15T10:26:00Z",
        "reception_as_expected": True,
        "capability_mismatch": False,
        "destination_changed": False,
        "further_transfer": False,
        "outcome_source": "DISPATCHER_RECORDED",
    }
    assert client.post("/api/outcomes", json=body, headers=as_user("u_coord1")).status_code == 403
    assert client.post("/api/outcomes", json=body, headers=as_user("u_medctl")).status_code == 403

    r = client.post("/api/outcomes", json=body, headers=as_user("u_dispatch"))
    assert r.status_code == 201, r.text
    assert r.json()["reconciliation"]["reconciliation_status"] == "RECONCILED_AS_EXPECTED"

    # Duplicate for same incident -> 409
    assert client.post("/api/outcomes", json=body, headers=as_user("u_dispatch")).status_code == 409

    lst = client.get("/api/outcomes", headers=as_user("u_medctl"))
    assert lst.status_code == 200
    assert any(o["incident_id"] == "INC-0001" for o in lst.json())


def test_simulation_run_results_reproducibility_and_rbac(client):
    assert client.post("/api/simulation/run", json={"seed": 42}, headers=as_user("u_coord1")).status_code == 403
    assert client.post("/api/simulation/run", json={"seed": 42}, headers=as_user("u_medctl")).status_code == 403

    r1 = client.post("/api/simulation/run", json={"seed": 42}, headers=as_user("u_dispatch"))
    assert r1.status_code == 201, r1.text
    r2 = client.post("/api/simulation/run", json={"seed": 42}, headers=as_user("u_admin"))
    assert r2.status_code == 201, r2.text

    def strip(strategies):
        return [{k: v for k, v in s.items() if k != "computation_latency_ms"} for s in strategies]

    assert strip(r1.json()["strategies"]) == strip(r2.json()["strategies"])
    proposed = next(s for s in r1.json()["strategies"] if s["strategy"] == "PROPOSED")
    b5 = next(s for s in r1.json()["strategies"] if s["strategy"] == "B5")
    assert proposed["software_imposed_departure_delay_min"] == 0.0
    assert proposed["unauthorised_destination_changes"] == 0
    assert proposed["invalid_evidence_usage"] == 0
    assert proposed["communication_workload"] < b5["communication_workload"]

    stored = client.get("/api/simulation/results", headers=as_user("u_medctl"))
    assert stored.status_code == 200
    assert len(stored.json()["runs"]) >= 2
