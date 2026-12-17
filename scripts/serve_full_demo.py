"""Temporary, authenticated full-stack demo; no AWS cloud resources."""
import base64
import hmac
import os
from pathlib import Path
import secrets
import subprocess
from urllib.parse import urlsplit

from fastapi import FastAPI
from starlette.responses import PlainTextResponse
from starlette.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
PORT = 8090
MAX_BODY = 6 * 1024 * 1024


class DemoGuard:
    def __init__(self, app, password):
        self.app = app
        self.expected = b"Basic " + base64.b64encode(("judge:" + password).encode())

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = dict(scope["headers"])
        async def reject(status, message, extra=None):
            response = PlainTextResponse(message, status_code=status,
                headers={"Cache-Control": "no-store", **(extra or {})})
            await response(scope, receive, send)
        if not hmac.compare_digest(headers.get(b"authorization", b""), self.expected):
            await reject(401, "Full demo: enter the private judge credentials.",
                         {"WWW-Authenticate": 'Basic realm="BackupProof AI demo"'})
            return
        if scope["method"] not in ("GET", "HEAD", "OPTIONS"):
            site = headers.get(b"sec-fetch-site", b"")
            origin = headers.get(b"origin", b"").decode("latin1")
            host = headers.get(b"host", b"").decode("latin1")
            if site in (b"cross-site", b"same-site") or (
                origin and site != b"same-origin" and urlsplit(origin).netloc != host
            ):
                await reject(403, "Cross-origin write blocked.")
                return
            # Bound the actual request bytes, including chunked uploads.
            chunks = []
            size = 0
            while True:
                item = await receive()
                if item["type"] == "http.disconnect":
                    return
                body = item.get("body", b"")
                size += len(body)
                if size > MAX_BODY:
                    await reject(413, "Demo request exceeds 6 MiB.")
                    return
                chunks.append(body)
                if not item.get("more_body"):
                    break
            original_receive = receive
            sent = False
            async def replay():
                nonlocal sent
                if sent:
                    return await original_receive()
                sent = True
                return {"type": "http.request", "body": b"".join(chunks), "more_body": False}
            receive = replay
        async def protected_send(message):
            if message["type"] == "http.response.start":
                message["headers"] = [(k,v) for k,v in message.get("headers", [])
                                      if k.lower() != b"cache-control"]
                message["headers"].extend([(b"cache-control", b"no-store"),
                                            (b"x-content-type-options", b"nosniff"),
                                            (b"x-frame-options", b"DENY")])
            await send(message)
        await self.app(scope, receive, protected_send)


def create_app(password, dist):
    from backend.main import app as backend
    if not password or len(password) < 16:
        raise ValueError("Use a long random demo password.")
    dist = Path(dist)
    if not (dist / "index.html").is_file():
        raise RuntimeError("Build the full frontend first.")
    app = FastAPI(title="BackupProof AI full demo", docs_url=None, redoc_url=None,
                  openapi_url=None)
    # Reuse every original API route, leaving the regular local app untouched.
    app.router.routes.extend(route for route in backend.routes
                             if getattr(route, "path", None) != "/")
    app.mount("/", StaticFiles(directory=dist, html=True), name="dashboard")
    return DemoGuard(app, password)


def main():
    import uvicorn
    # Always use local-only services and a separate synthetic archive table.
    os.environ["BACKUPPROOF_DYNAMODB_MODE"] = "local"
    os.environ["BACKUPPROOF_DYNAMODB_ENDPOINT"] = "http://127.0.0.1:8001"
    os.environ["BACKUPPROOF_DYNAMODB_TABLE"] = "BackupProofJudgeDemo"
    os.environ["BACKUPPROOF_OLLAMA_HOST"] = "http://127.0.0.1:11434"
    os.environ.pop("BACKUPPROOF_BEDROCK_MODEL_ID", None)
    os.environ["AWS_EC2_METADATA_DISABLED"] = "true"
    from backend.engine import assessment_store as store
    store.initialize(store.client())
    subprocess.run(["npm", "run", "build"], cwd=ROOT / "frontend",
                   env={**os.environ, "VITE_API_BASE_URL": ""}, check=True)
    password = secrets.token_urlsafe(24)
    app = create_app(password, ROOT / "frontend" / "dist")
    print("\nFull dashboard: http://127.0.0.1:8090/", flush=True)
    print("Username: judge", flush=True)
    print("Temporary password (share privately, never commit): " + password, flush=True)
    print("Synthetic inputs only. Stop the tunnel and this process after judging.", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=PORT, proxy_headers=False)


if __name__ == "__main__":
    main()
