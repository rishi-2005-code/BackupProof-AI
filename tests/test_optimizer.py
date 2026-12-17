from itertools import combinations
from fastapi.testclient import TestClient
from backend.main import app
from backend.engine.optimizer import ACTIONS, evaluate_selection, optimize_budget
from backend.engine.simulation import SCENARIOS, simulate_winter

client = TestClient(app)


def test_budget_constraint():
    for budget in (0, 39999, 40000, 160000, 800000):
        result = optimize_budget(budget_inr=budget)
        assert 0 <= result["spent_inr"] <= budget
        assert result["remaining_budget_inr"] == budget - result["spent_inr"]
        assert result["spent_inr"] == sum(a["cost_inr"] for a in result["selected_actions"])


def test_zero_budget():
    result = optimize_budget(budget_inr=0)
    assert result["spent_inr"] == 0
    assert [a["id"] for a in result["selected_actions"]] == ["reschedule"]
    assert result["additional_slots_covered"] == 13.5


def test_preparation_constraint():
    result = optimize_budget(prep_days=0)
    assert not result["selected_actions"]
    assert result["optimized_covered"] == result["baseline_covered"]
    result = optimize_budget(prep_days=7)
    assert all(a["lead_days"] <= 7 for a in result["selected_actions"])


def test_baseline_matches_simulator():
    for scenario in SCENARIOS:
        result = optimize_budget(scenario)
        baseline = simulate_winter(scenario)["summary"]
        assert result["baseline_covered"] == baseline["baseline_covered"]
        assert result["baseline_coverage"] == baseline["baseline_coverage"]


def test_optimality_against_exhaustive_search():
    for scenario in SCENARIOS:
        for budget, prep in ((0, 14), (40000, 7), (160000, 14), (800000, 14)):
            eligible = [a for a in ACTIONS if a["lead_days"] <= prep]
            feasible = []
            for n in range(len(eligible) + 1):
                for subset in combinations(eligible, n):
                    covered, cost = evaluate_selection(scenario, [a["id"] for a in subset])
                    if cost <= budget:
                        feasible.append((covered, -cost))
            result = optimize_budget(scenario, budget, prep)
            assert (round(result["optimized_covered"] * 100), -result["spent_inr"]) == max(feasible)


def test_monotonicity_and_bounds():
    for scenario in SCENARIOS:
        results = [optimize_budget(scenario, b) for b in (0, 40000, 160000, 800000)]
        values = [r["optimized_covered"] for r in results]
        assert values == sorted(values)
        assert all(r["baseline_covered"] <= r["optimized_covered"] <= r["requested_slots"] for r in results)


def test_optimizer_api():
    response = client.get("/api/optimizer?budget_inr=40000&prep_days=7")
    assert response.status_code == 200
    assert response.json()["solver_status"] == "OPTIMAL"
    assert response.json()["spent_inr"] == 40000


def test_invalid_optimizer_inputs():
    for query in ("budget_inr=-1", "budget_inr=2000001", "scenario=invalid", "prep_days=-1", "prep_days=91"):
        assert client.get("/api/optimizer?" + query).status_code == 422
