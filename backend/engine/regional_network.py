"""Bounded three-day fictional outpatient network planning, not real referrals."""
from itertools import combinations
from typing import Literal
from pydantic import BaseModel, Field
import networkx as nx
from backend.engine.geography import catalog

City=Literal["lucknow","delhi","shimla","mumbai"]
Scenario=Literal["fog","staff","compound"]
class RegionalRequest(BaseModel):
    city:City="lucknow"
    scenario:Scenario="fog"
    budget:int=Field(default=200000,ge=0,le=500000)
    prep_days:int=Field(default=14,ge=0,le=90)
    demand_surge:int=Field(default=0,ge=0,le=50)

# Fictional facilities deliberately not mapped to named real hospitals.
FACILITIES={
    "A":{"name":"Illustrative hospital A","demand":100,"capacity":110,"dependencies":["staff_pool","grid"]},
    "B":{"name":"Illustrative hospital B","demand":80,"capacity":110,"dependencies":["staff_pool","grid"]},
    "C":{"name":"Illustrative hospital C","demand":50,"capacity":100,"dependencies":["independent"]},
}
ACTIONS=[
    {"id":"reserve","label":"Independent reserve appointments at C","cost":80000,"lead_days":5},
    {"id":"staff","label":"Independent staffing reserve at A and B","cost":120000,"lead_days":7},
    {"id":"corridor","label":"Separate scheduling and transport corridor","cost":60000,"lead_days":3},
]
SCENARIOS={
    "fog":[(55,80,100,35,110),(70,90,100,60,105),(100,100,100,100,100)],
    "staff":[(100,50,100,100,110),(100,65,100,100,105),(100,85,100,100,100)],
    "compound":[(35,50,70,25,120),(50,65,80,45,115),(80,85,90,70,105)],
}
# Values: corridor accessibility, common staff, common grid, shared transfer quota %, demand %.
# Edge costs are fictional inconvenience scores, never real travel times/distances.
EDGE_COST={("A","B"):1,("B","A"):1,("A","C"):3,("C","A"):3,("B","C"):2,("C","B"):2}
LIMITATION="All capacity, dependencies, compatibility, disruption factors and transfer corridors are fictional planning assumptions. No actual referrals, patient routing, hospital capacity or agreements are verified."

def allocate_day(req,scenario,day,chosen=(),equitable=False):
    road,staff,grid,quota,surge=SCENARIOS[scenario][day]
    resources={"shared_road":road,"staff_pool":min(staff,road),"grid":grid,"independent":100}
    demand={k:(v["demand"]*(surge+req.demand_surge)+99)//100 for k,v in FACILITIES.items()}
    capacity={}
    for k,v in FACILITIES.items():
        deps=v["dependencies"]
        availability=min(resources[d] for d in deps)
        if k in ("A","B") and "staff" in chosen:availability=min(grid,max(resources["staff_pool"],85))
        capacity[k]=(v["capacity"]+(45 if k=="C" and "reserve" in chosen else 0))*availability//100
    local={k:min(demand[k],capacity[k]) for k in FACILITIES}
    deficit={k:demand[k]-local[k] for k in FACILITIES}
    spare={k:capacity[k]-local[k] for k in FACILITIES}
    # All modeled remote allocations share a bounded regional logistics quota.
    # Alternative corridor action increases the quota even when common road is impaired.
    transfer_limit=80*min(road,quota)//100+(45 if "corridor" in chosen else 0)
    graph=nx.DiGraph()
    graph.add_edge("source","gate",capacity=transfer_limit,weight=0)
    graph.add_node("sink")
    for k in FACILITIES:
        graph.add_edge("gate","origin_"+k,capacity=deficit[k],weight=0)
        graph.add_edge("dest_"+k,"sink",capacity=spare[k],weight=0)
    for (a,b),cost in EDGE_COST.items():
        graph.add_edge("origin_"+a,"dest_"+b,capacity=deficit[a],weight=cost)
    flow=nx.max_flow_min_cost(graph,"source","sink")
    if equitable:
        # Keep the exact maximum throughput, then maximize the minimum origin
        # coverage (basis points). Local allocations remain reserved.
        from ortools.sat.python import cp_model
        m=cp_model.CpModel()
        x={(a,b):m.NewIntVar(0,min(deficit[a],spare[b]),f"x_{a}_{b}") for a,b in EDGE_COST}
        m.Add(sum(x.values())==flow["source"]["gate"])
        floor=m.NewIntVar(0,10000,"minimum_coverage_bp")
        for k in FACILITIES:
            out=sum(v for (a,b),v in x.items() if a==k)
            inc=sum(v for (a,b),v in x.items() if b==k)
            m.Add(out<=deficit[k]);m.Add(inc<=spare[k])
            m.Add(10000*(local[k]+out)>=floor*demand[k])
        m.Maximize(floor*10000-sum(EDGE_COST[k]*v for k,v in x.items()))
        solver=cp_model.CpSolver()
        solver.parameters.num_search_workers=1
        if solver.Solve(m)!=cp_model.OPTIMAL:raise RuntimeError("Equity allocation not proven optimal")
        for (a,b),v in x.items():flow["origin_"+a]["dest_"+b]=solver.Value(v)
    transfers=[]
    outgoing={k:0 for k in FACILITIES};incoming=outgoing.copy()
    for (a,b),cost in EDGE_COST.items():
        slots=flow["origin_"+a].get("dest_"+b,0)
        if slots:
            transfers.append({"origin":a,"destination":b,"slots":slots,"independent_destination":not bool(set(FACILITIES[a]["dependencies"])&set(FACILITIES[b]["dependencies"]))})
            outgoing[a]+=slots;incoming[b]+=slots
    rows=[{"id":k,"demand":demand[k],"capacity":capacity[k],"local_covered":local[k],"transferred_out":outgoing[k],
           "transferred_in":incoming[k],"uncovered":deficit[k]-outgoing[k]} for k in FACILITIES]
    total=sum(demand.values());served=sum(local.values())+sum(outgoing.values())
    return {"day":day+1,"demand":total,"covered":served,"uncovered":total-served,"coverage":round(100*served/total,2),
            "resources":resources,"transfer_limit":transfer_limit,"transferred":sum(outgoing.values()),"facilities":rows,"transfers":transfers}

def simulate(req,scenario,chosen=(),equitable=False):
    days=[allocate_day(req,scenario,d,chosen,equitable) for d in range(3)]
    total=sum(d["demand"] for d in days);covered=sum(d["covered"] for d in days)
    return {"scenario":scenario,"coverage":round(100*covered/total,2),"demand":total,"covered":covered,"uncovered":total-covered,
            "transferred":sum(d["transferred"] for d in days),"days":days}

def optimize(req):
    eligible=[a for a in ACTIONS if a["lead_days"]<=req.prep_days]
    candidates=[]
    for n in range(len(eligible)+1):
        for subset in combinations(eligible,n):
            cost=sum(a["cost"] for a in subset)
            if cost>req.budget:continue
            ids=[a["id"] for a in subset]
            results={s:simulate(req,s,ids) for s in SCENARIOS}
            candidates.append({"ids":ids,"cost":cost,"nominal":results[req.scenario]["coverage"],
                               "worst":min(v["coverage"] for v in results.values()),"results":results})
    best=max(candidates,key=lambda x:(x["worst"],x["nominal"],-x["cost"]))
    base=next(c for c in candidates if not c["ids"])
    conflicts=[]
    for resource in ("shared_road","staff_pool","grid"):
        affected=[k for k,v in FACILITIES.items() if resource in v["dependencies"] or (resource=="shared_road" and "staff_pool" in v["dependencies"])]
        if len(affected)>1:conflicts.append({"resource":resource,"facilities":affected,"mechanism":"staff access depends on shared road" if resource=="shared_road" else "common resource"})
    return {"city":req.city,"scenario":req.scenario,"data_type":"fictional_regional_capacity_model","budget":req.budget,
            "prep_days":req.prep_days,"demand_surge":req.demand_surge,"baseline":base["results"][req.scenario],
            "optimized":best["results"][req.scenario],"baseline_worst":base["worst"],"optimized_worst":best["worst"],
            "selected_actions":[a for a in ACTIONS if a["id"] in best["ids"]],"cost":best["cost"],
            "candidates_evaluated":len(candidates),"alternatives":[{k:c[k] for k in ("ids","cost","nominal","worst")} for c in candidates],
            "scenario_comparison":[{"scenario":s,"baseline":base["results"][s]["coverage"],"optimized":best["results"][s]["coverage"]} for s in SCENARIOS],
            "shared_conflicts":conflicts,"network":[{"id":k,**v} for k,v in FACILITIES.items()],
            "geographic_context":[{k:v[k] for k in ("id","name","locality","directory","coordinate_note")} for v in catalog(req.city)["facilities"]],
            "limitation":LIMITATION,"objective":"Maximize worst-case coverage across three scenarios, then selected scenario coverage, then minimize cost. Local coverage reserved first; remaining deficits use available compatible fictional capacity."}
