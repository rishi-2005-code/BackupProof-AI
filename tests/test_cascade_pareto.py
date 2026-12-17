from backend.engine.advanced import Assessment, Failure, assess, evaluate, demo_plan, demo_signals, cascade_capacity

def test_cascade_rerouting_derates_survivor_and_is_bounded():
    caps, events=cascade_capacity({"a":0,"b":1000,"c":1000},
        {"a":["s"],"b":["s"],"c":["s"]},{"s":2700},{"a":100,"b":100,"c":100})
    assert caps=={"a":0,"b":750,"c":750}
    assert len(events)==2 and {e["provider"] for e in events}=={"b","c"}
    assert all(e["capacity_after"]<=e["capacity_before"] for e in events)

def test_cascade_never_routes_unlinked_services():
    caps,events=cascade_capacity({"a":0,"b":1000},{"a":["s"],"b":["t"]},{"s":3000},{"a":100,"b":100})
    assert caps["b"]==1000 and not events

def test_opt_in_cascade_does_not_increase_coverage():
    req=Assessment(plan=demo_plan(),signals=demo_signals(),failures=[Failure(resource="road",start=8,end=12)])
    normal=evaluate(req,detail=True)
    changed=evaluate(req.model_copy(update={"cascade":True}),detail=True)
    assert changed["coverage"]<=normal["coverage"]
    assert all(not row["cascade_events"] for row in normal["timeline"])
    assert all(row["covered"]<=row["demand"] for row in changed["timeline"])

def test_pareto_and_removal_explanation():
    req=Assessment(plan=demo_plan(),signals=demo_signals(),failures=[Failure(resource="road",start=8,end=12)])
    r=assess(req)
    assert r["baseline_stress"]==33.42 and r["selected"]["stress_coverage"]==83.74
    assert r["selected"]["cost"]<=req.budget
    assert r["pareto"]
    for p in r["pareto"]:
        assert p["lead_days"]<=req.prep_days
        for q in r["pareto"]:
            assert not (q["cost"]<=p["cost"] and q["lead_days"]<=p["lead_days"] and q["stress_coverage"]>=p["stress_coverage"]
                and (q["cost"]<p["cost"] or q["lead_days"]<p["lead_days"] or q["stress_coverage"]>p["stress_coverage"]))
    for x in r["counterfactuals"]:
        ids=[a for a in r["selected"]["ids"] if a!=x["action"]]
        assert x["stress_loss_pp"]==round(r["selected"]["stress_coverage"]-evaluate(req,ids,True)["coverage"],2)
        assert x["stress_pp_per_1000_inr"]==(round(x["stress_loss_pp"]*1000/x["cost"],5) if x["cost"] else None)
