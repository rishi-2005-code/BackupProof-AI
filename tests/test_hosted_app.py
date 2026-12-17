from fastapi.testclient import TestClient
from backend.engine.advanced import demo_signals
import app as hosted

def test_hosted_dashboard_and_safe_routes(tmp_path,monkeypatch):
    (tmp_path/"index.html").write_text("<h1>BackupProof hosted</h1>")
    monkeypatch.setattr(hosted,"monitor",hosted.LiveMonitor(fetch=lambda city:demo_signals()))
    with TestClient(hosted.create_hosted_app(tmp_path)) as c:
        assert c.get("/").status_code==200
        assert "BackupProof hosted" in c.get("/").text
        assert c.get("/api/health").json()["mode"]=="hosted"
        assert c.get("/api/geo/facilities?city=delhi").status_code==200
        assert c.get("/api/public/sample-plan").status_code==200
        req=c.get("/api/advanced/demo").json()
        assert c.post("/api/advanced/assess",json=req).status_code==200
        assert c.post("/api/advanced/report",json=req).content.startswith(b"%PDF-")
        assert c.get("/api/live/monitor").json()["snapshot"] is not None
        assert c.get("/api/live/monitor").json()["mode"]=="request_driven"
        assert c.get("/api/assessment-archive").status_code==403
        assert c.post("/api/plan-ingestion").status_code==403
        assert c.post("/api/advanced/agent/stream",json=req).status_code ==403
        assert c.get("/api/unknown").status_code==403

def test_hosted_evaluation_loads_all_inputs(tmp_path,monkeypatch):
    calls=[]
    monkeypatch.setattr(hosted.cache,"get",lambda city,year:(calls.append((city,year)) or None))
    (tmp_path/"index.html").write_text("dashboard")
    with TestClient(hosted.create_hosted_app(tmp_path)) as c:
        r=c.get("/api/evaluation/benchmark?city=mumbai")
        assert r.status_code==200 and r.json()["status"]=="incomplete"
    assert calls==[("mumbai",2024),("mumbai",2025),("mumbai",2026)]


def test_missing_static_directory_does_not_raise(tmp_path,monkeypatch):
    missing=tmp_path/"not-built"
    monkeypatch.delenv("VERCEL",raising=False)
    with TestClient(hosted.create_hosted_app(missing)) as c:
        assert c.get("/").status_code==503
        assert c.get("/api/geo/facilities?city=delhi").status_code==200
    monkeypatch.setenv("VERCEL","1")
    with TestClient(hosted.create_hosted_app(missing)) as c:
        assert c.get("/",follow_redirects=False).headers["location"]=="/index.html"
