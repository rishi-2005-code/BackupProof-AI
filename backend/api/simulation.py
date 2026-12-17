from typing import Literal
from fastapi import APIRouter
from backend.engine.simulation import SCENARIOS, simulate_winter

router = APIRouter()


@router.get("/api/simulation/scenarios")
def scenarios():
    return SCENARIOS


@router.get("/api/simulation")
def simulation(
    scenario: Literal[
        "cold_fog",
        "air_pollution",
        "mountain_winter",
        "festive"
    ] = "cold_fog"
):
    return simulate_winter(scenario)
