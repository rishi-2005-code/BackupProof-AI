from backend.engine.digital_twin import build_digital_twin
from backend.engine.simulation import SCENARIOS, simulate_winter


def evaluate_coverage(scenario, plan, demand_factor=1.0,
                      capacity_factor=1.0, availability_factor=1.0):
    config = SCENARIOS[scenario]
    twin = build_digital_twin(plan)["summary"]
    total_demand = total_covered = 0.0
    for day in range(3):
        demand = twin["declared_demand"] * config["demand"][day] * demand_factor
        availability = min(1.0, max(0.0, config["availability"][day] * availability_factor))
        capacity = twin["covered_capacity"] * capacity_factor * availability
        total_demand += demand
        total_covered += min(demand, capacity)
    return round(100 * total_covered / total_demand, 2) if total_demand else 0


def sensitivity_analysis(scenario="cold_fog"):
    factors = {
        "demand_factor": "Patient demand",
        "capacity_factor": "Effective service capacity",
        "availability_factor": "Service availability",
    }
    results = {}
    for plan in ("baseline", "improved"):
        reference = evaluate_coverage(scenario, plan)
        findings = []
        for key, label in factors.items():
            low = evaluate_coverage(scenario, plan, **{key: 0.8})
            high = evaluate_coverage(scenario, plan, **{key: 1.2})
            findings.append({
                "factor": key, "label": label,
                "minus_20_coverage": low, "plus_20_coverage": high,
                "minus_20_change_pp": round(low - reference, 2),
                "plus_20_change_pp": round(high - reference, 2),
                "impact_range_pp": round(abs(high - low), 2),
            })
        findings.sort(key=lambda x: x["impact_range_pp"], reverse=True)
        results[plan] = {
            "reference_coverage": reference,
            "factors": findings,
            "most_sensitive_factor": findings[0]["label"],
        }
    return {
        "scenario": scenario, "variation_percent": 20,
        "method": "One-factor-at-a-time sensitivity analysis",
        **results, "data_type": "synthetic",
        "limitation": "Illustrative input perturbations. Does not measure interactions between factors or establish real-world clinical risk.",
    }


def plan_reality_gap(scenario="cold_fog", declared_target=100.0):
    result = simulate_winter(scenario)["summary"]
    baseline = result["baseline_coverage"]
    improved = result["improved_coverage"]
    original_gap = max(0, declared_target - baseline)
    remaining_gap = max(0, declared_target - improved)
    return {
        "scenario": scenario, "declared_target": declared_target,
        "original_coverage": baseline, "improved_coverage": improved,
        "original_gap_pp": round(original_gap, 2),
        "remaining_gap_pp": round(remaining_gap, 2),
        "gap_closed_pp": round(original_gap - remaining_gap, 2),
        "gap_reduction_percent": round(100 * (original_gap - remaining_gap) / original_gap, 2) if original_gap else 0,
        "target_met": improved >= declared_target,
        "additional_slots_covered": result["additional_slots_covered"],
        "data_type": "synthetic",
        "limitation": "Compares a user-specified planning target against modeled coverage, not observed outcomes.",
    }
