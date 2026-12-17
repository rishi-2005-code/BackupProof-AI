import pytest
from backend.agents.adaptive_review import review
from backend.engine.advanced import Assessment,demo_plan,demo_signals

def body():return Assessment(plan=demo_plan(),signals=demo_signals())

def test_path_and_gate_with_explicit_test_runner():
    def runner(prompt,tools):
        tools[0]();tools[1]();tools[3]();return 3
    r=review(body(),runner)
    assert r["mode"]=="test_runner" and r["model"] is None
    assert [x["tool"] for x in r["trace"]]==["inspect_exposure","stress_review","assurance_gate"]

def test_missing_gate_rejected():
    def runner(prompt,tools):tools[0]();tools[1]();return 2
    with pytest.raises(RuntimeError):review(body(),runner)
