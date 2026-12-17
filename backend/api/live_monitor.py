from typing import Literal
from fastapi import APIRouter
from backend.engine.live_monitor import monitor

router = APIRouter(prefix="/api/live", tags=["Autonomous monitoring"])

@router.get("/monitor")
def status(city: Literal["lucknow","delhi","shimla","mumbai"]="lucknow"):
    return monitor.snapshot(city)
