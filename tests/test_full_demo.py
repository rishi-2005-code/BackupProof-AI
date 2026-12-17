from fastapi.testclient import TestClient
from scripts.serve_full_demo import create_app

PASSWORD = "long-test-password-123"

def test_full_demo_auth_and_routes(tmp_path):
    (tmp_path / "index.html").write_text("<h1>Full dashboard</h1>")
    client = TestClient(create_app(PASSWORD, tmp_path))
    assert client.get("/").status_code == 401
    assert client.get("/api/health").status_code == 401
    assert client.get("/", auth=("judge", "wrong")).status_code == 401
    auth = ("judge", PASSWORD)
    page = client.get("/", auth=auth)
    assert "Full dashboard" in page.text
    assert page.headers["cache-control"] == "no-store"
    assert client.get("/api/health", auth=auth).json()["status"] == "healthy"
    assert client.get("/api/advanced/demo", auth=auth).status_code == 200
    assert client.get("/docs", auth=auth).status_code == 200
    assert client.post("/api/advanced/assess", auth=auth,
                       headers={"Sec-Fetch-Site":"cross-site"}, json={}).status_code == 403
    assert client.post("/api/advanced/assess", auth=auth, json={}).status_code == 422
    assert client.post("/api/advanced/assess", auth=auth,
                       content=b"x" * (6*1024*1024+1)).status_code == 413
    from backend.main import app
    assert TestClient(app).get("/").json()["project"] == "BackupProof AI"

def test_public_demo_no_login_and_isolation(tmp_path):
    (tmp_path / "index.html").write_text("<h1>Full dashboard</h1>")
    client = TestClient(create_app(None, tmp_path, public=True))
    assert client.get("/").status_code == 200
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/twin").status_code == 200
    assert client.get("/api/public/sample-plan").status_code == 200
    assert client.get("/api/public/sample-plan").json()["edges"]
    for path in ("/api/assessment-archive", "/api/agent/assess", "/api/tabletop/agents",
                 "/api/plan-ingestion", "/api/unknown"):
        assert client.post(path, json={}).status_code == 403
    assert client.get("/api/assessment-archive").status_code == 403
    assert client.post("/api/advanced/assess", json={}).status_code == 422
    assert client.post("/api/advanced/assess", content=b"x" * (256*1024+1)).status_code == 413

def test_public_live_review_is_allowed_and_rate_limited(tmp_path):
    (tmp_path / "index.html").write_text("<h1>Full dashboard</h1>")
    client = TestClient(create_app(None, tmp_path, public=True))
    # Schema rejection proves the request reaches the actual review route.
    # No model is invoked by this automated test.
    assert client.post("/api/advanced/agent/stream", json={}).status_code == 422
    assert client.post("/api/advanced/agent/stream", json={}).status_code == 429
    assert client.post("/api/agent/assess").status_code == 403
