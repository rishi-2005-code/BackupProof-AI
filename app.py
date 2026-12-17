"""Vercel-compatible public workspace: actual solver, no local services or paid AWS."""
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Literal
from fastapi import FastAPI, HTTPException
from starlette.staticfiles import StaticFiles

# Never select cloud AWS integrations in this anonymous deployment.
os.environ["AWS_EC2_METADATA_DISABLED"]="true"
os.environ["BACKUPPROOF_DYNAMODB_MODE"]="local"
os.environ.pop("BACKUPPROOF_BEDROCK_MODEL_ID",None)
from backend.main import app as original
from backend.engine.live_monitor import LiveMonitor, INTERVAL
from backend.engine.historical_archive import cache, YEARS
from backend.engine.scientific_evaluation import benchmark
from backend.engine.plan_ingestion import ingest_pdf
from scripts.serve_full_demo import DemoGuard, PUBLIC_GET, PUBLIC_POST

ROOT=Path(__file__).resolve().parent
City=Literal["lucknow","delhi","shimla","mumbai"]
monitor=LiveMonitor()
refresh_lock=Lock()
evaluation_lock=Lock()

def create_hosted_app(directory=ROOT/"public"):
    app=FastAPI(title="BackupProof AI · Hosted workspace")
    # Only known public routes; never mount local archive, file uploads or agent endpoints.
    blocked={"/api/live/monitor","/api/evaluation/benchmark","/api/health",
             "/api/public/sample-plan","/api/advanced/agent/stream"}
    allowed=(PUBLIC_GET|PUBLIC_POST)-blocked
    for route in original.routes:
        path=getattr(route,"path",None)
        if path in allowed or path=="/api/historical-events/{event_id}":
            app.router.routes.append(route)

    @app.get("/api/health")
    def health():
        return {"status":"healthy","mode":"hosted","agent_framework":"AWS Strands Agents",
                "agent_status":"local_only","model":None}

    @app.get("/api/live/monitor")
    def live(city:City="lucknow"):
        # Request-driven refresh, bounded within the invocation. No resident worker.
        with refresh_lock:
            state=monitor.snapshot(city)
            attempted=state.get("attempted_at")
            if not attempted or (datetime.now(timezone.utc)-datetime.fromisoformat(attempted)).total_seconds()>=INTERVAL:
                monitor.refresh(city)
            state=monitor.snapshot(city)
            return {**state,"mode":"request_driven","worker_running":False}

    @app.get("/api/evaluation/benchmark")
    def evaluation(city:City="lucknow"):
        # All inputs loaded in the same invocation: never rely on shared instance memory.
        if not evaluation_lock.acquire(blocking=False):
            raise HTTPException(429,"Evaluation in progress; retry shortly.")
        try:
            return benchmark(city,{year:cache.get(city,year) for year in YEARS})
        finally:
            evaluation_lock.release()

    @app.get("/api/public/sample-plan")
    def sample():
        return ingest_pdf((ROOT/"data/sample_contingency_plan.pdf").read_bytes())

    app.add_middleware(DemoGuard,password=None,public=True)
    # Build command produces public/ from the actual React app.
    app.mount("/",StaticFiles(directory=directory,html=True,check_dir=False),name="dashboard")
    return app

app=create_hosted_app()
