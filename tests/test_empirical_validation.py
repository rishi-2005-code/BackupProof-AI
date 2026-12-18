from datetime import timedelta
from backend.engine.empirical_validation import DATA,START,END,load,archive_months,evaluate,retrieve
import pytest
import httpx

def test_extended_actual_cohort():
    raw=DATA.read_bytes()
    rows=load(raw)
    assert len(rows)==50 and rows[0]["month"]=="2021-01" and rows[-1]["month"]=="2025-02"
    assert rows[-2]["chest"]==2705 and rows[-1]["chest"]==2332
    out=evaluate(raw)
    assert out["training_months"]==24 and out["primary_holdout_months"]==12 and out["fresh_holdout_months"]==2
    for target in ("total","chest"):
        s=out[target]
        assert len(s["heldout"])==14
        assert s["heldout"][0]["month"]=="2024-01"
        assert s["heldout"][-1]["month"]=="2025-02"
        assert set(s["primary_metrics"])=={"seasonal_ar","persistence","seasonal_naive"}
        assert s["cold_association_visits_per_day_per_10c"] is None
        assert all(m["mae"]>=0 for m in s["fresh_metrics"].values())

def test_missing_month_rejected():
    raw=DATA.read_text().splitlines()
    with pytest.raises(ValueError):
        load(("\n".join(raw[:6]+raw[7:])+"\n").encode())

def fixture_archive():
    # Synthetic test fixture only; never a source of empirical evidence.
    days=[START+timedelta(days=i) for i in range((END-START).days+1)]
    return {"utc_offset_seconds":19800,"daily_units":{"temperature_2m_min":"°C"},
            "daily":{"time":[d.isoformat() for d in days],"temperature_2m_min":[10.0+d.month for d in days]}}

def test_weather_complete_and_lagged_no_future_leakage():
    raw=DATA.read_bytes()
    weather=archive_months(fixture_archive())
    base=evaluate(raw,weather,{"source":"test fixture only"})
    s=base["chest"]
    assert base["weather_status"]=="available"
    assert s["heldout"][0]["lagged_min_temperature_c"]==weather["2023-12"]["min_temperature_mean_c"]
    # Change January 2024 weather: cannot change its own prediction.
    modified={m:dict(v) for m,v in weather.items()}
    modified["2024-01"]["min_temperature_mean_c"]=30.
    other=evaluate(raw,modified)["chest"]
    assert s["heldout"][0]["weather_ar"]==other["heldout"][0]["weather_ar"]
    assert "weather_ar" in s["primary_metrics"]

def test_archive_rejects_missing_and_unavailable():
    fixture=fixture_archive()
    fixture["daily"]["temperature_2m_min"][4]=None
    with pytest.raises(ValueError):archive_months(fixture)
    def unavailable(*args,**kwargs):raise httpx.ConnectError("test")
    out=retrieve(True,unavailable)
    assert out["weather_status"]=="unavailable"
    assert "weather_ar" not in out["chest"]["primary_metrics"]
    assert out["weather"] is None
