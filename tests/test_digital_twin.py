from fastapi.testclient import TestClient
from backend.main import app
from backend.engine.digital_twin import build_digital_twin

client = TestClient(app)


def test_baseline_coverage():
    result = build_digital_twin("baseline")
    assert result["summary"]["coverage_percent"] == 62.5
    assert result["summary"]["capacity_shortfall"] == 30


def test_improved_coverage():
    result = build_digital_twin("improved")
    assert result["summary"]["coverage_percent"] == 100
    assert result["summary"]["capacity_shortfall"] == 0


def test_overlapping_commitments():
    result = build_digital_twin("baseline")
    assert len(result["findings"]) == 1
    assert result["findings"][0]["shortfall"] == 30


def test_improved_plan_findings():
    assert build_digital_twin("improved")["findings"] == []


def test_graph_structure():
    result = build_digital_twin()
    assert len(result["nodes"]) == 4
    assert len(result["edges"]) == 2


def test_twin_api():
    response = client.get("/api/twin")
    assert response.status_code == 200
    assert response.json()["data_type"] == "synthetic"


def test_invalid_plan():
    response = client.get("/api/twin?plan=invalid")
    assert response.status_code == 422
