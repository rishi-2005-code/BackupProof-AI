from backend.engine.assurance import EquityRequest,equity,ValidationRequest,validate_aggregate
from backend.engine.regional_network import RegionalRequest,simulate,SCENARIOS
from fastapi.testclient import TestClient
from backend.main import app

def test_equity_preserves_total_and_improves_floor():
    for scenario in SCENARIOS:
        req=RegionalRequest(scenario=scenario,demand_surge=20)
        a=simulate(req,scenario,["reserve","corridor"])
        b=simulate(req,scenario,["reserve","corridor"],equitable=True)
        for x,y in zip(a["days"],b["days"]):
            assert x["covered"]==y["covered"]
            floor=lambda d:min((z["demand"]-z["uncovered"])/z["demand"] for z in d["facilities"])
            assert floor(y)>=floor(x)-.0001
            assert y["transferred"]<=y["transfer_limit"]
            for z in y["facilities"]:
                assert z["local_covered"]+z["transferred_in"]<=z["capacity"]
                assert z["local_covered"]+z["transferred_out"]+z["uncovered"]==z["demand"]

def test_hours_and_controls():
    r=equity(EquityRequest(scenario="compound",slot_minutes=30))
    assert r["throughput_preserved"]
    assert r["equitable"]["covered_appointment_hours"]==r["equitable"]["covered_slots"]/2
    assert any(x["status"]=="external_verification_required" for x in r["controls"])

def fixture():
    return {"source":"user_supplied_aggregate","cutoff":"2026-01-04","prediction_provenance":"unverified",
            "rows":[{"day":f"2026-01-0{i}","requested":100,"covered":80 if i<4 else 60,"predicted_covered":60} for i in range(1,7)]}

def test_heldout_naive_and_validation():
    r=validate_aggregate(ValidationRequest.model_validate(fixture()))
    assert r["training_days"]==3 and r["heldout_days"]==3
    assert r["model"]["mae_pp"]==0 and r["naive"]["mae_pp"]==20
    with TestClient(app) as c:
        data=fixture()
        assert c.post("/api/assurance/aggregate",json=data).status_code==200
        data["rows"][0]["patient_name"]="not allowed"
        assert c.post("/api/assurance/aggregate",json=data).status_code==422
        data=fixture();data["rows"][0]["covered"]=101
        assert c.post("/api/assurance/aggregate",json=data).status_code==422
