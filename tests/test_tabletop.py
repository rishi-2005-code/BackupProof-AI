import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.engine.simulation import SCENARIOS
from backend.engine.stress_test import blue_assessment, red_assessment
from backend.agents.tabletop_agents import run_tabletop

client=TestClient(app)


def test_red_stress_cases():
    result=red_assessment('cold_fog')
    assert len(result['cases'])==4
    assert result['worst_case']=='compound'
    assert result['worst_coverage']<result['cases'][0]['coverage']


def test_blue_constraints():
    for budget,days in [(0,0),(40000,7),(200000,14)]:
        result=blue_assessment(budget_inr=budget,prep_days=days)
        assert result['spent_inr']<=budget
        assert all(a['lead_days']<=days for a in result['selected_actions'])
        assert result['remaining_budget_inr']==budget-result['spent_inr']


def test_robust_not_worse_than_nominal():
    for scenario in SCENARIOS:
        result=blue_assessment(scenario)
        assert result['robust_plan']['worst_coverage']>=result['nominal_plan']['worst_coverage']
        assert result['worst_case_gain_pp']>=0


def test_zero_preparation():
    result=blue_assessment(prep_days=0)
    assert result['selected_actions']==[]
    assert result['worst_case_gain_pp']==0


def test_tabletop_api():
    r=client.get('/api/tabletop?budget_inr=40000')
    assert r.status_code==200
    assert r.json()['spent_inr']<=40000


def test_invalid_input():
    assert client.get('/api/tabletop?budget_inr=-1').status_code==422
    assert client.post('/api/tabletop/agents?prep_days=91').status_code==422


def test_both_role_tools_mocked():
    calls=[]
    def runner(role,prompt,fn):
        calls.append(role)
        fn()
        return 'completed'
    result=run_tabletop(runner=runner)
    assert calls==['Red Team','Blue Team']
    assert result['status']=='tools_verified'
    assert {r['tool'] for r in result['trace']}=={'challenge_plan','defend_plan'}


def test_missing_role_tool_fails():
    def runner(role,prompt,fn):
        if role=='Red Team': fn()
        return 'completed'
    with pytest.raises(RuntimeError,match='Blue Team'):
        run_tabletop(runner=runner)
