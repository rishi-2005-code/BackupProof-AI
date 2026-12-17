import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.engine.advanced import Assessment, Failure, demo_plan, demo_signals, evaluate, assess

def request(**kw):
    return Assessment(plan=demo_plan(),signals=demo_signals(),**kw)

def test_shared_failure_propagates():
    r=evaluate(request(failures=[Failure(resource="road",start=8,end=12)]),detail=True)
    assert r["timeline"][8]["availability"]["a"]==0
    assert r["timeline"][8]["availability"]["b"]==0
    assert r["timeline"][8]["availability"]["c"]==1
    assert r["timeline"][12]["availability"]["a"]>0

def test_independent_backup_improves():
    req=request(failures=[Failure(resource="road",start=8,end=12)])
    assert evaluate(req,["contract"])["coverage"]>evaluate(req)["coverage"]

def test_budget_lead_time_and_frontier():
    result=assess(request(budget=40000,prep_days=7))
    assert result["selected"]["cost"]<=40000
    assert "staffing" not in result["selected"]["ids"]
    assert result["improved"]["covered"]<=result["improved"]["demand"]
    assert result["selected"]["stress_coverage"]>=result["baseline_stress"]
    assert result["shared"][0]["resource"]=="road"
    assert result["frontier"]

def test_no_preparation():
    assert assess(request(prep_days=0))["selected"]["ids"]==[]

def test_weather_changes_results():
    req=request()
    clear=req.model_copy(update={"signals":[s.model_copy(update={"visibility_m":2000}) for s in req.signals]})
    assert evaluate(clear)["coverage"]>evaluate(req)["coverage"]

def test_reject_cycle_and_unknown_resource():
    p=demo_plan().model_dump()
    p["nodes"][0]["depends_on"]=["road"]
    with pytest.raises(ValueError):
        Assessment(plan=p,signals=demo_signals())
    with pytest.raises(ValueError):
        request(failures=[Failure(resource="unknown",start=1,end=2)])

def test_api_roundtrip():
    c=TestClient(app)
    body=c.get("/api/advanced/demo").json()
    r=c.post("/api/advanced/assess",json=body)
    assert r.status_code==200
    assert len(r.json()["baseline"]["timeline"])==72
    body["signals"].pop()
    assert c.post("/api/advanced/assess",json=body).status_code==422
