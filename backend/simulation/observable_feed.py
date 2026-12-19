"""Observable feed — the ONLY bridge from ScenarioGroundTruth to ObservableSnapshot (SI-7).
Strips all hidden ground truth (`true_acceptance`, `true_capabilities`, `true_disruptions`)
and emits only noisy, delayed, duplicated, out-of-order, or silent observable records."""
from datetime import timedelta

from simulation.ground_truth import ScenarioGroundTruth


def emit_observable_snapshot(gt: ScenarioGroundTruth) -> dict:
    """Convert hidden ScenarioGroundTruth into an ObservableSnapshot that strategies and UERP 2.0 may read."""
    now = gt.now
    inc = dict(gt.incident)
    dest_id = inc.get("current_destination_id")
    inj = gt.active_injectors[0] if gt.active_injectors else ""
    req_caps = set(inc.get("capability_requirements") or [])

    hospitals = [dict(h) for h in gt.hospitals]
    permissible = [
        h for h in hospitals
        if (req_caps <= set(h["declared_capabilities"]) if req_caps else "EMERGENCY_GENERAL" in h["declared_capabilities"])
    ]

    # Observable ETAs (include simulated traffic disruption when traffic_disruption injector active).
    etas: dict[str, float] = {}
    baseline_dest_eta: float | None = None
    arrival_windows: dict[str, dict] = {}
    for h in permissible:
        hid = h["hospital_id"]
        t = gt.hospital_truths[hid]
        obs_eta = t.true_eta_min + t.true_disruption_min
        etas[hid] = obs_eta
        if hid == dest_id:
            baseline_dest_eta = t.true_eta_min
        arrival_windows[hid] = {
            "earliest_at": now + timedelta(minutes=obs_eta),
            "latest_at": now + timedelta(minutes=obs_eta + 8),
        }

    evidence_records: list[dict] = []
    acknowledgements: list[dict] = []
    restrictions: list[dict] = []
    iid = inc["incident_id"]

    # Build observable events per failure injector without exposing ground truth.
    if dest_id and dest_id in gt.hospital_truths:
        if inj == "incorrect_data":
            # Feed falsely claims reception available while true_acceptance is False.
            evidence_records.append({
                "hospital_id": dest_id,
                "incident_id": iid,
                "dimension": "reception",
                "claim": "AVAILABLE",
                "source": "SYNTHETIC_FEED",
                "reported_at": now - timedelta(minutes=12),
                "detail": "Stale synthetic feed report",
            })
        elif inj == "hospital_non_response":
            evidence_records.append({
                "hospital_id": dest_id,
                "incident_id": iid,
                "dimension": "reception",
                "claim": "NO_RESPONSE",
                "source": "SYSTEM",
                "reported_at": now - timedelta(minutes=1),
            })
        elif inj == "expired_ack":
            acknowledgements.append({
                "ack_id": f"SIM-ACK-{dest_id}-1",
                "incident_id": iid,
                "hospital_id": dest_id,
                "evidence_source": "PORTAL",
                "response_type": "ACK",
                "status": "ACTIVE",
                "version": 1,
                "confirmed_at": now - timedelta(minutes=45),
                "valid_from": now - timedelta(minutes=45),
                "valid_until": now - timedelta(minutes=5),
                "limitations": [],
            })
        elif inj == "revoked_ack":
            acknowledgements.append({
                "ack_id": f"SIM-ACK-{dest_id}-1",
                "incident_id": iid,
                "hospital_id": dest_id,
                "evidence_source": "PORTAL",
                "response_type": "ACK",
                "status": "REVOKED",
                "version": 1,
                "revoked_at_version": 2,
                "revoke_reason": "Simulated diversion",
                "confirmed_at": now - timedelta(minutes=10),
                "valid_from": now - timedelta(minutes=10),
                "valid_until": now + timedelta(minutes=50),
                "limitations": [],
            })
        elif inj == "delayed_out_of_order_events":
            # Newer revocation at v3 plus stale/delayed older ACTIVE ack at v1.
            acknowledgements.extend([
                {
                    "ack_id": f"SIM-ACK-{dest_id}-2",
                    "incident_id": iid,
                    "hospital_id": dest_id,
                    "evidence_source": "PORTAL",
                    "response_type": "ACK",
                    "status": "REVOKED",
                    "version": 2,
                    "revoked_at_version": 3,
                    "revoke_reason": "Capacity lost",
                    "confirmed_at": now - timedelta(minutes=6),
                    "valid_from": now - timedelta(minutes=6),
                    "valid_until": now + timedelta(minutes=50),
                    "limitations": [],
                },
                {
                    "ack_id": f"SIM-ACK-{dest_id}-1",
                    "incident_id": iid,
                    "hospital_id": dest_id,
                    "evidence_source": "PORTAL",
                    "response_type": "ACK",
                    "status": "ACTIVE",
                    "version": 1,
                    "confirmed_at": now - timedelta(minutes=15),
                    "valid_from": now - timedelta(minutes=15),
                    "valid_until": now + timedelta(minutes=45),
                    "limitations": [],
                },
            ])
        elif inj == "conflicting_evidence":
            acknowledgements.append({
                "ack_id": f"SIM-ACK-{dest_id}-1",
                "incident_id": iid,
                "hospital_id": dest_id,
                "evidence_source": "PORTAL",
                "response_type": "ACK",
                "status": "ACTIVE",
                "version": 1,
                "confirmed_at": now - timedelta(minutes=10),
                "valid_from": now - timedelta(minutes=10),
                "valid_until": now + timedelta(minutes=50),
                "limitations": [],
            })
            restrictions.append({
                "hospital_id": dest_id,
                "version": 1,
                "scope": "Simulated cath lab equipment fault",
                "capabilities_affected": list(req_caps),
                "reported_at": now - timedelta(minutes=2),
                "active": True,
            })
        elif inj == "competing_resource_commitments":
            restrictions.append({
                "hospital_id": dest_id,
                "version": 1,
                "scope": "Competing critical case committed",
                "capabilities_affected": [],
                "reported_at": now - timedelta(minutes=3),
                "active": True,
            })
            acknowledgements.append({
                "ack_id": f"SIM-ACK-{dest_id}-1",
                "incident_id": iid,
                "hospital_id": dest_id,
                "evidence_source": "PORTAL",
                "response_type": "ACK",
                "status": "ACTIVE",
                "version": 1,
                "confirmed_at": now - timedelta(minutes=8),
                "valid_from": now - timedelta(minutes=8),
                "valid_until": now + timedelta(minutes=40),
                "limitations": [],
            })

        # Give the second permissible alternate a valid acknowledgement in scenarios where an alternate exists
        # (except missing_data, no_participating_hospitals, network_failure, unknown_condition).
        if len(permissible) >= 2 and inj not in ("missing_data", "no_participating_hospitals", "network_failure"):
            alt_id = permissible[1]["hospital_id"]
            if gt.hospital_truths[alt_id].true_acceptance and gt.hospital_truths[alt_id].responds_to_portal:
                acknowledgements.append({
                    "ack_id": f"SIM-ACK-{alt_id}-1",
                    "incident_id": iid,
                    "hospital_id": alt_id,
                    "evidence_source": "PORTAL",
                    "response_type": "ACK",
                    "status": "ACTIVE",
                    "version": 1,
                    "confirmed_at": now - timedelta(minutes=4),
                    "valid_from": now - timedelta(minutes=4),
                    "valid_until": now + timedelta(minutes=56),
                    "limitations": [],
                })

    return {
        "scenario_id": gt.scenario_id,
        "name": gt.name,
        "active_injectors": list(gt.active_injectors),
        "now": now,
        "incident": inc,
        "permissible_hospitals": permissible,
        "etas": etas,
        "baseline_destination_eta_min": baseline_dest_eta,
        "arrival_windows": arrival_windows,
        "evidence_records": evidence_records,
        "acknowledgements": acknowledgements,
        "restrictions": restrictions,
        "cached_age_min": gt.network_offline_age_min,
        "remaining_window_min": gt.remaining_window_min,
        "broad_set": not req_caps,
    }
