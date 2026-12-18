from pathlib import Path
from copy import deepcopy
import pytest
from backend.engine.empirical_validation import DATA,load
from backend.engine.forecast_assurance import build_assurance,predictions,selection,intervals,extreme,missing_sensitivity

@pytest.fixture(scope="module")
def rows():return [r for r in load(DATA.read_bytes()) if r["month"]>="2022-01"]

@pytest.fixture(scope="module")
def report():return build_assurance(DATA.read_bytes())

def test_selection_uses_only_pre_holdout_folds(report):
    for s in report["outcomes"].values():
        v=s["selection"]
        assert len(v["folds"])==12
        assert all(f["target"]<"2024-01" and f["origin"]<f["target"] for f in v["folds"])
        assert v["leakage"]["future_label_sentinel_passed"]
        assert v["primary"]["n"]==12 and v["fresh"]["n"]==2
        if v["selected"]!="persistence":
            assert v["training_scores"][v["selected"]]["mae"]<=.95*v["training_scores"]["persistence"]["mae"]
            assert v["training_scores"][v["selected"]]["max_absolute_error"]<=v["training_scores"]["persistence"]["max_absolute_error"]

def test_future_mutation_cannot_change_training_selection(rows):
    altered=deepcopy(rows)
    for r in altered[24:]:r["chest"]+=100000
    a=selection(rows,"chest");b=selection(altered,"chest")
    assert a["selected"]==b["selected"] and a["training_scores"]==b["training_scores"]
    assert a["heldout"][0]["prediction"]==b["heldout"][0]["prediction"]
    with pytest.raises(ValueError):predictions(rows,"chest",24,25)

def test_finite_sample_interval_abstention(report):
    for s in report["outcomes"].values():
        a,b,c=s["intervals"]
        assert a["status"]==b["status"]=="evaluated"
        assert a["half_width"]<=b["half_width"]
        assert a["primary_covered"]<=b["primary_covered"]<=12
        assert c["status"]=="insufficient_calibration" and c["rank"]==13
        assert "half_width" not in c

def test_missing_and_extreme_statuses(rows,report):
    s=report["outcomes"]["chest"]
    assert s["extremes"]["cold"]["status"]=="unavailable"
    assert s["missing_sensitivity"]["status"]=="unavailable"
    # Synthetic environment is strictly a unit-test fixture, never scientific evidence.
    weather={r["month"]:{"min_temperature_mean_c":float(int(r["month"][-2:]))} for r in rows}
    x=extreme(rows,s["selection"]["heldout"],weather,None)
    assert x["cold"]["status"]=="evaluated" and x["cold"]["selected"]["n"]>=2
    m=missing_sensitivity(rows,"chest",weather,None)
    assert m["status"]=="evaluated" and m["variants"][0]["fallback_count"]==4
    assert m["complete"]["n"]==m["all_missing"]["n"]==12

def test_package_reproduction_and_integrity(tmp_path,report):
    from scripts.reproduce_forecast_assurance import write_package,reproduce
    from zipfile import ZipFile,ZIP_DEFLATED
    p=tmp_path/"research.zip"
    write_package({"forecast_assurance":report,"environment":{"temperature":{"status":"unavailable"},"pollution":{"status":"unavailable"}},"release_sha":"unit_test"},p)
    reproduce(p)
    with ZipFile(p) as z:files={n:z.read(n) for n in z.namelist()}
    files["attendance.csv"]+=b"\n"
    with ZipFile(p,"w",ZIP_DEFLATED) as z:
        for n,v in files.items():z.writestr(n,v)
    with pytest.raises(ValueError,match="Hash mismatch"):reproduce(p)
