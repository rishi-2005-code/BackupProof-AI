from typing import Literal
from fastapi import APIRouter, Query
from backend.engine.historical_archive import metadata, cache
router=APIRouter(prefix="/api/archive-data",tags=["Historical datasets"])
City=Literal["lucknow","delhi","shimla","mumbai"]

@router.get("/catalog")
def catalog(city:City="lucknow"):
    return metadata(city)

@router.get("/window")
def window(city:City="lucknow",year:int=Query(2024,ge=2024,le=2026)):
    return cache.get(city,year)
