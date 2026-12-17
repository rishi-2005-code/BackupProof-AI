from fastapi import APIRouter,HTTPException
from threading import Lock
from backend.engine.assurance import EquityRequest,ValidationRequest,equity,validate_aggregate
router=APIRouter(prefix="/api/assurance",tags=["Equity and validation"])
LOCK=Lock()
@router.post("/equity")
def run_equity(body:EquityRequest):
    if not LOCK.acquire(blocking=False):raise HTTPException(429,"Equity review busy")
    try:return equity(body)
    finally:LOCK.release()

@router.post("/aggregate")
def run_aggregate(body:ValidationRequest):
    return validate_aggregate(body)
