from datetime import datetime,timedelta
import pytest
from backend.engine.science_lab import DATA,benchmark,aggregate_air,AIR_START,AIR_END,POLLUTANTS,report
from backend.engine.robust_lab import robust

def test_actual_models_and_interval():
    out=benchmark(DATA.read_bytes())
    for s in out.values():
        assert s["reproduction_passed"]
        assert len(s["heldout"])==14
        assert len(s["primary"])==5
        assert s["uncertainty"]["calibration_n"]==12
        assert 0<=s["uncertainty"]["primary_covered"]<=12
        assert s["ablation"] is None
        assert all(m["mae"]>=0 for m in s["primary"].values())

def test_air_integrity_and_ablation():
    # Synthetic fixtures are exclusively regression tests, not research results.
    start=datetime.combine(AIR_START,datetime.min.time())
    n=((AIR_END-AIR_START).days+1)*24
    p={"utc_offset_seconds":19800,"hourly_units":{k:"μg/m³" for k in POLLUTANTS},
        "hourly":{"time":[(start+timedelta(hours=i)).isoformat(timespec="minutes") for i in range(n)],
                  **{k:[10.+i%30 for i in range(n)] for k in POLLUTANTS}}}
    air=aggregate_air(p)
    a=benchmark(DATA.read_bytes(),air=air)["chest"]
    assert a["ablation"]["all_available"]["training_rows"]==15
    assert len(a["ablation"])==8
    p["hourly"]["pm2_5"][0]=None
    with pytest.raises(ValueError):aggregate_air(p)

def test_robust_portfolio():
    result=robust()
    assert result["enumeration_agrees"]
    assert result["selected"]["cost"]<=160000
    assert result["selected"]["worst"]>=result["reference_only"]["worst"]
    assert result["selected"]["worst"]==min(result["selected"]["scores"].values())
    assert robust(0,0)["selected"]["ids"]==[]

def test_source_registry():
    r=report(False)
    assert r["dataset"]["months"]==50
    assert r["dataset"]["quality"]["missing_months"]==0
    assert r["environment"]["pollution"]["status"]=="not_requested"
