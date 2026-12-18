"""Bounded multi-scenario portfolio verification, fictional hospital exercise only."""
from itertools import combinations
from ortools.sat.python import cp_model
from backend.engine.advanced import Assessment,Failure,Plan,demo_plan,demo_signals,evaluate

def robust(budget=160000,prep_days=14):
    req=Assessment(plan=demo_plan(),signals=demo_signals(),budget=budget,prep_days=prep_days,cascade=True)
    scenarios={"reference":req,"shared_road":req.model_copy(update={"failures":[Failure(resource="road",start=8,end=16,availability=.2)]}),
       "correlated_road_staff":req.model_copy(update={"failures":[Failure(resource="road",start=8,end=16,availability=.2),Failure(resource="staff",start=8,end=16,availability=.2)]}),
       "compound_cold_fog_pollution":req.model_copy(update={"winter_compound":True,"signals":[s.model_copy(update={"temperature_c":2.,"visibility_m":50.,"us_aqi":250.}) for s in req.signals]})}
    # Synthetic demand stress; never map monthly hospital attendance onto fictional slots.
    plan=req.plan.model_dump()
    for n in plan["nodes"]:
        if n["kind"]=="service":n["slots"]=round(n["slots"]*1.2)
    scenarios["higher_demand"]=req.model_copy(update={"plan":Plan.model_validate(plan)})
    eligible=[a for a in req.plan.actions if a.lead_days<=prep_days]
    candidates=[]
    for n in range(len(eligible)+1):
        for subset in combinations(eligible,n):
            cost=sum(a.cost for a in subset)
            if cost>budget:continue
            ids=[a.id for a in subset]
            scores={k:evaluate(v,ids,True)["coverage"] for k,v in scenarios.items()}
            candidates.append({"ids":ids,"cost":cost,"scores":scores,"worst":min(scores.values()),"mean":round(sum(scores.values())/len(scores),2)})
    def objective(c):return (round(c["worst"]*100),round(c["mean"]*100),-c["cost"])
    independent=max(candidates,key=objective)
    # Integer lexicographic scalar, lower-cost tiebreak. Bounded to three actions.
    model=cp_model.CpModel();flags=[model.NewBoolVar(str(i)) for i in range(len(candidates))]
    model.AddExactlyOne(flags);weight=2000001
    model.Maximize(sum((objective(c)[0]*10001*weight+objective(c)[1]*weight-c["cost"])*f for c,f in zip(candidates,flags)))
    solver=cp_model.CpSolver();solver.parameters.num_search_workers=1
    if solver.Solve(model)!=cp_model.OPTIMAL:raise RuntimeError("Robust optimization not proven")
    selected=next(c for c,f in zip(candidates,flags) if solver.Value(f))
    if objective(selected)!=objective(independent):raise RuntimeError("Independent enumeration disagrees")
    reference=max(candidates,key=lambda c:(c["scores"]["reference"],-c["cost"]))
    return {"data_type":"fictional_scenario_model","budget":budget,"prep_days":prep_days,"selected":selected,"reference_only":reference,
      "no_action":candidates[0],"candidates":candidates,"enumeration_agrees":True,"worst_case_gain_pp":round(selected["worst"]-reference["worst"],2),
      "method":"CP-SAT maximizes worst stressed coverage, then mean coverage, then minimizes cost. Independent exhaustive tuple ordering verifies the portfolio objective over identical evaluated candidates.",
      "limitation":"Finite hypothetical scenarios, not probabilistic or universal worst-case bounds; shared max-flow engine is not independently verified. No hospital outcome, observed staffing or fog-delay calibration. Human approval required."}
