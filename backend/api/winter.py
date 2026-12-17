from typing import Literal
from fastapi import APIRouter
from backend.engine.winter import CITIES, get_winter_conditions

router = APIRouter()


@router.get("/api/winter/cities")
def cities():
    return CITIES


@router.get("/api/winter")
def winter(
    city: Literal[
        "lucknow", "delhi", "shimla", "mumbai"
    ] = "lucknow"
):
    return get_winter_conditions(city)
