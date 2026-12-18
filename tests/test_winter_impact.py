from datetime import datetime,timedelta,timezone
from backend.engine.winter_impact import DATA,benchmark,load_snapshot,severity,mobility,compound,REGIONS
from backend.engine.advanced import Assessment,Signal,demo_plan,demo_signals,assess
import pytest

@pytest.mark.parametrize("region",list(REGIONS))
def test_real_snapshot_and_temporal_validation(region):
    raw=DATA.read_bytes()
    rows=load_snapshot(raw,region)
    assert len(rows)==96
    result=benchmark(raw,region)
    assert result["train_weeks"]==52 and result["heldout_weeks"]==44
    assert len(result["heldout"])==44 and len(result["seasonal_comparison"])==2
    assert all(r["date"]>=result["cutoff"] for r in result["heldout"])
    assert result["heldout"][0]["persistence"]==rows[51][1]
    assert all(r["persistence"]==rows[i+51][1] for i,r in enumerate(result["heldout"]))
    assert all(m["mae"]>=0 and m["rmse"]>=m["mae"]-.01 for m in result["metrics"].values())
    assert result["source_blob_sha"]=="61fe81af17a3b867bd4d01a2fd8a665999c0926a"
    assert result["snapshot_forecast"]["date"]=="2026-09-05"

def test_missing_data_is_not_filled():
    raw=DATA.read_bytes().decode()
    rows=raw.splitlines()
    index=next(i for i,r in enumerate(rows) if '"17"' in r)
    rows.pop(index)
    with pytest.raises(ValueError):load_snapshot(("\n".join(rows)+"\n").encode(),"17")

def test_severity_requires_all_24_hours():
    start=datetime(2025,1,14,tzinfo=timezone(timedelta(hours=5,minutes=30)))
    rows=[{"time":(start+timedelta(hours=h)).isoformat(),"temperature_2m":-5,"visibility":0,"us_aqi":300} for h in range(24)]
    assert severity(rows)["days"][0]["score"]==100
    rows[0]["visibility"]=None
    assert severity(rows)["days"][0]["score"] is None

def test_compound_and_mobility():
    out=compound(3,50,250,200000,14,False,30)
    assert out["factors"]["demand_multiplier"]>1
    assert out["hazard_original"]["demand"]>out["neutral"]["demand"]
    assert out["hazard_optimized"]["coverage"]>=out["hazard_original"]["coverage"]
    assert out["selected"]["cost"]<=200000
    assert out["mobility"]["modeled_minutes"]>30
    assert mobility(30,1500)["modeled_minutes"]==30
    assert compound(15,2000,50,200000,14,False,30)["factors"]["demand_multiplier"]==1

def test_default_solver_is_unchanged():
    req=Assessment(plan=demo_plan(),signals=demo_signals())
    assert not req.winter_compound
    assert assess(req)["winter_compound_enabled"] is False
