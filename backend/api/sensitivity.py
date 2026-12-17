from typing import Literal
from fastapi import APIRouter, Query
from backend.engine.sensitivity import sensitivity_analysis, plan_reality_gap

router = APIRouter()
Scenario = Literal["cold_fog", "air_pollution", "mountain_winter", "festive"]


@router.get("/api/sensitivity")
def sensitivity(scenario: Scenario = "cold_fog"):
    return sensitivity_analysis(scenario)


@router.get("/api/plan-reality")
def plan_reality(scenario: Scenario = "cold_fog",
                 declared_target: float = Query(100.0, ge=0, le=100)):
    return plan_reality_gap(scenario, declared_target)
