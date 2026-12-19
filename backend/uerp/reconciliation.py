"""Outcome Reconciliation Engine (UERP 2.0). Pure and deterministic: plain dicts in, plain dicts out.
Compares reception evidence snapshot at decision/arrival time against recorded handover outcome.
Operational evaluation ONLY — never modifies thresholds, clinical rules, or destinations."""


def reconcile(evidence_snapshot: dict | None, outcome: dict) -> dict:
    """Compare evidence_snapshot (e.g. display_state, decision_state, limitations) against outcome."""
    ev_state = (evidence_snapshot or {}).get("display_state") or (evidence_snapshot or {}).get("state") or "UNKNOWN"
    ev_decision = (evidence_snapshot or {}).get("decision_state") or ev_state
    reception_ok = outcome.get("reception_as_expected")
    cap_mismatch = bool(outcome.get("capability_mismatch"))
    further_transfer = bool(outcome.get("further_transfer"))
    dest_changed = bool(outcome.get("destination_changed"))
    reason = (outcome.get("mismatch_reason") or "").strip()

    findings: list[str] = []
    if cap_mismatch:
        findings.append("Capability mismatch occurred at handover.")
    if reception_ok is False:
        findings.append("Reception did not match what was expected.")
    if further_transfer:
        findings.append("Patient required further inter-facility transfer.")
    if dest_changed:
        findings.append("Destination was changed during the incident.")

    # Classify reconciliation status transparently.
    if cap_mismatch and ev_decision == "ACKNOWLEDGED":
        status = "EVIDENCE_VS_OUTCOME_MISMATCH"
        summary = (
            f"Hospital evidence was {ev_state}, yet a capability mismatch occurred at handover."
            + (f" Reason: {reason}." if reason else "")
        )
    elif reception_ok is False and ev_decision == "ACKNOWLEDGED":
        status = "EVIDENCE_VS_OUTCOME_MISMATCH"
        summary = (
            f"Hospital evidence was {ev_state}, yet reception did not proceed as expected."
            + (f" Reason: {reason}." if reason else "")
        )
    elif cap_mismatch or further_transfer or reception_ok is False:
        status = "MISMATCH_UNDER_UNCERTAINTY"
        summary = (
            f"Handover mismatch recorded while reception evidence was {ev_state}."
            + (f" Reason: {reason}." if reason else "")
        )
    elif reception_ok is True:
        status = "RECONCILED_AS_EXPECTED"
        summary = f"Handover proceeded as expected (evidence state was {ev_state})."
    else:
        status = "INCOMPLETE_OUTCOME"
        summary = f"Outcome recorded without reception_as_expected confirmation (evidence state was {ev_state})."

    return {
        "incident_id": outcome.get("incident_id"),
        "evidence_state_at_handover": ev_state,
        "evidence_decision_state": ev_decision,
        "reconciliation_status": status,
        "mismatch": bool(cap_mismatch or further_transfer or reception_ok is False),
        "findings": findings,
        "summary": summary,
        "evaluation_only_note": "Operational evaluation only; does not modify thresholds or clinical rules.",
    }
