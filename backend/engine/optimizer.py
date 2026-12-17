"""Budget-constrained synthetic appointment capacity planning."""
from ortools.sat.python import cp_model
from backend.engine.digital_twin import build_digital_twin
from backend.engine.simulation import SCENARIOS

# Incremental daily capacity, assumed additive and available at the start.
ACTIONS = (
    {"id": "reschedule", "label": "Reschedule existing appointment capacity", "cost_inr": 0, "daily_slots": 5, "lead_days": 1},
    {"id": "independent_provider", "label": "Contract a separate service provider", "cost_inr": 40000, "daily_slots": 30, "lead_days": 7},
    {"id": "staffing", "label": "Additional staffing capacity", "cost_inr": 120000, "daily_slots": 12, "lead_days": 5},
    {"id": "mobile_clinic", "label": "Temporary mobile clinic capacity", "cost_inr": 250000, "daily_slots": 24, "lead_days": 14},
    {"id": "contracted_slots", "label": "Additional contracted appointment capacity", "cost_inr": 180000, "daily_slots": 10, "lead_days": 7},
)
SCALE = 100
MAX_BUDGET = 2_000_000


def inputs(scenario):
    config = SCENARIOS[scenario]
    twin = build_digital_twin("baseline")["summary"]
    demand = [round(SCALE * twin["declared_demand"] * m) for m in config["demand"]]
    base = [round(SCALE * twin["covered_capacity"] * a) for a in config["availability"]]
    extra = [[round(SCALE * action["daily_slots"] * a) for a in config["availability"]] for action in ACTIONS]
    return demand, base, extra


def evaluate_selection(scenario, action_ids):
    demand, base, extra = inputs(scenario)
    chosen = set(action_ids)
    if not chosen <= {a["id"] for a in ACTIONS}:
        raise ValueError("Unknown action")
    indices = [i for i, a in enumerate(ACTIONS) if a["id"] in chosen]
    covered = sum(min(demand[d], base[d] + sum(extra[i][d] for i in indices)) for d in range(3))
    cost = sum(ACTIONS[i]["cost_inr"] for i in indices)
    return covered, cost


def optimize_budget(scenario="cold_fog", budget_inr=800000, prep_days=14):
    if scenario not in SCENARIOS:
        raise ValueError("Unknown scenario")
    if not isinstance(budget_inr, int) or not 0 <= budget_inr <= MAX_BUDGET:
        raise ValueError("Budget outside supported range")
    if not isinstance(prep_days, int) or not 0 <= prep_days <= 90:
        raise ValueError("Preparation days outside supported range")
    demand, base, extra = inputs(scenario)
    model = cp_model.CpModel()
    selected = [model.NewBoolVar(a["id"]) for a in ACTIONS]
    for i, a in enumerate(ACTIONS):
        if a["lead_days"] > prep_days:
            model.Add(selected[i] == 0)
    cost = sum(a["cost_inr"] * selected[i] for i, a in enumerate(ACTIONS))
    model.Add(cost <= budget_inr)
    served = []
    for day in range(3):
        value = model.NewIntVar(0, demand[day], f"served_{day}")
        model.Add(value <= base[day] + sum(extra[i][day] * selected[i] for i in range(len(ACTIONS))))
        served.append(value)
    # One scaled slot unit outweighs every possible feasible cost difference.
    model.Maximize(sum(served) * (budget_inr + 1) - cost)
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 42
    status = solver.Solve(model)
    if status != cp_model.OPTIMAL:
        raise RuntimeError("Optimizer did not prove an optimal solution")
    chosen = [a for i, a in enumerate(ACTIONS) if solver.Value(selected[i])]
    total, spend = evaluate_selection(scenario, [a["id"] for a in chosen])
    original, _ = evaluate_selection(scenario, [])
    assert total == sum(solver.Value(v) for v in served)
    requested = sum(demand)
    return {
        "scenario": scenario, "city": SCENARIOS[scenario]["city"],
        "label": SCENARIOS[scenario]["label"], "solver": "Google OR-Tools CP-SAT",
        "solver_status": "OPTIMAL", "duration_hours": 72,
        "budget_inr": budget_inr, "prep_days": prep_days,
        "spent_inr": spend, "remaining_budget_inr": budget_inr - spend,
        "requested_slots": requested / SCALE,
        "baseline_covered": original / SCALE, "optimized_covered": total / SCALE,
        "additional_slots_covered": (total - original) / SCALE,
        "baseline_coverage": round(100 * original / requested, 2),
        "optimized_coverage": round(100 * total / requested, 2),
        "cost_per_additional_slot_inr": round(spend * SCALE / (total - original), 2) if total > original else None,
        "selected_actions": chosen,
        "catalogue": [{**a, "eligible": a["lead_days"] <= prep_days, "selected": a in chosen} for a in ACTIONS],
        "data_type": "synthetic",
        "limitation": "Illustrative costs, capacity and lead times. Assumes additive capacity, common seasonal availability and actions completed before the 72-hour window. Optimal only within this model; not a procurement quotation, independence guarantee or clinical outcome estimate."
    }
