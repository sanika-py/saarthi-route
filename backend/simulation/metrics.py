"""Metrics computation against hidden ground truth (Step 10).
Reports exact numbers produced — never fabricates results or improvement percentages."""
from simulation.ground_truth import ScenarioGroundTruth

TRANSFER_PENALTY_PROXY_MIN = 25.0  # synthetic proxy penalty when a destination mismatch requires secondary transfer


def score_scenario(gt: ScenarioGroundTruth, decision: dict) -> dict:
    """Evaluate one strategy's decision against hidden ScenarioGroundTruth."""
    chosen = decision["chosen_hospital_id"]
    req_caps = set(gt.incident.get("capability_requirements") or [])

    # Determine if ANY permissible hospital actually had true_acceptance=True (for avoidable mismatch).
    any_good_candidate = False
    for h in gt.hospitals:
        hid = h["hospital_id"]
        if req_caps and not (req_caps <= set(h["declared_capabilities"])):
            continue
        if not req_caps and "EMERGENCY_GENERAL" not in h["declared_capabilities"]:
            continue
        t = gt.hospital_truths.get(hid)
        if t and t.true_acceptance and (not req_caps or req_caps <= set(t.true_capabilities)):
            any_good_candidate = True
            break

    if chosen is None:
        avoidable_mismatch = any_good_candidate
        time_proxy = 0.0
        outcome_label = "ABSTAINED_NO_SUITABLE_DESTINATION" if not any_good_candidate else "ABSTAINED_MISSED_CANDIDATE"
    else:
        t = gt.hospital_truths[chosen]
        capable = (not req_caps) or (req_caps <= set(t.true_capabilities))
        matched = t.true_acceptance and capable
        avoidable_mismatch = (not matched) and any_good_candidate
        time_proxy = round(
            t.true_eta_min + t.true_disruption_min + decision["departure_delay_min"]
            + (TRANSFER_PENALTY_PROXY_MIN if not matched else 0.0),
            1,
        )
        outcome_label = "MATCHED_RECEPTION" if matched else ("AVOIDABLE_MISMATCH" if avoidable_mismatch else "UNAVOIDABLE_MISMATCH")

    return {
        "scenario_id": gt.scenario_id,
        "chosen_hospital_id": chosen,
        "avoidable_mismatch": avoidable_mismatch,
        "verification_requests": int(decision["verification_requests"]),
        "communication_workload": int(decision["non_mandatory_requests"]),
        "software_imposed_departure_delay_min": round(float(decision["departure_delay_min"]), 2),
        "unauthorised_destination_change": bool(decision["unauthorised_change"]),
        "invalid_evidence_usage": bool(decision["used_invalid_evidence"]),
        "decision_changed": bool(decision["decision_changed"]),
        "time_to_care_proxy_min": time_proxy,
        "outcome_label": outcome_label,
    }


def aggregate_strategy(code: str, name: str, rows: list[dict], latency_ms: float) -> dict:
    n = len(rows) or 1
    non_zero_proxies = [r["time_to_care_proxy_min"] for r in rows if r["time_to_care_proxy_min"] > 0]
    avg_proxy = round(sum(non_zero_proxies) / len(non_zero_proxies), 1) if non_zero_proxies else 0.0

    # Worst-case outcome priority: AVOIDABLE_MISMATCH > UNAVOIDABLE_MISMATCH > ABSTAINED > MATCHED
    severity = {
        "AVOIDABLE_MISMATCH": 4,
        "ABSTAINED_MISSED_CANDIDATE": 3,
        "UNAVOIDABLE_MISMATCH": 2,
        "ABSTAINED_NO_SUITABLE_DESTINATION": 1,
        "MATCHED_RECEPTION": 0,
    }
    worst = max(rows, key=lambda r: (severity.get(r["outcome_label"], 0), r["time_to_care_proxy_min"])) if rows else None

    return {
        "strategy": code,
        "name": name,
        "scenarios_run": len(rows),
        "avoidable_mismatches": sum(1 for r in rows if r["avoidable_mismatch"]),
        "verification_request_count": sum(r["verification_requests"] for r in rows),
        "communication_workload": sum(r["communication_workload"] for r in rows),
        "software_imposed_departure_delay_min": round(sum(r["software_imposed_departure_delay_min"] for r in rows), 2),
        "unauthorised_destination_changes": sum(1 for r in rows if r["unauthorised_destination_change"]),
        "invalid_evidence_usage": sum(1 for r in rows if r["invalid_evidence_usage"]),
        "decision_changes": sum(1 for r in rows if r["decision_changed"]),
        "computation_latency_ms": round(latency_ms, 3),
        "time_to_care_proxy_min": avg_proxy,
        "worst_case_outcome": f"{worst['outcome_label']} ({worst['scenario_id']})" if worst else "NONE",
    }
