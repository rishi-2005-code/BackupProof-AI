"""Bounded, deterministic discrete-event hospital operations exercise. No clinical use."""
from collections import deque,Counter
from heapq import heappush,heappop
from itertools import product
from random import Random
from statistics import mean
from math import ceil
from typing import Literal
from pydantic import BaseModel,Field,ConfigDict,model_validator

class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
class Profile(Strict):
    opd_servers:int=Field(default=4,ge=1,le=12)
    ed_servers:int=Field(default=3,ge=1,le=12)
    diagnostic_servers:int=Field(default=3,ge=1,le=12)
    ward_beds:int=Field(default=30,ge=1,le=150)
    icu_beds:int=Field(default=8,ge=1,le=40)
    general_nurses:int=Field(default=6,ge=1,le=30)
    critical_nurses:int=Field(default=3,ge=1,le=20)
    flex_nurses:int=Field(default=2,ge=0,le=10)
    initial_ward:int=Field(default=20,ge=0,le=150)
    initial_icu:int=Field(default=5,ge=0,le=40)
    opd_daily:int=Field(default=96,ge=0,le=300)
    ed_daily:int=Field(default=24,ge=0,le=100)
    ward_los_hours:int=Field(default=36,ge=6,le=168)
    icu_los_hours:int=Field(default=48,ge=6,le=168)
    fuel:int=Field(default=120,ge=0,le=10000)
    fuel_per_hour:int=Field(default=12,ge=1,le=100)
    oxygen:int=Field(default=300,ge=0,le=20000)
    inventory:int=Field(default=140,ge=0,le=20000)
    @model_validator(mode="after")
    def check(self):
        if self.initial_ward>self.ward_beds or self.initial_icu>self.icu_beds:raise ValueError("Initial occupancy exceeds beds")
        return self
class Request(Strict):
    profile:Profile=Field(default_factory=Profile)
    scenario:Literal["normal","fog","outage","compound"]="compound"
    seed:int=Field(default=17,ge=0,le=99999)
    budget:int=Field(default=160000,ge=0,le=2000000)
    years:int=Field(default=3,ge=1,le=10)
    optimize:bool=True
# Fixed catalogue: fictional INR costs and delays, not procurement quotes.
CAT=[
 {"id":"fuel","label":"Independent fuel delivery","lead":6,"capex":0,"opex":18000},
 {"id":"oxygen","label":"Independent oxygen reserve","lead":4,"capex":0,"opex":24000},
 {"id":"stock","label":"Essential supply replenishment","lead":4,"capex":0,"opex":12000},
 {"id":"staff","label":"Cross-qualified staffing reserve","lead":8,"capex":0,"opex":45000},
 {"id":"beds","label":"Pre-positioned ward expansion","lead":12,"capex":60000,"opex":8000}
]
def cost(a):return a["capex"]+a["opex"]
def effective_hour(a,order,scenario):
    # Hypothetical shared road closed hours 12–30; shipment cannot arrive during closure.
    t=order+a["lead"]
    if a["id"] in ("fuel","oxygen","stock","beds") and scenario in ("fog","compound") and 12<=t<30:t=30
    return t
def arrivals(p,scenario,seed):
    rng=Random(seed);out=[]
    for day in range(3):
        for kind,n in (("opd",p.opd_daily),("ed",p.ed_daily)):
            n=round(n*(1.25 if scenario=="compound" else 1))
            for _ in range(n):
                minute=day*1440+(rng.randrange(540,1020) if kind=="opd" else rng.randrange(1440))
                # Fixed synthetic route draw for common-random-number comparisons.
                u=rng.random()
                route=("opd","diagnostics") if kind=="opd" and u<.35 else ("opd",) if kind=="opd" else ("ed","diagnostics","icu") if u<.15 else ("ed","diagnostics","ward") if u<.55 else ("ed","diagnostics")
                out.append((minute,route))
    return sorted(out)
def simulate(req,schedule=(),trace=True):
    p=req.profile;H=4320;events=[];serial=0
    def push(t,k,v):
        nonlocal serial
        serial+=1;heappush(events,(t,serial,k,v))
    depts=("opd","ed","diagnostics","ward","icu")
    queues={d:deque() for d in depts};active=Counter();started=Counter();finished=Counter();waits={d:[] for d in depts};blocked=Counter()
    fuel,oxygen,stock=p.fuel,p.oxygen,p.inventory
    delivered=Counter();used=Counter()
    caps={"opd":p.opd_servers,"ed":p.ed_servers,"diagnostics":p.diagnostic_servers,"ward":p.ward_beds,"icu":p.icu_beds}
    general,critical,flex=p.general_nurses,p.critical_nurses,p.flex_nurses
    initial=p.initial_ward+p.initial_icu;entered=0;discharged=0
    for d,n,los in (("ward",p.initial_ward,p.ward_los_hours),("icu",p.initial_icu,p.icu_los_hours)):
        for j in range(n):
            active[d]+=1;push(1+(j+1)*los*60//max(1,n+1),"done",(d,()))
    for t,route in arrivals(p,req.scenario,req.seed):push(t,"arrival",route)
    # Actions arrive once at effective delivery time, not at order time.
    for a,order in schedule:push(effective_hour(a,order,req.scenario)*60,"supply",a["id"])
    for h in range(73):push(h*60,"tick",None)
    timeline=[];last=0;queue_minutes=0;unserved_care=0;unpowered_hours=0;resource_events=[];zero_seen=set();checks=0
    powered=True;oxygen_ok=True
    def invariant():
        nonlocal checks
        checks+=1
        if initial+entered!=discharged+sum(active.values())+sum(len(q) for q in queues.values()):raise AssertionError("Patient conservation")
        if not all(0<=active[d]<=caps[d] for d in depts):raise AssertionError("Capacity")
        if min(fuel,oxygen,stock)<0:raise AssertionError("Negative resource")
        if (fuel,oxygen,stock)!=(p.fuel+delivered["fuel"]-used["fuel"],p.oxygen+delivered["oxygen"]-used["oxygen"],p.inventory+delivered["stock"]-used["stock"]):raise AssertionError("Resource conservation")
    def capacity():
        # Fictional staff-to-bed workload ratios, NOT clinical staffing standards.
        g=max(0,general-(2 if req.scenario in ("fog","compound") and 12<=now//60<30 else 0))
        c=critical
        # Enumerate qualified reserve assignments; minimize current unsupported beds, then maximize usable bed slots.
        candidates=[]
        for f in range(flex+1):
            w=min(caps["ward"],(g+f)*5);i=min(caps["icu"],(c+flex-f)*2)
            candidates.append(((max(0,active["ward"]-w)+max(0,active["icu"]-i),-(min(w,active["ward"]+len(queues["ward"]))+min(i,active["icu"]+len(queues["icu"]))),f),w,i,f))
        _,w,i,f=min(candidates)
        return w,i,f
    while events:
        now=events[0][0]
        if now>H:break
        queue_minutes+=(now-last)*sum(len(q) for q in queues.values());last=now
        batch=[]
        while events and events[0][0]==now:batch.append(heappop(events))
        # Deterministic simultaneous events: deliveries, completions, arrivals, then hourly resource settlement.
        tick=False
        for _,_,kind,v in sorted(batch,key=lambda e:{"supply":0,"done":1,"arrival":2,"tick":3}[e[2]]):
            if kind=="arrival":
                entered+=1;queues[v[0]].append((now,v[1:]))
            elif kind=="done":
                d,route=v;active[d]-=1;finished[d]+=1
                if route:queues[route[0]].append((now,route[1:]))
                else:discharged+=1
            elif kind=="supply":
                if v=="fuel":fuel+=240;delivered["fuel"]+=240
                elif v=="oxygen":oxygen+=500;delivered["oxygen"]+=500
                elif v=="stock":stock+=250;delivered["stock"]+=250
                elif v=="staff":flex+=2
                elif v=="beds":caps["ward"]+=10
            else:tick=True
        if tick and now<H:
            outage=req.scenario in ("outage","compound") and 6<=now//60<42
            burn=min(fuel,p.fuel_per_hour) if outage else 0
            powered=not outage or burn==p.fuel_per_hour
            fuel-=burn;used["fuel"]+=burn;unpowered_hours+=int(not powered)
            need=active["icu"]*2+ceil(active["ward"]/5)
            burn=min(oxygen,need);oxygen-=burn;used["oxygen"]+=burn
            oxygen_ok=burn==need
            w,i,f=capacity()
            unserved_care+=max(0,active["ward"]-w)+max(0,active["icu"]-i)
            # Count hours at risk, not injuries, deaths or delayed clinical care.
            if not powered or not oxygen_ok:unserved_care+=active["ward"]+active["icu"]
        if now<H:
            w,i,f=capacity()
            for d in ("icu","ward","ed","diagnostics","opd"):
                limit={"ward":w,"icu":i}.get(d,caps[d])
                while queues[d]:
                    reason=None
                    if not powered:reason="power"
                    elif d in ("ward","icu") and not oxygen_ok:reason="oxygen"
                    elif active[d]>=limit:reason="staff" if d in ("ward","icu") and limit<caps[d] else "beds" if d in ("ward","icu") else "service_capacity"
                    elif stock<1:reason="inventory"
                    elif d=="opd" and not 540<=now%1440<1020:reason="opd_closed"
                    if reason:
                        if tick:blocked[d+":"+reason]+=len(queues[d])
                        break
                    t,route=queues[d].popleft();stock-=1;used["stock"]+=1;active[d]+=1;started[d]+=1;waits[d].append(now-t)
                    duration={"opd":15,"ed":30,"diagnostics":25,"ward":p.ward_los_hours*60,"icu":p.icu_los_hours*60}[d]
                    push(now+duration,"done",(d,route))
        invariant()
        if tick:
            for key,val in (("fuel",fuel),("oxygen",oxygen),("inventory",stock)):
                if val==0 and key not in zero_seen:zero_seen.add(key);resource_events.append({"hour":now//60,"resource":key,"event":"first zero stock"})
            if trace:
                w,i,f=capacity();timeline.append({"hour":now//60,"fuel":fuel,"oxygen":oxygen,"inventory":stock,"powered":powered,"oxygen_sufficient_for_modeled_hour":oxygen_ok,"ward_occupied":active["ward"],"icu_occupied":active["icu"],"ward_capacity":caps["ward"],"icu_capacity":caps["icu"],"ward_staffed_slots":w,"icu_staffed_slots":i,"flex_to_ward":f,"flex_total":flex,"queue":sum(len(q) for q in queues.values())})
    def stat(d):
        v=sorted(waits[d]);return {"started":started[d],"finished":finished[d],"queue":len(queues[d]),"active":active[d],"mean_wait_min":round(mean(v),2) if v else None,"p90_wait_min":v[ceil(.9*len(v))-1] if v else None}
    return {"arrivals":entered,"initial_patients":initial,"discharged":discharged,"remaining":sum(active.values())+sum(len(q) for q in queues.values()),"queue_patient_hours":round(queue_minutes/60,4),"care_risk_exposure_units":unserved_care,"unpowered_hours":unpowered_hours,"departments":{d:stat(d) for d in depts},"binding_constraints":[{"constraint":k,"queued_patient_hour_samples":v} for k,v in blocked.most_common()],"resource_events":resource_events,"resources":{"initial":{"fuel":p.fuel,"oxygen":p.oxygen,"stock":p.inventory},"delivered":dict(delivered),"consumed":dict(used),"remaining":{"fuel":fuel,"oxygen":oxygen,"stock":stock}},"invariant_checks":checks,"timeline":timeline}
def objective(r,c):
    # Prioritize modeled care-risk exposure, then queue time, then cost. No clinical optimization claim.
    return (r["care_risk_exposure_units"],r["queue_patient_hours"],c)
def assess(req):
    base=simulate(req);best=base;best_sched=[];best_cost=0;n=1
    triggered=bool(base['binding_constraints'] or base['resource_events'] or base['care_risk_exposure_units'] or base['queue_patient_hours'])
    if req.optimize and triggered:
        # Exhaustively enumerate each intervention absent/ordered at hour 0/12.
        for choices in product((None,0,12),repeat=len(CAT)):
            schedule=[(a,h) for a,h in zip(CAT,choices) if h is not None]
            if not schedule:continue
            c=sum(cost(a) for a,_ in schedule)
            if c>req.budget:continue
            n+=1;r=simulate(req,schedule,False)
            if objective(r,c)<objective(best,best_cost):best=r;best_sched=schedule;best_cost=c
    best=simulate(req,best_sched)
    actions=[{**a,"order_hour":h,"arrival_hour":effective_hour(a,h,req.scenario),"episode_cost":cost(a)} for a,h in best_sched]
    attribution=[]
    for a,h in best_sched:
        minus=simulate(req,[(b,j) for b,j in best_sched if b["id"]!=a["id"]],False)
        attribution.append({"id":a["id"],"leave_one_out_queue_hours":round(minus["queue_patient_hours"]-best["queue_patient_hours"],4),"leave_one_out_risk_units":minus["care_risk_exposure_units"]-best["care_risk_exposure_units"]})
    capex=sum(a["capex"] for a,_ in best_sched);opex=sum(a["opex"] for a,_ in best_sched)
    # Explicit assumption: one identical event per year, no discounting or maintenance.
    return {"schema":"hospital-operations-v1","scenario":req.scenario,"profile":req.profile.model_dump(),"seed":req.seed,"budget":req.budget,"baseline":base,"optimized":best,"actions":actions,"candidate_schedules":n,"attribution":attribution,"economics":{"capex_inr":capex,"episode_opex_inr":opex,"episode_total_inr":best_cost,"years":req.years,"one_episode_per_year_total_inr":capex+req.years*opex},"agents":[{"agent":"Monitor","triggered":triggered,"evidence":base["resource_events"][:3]},{"agent":"Planner","triggered":bool(req.optimize and triggered),"evaluated":n},{"agent":"Verifier","triggered":True,"checks":best["invariant_checks"],"status":"invariants passed"},{"agent":"Human review","triggered":bool(actions),"status":"required; no actions executed"}],"limitations":["Fictional deterministic planning scenario, not actual facility data or a clinical simulator. Resource oxygen and supplies are abstract planning units; fuel is assumed litres; no oxygen dosing or generator engineering advice.","Hourly stock settlement and discrete arrivals/completions. Existing inpatients remain counted during shortfalls; discharge times are assumed independent. Care-risk exposure is an additive flag measure, not unique patients or harm; binding constraints are first-blocking reasons sampled hourly. Waits refer to started stages only; unfinished queues separately reported.","Staff workload ratios, route probabilities, demand, LOS, transport window, costs and service times are assumptions. Reserve staff are cross-qualified in this exercise only. Finite enumerated schedule catalogue, not globally optimal hospital policy.","Counterfactual removal effects are non-additive. Multi-agent workflow is deterministic and event-triggered within a run, not an autonomous LLM or external execution. Capex/Opex projection assumes one identical episode/year; no discounting."]}
