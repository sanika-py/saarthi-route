"""Selective Verification Engine (UERP 2.0). Pure and deterministic: plain dicts in, plain dicts out.
No database, network, clock, or simulator access (SI-7).
Never blocks departure (SI-2), never changes a destination (SI-1), and never suppresses the mandatory pre-alert (SI-8).
No probabilities, no clinical predictions, and no bed/resource guarantees (SI-9)."""

from uerp import params

ESCALATING_STATES = {"REVOKED", "CONFLICTING", "EXPIRED"}
UNVERIFIED_STATES = {"UNKNOWN", "REPORTED", "CACHED"}
ACTIONABLE_OUTPUTS = {"ESCALATE", "VERIFY_FIRST", "OPTIONAL_FOLLOW_UP"}

OUTPUT_RANK = {
    "ESCALATE": 0,
    "VERIFY_FIRST": 1,
    "OPTIONAL_FOLLOW_UP": 2,
    "ABSTAIN": 3,
    "NO_ROUTINE_VERIFICATION": 4,
}


def _cap_names(caps: set[str]) -> str:
    return ", ".join(c.replace("_", " ").lower() for c in sorted(caps))


def _evidence_states(ev: dict | None) -> tuple[str, str]:
    if not ev:
        return "UNKNOWN", "UNKNOWN"
    display = ev.get("display_state") or ev.get("state") or "UNKNOWN"
    decision = ev.get("decision_state") or display
    return display, decision


def _channel_note(participating: bool) -> str:
    return "" if participating else " Hospital is not on the portal; verify by telephone and record phone verification."


def evaluate(
    candidates: list[dict],
    current_destination_id: str | None,
    evidence_by_hospital: dict[str, dict],
    etas_by_hospital: dict[str, float],
    *,
    expected_response_latency_min: float = params.RESPONSE_LATENCY_EST_MIN,
    remaining_reassessment_window_min: float = params.REASSESS_WINDOW_MIN,
    eta_delta_material_min: float = params.ETA_DELTA_MATERIAL_MIN,
    broad_set: bool = False,
) -> dict:
    """Rank selective verification outputs per clinically permissible hospital (rules R0–R6, first match wins)."""
    broad_note = (
        "Condition or capability requirements are UNKNOWN; permissible set is the broad general-emergency set."
        if broad_set
        else None
    )

    # R0: No clinically permissible candidate -> ABSTAIN and escalate to medical control.
    if not candidates:
        r0 = {
            "output": "ABSTAIN",
            "rule_id": "R0",
            "reason": (
                "No clinically permissible hospital declares every required capability. "
                "Abstain from routine verification and escalate to medical control."
            ),
            "inputs": {
                "candidate_count": 0,
                "current_destination_id": current_destination_id,
                "broad_set": broad_set,
            },
        }
        return {
            "broad_set": broad_set,
            "broad_set_note": broad_note,
            "no_participating_hospitals": False,
            "abstain": r0,
            "reference_destination_id": None,
            "provisional_reference": False,
            "mandatory_pre_alert": None,
            "outputs": [],
            "queue": [],
            "communication_workload": 0,
            "parameters": {
                "eta_delta_material_min": eta_delta_material_min,
                "expected_response_latency_min": expected_response_latency_min,
                "remaining_reassessment_window_min": remaining_reassessment_window_min,
                "note": "Synthetic demonstration assumptions; require clinical approval.",
            },
        }

    # Sort copy by ETA ascending, then hospital_id for deterministic reference selection.
    ordered = sorted(
        candidates,
        key=lambda h: (etas_by_hospital.get(h["hospital_id"], float("inf")), h["hospital_id"]),
    )
    by_id = {h["hospital_id"]: h for h in ordered}
    no_participating = all(not h.get("participating", False) for h in ordered)

    # Identify destination D (explicit current_destination_id if permissible; else nearest permissible as provisional reference).
    if current_destination_id and current_destination_id in by_id:
        dest = by_id[current_destination_id]
        provisional_ref = False
    else:
        dest = ordered[0]
        provisional_ref = True

    dest_id = dest["hospital_id"]
    dest_eta = etas_by_hospital.get(dest_id, 0.0)
    dest_caps = set(dest.get("declared_capabilities") or [])

    # R1: Mandatory pre-alert to the destination — ALWAYS created, outside ranking, never suppressed (SI-8).
    provisional_suffix = (
        " (No authorised destination recorded yet; nearest permissible hospital used as reference without changing destination.)"
        if provisional_ref
        else ""
    )
    mandatory_pre_alert = {
        "hospital_id": dest_id,
        "hospital_name": dest.get("name", dest_id),
        "participating": bool(dest.get("participating", False)),
        "eta_min": dest_eta,
        "output": "MANDATORY_PRE_ALERT",
        "rule_id": "R1",
        "mandatory": True,
        "reason": (
            f"Mandatory pre-alert to destination {dest_id} is always sent outside selective verification ranking (SI-8). "
            f"Departure never waits for a hospital reply (SI-2).{provisional_suffix}"
            f"{_channel_note(bool(dest.get('participating', False)))}"
        ),
        "inputs": {
            "hospital_id": dest_id,
            "is_current_destination": not provisional_ref,
            "provisional_reference": provisional_ref,
            "participating": bool(dest.get("participating", False)),
            "eta_min": dest_eta,
        },
    }

    window_fits = remaining_reassessment_window_min >= expected_response_latency_min
    outputs: list[dict] = []

    for h in ordered:
        hid = h["hospital_id"]
        h_name = h.get("name", hid)
        h_part = bool(h.get("participating", False))
        h_eta = etas_by_hospital.get(hid, 0.0)
        h_caps = set(h.get("declared_capabilities") or [])
        display_state, decision_state = _evidence_states(evidence_by_hospital.get(hid))
        is_dest = hid == dest_id
        eta_delta = round(h_eta - dest_eta, 2)
        extra_caps = h_caps - dest_caps

        base_inputs = {
            "hospital_id": hid,
            "is_destination": is_dest,
            "provisional_reference": provisional_ref if is_dest else False,
            "participating": h_part,
            "display_state": display_state,
            "decision_state": decision_state,
            "eta_min": h_eta,
            "eta_delta_min": eta_delta,
            "extra_capabilities": sorted(extra_caps),
            "expected_response_latency_min": expected_response_latency_min,
            "remaining_reassessment_window_min": remaining_reassessment_window_min,
            "eta_delta_material_min": eta_delta_material_min,
            "broad_set": broad_set,
        }

        if is_dest:
            # R2: Current destination REVOKED / CONFLICTING / EXPIRED -> ESCALATE (always fires before R6).
            if display_state in ESCALATING_STATES or decision_state in ESCALATING_STATES:
                state_for_msg = display_state if display_state in ESCALATING_STATES else decision_state
                output, rule_id = "ESCALATE", "R2"
                reason = (
                    f"Destination {hid} evidence is {state_for_msg}. Escalate immediately for dispatcher or medical control review."
                    f"{_channel_note(h_part)}"
                )
            # R6: Remaining window shorter than expected latency -> ABSTAIN from verification, preserve destination.
            elif not window_fits:
                output, rule_id = "ABSTAIN", "R6"
                reason = (
                    f"Remaining reassessment window ({remaining_reassessment_window_min} min) is shorter than "
                    f"expected response latency ({expected_response_latency_min} min). "
                    f"Abstain from verification and preserve current destination {hid}."
                )
            # R3: Current destination UNKNOWN / REPORTED / CACHED and latency fits -> VERIFY_FIRST (non-blocking).
            elif decision_state in UNVERIFIED_STATES:
                output, rule_id = "VERIFY_FIRST", "R3"
                reason = (
                    f"Destination {hid} reception evidence is {decision_state} and expected response latency "
                    f"({expected_response_latency_min} min) fits remaining window ({remaining_reassessment_window_min} min). "
                    f"Verify destination first; departure never waits (SI-2).{_channel_note(h_part)}"
                )
            # R5: Destination already validly acknowledged covering the arrival window.
            else:
                output, rule_id = "NO_ROUTINE_VERIFICATION", "R5"
                reason = (
                    f"Destination {hid} already has a valid incident-specific acknowledgement ({decision_state}). "
                    f"No routine verification required."
                )
        else:
            # Alternate hospital rules: R6 -> R4 -> R5.
            if not window_fits:
                output, rule_id = "ABSTAIN", "R6"
                reason = (
                    f"Remaining reassessment window ({remaining_reassessment_window_min} min) is shorter than "
                    f"expected response latency ({expected_response_latency_min} min). "
                    f"Abstain from verifying alternate {hid} and preserve current destination {dest_id}."
                )
            elif (
                eta_delta <= eta_delta_material_min
                and extra_caps
                and decision_state != "ACKNOWLEDGED"
            ):
                output, rule_id = "OPTIONAL_FOLLOW_UP", "R4"
                reason = (
                    f"Alternate {hid} is within ETA threshold (+{eta_delta} min <= {eta_delta_material_min} min), "
                    f"adds capability advantage ({_cap_names(extra_caps)}), and evidence is {decision_state}. "
                    f"Optional follow-up verification.{_channel_note(h_part)}"
                )
            else:
                output, rule_id = "NO_ROUTINE_VERIFICATION", "R5"
                if decision_state == "ACKNOWLEDGED":
                    why = f"already has a valid acknowledgement ({decision_state})"
                elif not extra_caps:
                    why = f"has no declared capability advantage over {dest_id} (ETA delta {eta_delta:+} min)"
                else:
                    why = (
                        f"is dominated on ETA (+{eta_delta} min > {eta_delta_material_min} min threshold) "
                        f"despite extra capabilities ({_cap_names(extra_caps)})"
                    )
                reason = f"Alternate {hid} {why}. Skip routine verification to reduce hospital workload."

        outputs.append(
            {
                "hospital_id": hid,
                "hospital_name": h_name,
                "participating": h_part,
                "is_destination": is_dest,
                "eta_min": h_eta,
                "eta_delta_min": eta_delta,
                "display_state": display_state,
                "decision_state": decision_state,
                "output": output,
                "rule_id": rule_id,
                "mandatory": False,
                "reason": reason,
                "inputs": base_inputs,
            }
        )

    outputs.sort(key=lambda o: (OUTPUT_RANK[o["output"]], o["eta_min"], o["hospital_id"]))
    queue = [o for o in outputs if o["output"] in ACTIONABLE_OUTPUTS]

    return {
        "broad_set": broad_set,
        "broad_set_note": broad_note,
        "no_participating_hospitals": no_participating,
        "abstain": None,
        "reference_destination_id": dest_id,
        "provisional_reference": provisional_ref,
        "mandatory_pre_alert": mandatory_pre_alert,
        "outputs": outputs,
        "queue": queue,
        "communication_workload": len(queue),
        "parameters": {
            "eta_delta_material_min": eta_delta_material_min,
            "expected_response_latency_min": expected_response_latency_min,
            "remaining_reassessment_window_min": remaining_reassessment_window_min,
            "note": "Synthetic demonstration assumptions; require clinical approval.",
        },
    }
