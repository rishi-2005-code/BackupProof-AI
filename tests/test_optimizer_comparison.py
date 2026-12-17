from backend.engine.advanced import Assessment, Failure, assess, demo_plan, demo_signals
import pytest

@pytest.mark.parametrize("budget,days",[(0,0),(40000,7),(120000,14),(200000,14)])
def test_baseline_comparison(budget,days):
    req=Assessment(plan=demo_plan(),signals=demo_signals(),failures=[Failure(resource="road",start=8,end=12)],budget=budget,prep_days=days)
    out=assess(req)
    benchmark=out["benchmark"]
    assert benchmark["cp_sat"]==out["selected"]
    for key in ("capacity_first","greedy","cp_sat"):
        p=benchmark[key]
        assert p["cost"]<=budget and p["lead_days"]<=days
        assert p["stress_coverage"]<=out["selected"]["stress_coverage"]
        assert p["cost"]==sum(a.cost for a in req.plan.actions if a.id in p["ids"])
    assert benchmark["gain_vs_greedy_pp"]==round(out["selected"]["stress_coverage"]-benchmark["greedy"]["stress_coverage"],2)
    assert benchmark["gain_vs_capacity_first_pp"]==round(out["selected"]["stress_coverage"]-benchmark["capacity_first"]["stress_coverage"],2)
