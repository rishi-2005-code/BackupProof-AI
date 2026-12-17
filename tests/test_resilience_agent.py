import json
import subprocess
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.agents.resilience_agent import run_assessment, AgentIncomplete

client = TestClient(app)


def fake_runner(prompt, functions):
    for function in functions:
        json.loads(function())
    return "Test-only summary"


def test_agent_tools_return_calculations():
    result = run_assessment(runner=fake_runner)
    assert result["results"]["assess_winter_coverage"]["baseline_covered"] == 135
    assert result["results"]["recommend_budget_plan"]["solver_status"] == "OPTIMAL"
    assert len(result["trace"]) == 2


def test_agent_budget_propagates():
    result = run_assessment(budget_inr=0, prep_days=0, runner=fake_runner)
    output = result["results"]["recommend_budget_plan"]
    assert output["spent_inr"] == 0
    assert output["selected_actions"] == []


def test_incomplete_agent_rejected():
    with pytest.raises(AgentIncomplete):
        run_assessment(runner=lambda prompt, functions: "No tools called")


def test_repeat_tool_is_cached():
    def repeat(prompt, functions):
        assert functions[0]() == functions[0]()
        functions[1]()
        return "test"
    assert len(run_assessment(runner=repeat)["trace"]) == 2


def test_agent_api(monkeypatch):
    monkeypatch.setattr("backend.api.agent.execute_local_agent",
        lambda s, b, p: run_assessment(s, b, p, runner=fake_runner))
    result = client.post("/api/agent/assess?budget_inr=40000").json()
    assert result["status"] == "completed"
    assert result["results"]["recommend_budget_plan"]["budget_inr"] == 40000


def test_agent_invalid_input():
    assert client.post("/api/agent/assess?budget_inr=-1").status_code == 422
    assert client.post("/api/agent/assess?scenario=invalid").status_code == 422


def test_agent_failure_is_explicit(monkeypatch):
    def fail(*args):
        raise subprocess.CalledProcessError(1, "worker")
    monkeypatch.setattr("backend.api.agent.execute_local_agent", fail)
    assert client.post("/api/agent/assess").status_code == 503


def test_agent_timeout(monkeypatch):
    def fail(*args):
        raise subprocess.TimeoutExpired("worker", 180)
    monkeypatch.setattr("backend.api.agent.execute_local_agent", fail)
    assert client.post("/api/agent/assess").status_code == 504
