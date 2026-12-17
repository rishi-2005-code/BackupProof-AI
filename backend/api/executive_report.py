from typing import Literal
from fastapi import APIRouter, Query, Response
from backend.engine.executive_report import make_report
router=APIRouter()

@router.get('/api/executive-report', responses={200:{'content':{'application/pdf':{}}}}, response_class=Response)
def report(scenario: Literal['cold_fog','air_pollution','mountain_winter','festive']='cold_fog', budget_inr:int=Query(200000,ge=0,le=2000000), prep_days:int=Query(14,ge=0,le=90)):
    return Response(make_report(scenario,budget_inr,prep_days),media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="BackupProof-{scenario}.pdf"','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
