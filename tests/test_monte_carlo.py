from fastapi.testclient import TestClient

from backend.main import app
from backend.engine.monte_carlo import run_monte_carlo
from backend.engine.simulation import SCENARIOS

client = TestClient(app)


def test_reproducibility():
    first = run_monte_carlo(trials=500, seed=42)
    second = run_monte_carlo(trials=500, seed=42)
    assert first == second


def test_percentile_order():
    result = run_monte_carlo()

    for plan in ["baseline", "improved"]:
        data = result[plan]
        assert 0 <= data["p5"] <= data["median"]
        assert data["median"] <= data["p95"] <= 100


def test_histogram_counts():
    result = run_monte_carlo(trials=500)

    for plan in ["baseline", "improved"]:
        assert sum(
            row["count"]
            for row in result[f"{plan}_histogram"]
        ) == 500


def test_all_scenarios():
    for scenario in SCENARIOS:
        result = run_monte_carlo(
            scenario=scenario,
            trials=200
        )
        assert result["scenario"] == scenario
        assert result["trials"] == 200


def test_probability_bounds():
    result = run_monte_carlo()

    for key in [
        "improved_outperformance_percent",
        "baseline_target_met_percent",
        "improved_target_met_percent"
    ]:
        assert 0 <= result[key] <= 100


def test_monte_carlo_api():
    response = client.get(
        "/api/monte-carlo?trials=500"
    )
    assert response.status_code == 200
    assert response.json()["trials"] == 500


def test_invalid_trial_count():
    assert client.get(
        "/api/monte-carlo?trials=0"
    ).status_code == 422


def test_invalid_scenario():
    assert client.get(
        "/api/monte-carlo?scenario=invalid"
    ).status_code == 422


def test_different_seeds():
    first = run_monte_carlo(seed=42)
    second = run_monte_carlo(seed=43)

    assert first["baseline_histogram"] != (
        second["baseline_histogram"]
    )
