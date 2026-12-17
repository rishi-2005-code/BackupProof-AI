from datetime import datetime, timezone, timedelta
from backend.engine.advanced import demo_signals
from backend.engine.live_monitor import LiveMonitor, summarize
from fastapi.testclient import TestClient

def test_snapshot_and_outlook():
    now=datetime(2026,12,17,tzinfo=timezone.utc)
    data=summarize("lucknow",demo_signals(),now)
    assert len(data["points"])==24
    assert data["source"]=="Open-Meteo / CAMS model forecasts"
    assert data["risk_hours"]==sum(p["baseline"]<70 for p in data["points"])
    assert 0<=data["baseline"]<=100
    assert data["missing_hours"]["us_aqi"]==0
    assert data["cost"]<=data["budget"]

def test_monitor_failure_and_freshness():
    now=[datetime(2026,12,17,tzinfo=timezone.utc)]
    fail=[False]
    def fetch(city):
        if fail[0]: raise ValueError("offline")
        return demo_signals()
    m=LiveMonitor(fetch=fetch,clock=lambda:now[0])
    assert m.snapshot("lucknow")["status"]=="waiting"
    m.refresh("lucknow")
    first=m.snapshot("lucknow")
    assert first["status"]=="available"
    m.refresh("lucknow")
    assert m.snapshot("lucknow")["history"]==first["history"]
    now[0]+=timedelta(minutes=16)
    assert m.snapshot("lucknow")["status"]=="stale"
    fail[0]=True
    m.refresh("lucknow")
    stale=m.snapshot("lucknow")
    assert stale["status"]=="stale" and stale["snapshot"]==first["snapshot"]
    m.refresh("delhi")
    assert m.snapshot("delhi")["status"]=="unavailable"
    assert m.snapshot("delhi")["snapshot"] is None
    fail[0]=False
    m.refresh("lucknow")
    assert m.snapshot("lucknow")["status"]=="available"

def test_public_monitor_route(tmp_path):
    from scripts.serve_full_demo import create_app
    (tmp_path/"index.html").write_text("dashboard")
    with TestClient(create_app(None,tmp_path,public=True)) as client:
        r=client.get("/api/live/monitor?city=lucknow")
        assert r.status_code==200
        assert r.json()["city"]=="lucknow"
        assert client.get("/api/live/monitor?city=unknown").status_code==422
        assert client.post("/api/live/monitor").status_code==403
