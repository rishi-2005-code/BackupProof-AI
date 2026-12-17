from fastapi import APIRouter, HTTPException
from threading import Lock
from backend.engine.regional_network import RegionalRequest,optimize
router=APIRouter(prefix="/api/regional",tags=["Regional network planning"])
LOCK=Lock()
@router.post("/optimize")
def regional_optimize(body:RegionalRequest):
    if not LOCK.acquire(blocking=False):raise HTTPException(429,"Regional optimization busy; retry shortly.")
    try:return optimize(body)
    finally:LOCK.release()
