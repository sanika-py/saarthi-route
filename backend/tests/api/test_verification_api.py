"""Step 08: Selective Verification Engine API integration tests (SI-2, SI-8)."""
import ast
from pathlib import Path

from routes import verification as verification_route
from tests.api.conftest import as_user


def test_get_verification_returns_rules_reasons_and_workload(client):
    # INC-0002 requires CATH_LAB -> 4 candidates (H-01, H-02, H-03, H-09)
    r = client.get("/api/incidents/INC-0002/verification", headers=as_user("u_dispatch"))
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["incident_id"] == "INC-0002"
    assert d["mandatory_pre_alert"]["rule_id"] == "R1"
    assert d["mandatory_pre_alert"]["mandatory"] is True
    assert len(d["outputs"]) == 4
    assert all(o["reason"] and o["rule_id"] and o["inputs"] for o in d["outputs"])
    assert d["communication_workload"] == len(d["queue"])
    assert d["communication_workload"] >= 1


def test_post_verification_creates_requests_and_audits_without_waiting(client):
    # Use INC-0003 (untouched by decision tests) so test isolation holds across xdist workers.
    r = client.post("/api/incidents/INC-0003/verification", headers=as_user("u_dispatch"))
    assert r.status_code == 201, r.text
    d = r.json()
    assert any(req["mandatory"] is True and req["rule_id"] == "R1" for req in d["created"])
    assert any(req["mandatory"] is False for req in d["created"])

    # Repeat call is idempotent on already-open requests
    r2 = client.post("/api/incidents/INC-0003/verification", headers=as_user("u_dispatch"))
    assert r2.status_code == 201
    assert r2.json()["created"] == []
    assert len(r2.json()["skipped"]) >= 1

    # Audit events recorded
    aud = client.get("/api/audit?entity=incidents/INC-0003", headers=as_user("u_admin")).json()
    actions = {a["action"] for a in aud}
    assert "MANDATORY_PRE_ALERT_SENT" in actions
    assert "VERIFICATION_REQUEST_CREATED" in actions


def test_r0_and_r6_and_rbac_on_verification_endpoints(client):
    # INC-0005 requires REPLANTATION_SURGERY -> no hospital declares it -> R0 ABSTAIN
    r0 = client.get("/api/incidents/INC-0005/verification", headers=as_user("u_dispatch"))
    assert r0.status_code == 200
    assert r0.json()["abstain"]["rule_id"] == "R0"
    assert r0.json()["communication_workload"] == 0

    # R6 via short remaining window query param: R1 mandatory pre-alert still present (SI-8)
    r6 = client.get("/api/incidents/INC-0002/verification?remaining_window_min=1", headers=as_user("u_dispatch"))
    assert r6.status_code == 200
    assert r6.json()["mandatory_pre_alert"]["rule_id"] == "R1"
    assert all(o["rule_id"] == "R6" for o in r6.json()["outputs"])
    assert r6.json()["communication_workload"] == 0

    # RBAC checks
    assert client.get("/api/incidents/INC-0002/verification", headers=as_user("u_coord1")).status_code == 403
    assert client.post("/api/incidents/INC-0002/verification", headers=as_user("u_medctl")).status_code == 403
    assert client.get("/api/incidents/INC-0002/verification", headers=as_user("u_medctl")).status_code == 200
    assert client.get("/api/incidents/INC-9999/verification", headers=as_user("u_dispatch")).status_code == 404


def test_no_code_path_in_verification_awaits_hospital_response():
    """SI-2: prove verification route never sleeps, polls, or awaits a hospital reply before returning."""
    src = Path(verification_route.__file__).read_text(encoding="utf-8")
    for forbidden in ("asyncio.sleep", "time.sleep", "wait_for", "while True"):
        assert forbidden not in src
    tree = ast.parse(src)
    # No route mutates current_destination_id (SI-1)
    assert "current_destination_id" not in [
        n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)
    ]
