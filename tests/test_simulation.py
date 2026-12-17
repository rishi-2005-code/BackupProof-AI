from fastapi.testclient import TestClient
from backend.main import app
from backend.engine.simulation import simulate_winter, SCENARIOS

client = TestClient(app)


def test_timeline_length():
    result = simulate_winter()
    assert len(result["timeline"]) == 72


def test_baseline_capacity():
    result = simulate_winter()["summary"]
    assert result["baseline_covered"] == 135


def test_improved_capacity():
    result = simulate_winter()["summary"]
    assert result["improved_covered"] == 216


def test_additional_coverage():
    result = simulate_winter()["summary"]
    assert result["additional_slots_covered"] == 81


def test_all_scenarios():
    for scenario in SCENARIOS:
        result = simulate_winter(scenario)
        for row in result["timeline"]:
            assert 0 <= row["baseline_covered"] \
                <= row["improved_covered"] \
                <= row["demand"]


def test_simulation_api():
    response = client.get("/api/simulation")
    assert response.status_code == 200
    assert response.json()["duration_hours"] == 72


def test_invalid_scenario():
    response = client.get(
        "/api/simulation?scenario=invalid"
    )
    assert response.status_code == 422
