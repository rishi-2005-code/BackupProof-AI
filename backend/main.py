from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="BackupProof AI",
    description="Winter Healthcare Resilience Intelligence",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/")
def root():
    return {
        "project": "BackupProof AI",
        "edition": "Winter Resilience Edition",
        "status": "online",
        "version": "0.1.0"
    }

@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "mode": "local",
        "agent_framework": "AWS Strands Agents",
        "agent_status": "configured_unverified",
        "model": "qwen3:4b"
    }

@app.get("/api/hospital")
def hospital():
    return {
        "name": "Demo District Hospital",
        "city": "Lucknow",
        "data_type": "synthetic",
        "total_beds": 200,
        "icu_beds": 30,
        "staff": 150,
        "daily_opd_capacity": 400,
        "simulation_hours": 72,
        "budget_inr": 800000
    }

from backend.api.twin import router as twin_router

app.include_router(twin_router)

from backend.api.independence import router as independence_router

app.include_router(independence_router)

from backend.api.winter import router as winter_router

app.include_router(winter_router)

from backend.api.simulation import router as simulation_router

app.include_router(simulation_router)

from backend.api.monte_carlo import router as monte_carlo_router

app.include_router(monte_carlo_router)


from backend.api.sensitivity import router as sensitivity_router

app.include_router(sensitivity_router)

from backend.api.optimizer import router as optimizer_router
app.include_router(optimizer_router)

from backend.api.agent import router as agent_router
app.include_router(agent_router)

from backend.api.tabletop import router as tabletop_router
app.include_router(tabletop_router)

from backend.api.patient_impact import router as patient_impact_router
app.include_router(patient_impact_router)

from backend.api.plan_ingestion import router as plan_ingestion_router
app.include_router(plan_ingestion_router)

from backend.api.assessment_archive import router as assessment_archive_router
app.include_router(assessment_archive_router)

from backend.api.historical import router as historical_router
app.include_router(historical_router)

from backend.api.executive_report import router as executive_report_router
app.include_router(executive_report_router)

from backend.api.advanced import router as advanced_router
app.include_router(advanced_router)

from backend.api.live_monitor import router as live_monitor_router
app.include_router(live_monitor_router)

@app.on_event("startup")
def start_live_monitor():
    import os
    if os.getenv("BACKUPPROOF_LIVE_MONITOR") == "1":
        from backend.engine.live_monitor import monitor
        monitor.start()

@app.on_event("shutdown")
def stop_live_monitor():
    from backend.engine.live_monitor import monitor
    monitor.stop()

from backend.api.geography import router as geography_router
app.include_router(geography_router)

from backend.api.historical_archive import router as historical_archive_router
app.include_router(historical_archive_router)

from backend.api.scientific_evaluation import router as scientific_evaluation_router
app.include_router(scientific_evaluation_router)

from backend.api.regional_network import router as regional_network_router
app.include_router(regional_network_router)

from backend.api.assurance import router as assurance_router
app.include_router(assurance_router)
