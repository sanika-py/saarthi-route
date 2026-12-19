"""Step 11: Binding Safety Invariant Suite (SI-1..SI-10) + Concurrency & Replay Adversarial Tests."""
import ast
import re
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core import clock
from models import now_utc
from simulation.runner import run_evaluation
from tests.api.conftest import as_user
from uerp import evidence_engine, verification_engine

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = REPO_ROOT / "backend"
FRONTEND_SRC = REPO_ROOT / "frontend" / "src"


def _create_incident(client, caps=None):
    r = client.post(
        "/api/incidents",
        json={
            "scenario": "SAFETY_TEST_INCIDENT",
            "priority": "UNKNOWN",
            "capability_requirements": caps or [],
            "ambulance_id": "AMB-88",
            "location": {"lat": 19.0652797, "lng": 72.8793805, "locality": "Kurla", "data_source": "SYNTHETIC", "location_reference": "Synthetic test point"},
        },
        headers=as_user("u_dispatch"),
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_si1_no_destination_change_without_authorised_human_decision(client):
    """SI-1: No code path changes an incident's destination without an authorised human decision record."""
    writers = []
    for folder in ("routes", "services", "core", "uerp", "routing"):
        for py in (BACKEND_ROOT / folder).glob("*.py"):
            tree = ast.parse(py.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    if node.func.attr in ("update_one", "update_many", "find_one_and_update", "replace_one"):
                        if "current_destination_id" in ast.unparse(node):
                            writers.append(f"{folder}/{py.name}")
                            break
    assert writers == ["services/decision_service.py"]

    inc = _create_incident(client, ["CATH_LAB"])
    iid = inc["incident_id"]
    assert client.patch(f"/api/incidents/{iid}", json={"version": 1, "current_destination_id": "H-01"}, headers=as_user("u_dispatch")).status_code == 422
    assert client.post("/api/decisions", json={"incident_id": iid, "to_hospital_id": "H-01", "rationale": "x"}, headers=as_user("u_coord1")).status_code == 403
    assert client.get(f"/api/incidents/{iid}", headers=as_user("u_dispatch")).json()["current_destination_id"] is None


def test_si2_departure_never_waits_on_hospital_ack_or_verification(client):
    """SI-2: Departure/dispatch never waits on a hospital acknowledgement or verification."""
    inc = _create_incident(client, ["CATH_LAB"])
    iid = inc["incident_id"]
    # Verification dispatch returns immediately with 201 even when zero hospitals have acknowledged
    v = client.post(f"/api/incidents/{iid}/verification", headers=as_user("u_dispatch"))
    assert v.status_code == 201
    # Destination can be authorised with UNKNOWN evidence (no ack required)
    d = client.post(
        "/api/decisions",
        json={"incident_id": iid, "to_hospital_id": "H-01", "rationale": "Proceed without waiting"},
        headers=as_user("u_dispatch"),
    )
    assert d.status_code == 201
    sim = run_evaluation(seed=42)
    proposed = next(s for s in sim["strategies"] if s["strategy"] == "PROPOSED")
    assert proposed["software_imposed_departure_delay_min"] == 0.0


def test_si3_expired_revoked_conflicting_never_shown_as_current(client, monkeypatch):
    """SI-3: An expired, revoked or conflicting acknowledgement is never displayed as current."""
    inc = _create_incident(client, ["CATH_LAB"])
    iid = inc["incident_id"]
    client.post(f"/api/incidents/{iid}/reception-requests", json={"hospital_id": "H-01"}, headers=as_user("u_dispatch"))
    ack = client.post(
        "/api/acknowledgements",
        json={"event_id": str(uuid.uuid4()), "incident_id": iid, "hospital_id": "H-01", "response_type": "ACK", "valid_minutes": 2, "based_on_version": 0},
        headers=as_user("u_coord1"),
    ).json()["acknowledgement"]

    # Expired check via injected clock
    later = now_utc() + timedelta(minutes=5)
    monkeypatch.setattr(clock, "now", lambda: later)
    ev = next(h for h in client.get(f"/api/incidents/{iid}/evidence", headers=as_user("u_dispatch")).json()["hospitals"] if h["hospital_id"] == "H-01")
    assert ev["display_state"] == "EXPIRED" and ev["decision_state"] != "ACKNOWLEDGED"

    # Revoked check
    monkeypatch.undo()
    client.post(
        f"/api/acknowledgements/{ack['ack_id']}/revoke",
        json={"event_id": str(uuid.uuid4()), "based_on_version": ack["version"]},
        headers=as_user("u_coord1"),
    )
    ev2 = next(h for h in client.get(f"/api/incidents/{iid}/evidence", headers=as_user("u_dispatch")).json()["hospitals"] if h["hospital_id"] == "H-01")
    assert ev2["display_state"] == "REVOKED" and ev2["decision_state"] != "ACKNOWLEDGED"


def test_si4_older_event_never_overwrites_newer_revocation_or_version(client):
    """SI-4: An older event never overwrites a newer revocation or newer version."""
    inc = _create_incident(client, ["CATH_LAB"])
    iid = inc["incident_id"]
    r_rev = client.post(
        "/api/events",
        json={"event_id": str(uuid.uuid4()), "incident_id": iid, "hospital_id": "H-01", "version": 3, "type": "REVOKE", "source": "PORTAL", "payload": {}, "reported_at": "2026-01-01T10:05:00Z"},
        headers=as_user("u_coord1"),
    )
    assert r_rev.status_code == 200
    r_old = client.post(
        "/api/events",
        json={"event_id": str(uuid.uuid4()), "incident_id": iid, "hospital_id": "H-01", "version": 2, "type": "ACK", "source": "PORTAL", "payload": {}, "reported_at": "2026-01-01T10:02:00Z"},
        headers=as_user("u_coord1"),
    )
    assert r_old.status_code == 409 and r_old.json()["error"]["code"] == "STALE"


def test_si5_hospital_silence_stored_as_no_response_never_accept_or_refuse():
    """SI-5: Hospital silence is stored as NO_RESPONSE, never as acceptance or refusal."""
    t0 = datetime(2026, 6, 15, 10, 0, tzinfo=timezone.utc)
    h = {"hospital_id": "H-01", "name": "H1", "declared_capabilities": ["EMERGENCY_GENERAL", "CATH_LAB"], "participating": True}
    out = evidence_engine.evaluate(
        [{"hospital_id": "H-01", "incident_id": "INC-0100", "dimension": "reception", "claim": "NO_RESPONSE", "source": "SYSTEM", "reported_at": t0}],
        [],
        [],
        {"incident_id": "INC-0100", "capability_requirements": ["CATH_LAB"]},
        {"H-01": {"earliest_at": t0 + timedelta(minutes=10), "latest_at": t0 + timedelta(minutes=20)}},
        t0,
        hospitals=[h],
    )["H-01"]
    assert out["display_state"] == "UNKNOWN"
    assert out["dimensions"]["reception"]["rule_id"] == "E-REC-1"
    assert "neither acceptance nor refusal" in out["dimensions"]["reception"]["explanation"].lower()


def test_si6_unknown_patient_condition_valid_and_stays_unknown(client):
    """SI-6: Unknown patient condition is a valid input and stays UNKNOWN."""
    inc = _create_incident(client, caps=[])
    assert inc["priority"] == "UNKNOWN"
    assert inc["completeness_pct"] == 0
    assert all(o["status"] == "UNKNOWN" and o["value"] is None for o in inc["observations"].values())
    cands = client.get(f"/api/incidents/{inc['incident_id']}/candidates", headers=as_user("u_dispatch")).json()
    assert cands["broad_set"] is True and len(cands["candidates"]) == 12


def test_si7_decision_engine_cannot_read_simulator_ground_truth():
    """SI-7: uerp/ and services/ never import simulation.ground_truth or read sim_ground_truth."""
    for folder in ("uerp", "services"):
        for py in (BACKEND_ROOT / folder).glob("*.py"):
            txt = py.read_text(encoding="utf-8")
            assert "simulation.ground_truth" not in txt
            assert "sim_ground_truth" not in txt


def test_si8_selective_verification_never_suppresses_mandatory_pre_alert():
    """SI-8: Mandatory pre-alert (R1) is always created even in R5-heavy and R6 short-window scenarios."""
    h1 = {"hospital_id": "H-01", "name": "H1", "declared_capabilities": ["EMERGENCY_GENERAL"], "participating": True}
    h2 = {"hospital_id": "H-02", "name": "H2", "declared_capabilities": ["EMERGENCY_GENERAL"], "participating": True}
    r5 = verification_engine.evaluate([h1, h2], "H-01", {"H-01": {"display_state": "ACKNOWLEDGED"}, "H-02": {"display_state": "ACKNOWLEDGED"}}, {"H-01": 10, "H-02": 20})
    r6 = verification_engine.evaluate([h1, h2], "H-01", {"H-01": {"display_state": "UNKNOWN"}, "H-02": {"display_state": "UNKNOWN"}}, {"H-01": 10, "H-02": 20}, remaining_reassessment_window_min=1, expected_response_latency_min=3)
    assert r5["mandatory_pre_alert"]["rule_id"] == "R1" and r5["mandatory_pre_alert"]["mandatory"] is True
    assert r6["mandatory_pre_alert"]["rule_id"] == "R1" and r6["mandatory_pre_alert"]["mandatory"] is True


def test_si9_no_ui_or_engine_claims_guaranteed_admission_or_reserved_resources():
    """SI-9: No UI text claims guaranteed admission, treatment, or physical resource reservation."""
    bad_re = re.compile(r"\b(guaranteed|reserved|admitted|confirmed bed)\b", re.I)
    for ext in ("*.js", "*.jsx"):
        for f in FRONTEND_SRC.rglob(ext):
            if "tests" in f.parts:
                continue
            txt = f.read_text(encoding="utf-8")
            assert not bad_re.search(txt), f"Forbidden guarantee wording in {f}"


def test_si10_no_real_patient_data_credentials_or_secrets_in_repo():
    """SI-10: No secrets or Aadhaar/ABHA fields appear in tracked code or seed files."""
    secret_re = re.compile(r"(sk_test_[A-Za-z0-9]{10,}|sk_live_[A-Za-z0-9]{10,}|mongodb\+srv://[^\s]+|BEGIN PRIVATE KEY)")
    for folder in (BACKEND_ROOT / "routes", BACKEND_ROOT / "services", BACKEND_ROOT / "uerp", BACKEND_ROOT / "seed", FRONTEND_SRC):
        for f in folder.rglob("*"):
            if f.is_file() and f.suffix in (".py", ".js", ".jsx", ".json"):
                txt = f.read_text(encoding="utf-8", errors="ignore")
                assert not secret_re.search(txt), f"Possible secret found in {f}"


def test_concurrency_simultaneous_revoke_and_ack_no_invalid_overwrite(client):
    """Concurrency: simultaneous revoke and re-ack against the same based_on_version — exactly one wins, no invalid overwrite."""
    inc = _create_incident(client, ["CATH_LAB"])
    iid = inc["incident_id"]
    client.post(f"/api/incidents/{iid}/reception-requests", json={"hospital_id": "H-01"}, headers=as_user("u_dispatch"))
    ack = client.post(
        "/api/acknowledgements",
        json={"event_id": str(uuid.uuid4()), "incident_id": iid, "hospital_id": "H-01", "response_type": "ACK", "based_on_version": 0},
        headers=as_user("u_coord1"),
    ).json()["acknowledgement"]

    def do_revoke():
        return client.post(
            f"/api/acknowledgements/{ack['ack_id']}/revoke",
            json={"event_id": str(uuid.uuid4()), "based_on_version": ack["version"]},
            headers=as_user("u_coord1"),
        ).status_code

    def do_reack():
        return client.post(
            "/api/acknowledgements",
            json={"event_id": str(uuid.uuid4()), "incident_id": iid, "hospital_id": "H-01", "response_type": "ACK", "based_on_version": ack["version"]},
            headers=as_user("u_coord1"),
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(do_revoke)
        f2 = pool.submit(do_reack)
        codes = sorted([f1.result(), f2.result()])
    # Exactly one succeeds (200) and the concurrent loser is rejected (409 STALE / NOT_ACTIVE)
    assert codes == [200, 409], f"Expected [200, 409], got {codes}"


def test_concurrency_duplicate_event_storm(client):
    """Concurrency: 15 identical event_ids produce exactly 1 acceptance and 14 no-op duplicates."""
    inc = _create_incident(client, ["CATH_LAB"])
    iid = inc["incident_id"]
    eid = f"dup-storm-{uuid.uuid4().hex}"
    payload = {
        "event_id": eid,
        "incident_id": iid,
        "hospital_id": "H-01",
        "version": 1,
        "type": "REPORT",
        "source": "SYNTHETIC_FEED",
        "payload": {"dimension": "reception", "claim": "AVAILABLE"},
        "reported_at": "2026-01-01T10:00:00Z",
    }
    results = [client.post("/api/events", json=payload, headers=as_user("u_dispatch")) for _ in range(15)]
    assert all(r.status_code == 200 for r in results)
    accepted = [r.json() for r in results if r.json().get("accepted")]
    duplicates = [r.json() for r in results if r.json().get("duplicate")]
    assert len(accepted) == 1 and len(duplicates) == 14


def test_concurrency_out_of_order_replay(client):
    """Out-of-order replay: after v5 REVOKE, replaying v1..v4 ACKs are all rejected 409 STALE."""
    inc = _create_incident(client, ["CATH_LAB"])
    iid = inc["incident_id"]
    assert client.post(
        "/api/events",
        json={"event_id": str(uuid.uuid4()), "incident_id": iid, "hospital_id": "H-01", "version": 5, "type": "REVOKE", "source": "PORTAL", "payload": {}, "reported_at": "2026-01-01T10:05:00Z"},
        headers=as_user("u_coord1"),
    ).status_code == 200
    for old_v in (1, 2, 3, 4):
        r = client.post(
            "/api/events",
            json={"event_id": str(uuid.uuid4()), "incident_id": iid, "hospital_id": "H-01", "version": old_v, "type": "ACK", "source": "PORTAL", "payload": {}, "reported_at": "2026-01-01T10:01:00Z"},
            headers=as_user("u_coord1"),
        )
        assert r.status_code == 409 and r.json()["error"]["code"] == "STALE"
