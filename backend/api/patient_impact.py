from typing import Literal
from fastapi import APIRouter, Query
from backend.engine.patient_impact import patient_impact

router = APIRouter()
Scenario = Literal['cold_fog','air_pollution','mountain_winter','festive']
Stress = Literal['seasonal','demand_surge','availability_loss','compound']

@router.get('/api/patient-impact')
def impact(scenario: Scenario = 'cold_fog',
           budget_inr: int = Query(200000, ge=0, le=2000000),
           prep_days: int = Query(14, ge=0, le=90),
           stress: Stress = 'seasonal',
           slot_minutes: int = Query(30, ge=15, le=120)):
    return patient_impact(scenario, budget_inr, prep_days, stress, slot_minutes)
