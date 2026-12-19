"""Decision Stability Engine (UERP 2.0). Pure and deterministic: plain dicts in, plain dicts out.
Separates evidence updates from destination decisions: evidence updates NEVER change a destination (SI-1).
Preserves the current destination unless a material change occurs, and even then only proposes
reassessment with consequences for explicit human authorisation."""

from uerp import params

INVALID_STATES = {"REVOKED", "EXPIRED", "CONFLICTING"}
ALT_EVIDENCE_RANK = {
    "ACKNOWLEDGED": 0,
    "REPORTED": 1,
    "CACHED": 2,
    "UNKNOWN": 3,
}


def _states(ev: dict | None) -> tuple[str, str]:
    if not ev:
        return "UNKNOWN", "UNKNOWN"
    display = ev.get("display_state") or ev.get("state") or "UNKNOWN"
    decision = ev.get("decision_state") or display
    return display, decision


def evaluate(
    candidates: list[dict],
    current_destination_id: str | None,
    evidence_by_hospital: dict[str, dict],
    etas_by_hospital: dict[str, float],
    *,
    baseline_destination_eta_min: float | None = None,
    capability_requirements_changed: bool = False,
    escalated_to_medical_control: bool = False,
    eta_change_material_min: float = params.ETA_CHANGE_MATERIAL_MIN,
) -> dict:
    """Evaluate decision stability and return one of:
    PRESERVE, ELIGIBLE_FOR_REASSESSMENT, REASSESSMENT_PROPOSED, ESCALATED, ABSTAINED."""
    if escalated_to_medical_control:
        return {
            "state": "ESCALATED",
            "material_change": True,
            "triggers": ["MEDICAL_CONTROL_ESCALATED"],
            "reason": "Incident has been escalated to medical control; awaiting authorised human direction.",
            "current_destination_id": current_destination_id,
            "proposal": None,
            "escalate_recommended": True,
        }

    # No permissible candidates at all -> ABSTAINED.
    if not candidates:
        return {
            "state": "ABSTAINED",
            "material_change": True,
            "triggers": ["NO_PERMISSIBLE_CANDIDATES"],
            "reason": "No clinically permissible hospital is available. Abstaining from reassessment; escalate to medical control.",
            "current_destination_id": current_destination_id,
            "proposal": None,
            "escalate_recommended": True,
        }

    by_id = {h["hospital_id"]: h for h in candidates}

    # If no destination is authorised yet, preserve current protocol until a human authorises one.
    if not current_destination_id:
        return {
            "state": "PRESERVE",
            "material_change": False,
            "triggers": [],
            "reason": "No authorised destination is recorded yet. Ambulance proceeds under existing protocol until a human authorises a destination.",
            "current_destination_id": None,
            "proposal": None,
            "escalate_recommended": False,
        }

    dest = by_id.get(current_destination_id)
    dest_caps = set(dest.get("declared_capabilities") or []) if dest else set()
    dest_display, dest_decision = _states(evidence_by_hospital.get(current_destination_id))
    dest_eta = etas_by_hospital.get(current_destination_id)

    triggers: list[str] = []
    trigger_notes: list[str] = []

    # 1. Current destination evidence becomes REVOKED, EXPIRED, or CONFLICTING.
    if dest_display in INVALID_STATES or dest_decision in INVALID_STATES:
        bad = dest_display if dest_display in INVALID_STATES else dest_decision
        triggers.append("EVIDENCE_INVALIDATED")
        trigger_notes.append(f"Current destination {current_destination_id} evidence is {bad}.")

    # 2. Route ETA worsens beyond ETA_CHANGE_MATERIAL_MIN.
    eta_worsening = 0.0
    if baseline_destination_eta_min is not None and dest_eta is not None:
        eta_worsening = round(dest_eta - baseline_destination_eta_min, 1)
        if eta_worsening > eta_change_material_min:
            triggers.append("ETA_WORSENED")
            trigger_notes.append(
                f"Route ETA to {current_destination_id} worsened by +{eta_worsening} min "
                f"(exceeds {eta_change_material_min} min synthetic threshold)."
            )

    # 3. Authorised capability requirements changed (or destination is no longer permissible).
    if capability_requirements_changed or dest is None:
        triggers.append("CAPABILITY_REQUIREMENT_CHANGED")
        if dest is None:
            trigger_notes.append(
                f"Current destination {current_destination_id} no longer meets the authorised capability requirements."
            )
        else:
            trigger_notes.append("Authorised capability requirements were updated by a dispatcher or medical control.")

    # 4. An alternate gains a valid acknowledgement (decision_state == ACKNOWLEDGED) with a capability advantage.
    ack_advantage_alts: list[dict] = []
    for h in candidates:
        hid = h["hospital_id"]
        if hid == current_destination_id:
            continue
        _, alt_dec = _states(evidence_by_hospital.get(hid))
        extra_caps = set(h.get("declared_capabilities") or []) - dest_caps
        if alt_dec == "ACKNOWLEDGED" and extra_caps:
            ack_advantage_alts.append(h)
    if ack_advantage_alts:
        triggers.append("ALTERNATE_ACKNOWLEDGED_WITH_ADVANTAGE")
        names = ", ".join(h["hospital_id"] for h in ack_advantage_alts)
        trigger_notes.append(f"Alternate hospital ({names}) gained a valid acknowledgement with additional declared capability.")

    # No material change -> PRESERVE current destination.
    if not triggers:
        return {
            "state": "PRESERVE",
            "material_change": False,
            "triggers": [],
            "reason": (
                f"No material change detected for current destination {current_destination_id}. "
                "Preserve current destination; routine evidence updates do not trigger rerouting."
            ),
            "current_destination_id": current_destination_id,
            "proposal": None,
            "escalate_recommended": False,
        }

    # Material change occurred -> select the best safe permissible alternate.
    safe_alternates = []
    for h in candidates:
        hid = h["hospital_id"]
        if hid == current_destination_id:
            continue
        alt_disp, alt_dec = _states(evidence_by_hospital.get(hid))
        if alt_disp in INVALID_STATES or alt_dec in INVALID_STATES:
            continue
        safe_alternates.append((h, alt_disp, alt_dec))

    if not safe_alternates:
        return {
            "state": "ABSTAINED",
            "material_change": True,
            "triggers": triggers,
            "reason": (
                f"{' '.join(trigger_notes)} No safe permissible alternate hospital is available. "
                "Abstaining from reassessment proposal; preserve current destination or escalate to medical control."
            ),
            "current_destination_id": current_destination_id,
            "proposal": None,
            "escalate_recommended": True,
        }

    # Deterministic ranking: best evidence state (ACKNOWLEDGED first), then lowest ETA, then hospital_id.
    safe_alternates.sort(
        key=lambda item: (
            ALT_EVIDENCE_RANK.get(item[2], 9),
            etas_by_hospital.get(item[0]["hospital_id"], float("inf")),
            item[0]["hospital_id"],
        )
    )
    best_h, best_disp, best_dec = safe_alternates[0]
    best_id = best_h["hospital_id"]
    best_eta = etas_by_hospital.get(best_id)
    eta_delta = round(best_eta - dest_eta, 1) if (best_eta is not None and dest_eta is not None) else None

    proposal = {
        "trigger": triggers[0],
        "triggers": triggers,
        "trigger_summary": " ".join(trigger_notes),
        "from_hospital_id": current_destination_id,
        "candidate_hospital_id": best_id,
        "candidate_hospital_name": best_h.get("name", best_id),
        "consequences": {
            "eta_delta_min": eta_delta,
            "candidate_eta_min": best_eta,
            "current_eta_min": dest_eta,
            "evidence_delta": f"{dest_display} -> {best_disp}",
            "candidate_decision_state": best_dec,
            "pre_alert_resend_needed": True,
            "previous_hospital_notice_needed": True,
        },
    }

    return {
        "state": "REASSESSMENT_PROPOSED",
        "material_change": True,
        "triggers": triggers,
        "reason": (
            f"{' '.join(trigger_notes)} Reassessment proposed to {best_id} ({best_h.get('name', best_id)}). "
            "Destination does NOT change until a dispatcher or medical control explicitly accepts (SI-1)."
        ),
        "current_destination_id": current_destination_id,
        "proposal": proposal,
        "escalate_recommended": "EVIDENCE_INVALIDATED" in triggers,
    }
