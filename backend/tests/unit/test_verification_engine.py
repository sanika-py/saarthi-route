"""Step 08: Selective Verification Engine (rules R0–R6) unit tests."""
import ast
import copy
from pathlib import Path

import pytest

from uerp import verification_engine as ve

H1 = {"hospital_id": "H-01", "name": "Hospital A", "declared_capabilities": ["EMERGENCY_GENERAL", "CATH_LAB"], "participating": True}
H2 = {"hospital_id": "H-02", "name": "Hospital B", "declared_capabilities": ["EMERGENCY_GENERAL", "CATH_LAB", "ICU"], "participating": True}
H3 = {"hospital_id": "H-03", "name": "Hospital C", "declared_capabilities": ["EMERGENCY_GENERAL", "CATH_LAB"], "participating": True}
H4_FAR = {"hospital_id": "H-04", "name": "Hospital D", "declared_capabilities": ["EMERGENCY_GENERAL", "CATH_LAB", "ICU", "NEUROSURGERY"], "participating": True}
H5_NON_PORTAL = {"hospital_id": "H-05", "name": "Hospital E", "declared_capabilities": ["EMERGENCY_GENERAL", "BURNS_UNIT"], "participating": False}


def _ev(state: str, decision: str | None = None) -> dict:
    return {"display_state": state, "decision_state": decision or state}


def test_r0_no_permissible_candidate_abstains_and_escalates():
    res = ve.evaluate([], None, {}, {})
    assert res["abstain"] is not None
    assert res["abstain"]["output"] == "ABSTAIN"
    assert res["abstain"]["rule_id"] == "R0"
    assert "medical control" in res["abstain"]["reason"].lower()
    assert res["mandatory_pre_alert"] is None
    assert res["outputs"] == []
    assert res["communication_workload"] == 0


def test_r1_mandatory_pre_alert_always_present_even_in_r5_heavy_scenario():
    # Destination and all alternates already ACKNOWLEDGED -> every hospital is R5, yet R1 MUST still be created (SI-8).
    res = ve.evaluate(
        [H1, H2, H3],
        "H-01",
        {"H-01": _ev("ACKNOWLEDGED"), "H-02": _ev("ACKNOWLEDGED"), "H-03": _ev("ACKNOWLEDGED")},
        {"H-01": 10, "H-02": 12, "H-03": 14},
    )
    assert res["mandatory_pre_alert"] is not None
    assert res["mandatory_pre_alert"]["rule_id"] == "R1"
    assert res["mandatory_pre_alert"]["output"] == "MANDATORY_PRE_ALERT"
    assert res["mandatory_pre_alert"]["mandatory"] is True
    assert res["mandatory_pre_alert"]["hospital_id"] == "H-01"
    assert all(o["output"] == "NO_ROUTINE_VERIFICATION" and o["rule_id"] == "R5" for o in res["outputs"])
    assert res["queue"] == []
    assert res["communication_workload"] == 0


@pytest.mark.parametrize("bad_state", ["REVOKED", "CONFLICTING", "EXPIRED"])
def test_r2_current_destination_escalates_even_when_window_short(bad_state):
    # R2 must escalate even when remaining_reassessment_window_min < expected_response_latency_min.
    res = ve.evaluate(
        [H1, H2],
        "H-01",
        {"H-01": _ev(bad_state), "H-02": _ev("UNKNOWN")},
        {"H-01": 10, "H-02": 12},
        expected_response_latency_min=3,
        remaining_reassessment_window_min=1,
    )
    by_h = {o["hospital_id"]: o for o in res["outputs"]}
    assert by_h["H-01"]["output"] == "ESCALATE" and by_h["H-01"]["rule_id"] == "R2"
    assert by_h["H-02"]["output"] == "ABSTAIN" and by_h["H-02"]["rule_id"] == "R6"
    assert res["mandatory_pre_alert"]["rule_id"] == "R1"
    assert res["communication_workload"] == 1


@pytest.mark.parametrize("state", ["UNKNOWN", "REPORTED", "CACHED"])
def test_r3_current_destination_verify_first_at_exact_latency_boundary(state):
    res = ve.evaluate(
        [H1],
        "H-01",
        {"H-01": _ev(state)},
        {"H-01": 12},
        expected_response_latency_min=3,
        remaining_reassessment_window_min=3,  # exact boundary: 3 >= 3 fits
    )
    o = res["outputs"][0]
    assert o["output"] == "VERIFY_FIRST" and o["rule_id"] == "R3"
    assert "never waits" in o["reason"].lower()
    assert res["communication_workload"] == 1


def test_r4_and_r5_three_candidate_selective_filtering_and_eta_boundary():
    # H-01 dest (ETA 10, UNKNOWN -> R3 VERIFY_FIRST)
    # H-02 alt (ETA 15 -> delta == 5.0 boundary, extra ICU, UNKNOWN -> R4 OPTIONAL_FOLLOW_UP)
    # H-03 alt (ETA 12 -> no extra caps -> R5 NO_ROUTINE_VERIFICATION)
    # H-04 alt (ETA 15.1 -> delta > 5.0 despite extra caps -> R5 NO_ROUTINE_VERIFICATION)
    res = ve.evaluate(
        [H1, H2, H3, H4_FAR],
        "H-01",
        {"H-01": _ev("UNKNOWN"), "H-02": _ev("REPORTED"), "H-03": _ev("UNKNOWN"), "H-04": _ev("UNKNOWN")},
        {"H-01": 10.0, "H-02": 15.0, "H-03": 12.0, "H-04": 15.1},
        eta_delta_material_min=5.0,
    )
    by_h = {o["hospital_id"]: o for o in res["outputs"]}
    assert by_h["H-01"]["output"] == "VERIFY_FIRST" and by_h["H-01"]["rule_id"] == "R3"
    assert by_h["H-02"]["output"] == "OPTIONAL_FOLLOW_UP" and by_h["H-02"]["rule_id"] == "R4"
    assert "icu" in by_h["H-02"]["reason"].lower()
    assert by_h["H-03"]["output"] == "NO_ROUTINE_VERIFICATION" and by_h["H-03"]["rule_id"] == "R5"
    assert by_h["H-04"]["output"] == "NO_ROUTINE_VERIFICATION" and by_h["H-04"]["rule_id"] == "R5"
    # Queue contains only decision-relevant hospitals (H-01, H-02), NOT H-03 or H-04.
    assert [q["hospital_id"] for q in res["queue"]] == ["H-01", "H-02"]
    assert res["communication_workload"] == 2
    assert res["mandatory_pre_alert"]["hospital_id"] == "H-01"


def test_r6_remaining_window_shorter_than_latency_abstains_and_preserves_destination():
    res = ve.evaluate(
        [H1, H2],
        "H-01",
        {"H-01": _ev("UNKNOWN"), "H-02": _ev("UNKNOWN")},
        {"H-01": 10, "H-02": 12},
        expected_response_latency_min=3.0,
        remaining_reassessment_window_min=2.9,
    )
    assert all(o["output"] == "ABSTAIN" and o["rule_id"] == "R6" for o in res["outputs"])
    assert res["queue"] == []
    assert res["communication_workload"] == 0
    # Mandatory pre-alert R1 is STILL present (SI-8).
    assert res["mandatory_pre_alert"]["rule_id"] == "R1"


def test_unknown_condition_broad_set_flagged():
    res = ve.evaluate(
        [H1, H2],
        None,
        {"H-01": _ev("UNKNOWN"), "H-02": _ev("UNKNOWN")},
        {"H-01": 10, "H-02": 12},
        broad_set=True,
    )
    assert res["broad_set"] is True
    assert "broad" in res["broad_set_note"].lower()
    assert res["provisional_reference"] is True
    assert res["reference_destination_id"] == "H-01"
    assert res["mandatory_pre_alert"]["rule_id"] == "R1"


def test_no_participating_hospitals_scenario():
    res = ve.evaluate(
        [H5_NON_PORTAL],
        "H-05",
        {"H-05": _ev("UNKNOWN")},
        {"H-05": 14},
    )
    assert res["no_participating_hospitals"] is True
    assert res["mandatory_pre_alert"]["rule_id"] == "R1"
    assert "telephone" in res["mandatory_pre_alert"]["reason"].lower()
    assert res["outputs"][0]["output"] == "VERIFY_FIRST"
    assert "telephone" in res["outputs"][0]["reason"].lower()


def test_determinism_purity_and_no_forbidden_wording_or_blocking():
    cands = [H1, H2, H3]
    ev = {"H-01": _ev("REPORTED"), "H-02": _ev("UNKNOWN"), "H-03": _ev("UNKNOWN")}
    etas = {"H-01": 10, "H-02": 13, "H-03": 22}
    snap = copy.deepcopy((cands, ev, etas))

    out1 = ve.evaluate(cands, "H-01", ev, etas)
    out2 = ve.evaluate(cands, "H-01", ev, etas)
    assert out1 == out2
    assert (cands, ev, etas) == snap

    blob = str(out1).lower()
    for forbidden in ("guaranteed", "reserved", "confirmed bed", "probability", "predict"):
        assert forbidden not in blob

    # Prove verification_engine.py is pure, synchronous, and never awaits a hospital response or touches DB/simulator.
    src = Path(ve.__file__).read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        assert not isinstance(node, (ast.AsyncFunctionDef, ast.Await)), "verification_engine must be pure synchronous"
    for bad in ("motor", "pymongo", "sim_ground_truth", "time.sleep", "asyncio.sleep"):
        assert bad not in src
