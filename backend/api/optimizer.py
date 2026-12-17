from typing import Literal
from fastapi import APIRouter, Query
from backend.engine.optimizer import optimize_budget

router = APIRouter()
Scenario = Literal["cold_fog", "air_pollution", "mountain_winter", "festive"]

@router.get("/api/optimizer")
def optimizer(scenario: Scenario = "cold_fog",
              budget_inr: int = Query(800000, ge=0, le=2000000),
              prep_days: int = Query(14, ge=0, le=90)):
    return optimize_budget(scenario, budget_inr, prep_days)
