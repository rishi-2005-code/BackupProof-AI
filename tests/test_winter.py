from fastapi.testclient import TestClient
from backend.main import app
from backend.engine.winter import get_winter_conditions

client = TestClient(app)


def test_city_presets():
    response = client.get("/api/winter/cities")
    assert response.status_code == 200
    assert len(response.json()) == 4


def test_invalid_city():
    assert client.get(
        "/api/winter?city=invalid"
    ).status_code == 422


def test_offline_mode(monkeypatch):
    monkeypatch.setattr(
        "backend.engine.winter.get_current",
        lambda *args: None
    )
    result = get_winter_conditions()
    assert result["status"] == "offline"
    assert result["weather"] is None
    assert result["air_quality"] is None


def test_available_data(monkeypatch):
    values = iter([
        {"temperature_2m": 8.5},
        {"us_aqi": 150, "pm2_5": 55}
    ])
    monkeypatch.setattr(
        "backend.engine.winter.get_current",
        lambda *args: next(values)
    )
    result = get_winter_conditions()
    assert result["status"] == "available"
    assert result["weather"]["temperature_2m"] == 8.5
    assert result["air_quality"]["us_aqi"] == 150


def test_partial_data(monkeypatch):
    values = iter([
        {"temperature_2m": 8.5}, None
    ])
    monkeypatch.setattr(
        "backend.engine.winter.get_current",
        lambda *args: next(values)
    )
    assert get_winter_conditions()["status"] == "partial"
