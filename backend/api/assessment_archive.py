import os
from typing import Literal
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from botocore.exceptions import BotoCoreError, ClientError
from backend.engine import assessment_store as store
from backend.engine.patient_impact import patient_impact

router = APIRouter()


class AssessmentInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    scenario: Literal['cold_fog','air_pollution','mountain_winter','festive'] = 'cold_fog'
    stress: Literal['seasonal','demand_surge','availability_loss','compound'] = 'seasonal'
    budget_inr: int = Field(200000, ge=0, le=2000000)
    prep_days: int = Field(14, ge=0, le=90)
    slot_minutes: int = Field(30, ge=15, le=120)


def unavailable(exc):
    return HTTPException(503, 'Assessment database unavailable. Check the configured storage and permissions.')


@router.get('/api/assessment-archive')
def list_assessments(limit: int = Query(20, ge=1, le=20)):
    try:
        return {'storage': 'Amazon DynamoDB' if os.getenv('BACKUPPROOF_DYNAMODB_MODE') == 'aws' else 'DynamoDB Local', 'records': store.recent(store.client(), limit)}
    except (BotoCoreError, ClientError) as exc:
        raise unavailable(exc) from exc


@router.post('/api/assessment-archive', status_code=201)
def save_assessment(inputs: AssessmentInput):
    assessment = patient_impact(**inputs.model_dump())
    try:
        return store.save(store.client(), assessment)
    except (BotoCoreError, ClientError) as exc:
        raise unavailable(exc) from exc
