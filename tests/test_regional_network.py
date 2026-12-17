from backend.engine.regional_network import RegionalRequest,optimize,simulate,SCENARIOS
from fastapi.testclient import TestClient
from backend.main import app

def test_conservation_and_no_overbooking():
    req=RegionalRequest(scenario="compound",demand_surge=25)
    for scenario in SCENARIOS:
        for chosen in ([],["reserve","staff","corridor"]):
            for d in simulate(req,scenario,chosen)["days"]:
                assert d["covered"]+d["uncovered"]==d["demand"]
                assert d["transferred"]<=d["transfer_limit"]
                assert sum(t["slots"] for t in d["transfers"])==d["transferred"]
                assert sum(x["transferred_in"] for x in d["facilities"])==d["transferred"]
                assert sum(x["transferred_out"] for x in d["facilities"])==d["transferred"]
                assert sum(x["uncovered"] for x in d["facilities"])==d["uncovered"]
                for x in d["facilities"]:
                    assert x["local_covered"]+x["transferred_in"]<=x["capacity"]
                    assert x["local_covered"]+x["transferred_out"]+x["uncovered"]==x["demand"]
                    assert x["uncovered"]>=0

def test_robust_optimization_and_constraints():
    r=optimize(RegionalRequest(scenario="compound"))
    assert r["optimized_worst"]>=r["baseline_worst"]
    assert r["cost"]<=r["budget"] and r["shared_conflicts"]
    assert r["optimized"]["coverage"]>=r["baseline"]["coverage"]
    assert all(a["lead_days"]<=r["prep_days"] for a in r["selected_actions"])
    for req in (RegionalRequest(budget=0),RegionalRequest(prep_days=0)):
        out=optimize(req)
        assert out["cost"]==0 and not out["selected_actions"]
        assert out["optimized"]==out["baseline"]

def test_shared_road_cascade():
    d=simulate(RegionalRequest(),"compound")["days"][0]
    assert d["resources"]["staff_pool"]<=d["resources"]["shared_road"]
    assert d["facilities"][0]["capacity"]<110
    assert d["facilities"][2]["capacity"]==100

def test_regions_and_validation():
    with TestClient(app) as c:
        for city in ("lucknow","delhi","shimla","mumbai"):
            resp=c.post("/api/regional/optimize",json={"city":city})
            assert resp.status_code==200
            r=resp.json()
            assert r["city"]==city and r["geographic_context"]
            assert all(n["name"].startswith("Illustrative") for n in r["network"])
        assert c.post("/api/regional/optimize",json={"budget":-1}).status_code==422
        assert c.post("/api/regional/optimize",json={"city":"unknown"}).status_code==422
