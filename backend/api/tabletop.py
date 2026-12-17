import json
import subprocess
import sys
from typing import Literal
from fastapi import APIRouter, Query, HTTPException
from backend.api.agent import LOCK, ROOT
from backend.engine.stress_test import blue_assessment

router=APIRouter()
Scenario=Literal['cold_fog','air_pollution','mountain_winter','festive']

@router.get('/api/tabletop')
def tabletop(scenario:Scenario='cold_fog', budget_inr:int=Query(200000,ge=0,le=2000000),prep_days:int=Query(14,ge=0,le=90)):
    return blue_assessment(scenario,budget_inr,prep_days)

@router.post('/api/tabletop/agents')
def agents(scenario:Scenario='cold_fog', budget_inr:int=Query(200000,ge=0,le=2000000),prep_days:int=Query(14,ge=0,le=90)):
    if not LOCK.acquire(blocking=False):
        raise HTTPException(409,'Another local AI assessment is running.')
    try:
        p=subprocess.run([sys.executable,'-u','-m','backend.agents.tabletop_agents','--scenario',scenario,'--budget',str(budget_inr),'--prep-days',str(prep_days)],cwd=ROOT,stdout=subprocess.PIPE,text=True,timeout=300,check=True)
        result=json.loads(p.stdout.strip().splitlines()[-1])
        expected={('Red Team','challenge_plan'),('Blue Team','defend_plan')}
        actual={(r['role'],r['tool']) for r in result['trace'] if r['status']=='completed'}
        if result['status']!='tools_verified' or actual!=expected:
            raise ValueError('Incomplete tool records')
        return result
    except subprocess.TimeoutExpired:
        raise HTTPException(504,'Local agents timed out; no completed assessment returned.')
    except (subprocess.CalledProcessError,ValueError,KeyError,IndexError):
        raise HTTPException(502,'Local agent assessment did not complete. Check server logs.')
    finally:
        LOCK.release()
