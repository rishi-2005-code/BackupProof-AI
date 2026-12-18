"""Temporary, authenticated full-stack demo; no AWS cloud resources."""
import argparse
import asyncio
from collections import deque
import time
import base64
import hmac
import os
from pathlib import Path
import secrets
import subprocess
from urllib.parse import urlsplit

from fastapi import FastAPI
from starlette.responses import PlainTextResponse, JSONResponse
from starlette.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
PORT = 8090
MAX_BODY = 6 * 1024 * 1024
PUBLIC_GET = frozenset({"/api/health","/api/hospital","/api/twin","/api/independence",
    "/api/winter","/api/winter/cities","/api/simulation","/api/simulation/scenarios",
    "/api/monte-carlo","/api/sensitivity","/api/plan-reality","/api/optimizer",
    "/api/tabletop","/api/patient-impact","/api/historical-events","/api/executive-report",
    "/api/advanced/operations-profile","/api/advanced/inpatient-evidence","/api/advanced/science-lab","/api/advanced/additional-temporal-validation","/api/advanced/robust-lab","/api/advanced/winter-impact/empirical-validation","/api/advanced/winter-impact/india-opd","/api/advanced/winter-impact/respiratory","/api/advanced/winter-impact/history","/api/advanced/demo","/api/advanced/forecast","/api/advanced/regional-context",
    "/api/advanced/historical-fog","/api/advanced/event-replay","/api/public/sample-plan","/api/live/monitor","/api/geo/facilities","/api/geo/compare","/api/archive-data/catalog","/api/archive-data/window","/api/evaluation/benchmark","/api/assurance/public-capacity"})
PUBLIC_POST = frozenset({"/api/advanced/hospital-operations","/api/advanced/winter-impact/compound","/api/advanced/assess","/api/advanced/report","/api/advanced/agent/stream","/api/advanced/specialists","/api/regional/optimize","/api/assurance/equity","/api/assurance/aggregate"})


class DemoGuard:
    def __init__(self, app, password, public=False):
        self.app = app
        self.public = public
        self.expected = None if public else b"Basic " + base64.b64encode(("judge:" + password).encode())
        self.active = 0
        self.requests = deque()
        self.review_active = False
        self.review_last = None

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = dict(scope["headers"])
        async def reject(status, message, extra=None):
            response = JSONResponse({"detail": message}, status_code=status,
                headers={"Cache-Control": "no-store", **(extra or {})})
            await response(scope, receive, send)
        if not self.public and not hmac.compare_digest(headers.get(b"authorization", b""), self.expected):
            await reject(401, "Full demo: enter the private judge credentials.",
                         {"WWW-Authenticate": 'Basic realm="Himweft demo"'})
            return
        path, method = scope["path"], scope["method"]
        public_api = self.public and path.startswith("/api/")
        if self.public:
            historical = path.startswith("/api/historical-events/") and path.count("/") == 3
            allowed = ((method in ("GET", "HEAD") and (path in PUBLIC_GET or historical)) or
                       (method == "POST" and path in PUBLIC_POST))
            if (public_api and not allowed) or (not public_api and method not in ("GET", "HEAD")):
                await reject(403, "Restricted in public demo; use the private/local version.")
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
                try:
                    item = await asyncio.wait_for(receive(), timeout=10)
                except TimeoutError:
                    await reject(408, "Request body timed out.")
                    return
                if item["type"] == "http.disconnect":
                    return
                body = item.get("body", b"")
                size += len(body)
                if size > (256 * 1024 if self.public else MAX_BODY):
                    await reject(413, "Demo request exceeds the configured size limit.")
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
        if public_api:
            now = time.monotonic()
            while self.requests and now - self.requests[0] >= 60:
                self.requests.popleft()
            if len(self.requests) >= 180 or self.active >= 12:
                await reject(429, "Public demo busy; retry shortly.", {"Retry-After": "10"})
                return
            review = path == '/api/advanced/agent/stream'
            if review and (self.review_active or (self.review_last is not None and now-self.review_last<120)):
                await reject(429, 'Live review busy or cooling down.', {'Retry-After':'120'})
                return
            if review:
                self.review_active = True
                self.review_last = now
            self.requests.append(now)
            self.active += 1
            try:
                await self.app(scope, receive, protected_send)
            finally:
                self.active -= 1
                if review:
                    self.review_active = False
        else:
            await self.app(scope, receive, protected_send)


def create_app(password, dist, public=False):
    from backend.main import app as backend
    if not public and (not password or len(password) < 16):
        raise ValueError("Use a long random demo password.")
    dist = Path(dist)
    if not (dist / "index.html").is_file():
        raise RuntimeError("Build the full frontend first.")
    app = FastAPI(title="Himweft full demo", docs_url=None, redoc_url=None,
                  openapi_url=None)
    # Reuse every original API route, leaving the regular local app untouched.
    app.router.routes.extend(route for route in backend.routes
                             if getattr(route, "path", None) != "/")
    if public:
        from backend.engine.plan_ingestion import ingest_pdf
        # Only the shipped fictional PDF is ever parsed in public mode.
        sample = ingest_pdf((ROOT / "data/sample_contingency_plan.pdf").read_bytes())
        @app.get("/api/public/sample-plan")
        def sample_plan():
            return sample
    app.mount("/", StaticFiles(directory=dist, html=True), name="dashboard")
    return DemoGuard(app, password, public=public)


def main():
    import uvicorn
    parser = argparse.ArgumentParser()
    parser.add_argument("--public", action="store_true", help="No login; restricted synthetic demo")
    args = parser.parse_args()
    # Always use local-only services and a separate synthetic archive table.
    os.environ["BACKUPPROOF_DYNAMODB_MODE"] = "local"
    os.environ["BACKUPPROOF_DYNAMODB_ENDPOINT"] = "http://127.0.0.1:8001"
    os.environ["BACKUPPROOF_DYNAMODB_TABLE"] = "BackupProofJudgeDemo"
    os.environ["BACKUPPROOF_OLLAMA_HOST"] = "http://127.0.0.1:11434"
    os.environ.pop("BACKUPPROOF_BEDROCK_MODEL_ID", None)
    os.environ["AWS_EC2_METADATA_DISABLED"] = "true"
    if not args.public:
        from backend.engine import assessment_store as store
        store.initialize(store.client())
    subprocess.run(["npm", "run", "build"], cwd=ROOT / "frontend",
                   env={**os.environ, "VITE_API_BASE_URL": "",
                        "VITE_PUBLIC_DEMO": "true" if args.public else "false"}, check=True)
    password = None if args.public else secrets.token_urlsafe(24)
    app = create_app(password, ROOT / "frontend" / "dist", public=args.public)
    print("\nFull dashboard: http://127.0.0.1:8090/", flush=True)
    if args.public:
        print("PUBLIC WORKSPACE: no login; guided live AI rate limited; arbitrary uploads and server archive disabled.", flush=True)
    else:
        print("Username: judge", flush=True)
        print("Temporary password (share privately, never commit): " + password, flush=True)
    print("Synthetic inputs only. Stop the tunnel and this process after judging.", flush=True)
    from backend.engine.live_monitor import monitor
    monitor.start()
    try:
        uvicorn.run(app, host="127.0.0.1", port=PORT, proxy_headers=False)
    finally:
        monitor.stop()


if __name__ == "__main__":
    main()
