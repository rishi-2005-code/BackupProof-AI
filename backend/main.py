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
        "agent_status": "integration_pending",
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
