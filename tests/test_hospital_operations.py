from itertools import product
import pytest
from pydantic import ValidationError
from backend.engine.hospital_operations import Profile,Request,simulate,assess,CAT,effective_hour,objective
from backend.engine.inpatient_evidence import report,FILE

@pytest.mark.parametrize("scenario,seed,fuel,oxygen,inventory",list(product(("normal","fog","outage","compound"),(0,17,42),(0,120),(0,300),(0,140))))
def test_scenario_matrix(scenario,seed,fuel,oxygen,inventory):
    req=Request(scenario=scenario,seed=seed,profile=Profile(fuel=fuel,oxygen=oxygen,inventory=inventory))
    result=simulate(req)
    assert result["initial_patients"]+result["arrivals"]==result["discharged"]+result["remaining"]
    assert len(result["timeline"])==73 and result["invariant_checks"]>=73
    for row in result["timeline"]:
        assert min(row["fuel"],row["oxygen"],row["inventory"])>=0
        assert row["ward_occupied"]<=row["ward_capacity"] and row["icu_occupied"]<=row["icu_capacity"]
        assert 0<=row["flex_to_ward"]<=row["flex_total"]
    assert result["queue_patient_hours"]>=0
    for resource in ("fuel","oxygen","stock"):
        s=result["resources"]
        assert s["initial"][resource]+s["delivered"].get(resource,0)-s["consumed"].get(resource,0)==s["remaining"][resource]

def test_no_arrivals_no_initial_patients():
    r=simulate(Request(profile=Profile(initial_ward=0,initial_icu=0,opd_daily=0,ed_daily=0),scenario="normal"))
    assert r["arrivals"]==r["remaining"]==r["discharged"]==r["queue_patient_hours"]==0

def test_fixed_initial_discharge_and_fuel():
    p=Profile(initial_ward=1,initial_icu=0,opd_daily=0,ed_daily=0,ward_los_hours=6,fuel=12,fuel_per_hour=12)
    r=simulate(Request(profile=p,scenario="outage"))
    assert r["discharged"]==1 and r["timeline"][2]["ward_occupied"]==1 and r["timeline"][4]["ward_occupied"]==0
    assert r["unpowered_hours"]==35 and r["resources"]["consumed"]["fuel"]==12

def test_sequence_reproducible_and_cost_bounded():
    q=Request(profile=Profile(opd_daily=20,ed_daily=8),budget=60000)
    result=assess(q)
    assert result==assess(q)
    assert objective(result["optimized"],result["economics"]["episode_total_inr"])<=objective(result["baseline"],0)
    assert result["economics"]["episode_total_inr"]<=q.budget
    assert result["candidate_schedules"]<=243
    assert len(result["attribution"])==len(result["actions"])
    assert effective_hour(CAT[0],0,"compound")==6
    assert effective_hour(CAT[0],12,"compound")==30

def test_zero_budget_and_disabled():
    for q in (Request(budget=0),Request(optimize=False)):
        r=assess(q)
        assert r["actions"]==[] and r["baseline"]==r["optimized"]
        assert r["candidate_schedules"]==1

def test_custom_validation():
    with pytest.raises(ValidationError):Profile(ward_beds=1,initial_ward=2)
    with pytest.raises(ValidationError):Profile(fuel=-1)
    with pytest.raises(ValidationError):Profile(opd_daily="100")
    with pytest.raises(ValidationError):Profile(patient_name="not accepted")

def test_public_inpatient_benchmark():
    r=report()
    assert r["months"]==r["matched_overall_admissions_months"]==18
    assert r["train_months"]==12 and r["heldout_months"]==6
    assert r["published_teaching_beds"]["pulmonary"]==40
    assert all(len(v["heldout"])==6 for v in r["benchmark"].values())
    with pytest.raises(ValueError):report(FILE.read_bytes().replace(b"5970,68",b"5971,68",1))


def test_analytic_fifo_wait_and_event_trigger(monkeypatch):
    import backend.engine.hospital_operations as engine
    monkeypatch.setattr(engine,"arrivals",lambda *args:[(540,("opd",)),(540,("opd",))])
    p=Profile(opd_servers=1,initial_ward=0,initial_icu=0,opd_daily=0,ed_daily=0)
    r=simulate(Request(profile=p,scenario="normal"))
    assert r["discharged"]==2
    assert r["departments"]["opd"]["mean_wait_min"]==7.5
    assert r["departments"]["opd"]["p90_wait_min"]==15
    assert r["queue_patient_hours"]==0.25
    monkeypatch.setattr(engine,"arrivals",lambda *args:[])
    empty=assess(Request(profile=p,scenario="normal"))
    assert empty["candidate_schedules"]==1
    assert not empty["agents"][0]["triggered"] and not empty["agents"][1]["triggered"]
