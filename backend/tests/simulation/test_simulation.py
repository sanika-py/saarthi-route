"""Step 10: Simulator, SI-7 isolation, failure injectors, reproducibility, metrics sanity, and reconciliation tests."""
from datetime import datetime, timezone
from pathlib import Path

from simulation.failures import ALL_FAILURE_INJECTORS
from simulation.ground_truth import HospitalTruth, ScenarioGroundTruth
from simulation.metrics import TRANSFER_PENALTY_PROXY_MIN, score_scenario
from simulation.observable_feed import emit_observable_snapshot
from simulation.runner import run_evaluation
from simulation.scenarios import build_scenarios
from uerp import reconciliation


def _strip_latency(res: dict) -> dict:
    return {
        **res,
        "strategies": [{k: v for k, v in s.items() if k != "computation_latency_ms"} for s in res["strategies"]],
    }


def test_seed_reproducibility_identical_output():
    r1 = run_evaluation(seed=42)
    r2 = run_evaluation(seed=42)
    assert _strip_latency(r1) == _strip_latency(r2)
    assert r1["scenario_count"] == 14
    assert len(r1["strategies"]) == 6


def test_si7_ground_truth_isolation_in_uerp_services_and_baselines():
    """SI-7: nothing under uerp/, services/, or simulation/baselines.py may import ground_truth or read sim_ground_truth."""
    backend_root = Path(__file__).resolve().parents[2]
    checked_files = (
        list((backend_root / "uerp").glob("*.py"))
        + list((backend_root / "services").glob("*.py"))
        + [backend_root / "simulation" / "baselines.py"]
    )
    assert len(checked_files) >= 8
    for py in checked_files:
        txt = py.read_text(encoding="utf-8")
        assert "simulation.ground_truth" not in txt, f"{py} imports simulation.ground_truth"
        assert "sim_ground_truth" not in txt, f"{py} references sim_ground_truth"
        assert "true_acceptance" not in txt, f"{py} references hidden ground-truth field true_acceptance"


def test_all_14_failure_injectors_trigger_and_baselines_never_see_ground_truth():
    assert len(ALL_FAILURE_INJECTORS) == 14
    scenarios = build_scenarios(seed=7)
    assert len(scenarios) == 14
    seen = set()
    for gt in scenarios:
        assert len(gt.active_injectors) == 1
        seen.add(gt.active_injectors[0])
        snap = emit_observable_snapshot(gt)
        # Observable snapshot MUST NOT contain any hidden ground-truth keys.
        blob = str(snap)
        assert "hospital_truths" not in blob
        assert "true_acceptance" not in blob
        assert "true_disruption_min" not in blob
    assert seen == set(ALL_FAILURE_INJECTORS)


def test_metrics_sanity_on_hand_computed_tiny_scenario():
    now = datetime(2026, 6, 15, 10, 0, tzinfo=timezone.utc)
    h1 = {"hospital_id": "H-01", "name": "H1", "declared_capabilities": ["EMERGENCY_GENERAL", "CATH_LAB"], "participating": True}
    h2 = {"hospital_id": "H-02", "name": "H2", "declared_capabilities": ["EMERGENCY_GENERAL", "CATH_LAB"], "participating": True}
    gt = ScenarioGroundTruth(
        scenario_id="SCEN-TINY",
        name="Tiny",
        seed=1,
        now=now,
        incident={"incident_id": "INC-9999", "capability_requirements": ["CATH_LAB"], "current_destination_id": "H-01"},
        hospitals=(h1, h2),
        hospital_truths={
            "H-01": HospitalTruth("H-01", true_acceptance=False, true_capabilities=("EMERGENCY_GENERAL", "CATH_LAB"), true_eta_min=10.0),
            "H-02": HospitalTruth("H-02", true_acceptance=True, true_capabilities=("EMERGENCY_GENERAL", "CATH_LAB"), true_eta_min=14.0),
        },
    )
    # Choosing H-01 (true_acceptance=False while H-02 is True) -> avoidable_mismatch=True, proxy = 10 + 2 + 25 = 37.0
    bad = score_scenario(gt, {
        "chosen_hospital_id": "H-01", "verification_requests": 1, "non_mandatory_requests": 1,
        "departure_delay_min": 2.0, "unauthorised_change": False, "used_invalid_evidence": False, "decision_changed": False,
    })
    assert bad["avoidable_mismatch"] is True
    assert bad["time_to_care_proxy_min"] == 10.0 + 2.0 + TRANSFER_PENALTY_PROXY_MIN
    assert bad["outcome_label"] == "AVOIDABLE_MISMATCH"

    # Choosing H-02 (true_acceptance=True) -> avoidable_mismatch=False, proxy = 14.0
    good = score_scenario(gt, {
        "chosen_hospital_id": "H-02", "verification_requests": 2, "non_mandatory_requests": 1,
        "departure_delay_min": 0.0, "unauthorised_change": False, "used_invalid_evidence": False, "decision_changed": True,
    })
    assert good["avoidable_mismatch"] is False
    assert good["time_to_care_proxy_min"] == 14.0
    assert good["outcome_label"] == "MATCHED_RECEPTION"


def test_reconciliation_classifications():
    ok = reconciliation.reconcile(
        {"display_state": "ACKNOWLEDGED", "decision_state": "ACKNOWLEDGED"},
        {"incident_id": "INC-0001", "reception_as_expected": True, "capability_mismatch": False, "further_transfer": False},
    )
    assert ok["reconciliation_status"] == "RECONCILED_AS_EXPECTED" and ok["mismatch"] is False

    bad_ack = reconciliation.reconcile(
        {"display_state": "ACKNOWLEDGED", "decision_state": "ACKNOWLEDGED"},
        {"incident_id": "INC-0001", "reception_as_expected": False, "capability_mismatch": True, "mismatch_reason": "Cath lab busy"},
    )
    assert bad_ack["reconciliation_status"] == "EVIDENCE_VS_OUTCOME_MISMATCH" and bad_ack["mismatch"] is True

    uncertain = reconciliation.reconcile(
        {"display_state": "UNKNOWN", "decision_state": "UNKNOWN"},
        {"incident_id": "INC-0001", "reception_as_expected": False, "further_transfer": True},
    )
    assert uncertain["reconciliation_status"] == "MISMATCH_UNDER_UNCERTAINTY" and uncertain["mismatch"] is True
