from datetime import datetime,timedelta,timezone
from backend.engine.scientific_evaluation import benchmark,reference_request,quantile
from fastapi.testclient import TestClient

def fixture(year,visibility=300):
    start=datetime(year,1,14,tzinfo=timezone(timedelta(hours=5,minutes=30)))
    return {"coverage":{"temperature_2m":72,"visibility":72,"us_aqi":72},
            "rows":[{"time":(start+timedelta(hours=i)).isoformat(),"temperature_2m":4,
                     "visibility":visibility,"us_aqi":170} for i in range(72)]}

def test_benchmark_held_out_and_reproducible():
    data={2024:fixture(2024),2025:fixture(2025,80),2026:fixture(2026,1000)}
    result=benchmark("lucknow",data)
    assert result["status"]=="available"
    assert [r["year"] for r in result["results"]]==[2025,2026]
    assert result==benchmark("lucknow",data)
    changed=benchmark("lucknow",{**data,2026:fixture(2026,30)})
    assert result["policies"]==changed["policies"]
    assert all(p["cost"]<=result["budget"] for p in result["policies"].values())
    for window in result["results"]:
        for s in window["strategies"].values():
            assert 0<=s["p05"]<=s["p50"]<=s["p95"]<=100
            assert 0<=s["coverage"]<=100 and len(s["sensitivity"])==4

def test_incomplete_never_imputed():
    incomplete=fixture(2024)
    incomplete["rows"][0]["visibility"]=None
    assert reference_request("delhi",incomplete) is None
    assert benchmark("delhi",{2024:incomplete,2025:fixture(2025)})["status"]=="incomplete"
    result=benchmark("shimla",{2024:fixture(2024),2025:fixture(2025)})
    assert result["status"]=="partial" and len(result["results"])==1

def test_quantile_and_public_route(tmp_path,monkeypatch):
    assert quantile([0,100],.05)==5
    from scripts.serve_full_demo import create_app
    import backend.api.scientific_evaluation as api
    monkeypatch.setattr(api.cache,"peek",lambda city,year:None)
    monkeypatch.setattr(api,"results",{})
    (tmp_path/"index.html").write_text("dashboard")
    with TestClient(create_app(None,tmp_path,public=True)) as c:
        for city in ("lucknow","delhi","shimla","mumbai"):
            response=c.get("/api/evaluation/benchmark",params={"city":city})
            assert response.status_code==200 and response.json()["status"]=="incomplete"
        assert c.get("/api/evaluation/benchmark?city=unknown").status_code==422
        assert c.post("/api/evaluation/benchmark").status_code==403
