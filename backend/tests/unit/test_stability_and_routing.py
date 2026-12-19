"""Step 09: Decision Stability Engine and RoutingAdapter unit tests."""
import copy

import pytest

from routing.adapter import route_with_fallback
from routing.stored_adapter import StoredAdapter
from uerp import stability_engine as se

H1 = {"hospital_id": "H-01", "name": "Hospital A", "declared_capabilities": ["EMERGENCY_GENERAL", "CATH_LAB"]}
H2 = {"hospital_id": "H-02", "name": "Hospital B", "declared_capabilities": ["EMERGENCY_GENERAL", "CATH_LAB", "ICU"]}
H3 = {"hospital_id": "H-03", "name": "Hospital C", "declared_capabilities": ["EMERGENCY_GENERAL", "CATH_LAB"]}


def _ev(state: str, decision: str | None = None) -> dict:
    return {"display_state": state, "decision_state": decision or state}


def test_preserve_when_no_material_change():
    res = se.evaluate(
        [H1, H2],
        "H-01",
        {"H-01": _ev("REPORTED"), "H-02": _ev("REPORTED")},
        {"H-01": 12, "H-02": 14},
        baseline_destination_eta_min=10,  # +2 min <= 5 min threshold
    )
    assert res["state"] == "PRESERVE"
    assert res["material_change"] is False
    assert res["proposal"] is None


@pytest.mark.parametrize("bad_state", ["REVOKED", "EXPIRED", "CONFLICTING"])
def test_evidence_invalidation_proposes_reassessment_with_consequences(bad_state):
    res = se.evaluate(
        [H1, H2, H3],
        "H-01",
        {"H-01": _ev(bad_state), "H-02": _ev("ACKNOWLEDGED"), "H-03": _ev("UNKNOWN")},
        {"H-01": 10, "H-02": 14, "H-03": 12},
    )
    assert res["state"] == "REASSESSMENT_PROPOSED"
    assert "EVIDENCE_INVALIDATED" in res["triggers"]
    p = res["proposal"]
    assert p["candidate_hospital_id"] == "H-02"  # prefers ACKNOWLEDGED alternate
    c = p["consequences"]
    assert c["eta_delta_min"] == 4.0
    assert c["evidence_delta"] == f"{bad_state} -> ACKNOWLEDGED"
    assert c["pre_alert_resend_needed"] is True
    assert c["previous_hospital_notice_needed"] is True


def test_eta_worsening_threshold_and_capability_change_and_alt_ack():
    # Exact boundary +5 min -> PRESERVE
    at_boundary = se.evaluate(
        [H1, H2], "H-01", {"H-01": _ev("ACKNOWLEDGED"), "H-02": _ev("UNKNOWN")},
        {"H-01": 15, "H-02": 12}, baseline_destination_eta_min=10, eta_change_material_min=5,
    )
    assert at_boundary["state"] == "PRESERVE"

    # Beyond threshold (+6 min > 5) -> REASSESSMENT_PROPOSED
    worsened = se.evaluate(
        [H1, H2], "H-01", {"H-01": _ev("ACKNOWLEDGED"), "H-02": _ev("UNKNOWN")},
        {"H-01": 16, "H-02": 12}, baseline_destination_eta_min=10, eta_change_material_min=5,
    )
    assert worsened["state"] == "REASSESSMENT_PROPOSED"
    assert "ETA_WORSENED" in worsened["triggers"]

    # Capability requirement changed -> REASSESSMENT_PROPOSED
    cap_changed = se.evaluate(
        [H1, H2], "H-01", {"H-01": _ev("ACKNOWLEDGED"), "H-02": _ev("UNKNOWN")},
        {"H-01": 10, "H-02": 12}, capability_requirements_changed=True,
    )
    assert cap_changed["state"] == "REASSESSMENT_PROPOSED"
    assert "CAPABILITY_REQUIREMENT_CHANGED" in cap_changed["triggers"]

    # Alternate gains valid ACKNOWLEDGED with capability advantage (ICU) -> REASSESSMENT_PROPOSED
    alt_ack = se.evaluate(
        [H1, H2], "H-01", {"H-01": _ev("REPORTED"), "H-02": _ev("ACKNOWLEDGED")},
        {"H-01": 10, "H-02": 12},
    )
    assert alt_ack["state"] == "REASSESSMENT_PROPOSED"
    assert "ALTERNATE_ACKNOWLEDGED_WITH_ADVANTAGE" in alt_ack["triggers"]


def test_no_alternates_yields_abstained_and_escalated_state():
    abstained = se.evaluate(
        [H1], "H-01", {"H-01": _ev("REVOKED")}, {"H-01": 10},
    )
    assert abstained["state"] == "ABSTAINED"
    assert abstained["proposal"] is None
    assert "no safe permissible alternate" in abstained["reason"].lower()

    escalated = se.evaluate([H1, H2], "H-01", {}, {}, escalated_to_medical_control=True)
    assert escalated["state"] == "ESCALATED"


def test_stability_purity_and_determinism():
    args = ([H1, H2], "H-01", {"H-01": _ev("EXPIRED"), "H-02": _ev("UNKNOWN")}, {"H-01": 10, "H-02": 14})
    snap = copy.deepcopy(args)
    a, b = se.evaluate(*args), se.evaluate(*args)
    assert a == b and args == snap


def test_stored_adapter_disruption_and_osrm_fallback():
    origin = {"lat": 19.0652797, "lng": 72.8793805}
    dest = {"lat": 19.0117388, "lng": 72.8178706, "hospital_id": "H-01"}

    base = StoredAdapter().route(origin, dest)
    assert len(base["polyline"]) >= 2
    assert base["source"] == "STORED"
    assert "Route source: stored estimate" in base["source_label"]
    assert base["disruption_applied"] is False

    disrupted = StoredAdapter().route(
        origin, dest, [{"hospital_id": "H-01", "delay_multiplier": 1.5, "delay_minutes": 10, "reason": "Flooding"}]
    )
    assert disrupted["eta_min"] > base["eta_min"]
    assert disrupted["disruption_applied"] is True
    assert "simulated disruption" in disrupted["disruption_label"]

    # OSRM unreachable -> automatic fallback to stored with visible label
    fb = route_with_fallback(origin, dest, mode="OSRM", osrm_url="http://127.0.0.1:1")
    assert fb["source"] == "STORED_FALLBACK"
    assert "Route source: stored estimate" in fb["source_label"]
