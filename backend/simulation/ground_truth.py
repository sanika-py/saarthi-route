"""Hidden simulator ground truth (SI-7).
ONLY simulation/observable_feed.py and simulation/runner.py may import this module.
Nothing under uerp/, services/, routes/, or baselines.py may ever import it or read sim_ground_truth."""
from dataclasses import dataclass, field
from datetime import datetime

SIM_GROUND_TRUTH_COLLECTION = "sim_ground_truth"


@dataclass(frozen=True)
class HospitalTruth:
    hospital_id: str
    true_acceptance: bool
    true_capabilities: tuple[str, ...]
    true_eta_min: float
    true_disruption_min: float = 0.0
    competing_demand: bool = False
    responds_to_portal: bool = True
    response_delay_min: float = 2.0


@dataclass(frozen=True)
class ScenarioGroundTruth:
    scenario_id: str
    name: str
    seed: int
    now: datetime
    incident: dict
    hospitals: tuple[dict, ...]
    hospital_truths: dict[str, HospitalTruth]
    active_injectors: tuple[str, ...] = field(default_factory=tuple)
    network_offline_age_min: int | None = None
    remaining_window_min: float = 10.0
