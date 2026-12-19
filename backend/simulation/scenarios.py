"""Deterministic synthetic scenario generator for Step 10 evaluation (seeded)."""
import json
import random
from datetime import datetime, timezone
from pathlib import Path

from routing.stored_adapter import estimate
from simulation.failures import ALL_FAILURE_INJECTORS
from simulation.ground_truth import HospitalTruth, ScenarioGroundTruth

SEED_HOSPITALS_PATH = Path(__file__).resolve().parents[1] / "seed" / "hospitals.json"
BASE_NOW = datetime(2026, 6, 15, 10, 0, tzinfo=timezone.utc)


def _load_hospitals() -> list[dict]:
    return json.loads(SEED_HOSPITALS_PATH.read_text(encoding="utf-8"))


def build_scenarios(
    seed: int,
    selected_injectors: list[str] | None = None,
) -> list[ScenarioGroundTruth]:
    """Generate one deterministic adversarial scenario per selected failure injector (default: all 14)."""
    rng = random.Random(seed)
    base_hospitals = _load_hospitals()
    injectors = [i for i in (selected_injectors or list(ALL_FAILURE_INJECTORS)) if i in ALL_FAILURE_INJECTORS]
    if not injectors:
        injectors = list(ALL_FAILURE_INJECTORS)

    scenarios: list[ScenarioGroundTruth] = []
    # Synthetic incident origin in central Mumbai (Kurla locality point)
    origin = {"lat": 19.0652797, "lng": 72.8793805, "locality": "Kurla"}

    for idx, inj in enumerate(injectors, start=1):
        hospitals = [dict(h) for h in base_hospitals]
        req_caps = ["CATH_LAB"]

        if inj == "unknown_condition":
            req_caps = []
        elif inj == "no_suitable_destination":
            req_caps = ["REPLANTATION_SURGERY"]
        elif inj == "no_participating_hospitals":
            for h in hospitals:
                h["participating"] = False

        # Compute base ETAs and pick nearest permissible hospital as initial destination (except R0).
        permissible = [
            h for h in hospitals
            if (set(req_caps) <= set(h["declared_capabilities"]) if req_caps else "EMERGENCY_GENERAL" in h["declared_capabilities"])
        ]
        etas = {}
        for h in hospitals:
            r = estimate(origin["lat"], origin["lng"], h["lat"], h["lng"])
            jitter = rng.randint(0, 3)
            etas[h["hospital_id"]] = float(r["eta_min_low"] + jitter)

        permissible.sort(key=lambda h: (etas[h["hospital_id"]], h["hospital_id"]))
        initial_dest = permissible[0]["hospital_id"] if permissible else None

        truths: dict[str, HospitalTruth] = {}
        for pos, h in enumerate(hospitals):
            hid = h["hospital_id"]
            is_top = hid == initial_dest
            true_acc = True
            true_caps = tuple(h["declared_capabilities"])
            disruption = 0.0
            competing = False
            responds = h.get("participating", True)
            delay = float(rng.choice([1, 2, 3]))

            if is_top:
                if inj in ("incorrect_data", "expired_ack", "revoked_ack", "conflicting_evidence", "delayed_out_of_order_events"):
                    true_acc = False
                elif inj == "competing_resource_commitments":
                    true_acc = False
                    competing = True
                elif inj == "untracked_demand":
                    true_acc = False
                elif inj == "hospital_non_response":
                    responds = False
                    delay = 9.0
                    true_acc = rng.random() > 0.5
                elif inj == "traffic_disruption":
                    disruption = 14.0
            else:
                # Alternates are mostly genuinely able to accept so avoidable mismatches are measurable.
                if inj == "missing_data" and pos % 3 == 0:
                    responds = False

            truths[hid] = HospitalTruth(
                hospital_id=hid,
                true_acceptance=true_acc,
                true_capabilities=true_caps,
                true_eta_min=etas[hid],
                true_disruption_min=disruption,
                competing_demand=competing,
                responds_to_portal=responds,
                response_delay_min=delay,
            )

        inc = {
            "incident_id": f"INC-{9000 + idx:04d}",
            "scenario": f"SIM_{inj}",
            "priority": "UNKNOWN" if inj == "unknown_condition" else "P1",
            "capability_requirements": req_caps,
            "current_destination_id": initial_dest,
            "location": origin,
            "created_at": BASE_NOW,
        }

        scenarios.append(
            ScenarioGroundTruth(
                scenario_id=f"SCEN-{idx:02d}-{inj}",
                name=f"Adversarial: {inj.replace('_', ' ')}",
                seed=seed,
                now=BASE_NOW,
                incident=inc,
                hospitals=tuple(hospitals),
                hospital_truths=truths,
                active_injectors=(inj,),
                network_offline_age_min=7 if inj == "network_failure" else None,
                remaining_window_min=10.0,
            )
        )

    return scenarios
