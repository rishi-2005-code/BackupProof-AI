from backend.engine.india_opd import DATA,load,benchmark
import pytest

def test_indian_public_records_and_temporal_holdout():
    result=benchmark(DATA.read_bytes())
    assert len(result["rows"])==36
    assert result["training_months"]==24 and result["heldout_months"]==12
    assert result["rows"][0]["total_opd"]==51754
    assert result["rows"][24]["chest_opd"]==2941
    for key in ("total","chest"):
        series=result[key]
        assert len(series["heldout"])==12 and series["heldout"][0]["date"]=="2024-01"
        assert set(series["metrics"])=={"seasonal_ar","persistence","seasonal_naive"}
        assert all(m["mae"]>=0 for m in series["metrics"].values())
    assert result["total"]["seasonal_comparison"][1]["winter_daily"]==2191.32
    assert result["chest"]["seasonal_comparison"][1]["winter_daily"]==91.87
    assert result["chest"]["seasonal_comparison"][1]["summer_daily"]==78.27

def test_missing_month_not_synthetic():
    lines=DATA.read_text().splitlines()
    with pytest.raises(ValueError):load(("\n".join(lines[:5]+lines[6:])+"\n").encode())
