from fastapi.testclient import TestClient
from backend.main import app
from backend.engine.simulation import SCENARIOS, simulate_winter
from backend.engine.sensitivity import sensitivity_analysis, plan_reality_gap, evaluate_coverage

client = TestClient(app)


def test_reference_matches_simulation():
    for scenario in SCENARIOS:
        result = simulate_winter(scenario)["summary"]
        assert evaluate_coverage(scenario, "baseline") == result["baseline_coverage"]
        assert evaluate_coverage(scenario, "improved") == result["improved_coverage"]


def test_sensitivity_bounds():
    result = sensitivity_analysis()
    for plan in ["baseline", "improved"]:
        for factor in result[plan]["factors"]:
            assert 0 <= factor["minus_20_coverage"] <= 100
            assert 0 <= factor["plus_20_coverage"] <= 100


def test_demand_direction():
    assert evaluate_coverage("cold_fog", "baseline", demand_factor=0.8) >= evaluate_coverage("cold_fog", "baseline", demand_factor=1.2)


def test_plan_reality_gap():
    result = plan_reality_gap()
    assert result["original_gap_pp"] == 53.77
    assert result["remaining_gap_pp"] == 26.03


def test_sensitivity_api():
    response = client.get("/api/sensitivity")
    assert response.status_code == 200
    assert len(response.json()["baseline"]["factors"]) == 3


def test_plan_reality_api():
    response = client.get("/api/plan-reality?declared_target=80")
    assert response.status_code == 200
    assert response.json()["declared_target"] == 80


def test_invalid_inputs():
    assert client.get("/api/sensitivity?scenario=invalid").status_code == 422
    assert client.get("/api/plan-reality?declared_target=120").status_code == 422
