"""All 14 adversarial failure injectors for the SAARTHI synthetic simulator (Step 10)."""

ALL_FAILURE_INJECTORS: tuple[str, ...] = (
    "unknown_condition",
    "missing_data",
    "incorrect_data",
    "hospital_non_response",
    "expired_ack",
    "revoked_ack",
    "conflicting_evidence",
    "competing_resource_commitments",
    "untracked_demand",
    "traffic_disruption",
    "network_failure",
    "delayed_out_of_order_events",
    "no_participating_hospitals",
    "no_suitable_destination",
)

INJECTOR_DESCRIPTIONS: dict[str, str] = {
    "unknown_condition": "Patient observations and capability requirements are all UNKNOWN (broad hospital set).",
    "missing_data": "Reception records and feed updates are missing for candidate hospitals.",
    "incorrect_data": "Synthetic feed reports a hospital available when ground-truth capacity is unavailable.",
    "hospital_non_response": "Hospital does not reply before deadline (recorded as NO_RESPONSE, never acceptance/refusal).",
    "expired_ack": "Hospital acknowledgement validity window has expired before arrival.",
    "revoked_ack": "Hospital revokes an earlier acknowledgement after capacity is lost.",
    "conflicting_evidence": "Service restriction or feed report contradicts declared capability or earlier acknowledgement.",
    "competing_resource_commitments": "Another emergency consumes the hospital's true capacity mid-transit.",
    "untracked_demand": "Walk-in surge overwhelms true capacity with no digital report.",
    "traffic_disruption": "Simulated monsoon corridor delay increases ETA beyond material threshold.",
    "network_failure": "Connectivity drops; only cached last-known data with age is observable.",
    "delayed_out_of_order_events": "An older acknowledgement arrives after a newer revocation (must stay REVOKED, SI-4).",
    "no_participating_hospitals": "None of the permissible hospitals participate on the digital portal.",
    "no_suitable_destination": "Required capability is not declared by any hospital in the registry (R0 ABSTAIN).",
}
