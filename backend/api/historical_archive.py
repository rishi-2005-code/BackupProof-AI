from typing import Literal
from fastapi import APIRouter
from backend.engine.historical_archive import metadata, cache
router=APIRouter(prefix="/api/archive-data",tags=["Historical datasets"])
City=Literal["lucknow","delhi","shimla","mumbai"]
Year=Literal[2024,2025,2026]

@router.get("/catalog")
def catalog(city:City="lucknow"):
    return metadata(city)

@router.get("/window")
def window(city:City="lucknow",year:Year=2024):
    return cache.get(city,year)
