"""Configurable winter continuity model. All capacities are planning assumptions."""
from datetime import datetime, timedelta, timezone
from itertools import combinations
from typing import Literal
import math
import networkx as nx
import httpx
from pydantic import BaseModel, Field, model_validator

class Node(BaseModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,48}$")
    label: str = Field(min_length=1, max_length=100)
    kind: Literal["resource", "provider", "service"]
    tag: Literal["transport", "staff", "power", "other"] = "other"
    slots: int = Field(default=0, ge=0, le=10000)
    priority: int = Field(default=1, ge=1, le=5)
    depends_on: list[str] = Field(default_factory=list, max_length=20)
    serves: list[str] = Field(default_factory=list, max_length=20)
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)

class Action(BaseModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,48}$")
    label: str = Field(min_length=1, max_length=100)
    provider: str
    extra_slots: int = Field(gt=0, le=10000)
    cost: int = Field(ge=0, le=2000000)
    lead_days: int = Field(ge=0, le=90)

class InputEvidence(BaseModel):
    target: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,48}$")
    field: Literal["slots","extra_slots","cost","lead_days"]
    lower: int = Field(ge=0,le=2000000,strict=True)
    reference: int = Field(ge=0,le=2000000,strict=True)
    upper: int = Field(ge=0,le=2000000,strict=True)
    source_type: Literal["assumption","published_reference","site_supplied"] = "assumption"
    source_reference: str = Field(default="",max_length=160)
    observation_period: str = Field(default="",max_length=80)
    @model_validator(mode="after")
    def validate_range(self):
        if not self.lower<=self.reference<=self.upper:
            raise ValueError("Input range must contain its reference")
        if self.source_type!="assumption" and (not self.source_reference.strip() or not self.observation_period.strip()):
            raise ValueError("Sourced inputs require a source reference and observation period")
        return self

class Plan(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    nodes: list[Node] = Field(min_length=2, max_length=40)
    actions: list[Action] = Field(default_factory=list, max_length=5)
    input_evidence: list[InputEvidence] = Field(default_factory=list,max_length=55)
    @model_validator(mode="after")
    def validate_graph(self):
        nodes = {n.id:n for n in self.nodes}
        if len(nodes) != len(self.nodes):
            raise ValueError("Duplicate node ID")
        if not any(n.kind=="service" and n.slots>0 for n in self.nodes):
            raise ValueError("Specify at least one service with positive daily demand")
        if not any(n.kind=="provider" for n in self.nodes):
            raise ValueError("Specify at least one provider")
        graph = nx.DiGraph()
        graph.add_nodes_from(nodes)
        for n in self.nodes:
            if (n.latitude is None) != (n.longitude is None):
                raise ValueError("Provide both coordinates or neither")
            if len(set(n.depends_on)) != len(n.depends_on) or len(set(n.serves)) != len(n.serves):
                raise ValueError("Duplicate relationship")
            for d in n.depends_on:
                if d not in nodes or nodes[d].kind != "resource":
                    raise ValueError("Dependencies must reference resource IDs")
                graph.add_edge(d,n.id)
            if n.serves and n.kind != "provider":
                raise ValueError("Only providers can serve services")
            for s in n.serves:
                if s not in nodes or nodes[s].kind != "service":
                    raise ValueError("Provider links must reference service IDs")
        if not nx.is_directed_acyclic_graph(graph):
            raise ValueError("Dependency cycles are not supported")
        if len({a.id for a in self.actions}) != len(self.actions):
            raise ValueError("Duplicate action ID")
        if any(a.provider not in nodes or nodes[a.provider].kind!="provider" for a in self.actions):
            raise ValueError("Actions must reference providers")
        keys=set()
        actions={a.id:a for a in self.actions}
        for row in self.input_evidence:
            key=(row.target,row.field)
            if key in keys:raise ValueError("Duplicate input evidence")
            keys.add(key)
            obj=nodes.get(row.target) if row.field=="slots" else actions.get(row.target)
            if obj is None or (row.field=="slots" and obj.kind not in ("service","provider")):
                raise ValueError("Evidence must reference a capacity, demand or intervention field")
            limits={"slots":(0,10000),"extra_slots":(1,10000),"cost":(0,2000000),"lead_days":(0,90)}
            lo,hi=limits[row.field]
            if row.lower<lo or row.upper>hi or row.reference!=getattr(obj,row.field):
                raise ValueError("Evidence bounds or reference do not match plan field")
        return self

class Signal(BaseModel):
    time: datetime
    visibility_m: float | None = Field(default=None, ge=0, le=1000000, allow_inf_nan=False)
    temperature_c: float | None = Field(default=None, ge=-100, le=70, allow_inf_nan=False)
    us_aqi: float | None = Field(default=None, ge=0, le=1000, allow_inf_nan=False)

class Failure(BaseModel):
    resource: str
    start: int = Field(ge=0, lt=72)
    end: int = Field(gt=0, le=72)
    availability: float = Field(default=0, ge=0, le=1, allow_inf_nan=False)
    @model_validator(mode="after")
    def validate_window(self):
        if self.end<=self.start:
            raise ValueError("Failure end must follow start")
        return self

class Assessment(BaseModel):
    plan: Plan
    budget: int = Field(default=200000, ge=0, le=2000000)
    prep_days: int = Field(default=14, ge=0, le=90)
    signals: list[Signal] = Field(min_length=72, max_length=72)
    failures: list[Failure] = Field(default_factory=list, max_length=20)
    cascade: bool = False
    winter_compound: bool = False
    @model_validator(mode="after")
    def validate_inputs(self):
        for i,s in enumerate(self.signals):
            if s.time.tzinfo is None or (i and s.time-self.signals[i-1].time != timedelta(hours=1)):
                raise ValueError("Use 72 consecutive timezone-aware hourly signals")
        resources={n.id for n in self.plan.nodes if n.kind=="resource"}
        if any(f.resource not in resources for f in self.failures):
            raise ValueError("Failure must reference a resource")
        return self

def demo_plan():
    return Plan(name="Fictional Lucknow district hospital",nodes=[
        Node(id="road",label="Shared transport corridor",kind="resource",tag="transport"),
        Node(id="staff",label="Local staffing pool",kind="resource",tag="staff"),
        Node(id="power",label="Local power supply",kind="resource",tag="power"),
        Node(id="backup",label="Independent local backup resources",kind="resource"),
        Node(id="a",label="Provider A",kind="provider",latitude=26.86,longitude=80.93,slots=50,depends_on=["road","power"],serves=["diagnostics","followup"]),
        Node(id="b",label="Provider B",kind="provider",latitude=26.84,longitude=80.96,slots=40,depends_on=["road","staff"],serves=["diagnostics","followup"]),
        Node(id="c",label="Independent standby provider",kind="provider",latitude=26.80,longitude=80.95,slots=0,depends_on=["backup"],serves=["diagnostics","followup"]),
        Node(id="diagnostics",label="Diagnostics appointments",kind="service",slots=40,priority=2),
        Node(id="followup",label="Routine follow-up appointments",kind="service",slots=40),
    ], actions=[
        Action(id="contract",label="Activate independent backup",provider="c",extra_slots=40,cost=40000,lead_days=7),
        Action(id="staffing",label="Add standby staffing capacity",provider="c",extra_slots=25,cost=120000,lead_days=5),
        Action(id="reschedule",label="Reallocate provider A capacity",provider="a",extra_slots=5,cost=0,lead_days=1),
    ])

IPHS_SOURCE="IPHS 2022 SDH/DH, printed p. 50; minimum performance standards"

def iphs_reference_plan():
    """Separate hypothetical consultation-only plan anchored to published workload norms."""
    plan=demo_plan().model_dump()
    plan["name"]="Hypothetical OPD consultation plan (IPHS 2022 reference)"
    for node in plan["nodes"]:
        if node["id"]=="a":
            node.update(label="Hypothetical medical officer",slots=75)
        elif node["id"]=="b":
            node.update(label="Hypothetical general medicine specialist",slots=60)
        elif node["id"]=="diagnostics":
            node.update(label="General OPD consultations")
        elif node["id"]=="followup":
            node.update(label="Routine OPD follow-up consultations")
    plan["input_evidence"]=[dict(target=target,field="slots",lower=value,reference=value,upper=value,
        source_type="published_reference",source_reference=IPHS_SOURCE,observation_period="2022 normative reference; not measured") for target,value in (("a",75),("b",60))]
    return Plan.model_validate(plan)

def demo_signals():
    start=datetime(2026,12,17,0,tzinfo=timezone(timedelta(hours=5,minutes=30)))
    return [Signal(time=start+timedelta(hours=h),visibility_m=50 if 6<=h%24<13 else 1500,
                   temperature_c=7,us_aqi=160) for h in range(72)]

def weather_signals(city):
    from backend.engine.winter import CITIES
    c=CITIES[city]
    params=dict(latitude=c["latitude"],longitude=c["longitude"],timezone="GMT",forecast_hours=72)
    def read(url,fields):
        response=httpx.get(url,params={**params,"hourly":fields},timeout=10)
        response.raise_for_status()
        return response.json()["hourly"]
    weather=read("https://api.open-meteo.com/v1/forecast","visibility,temperature_2m")
    try:
        air=read("https://air-quality-api.open-meteo.com/v1/air-quality","us_aqi")
        aq=dict(zip(air["time"],air["us_aqi"]))
    except (httpx.HTTPError,KeyError,ValueError,TypeError):
        aq={}
    rows=[]
    for t,v,temp in zip(weather["time"],weather["visibility"],weather["temperature_2m"]):
        rows.append(Signal(time=datetime.fromisoformat(t).replace(tzinfo=timezone.utc),visibility_m=v,temperature_c=temp,us_aqi=aq.get(t)))
    if len(rows)!=72 or any(s.visibility_m is None and s.temperature_c is None for s in rows):
        raise ValueError("Forecast incomplete")
    return rows

def risk(s,tag,stress=False):
    # Explicit uncalibrated planning rules, not measured probabilities.
    if tag=="transport" and s.visibility_m is not None:
        a=.30 if s.visibility_m<100 else .65 if s.visibility_m<500 else 1.
    elif tag=="staff" and s.temperature_c is not None:
        a=.85 if s.temperature_c<5 else 1.
    else:
        a=1.
    return a * (.8 if stress and tag in ("transport","staff","power") else 1.)

def compound_factors(s):
    # Explicit illustrative scenario coefficients; not estimated from clinical records.
    fog=max(0.,min(1.,(1000-s.visibility_m)/1000)) if s.visibility_m is not None else 0.
    cold=max(0.,min(1.,(10-s.temperature_c)/15)) if s.temperature_c is not None else 0.
    pollution=max(0.,min(1.,(s.us_aqi-50)/250)) if s.us_aqi is not None else 0.
    return {"fog":fog,"cold":cold,"pollution":pollution,
            "transport_availability":1-.55*fog,
            "staff_availability":1-.20*cold-.15*pollution,
            "demand_multiplier":1+.15*cold+.20*pollution+.10*cold*pollution}

def cascade_capacity(capacities, providers, service_demand, nominal, threshold=1.10, derating=.75):
    """Bounded per-hour overload model, not empirically calibrated.
    Normal demand is split by nominal provider share, then displaced load is
    reassigned to available alternatives proportional to remaining capacity.
    A provider receiving >110% of available capacity derates once by 25%.
    """
    caps=dict(capacities)
    overloaded=set()
    history=[]
    for wave in range(len(caps)+1):
        offered={k:0.0 for k in caps}
        for sid,need in service_demand.items():
            peers=[k for k in caps if sid in providers[k]]
            total=sum(nominal[k] for k in peers)
            if not total:continue
            for k in peers:offered[k]+=need*nominal[k]/total
        # Reassign the unmet share from unavailable or saturated providers
        # to other providers of the same service (no unlinked referrals).
        for sid,need in service_demand.items():
            peers=[k for k in caps if sid in providers[k]]
            total=sum(nominal[k] for k in peers)
            if not total:continue
            displaced=sum((need*nominal[k]/total)*max(0,1-caps[k]/offered[k]) for k in peers if offered[k]>0)
            survivors=[k for k in peers if caps[k]>0 and offered[k]<caps[k]]
            total_spare=sum(caps[k]-offered[k] for k in survivors)
            if total_spare:
                for k in survivors:offered[k]+=displaced*(caps[k]-offered[k])/total_spare
        hit=[k for k in caps if k not in overloaded and caps[k]>0 and offered[k]>threshold*caps[k]]
        if not hit:break
        for k in hit:
            before=caps[k]
            caps[k]=round(before*derating)
            overloaded.add(k)
            history.append({"wave":wave+1,"provider":k,"offered":round(offered[k]/100,2),"capacity_before":before/100,"capacity_after":caps[k]/100})
    return caps,history

def evaluate(req, chosen=(), stress=False, detail=False):
    nodes={n.id:n for n in req.plan.nodes}
    graph=nx.DiGraph()
    graph.add_nodes_from(nodes)
    graph.add_edges_from((d,n.id) for n in nodes.values() for d in n.depends_on)
    order=list(nx.topological_sort(graph))
    extra={n:sum(a.extra_slots for a in req.plan.actions if a.id in chosen and a.provider==n) for n in nodes}
    scale=100
    requested=served=0
    rows=[]
    alerts=[]
    service_totals={n.id:{"demand":0,"covered":0} for n in nodes.values() if n.kind=="service"}
    for h,s in enumerate(req.signals):
        factors=compound_factors(s) if req.winter_compound else None
        availability={}
        for k in order:
            n=nodes[k]
            a=risk(s,n.tag,stress) if n.kind=="resource" else 1.
            if factors and n.kind=="resource" and n.tag in ("transport","staff"):
                a=factors[n.tag+"_availability"]*(.8 if stress else 1.)
            for f in req.failures:
                if f.resource==k and f.start<=h<f.end:
                    a=min(a,f.availability)
            availability[k]=min([a]+[availability[d] for d in n.depends_on])
        local_hour=s.time.astimezone(timezone(timedelta(hours=5,minutes=30))).hour
        active=8<=local_hour<16
        surge=(factors["demand_multiplier"] if factors else (1.15 if s.us_aqi is not None and s.us_aqi>=150 else 1.))*(1.2 if stress else 1.)
        flow=nx.DiGraph()
        source=("source",)
        sink=("sink",)
        flow.add_nodes_from([source,sink])
        demand=0
        provider_nodes=[n for n in nodes.values() if n.kind=="provider"]
        capacities={n.id:round(scale*(n.slots+extra[n.id])*availability[n.id]/8) if active else 0 for n in provider_nodes}
        events=[]
        if req.cascade and active:
            capacities,events=cascade_capacity(capacities,{n.id:n.serves for n in provider_nodes},
                {n.id:round(scale*n.slots*surge/8) for n in nodes.values() if n.kind=="service"},
                {n.id:n.slots+extra[n.id] for n in provider_nodes})
        for n in nodes.values():
            if n.kind=="provider":
                cap=capacities[n.id]
                flow.add_edge(source,n.id,capacity=cap,weight=0)
                for dest in n.serves:
                    flow.add_edge(n.id,dest,capacity=cap,weight=0)
            elif n.kind=="service":
                need=round(scale*n.slots*surge/8) if active else 0
                demand+=need
                service_totals[n.id]["demand"]+=need
                flow.add_edge(n.id,sink,capacity=round(need*availability[n.id]),weight=-n.priority)
        result=nx.max_flow_min_cost(flow,source,sink) if active else {}
        covered=sum(result.get(k,{}).get(sink,0) for k in service_totals)
        for k in service_totals:
            service_totals[k]["covered"]+=result.get(k,{}).get(sink,0)
        requested+=demand
        served+=covered
        if detail:
            rows.append({"hour":h,"time":s.time.isoformat(),"demand":demand/scale,"covered":covered/scale,
                         "availability":availability,"cascade_events":events})
            if active and demand and covered/demand<.7:
                alerts.append({"hour":h,"time":s.time.isoformat(),"coverage":round(100*covered/demand,2)})
    return {"coverage":round(100*served/requested,2) if requested else 0,
            "covered":served/scale,"demand":requested/scale,"timeline":rows,"alerts":alerts,
            "services":{k:{field:value/scale for field,value in v.items()} for k,v in service_totals.items()}}

def input_sensitivity(req,selected):
    """Three deterministic reference/corner scenarios; not a confidence interval or robust optimum."""
    rows=req.plan.input_evidence
    if not rows:return None
    nodes={n.id:n for n in req.plan.nodes}
    chosen=set(selected["ids"])
    cases=[]
    for name in ("conservative","reference","favorable"):
        plan=req.plan.model_dump()
        plan["input_evidence"]=[]
        for row in rows:
            is_demand=row.field=="slots" and nodes[row.target].kind=="service"
            adverse_high=is_demand or row.field in ("cost","lead_days")
            value=row.reference if name=="reference" else (row.upper if (name=="conservative")==adverse_high else row.lower)
            target=next(x for x in plan["nodes" if row.field=="slots" else "actions"] if x["id"]==row.target)
            target[row.field]=value
        # Never evaluate a zero-demand corner or silently activate an infeasible portfolio.
        if not any(n["kind"]=="service" and n["slots"]>0 for n in plan["nodes"]):
            cases.append({"case":name,"status":"no_demand","cost":None,"lead_days":None,"stress_coverage":None})
            continue
        variant=req.model_copy(update={"plan":Plan.model_validate(plan)})
        actions=[a for a in variant.plan.actions if a.id in chosen]
        cost=sum(a.cost for a in actions)
        lead=max((a.lead_days for a in actions),default=0)
        feasible=cost<=req.budget and lead<=req.prep_days
        cases.append({"case":name,"status":"feasible" if feasible else "infeasible","cost":cost,"lead_days":lead,
                      "stress_coverage":evaluate(variant,chosen,True)["coverage"] if feasible else None})
    fields=sum(n.kind in ("provider","service") for n in req.plan.nodes)+3*len(req.plan.actions)
    return {"tracked_fields":len(rows),"total_fields":fields,
            "source_counts":{s:sum(r.source_type==s for r in rows) for s in ("assumption","published_reference","site_supplied")},
            "cases":cases,"limitation":"Selected reference portfolio held fixed. Simultaneous directional corners are illustrative, not guaranteed bounds, probabilities, calibrated predictions or independently verified inputs. Untracked fields and weather-to-capacity rules remain assumptions."}

def assess(req):
    eligible=[a for a in req.plan.actions if a.lead_days<=req.prep_days]
    candidates=[]
    for count in range(len(eligible)+1):
        for subset in combinations(eligible,count):
            cost=sum(a.cost for a in subset)
            ids=tuple(a.id for a in subset)
            normal=evaluate(req,ids)
            severe=evaluate(req,ids,True)
            candidates.append({"cost":cost,"ids":list(ids),"coverage":normal["coverage"],"stress_coverage":severe["coverage"],"lead_days":max((a.lead_days for a in subset),default=0)})
    feasible=[c for c in candidates if c["cost"]<=req.budget]
    # CP-SAT selects one pre-evaluated feasible intervention portfolio.
    from ortools.sat.python import cp_model
    model=cp_model.CpModel()
    flags=[model.NewBoolVar(f"portfolio_{i}") for i in range(len(feasible))]
    model.AddExactlyOne(flags)
    # Lexicographic objective: stress coverage, nominal coverage, then lower cost.
    cost_weight=2000001
    model.Maximize(sum((round(c["stress_coverage"]*100)*10001*cost_weight+
                        round(c["coverage"]*100)*cost_weight-c["cost"])*x
                       for c,x in zip(feasible,flags)))
    solver=cp_model.CpSolver()
    solver.parameters.num_search_workers=1
    if solver.Solve(model)!=cp_model.OPTIMAL:
        raise RuntimeError("Portfolio optimization failed")
    best=next(c for c,x in zip(feasible,flags) if solver.Value(x))
    # Both heuristics are evaluated on precisely the same precomputed feasible
    # portfolios. No extra solver invocations or favorable test-case selection.
    lookup={frozenset(c["ids"]):c for c in feasible}
    capacity_ids=[]
    for action in sorted(eligible,key=lambda a:(-a.extra_slots,a.cost,a.lead_days,a.id)):
        trial=capacity_ids+[action.id]
        if frozenset(trial) in lookup:capacity_ids=trial
    capacity_first=lookup[frozenset(capacity_ids)]
    greedy=lookup[frozenset()]
    while True:
        options=[]
        for action in eligible:
            if action.id in greedy["ids"]:continue
            trial=lookup.get(frozenset(greedy["ids"]+[action.id]))
            if trial is None:continue
            gain=round(trial["stress_coverage"]-greedy["stress_coverage"],2)
            if gain>0:
                options.append((gain/max(1,action.cost),gain,trial["coverage"],-action.cost,action.id,trial))
        if not options:break
        greedy=max(options,key=lambda x:x[:-1])[-1]
    benchmark={"capacity_first":capacity_first,"greedy":greedy,
        "cp_sat":best,"feasible_portfolios":len(feasible),
        "gain_vs_capacity_first_pp":round(best["stress_coverage"]-capacity_first["stress_coverage"],2),
        "gain_vs_greedy_pp":round(best["stress_coverage"]-greedy["stress_coverage"],2),
        "method":"Capacity-first ranks nominal added slots; greedy ranks positive marginal stressed coverage per rupee (zero-cost denominator 1). Same scenario, action set, budget and lead-time limit. CP-SAT selects from all feasible evaluated portfolios. Ties are reported, not hidden.",
        "limitation":"Modeled stressed coverage, not measured hospital improvement or a solver runtime comparison."}
    frontier=[c for c in candidates if not any(d["cost"]<=c["cost"] and d["coverage"]>=c["coverage"] and d["stress_coverage"]>=c["stress_coverage"] and
        (d["cost"]<c["cost"] or d["coverage"]>c["coverage"] or d["stress_coverage"]>c["stress_coverage"]) for d in candidates)]
    baseline=evaluate(req,detail=True)
    improved=evaluate(req,best["ids"],detail=True)
    explanations=[]
    for a in best["ids"]:
        action=next(x for x in eligible if x.id==a)
        remaining=[x for x in best["ids"] if x!=a]
        nominal_loss=round(improved["coverage"]-evaluate(req,remaining)["coverage"],2)
        stress_loss=round(best["stress_coverage"]-evaluate(req,remaining,True)["coverage"],2)
        explanations.append({"action":a,"coverage_loss_pp":nominal_loss,"stress_loss_pp":stress_loss,
                             "cost":action.cost,"stress_pp_per_1000_inr":round(stress_loss*1000/action.cost,5) if action.cost else None})
    pareto=[c for c in candidates if not any(
        d["cost"]<=c["cost"] and d["lead_days"]<=c["lead_days"] and d["stress_coverage"]>=c["stress_coverage"] and
        (d["cost"]<c["cost"] or d["lead_days"]<c["lead_days"] or d["stress_coverage"]>c["stress_coverage"]) for d in candidates)]
    shared=[]
    dependency_graph=nx.DiGraph()
    dependency_graph.add_nodes_from(n.id for n in req.plan.nodes)
    dependency_graph.add_edges_from((d,n.id) for n in req.plan.nodes for d in n.depends_on)
    for n in req.plan.nodes:
        if n.kind=="resource":
            descendants=nx.descendants(dependency_graph,n.id)
            providers=[p.id for p in req.plan.nodes if p.kind=="provider" and p.id in descendants]
            if len(providers)>1: shared.append({"resource":n.id,"providers":providers})
    return {"baseline":baseline,"improved":improved,"baseline_stress":evaluate(req,stress=True)["coverage"],
            "selected":best,"input_sensitivity":input_sensitivity(req,best),"benchmark":benchmark,"frontier":sorted(frontier,key=lambda c:(c["cost"],c["coverage"])),
            "shared":shared,"counterfactuals":explanations,"pareto":sorted(pareto,key=lambda c:(c["cost"],c["lead_days"],-c["stress_coverage"])),"cascade_enabled":req.cascade,"winter_compound_enabled":req.winter_compound,"data_type":"synthetic_capacity_model",
            "limitation":"Forecast-to-capacity rules and costs are uncalibrated planning assumptions. Priority is an operational tie-break, not clinical triage. Missing signals do not imply safety."}
