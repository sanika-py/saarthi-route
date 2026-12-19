"""Seeded deterministic evaluation runner comparing B1–B5 vs PROPOSED UERP 2.0 (Step 10)."""
import time

from simulation.baselines import ALL_STRATEGIES
from simulation.failures import ALL_FAILURE_INJECTORS
from simulation.metrics import aggregate_strategy, score_scenario
from simulation.observable_feed import emit_observable_snapshot
from simulation.scenarios import build_scenarios

LIMITATIONS = [
    "Synthetic data only: hospital capabilities, reception replies, traffic disruptions and outcomes are simulated.",
    "Small-scale deterministic adversarial suite (not a large-scale Monte Carlo clinical study).",
    "No hospital partnership, no live telephony, no live traffic feed.",
    "Not clinically validated and not DPDP-certified.",
    "Not authorised for live emergency medical use.",
]


def run_evaluation(
    seed: int = 42,
    failure_injectors: list[str] | None = None,
) -> dict:
    """Run all strategies over identical seeded scenarios and identical observable snapshots."""
    chosen_injectors = [i for i in (failure_injectors or list(ALL_FAILURE_INJECTORS)) if i in ALL_FAILURE_INJECTORS]
    if not chosen_injectors:
        chosen_injectors = list(ALL_FAILURE_INJECTORS)

    scenarios = build_scenarios(seed=seed, selected_injectors=chosen_injectors)
    snapshots = [emit_observable_snapshot(gt) for gt in scenarios]

    results = []
    per_strategy_details = {}
    for strat in ALL_STRATEGIES:
        t0 = time.perf_counter()
        rows = []
        for gt, snap in zip(scenarios, snapshots):
            dec = strat.decide(snap)
            rows.append(score_scenario(gt, dec))
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        results.append(aggregate_strategy(strat.code, strat.name, rows, elapsed_ms))
        per_strategy_details[strat.code] = rows

    return {
        "seed": seed,
        "scenario_count": len(scenarios),
        "failure_injectors": chosen_injectors,
        "strategies": results,
        "details": per_strategy_details,
        "limitations": LIMITATIONS,
    }
