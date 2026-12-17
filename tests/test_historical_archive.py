from datetime import datetime,timedelta
import httpx
from fastapi.testclient import TestClient
from backend.engine.historical_archive import build_archive, ArchiveCache, metadata, SOURCES

def fake(url,params,**kwargs):
    start=datetime.fromisoformat(params["start_date"])
    times=[(start+timedelta(hours=i)).isoformat(timespec="minutes") for i in range(72)]
    values={"temperature_2m":8,"relative_humidity_2m":90,"precipitation":0,"visibility":80,"us_aqi":180,"pm2_5":55,"pm10":90}
    hourly={"time":times,**{f:[values[f]]*72 for f in params["hourly"].split(",")}}
    return httpx.Response(200,json={"utc_offset_seconds":19800,"hourly":hourly},request=httpx.Request("GET",url))

def test_all_regions_archive_and_replay():
    for city in ("lucknow","delhi","shimla","mumbai"):
        d=build_archive(city,2024,fetch=fake)
        assert d["status"]=="available" and len(d["rows"])==72
        assert d["summary"]["low_visibility_hours"]==72
        assert all(v==72 for v in d["coverage"].values())
        assert d["replay"] and 0<=d["replay"]["baseline"]<=100
        assert metadata(city)["healthcare"]["series"]

def test_missing_visibility_never_fabricated():
    def missing(url,**kwargs):
        if url==SOURCES["visibility"]["url"]:raise httpx.ConnectError("offline")
        return fake(url,**kwargs)
    d=build_archive("delhi",2025,fetch=missing)
    assert d["status"]=="partial" and d["replay"] is None
    assert d["coverage"]["visibility"]==0 and d["summary"]["low_visibility_hours"] is None
    assert all(r["visibility"] is None for r in d["rows"])

def test_invalid_and_misaligned_data():
    def broken(url,params,**kwargs):
        r=fake(url,params,**kwargs).json()
        r["utc_offset_seconds"]=0
        return httpx.Response(200,json=r,request=httpx.Request("GET",url))
    d=build_archive("mumbai",2026,fetch=broken)
    assert d["status"]=="unavailable" and d["replay"] is None

def test_archive_cache():
    calls=[]
    c=ArchiveCache(loader=lambda city,year:(calls.append((city,year)) or {"status":"available"}))
    c.get("lucknow",2024);c.get("lucknow",2024);c.get("delhi",2024)
    assert len(calls)==2

def test_public_archive_api(tmp_path,monkeypatch):
    from scripts.serve_full_demo import create_app
    import backend.api.historical_archive as api
    monkeypatch.setattr(api.cache,"get",lambda city,year:{"city":city,"year":year})
    (tmp_path/"index.html").write_text("dashboard")
    with TestClient(create_app(None,tmp_path,public=True)) as c:
        for city in ("lucknow","delhi","shimla","mumbai"):
            assert c.get("/api/archive-data/catalog",params={"city":city}).json()["healthcare"]["series"]
            assert c.get("/api/archive-data/window",params={"city":city,"year":2025}).json()["year"]==2025
        assert c.get("/api/archive-data/window?year=2020").status_code==422
        assert c.get("/api/archive-data/window?city=other").status_code==422
        assert c.post("/api/archive-data/window").status_code==403
