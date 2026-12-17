from fastapi.testclient import TestClient
from backend.main import app
from backend.engine.independence import calculate_independence

client = TestClient(app)


def test_baseline_score():
    result = calculate_independence("baseline")
    assert result["independence_score"] == 50


def test_improved_score():
    result = calculate_independence("improved")
    assert result["independence_score"] == 100


def test_effective_providers():
    assert calculate_independence(
        "baseline"
    )["effective_providers"] == 1

    assert calculate_independence(
        "improved"
    )["effective_providers"] == 2


def test_provider_shares():
    result = calculate_independence("improved")
    assert sum(result["provider_shares"].values()) == 100


def test_concentration():
    assert calculate_independence(
        "baseline"
    )["concentration_index"] == 1

    assert calculate_independence(
        "improved"
    )["concentration_index"] == 0.5


def test_independence_api():
    response = client.get("/api/independence")
    assert response.status_code == 200
    assert response.json()["score_improvement"] == 50
