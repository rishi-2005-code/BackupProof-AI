import numpy as np

from backend.engine.digital_twin import build_digital_twin
from backend.engine.simulation import SCENARIOS


def run_monte_carlo(
    scenario="cold_fog",
    trials=2000,
    seed=42
):
    if scenario not in SCENARIOS:
        raise ValueError("Unknown scenario")

    if not 200 <= trials <= 10000:
        raise ValueError("Invalid trial count")

    config = SCENARIOS[scenario]
    rng = np.random.default_rng(seed)

    baseline = build_digital_twin("baseline")
    improved = build_digital_twin("improved")

    daily_demand = baseline["summary"]["declared_demand"]

    demand_noise = rng.normal(
        0, 0.10, size=(trials, 3)
    )

    demand = (
        daily_demand
        * np.asarray(config["demand"])
        * np.clip(1 + demand_noise, 0.5, 1.5)
    )

    common_noise = rng.normal(
        0, 0.10, size=(trials, 3)
    )

    provider_noise = {}

    for node in baseline["nodes"]:
        if node["kind"] == "provider":
            provider_noise[node["id"]] = rng.normal(
                0, 0.12, size=(trials, 3)
            )

    availability = {}

    for provider, noise in provider_noise.items():
        availability[provider] = np.clip(
            np.asarray(config["availability"])
            + common_noise
            + noise,
            0,
            1
        )

    def evaluate(twin):
        capacity = np.zeros((trials, 3))

        for node in twin["nodes"]:
            if node["kind"] != "provider":
                continue

            allocated = min(
                node["capacity"],
                node["committed"]
            )

            capacity += (
                allocated * availability[node["id"]]
            )

        return np.minimum(
            demand, capacity
        ).sum(axis=1)

    demand_total = demand.sum(axis=1)

    baseline_slots = evaluate(baseline)
    improved_slots = evaluate(improved)

    baseline_coverage = (
        baseline_slots / demand_total * 100
    )

    improved_coverage = (
        improved_slots / demand_total * 100
    )

    gains = improved_slots - baseline_slots

    def statistics(values):
        p5, median, p95 = np.quantile(
            values, [0.05, 0.50, 0.95]
        )

        return {
            "mean": round(float(np.mean(values)), 2),
            "median": round(float(median), 2),
            "p5": round(float(p5), 2),
            "p95": round(float(p95), 2)
        }

    def histogram(values):
        counts, edges = np.histogram(
            values,
            bins=20,
            range=(0, 100)
        )

        return [
            {
                "start": float(edges[i]),
                "end": float(edges[i + 1]),
                "count": int(counts[i])
            }
            for i in range(len(counts))
        ]

    return {
        "scenario": scenario,
        "label": config["label"],
        "city": config["city"],
        "trials": trials,
        "seed": seed,
        "duration_hours": 72,
        "baseline": statistics(baseline_coverage),
        "improved": statistics(improved_coverage),
        "additional_slots": statistics(gains),
        "baseline_histogram": histogram(
            baseline_coverage
        ),
        "improved_histogram": histogram(
            improved_coverage
        ),
        "improved_outperformance_percent": round(
            float(np.mean(gains > 0) * 100), 2
        ),
        "coverage_target": 80,
        "baseline_target_met_percent": round(
            float(np.mean(
                baseline_coverage >= 80
            ) * 100), 2
        ),
        "improved_target_met_percent": round(
            float(np.mean(
                improved_coverage >= 80
            ) * 100), 2
        ),
        "assumptions": {
            "demand_multiplier_sd": 0.10,
            "shared_availability_sd": 0.10,
            "provider_availability_sd": 0.12
        },
        "data_type": "synthetic",
        "limitation": (
            "Results are conditional on illustrative "
            "scenario assumptions. The 5th to 95th "
            "percentile range describes simulated "
            "outcomes, not a clinical confidence interval. "
            "The 80 percent coverage target is illustrative."
        )
    }
