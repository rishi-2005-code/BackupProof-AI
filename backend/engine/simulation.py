from backend.engine.digital_twin import build_digital_twin

SCENARIOS = {
    "cold_fog": {
        "label": "Cold and Fog",
        "city": "Lucknow",
        "demand": [1.10, 1.35, 1.20],
        "availability": [0.95, 0.85, 0.90]
    },
    "air_pollution": {
        "label": "Winter Air Pollution",
        "city": "Delhi",
        "demand": [1.25, 1.40, 1.30],
        "availability": [1.0, 0.95, 0.95]
    },
    "mountain_winter": {
        "label": "Mountain Winter",
        "city": "Shimla",
        "demand": [1.10, 1.20, 1.15],
        "availability": [0.90, 0.80, 0.85]
    },
    "festive": {
        "label": "Festive Season",
        "city": "Mumbai",
        "demand": [1.15, 1.25, 1.10],
        "availability": [0.90, 0.85, 0.95]
    }
}


def simulate_winter(scenario="cold_fog"):
    config = SCENARIOS[scenario]

    original = build_digital_twin("baseline")["summary"]
    improved = build_digital_twin("improved")["summary"]

    daily_demand = original["declared_demand"]
    baseline_capacity = original["covered_capacity"]
    improved_capacity = improved["covered_capacity"]

    timeline = []
    total_demand = 0.0
    total_baseline = 0.0
    total_improved = 0.0

    for hour in range(72):
        day = hour // 24
        active = 8 <= hour % 24 < 16

        demand = 0.0
        baseline = 0.0
        enhanced = 0.0

        if active:
            demand = daily_demand * config["demand"][day] / 8
            availability = config["availability"][day]

            baseline = min(
                demand,
                baseline_capacity * availability / 8
            )

            enhanced = min(
                demand,
                improved_capacity * availability / 8
            )

        total_demand += demand
        total_baseline += baseline
        total_improved += enhanced

        timeline.append({
            "hour": hour,
            "demand": round(demand, 4),
            "baseline_covered": round(baseline, 4),
            "improved_covered": round(enhanced, 4),
            "cumulative_demand": round(total_demand, 2),
            "cumulative_baseline": round(total_baseline, 2),
            "cumulative_improved": round(total_improved, 2)
        })

    def coverage(value):
        return round(100 * value / total_demand, 2) \
            if total_demand else 0

    return {
        "scenario": scenario,
        "label": config["label"],
        "city": config["city"],
        "duration_hours": 72,
        "data_type": "synthetic",
        "assumptions": config,
        "timeline": timeline,
        "summary": {
            "total_demand": round(total_demand, 2),
            "baseline_covered": round(total_baseline, 2),
            "improved_covered": round(total_improved, 2),
            "baseline_coverage": coverage(total_baseline),
            "improved_coverage": coverage(total_improved),
            "additional_slots_covered": round(
                total_improved - total_baseline, 2
            )
        },
        "limitation": (
            "Hypothetical appointment-capacity model. "
            "Assumes eight operating hours per day. "
            "Scenario multipliers are illustrative and "
            "not calibrated from real hospital records."
        )
    }
