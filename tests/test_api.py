from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["project"] == "BackupProof AI"


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_hospital():
    response = client.get("/api/hospital")
    assert response.status_code == 200
    data = response.json()
    assert data["total_beds"] == 200
    assert data["icu_beds"] == 30
    assert data["simulation_hours"] == 72
    assert data["data_type"] == "synthetic"


def test_documentation():
    response = client.get("/docs")
    assert response.status_code == 200


def test_openapi():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "/api/hospital" in response.json()["paths"]
