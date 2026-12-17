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


from backend.engine.public_capacity import Region,retrieve
from functools import lru_cache
from time import monotonic
@lru_cache(maxsize=9)
def cached_capacity(region,window):
    return retrieve(region)

@router.get("/public-capacity")
def public_capacity(region:Region="NY"):
    return cached_capacity(region,int(monotonic()//300))
