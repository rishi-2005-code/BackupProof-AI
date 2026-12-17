from typing import Literal

from fastapi import APIRouter, Query
from backend.engine.monte_carlo import run_monte_carlo

router = APIRouter()


@router.get("/api/monte-carlo")
def monte_carlo(
    scenario: Literal[
        "cold_fog",
        "air_pollution",
        "mountain_winter",
        "festive"
    ] = "cold_fog",
    trials: int = Query(2000, ge=200, le=10000),
    seed: int = Query(42, ge=0, le=2147483647)
):
    return run_monte_carlo(
        scenario=scenario,
        trials=trials,
        seed=seed
    )
