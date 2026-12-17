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
