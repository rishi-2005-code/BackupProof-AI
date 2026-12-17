"""Held-out environmental scenario evaluation, not empirical hospital validation."""
from itertools import combinations
from statistics import mean
from random import Random
from math import floor, ceil
from backend.engine.advanced import Assessment, Signal, demo_plan, evaluate, assess
from backend.engine.historical_archive import YEARS
from backend.engine.winter import CITIES

SEED=53
SAMPLES=24
REQUIRED=("temperature_2m","visibility","us_aqi")

def reference_request(city, archive):
    if not archive or not all(archive.get("coverage",{}).get(field)==72 for field in REQUIRED):
        return None
    rows=archive.get("rows",[])
    if len(rows)!=72 or any(row.get(field) is None for row in rows for field in REQUIRED):
        return None
    plan=demo_plan()
    plan.name="Illustrative reference plan for "+CITIES[city]["name"]
    for node in plan.nodes:
        node.latitude=None
        node.longitude=None
    return Assessment(plan=plan, signals=[Signal(time=row["time"],temperature_c=row["temperature_2m"],
                      visibility_m=row["visibility"],us_aqi=row["us_aqi"]) for row in rows])

def choose(req):
    # Select both policies only on 2024. Neither sees held-out conditions.
    candidates=[]
    eligible=[a for a in req.plan.actions if a.lead_days<=req.prep_days]
    for n in range(len(eligible)+1):
        for subset in combinations(eligible,n):
            cost=sum(a.cost for a in subset)
            if cost>req.budget: continue
            ids=tuple(a.id for a in subset)
            normal=evaluate(req,ids)["coverage"]
            candidates.append((normal,cost,ids))
    nominal=min(candidates,key=lambda p:(-p[0],p[1],p[2]))
    robust=assess(req)["selected"]
    return {"unchanged":{"ids":[],"cost":0},
            "nominal":{"ids":list(nominal[2]),"cost":nominal[1]},
            "robust":{"ids":robust["ids"],"cost":robust["cost"]}}

def quantile(values,q):
    s=sorted(values)
    i=(len(s)-1)*q
    return round(s[floor(i)]+(s[ceil(i)]-s[floor(i)])*(i-floor(i)),2)

def perturb(req,visibility_factor,temp_shift,aqi_shift):
    signals=[Signal(time=s.time,visibility_m=min(1000000,max(0,s.visibility_m*visibility_factor)),
               temperature_c=min(70,max(-100,s.temperature_c+temp_shift)),
               us_aqi=min(1000,max(0,s.us_aqi+aqi_shift))) for s in req.signals]
    return req.model_copy(update={"signals":signals})

def score(req,policies):
    rng=Random(SEED)
    # Shared scenario draws: identical inputs for every policy. Assumed ranges, not fitted distributions.
    draws=[(rng.uniform(.5,1.5),rng.uniform(-3,3),rng.uniform(-30,30),bool(rng.getrandbits(1))) for _ in range(SAMPLES)]
    cases=[("visibility halved",.5,0,0,False),("temperature −3°C",1,-3,0,False),
           ("AQI +30",1,0,30,False),("compound disruption",.5,-3,30,True)]
    results={}
    for key,policy in policies.items():
        ids=policy["ids"]
        base=evaluate(req,ids,detail=True)
        stress=evaluate(req,ids,stress=True)
        samples=[evaluate(perturb(req,v,t,a),ids,stress=s)["coverage"] for v,t,a,s in draws]
        sensitivity=[{"case":name,"coverage":evaluate(perturb(req,v,t,a),ids,stress=s)["coverage"]}
                     for name,v,t,a,s in cases]
        results[key]={"coverage":base["coverage"],"stress":stress["coverage"],"risk_hours":len(base["alerts"]),
                      "covered_slots":base["covered"],"demand_slots":base["demand"],
                      "scenario_mean":round(mean(samples),2),"p05":quantile(samples,.05),"p50":quantile(samples,.5),
                      "p95":quantile(samples,.95),"min":min(samples),"max":max(samples),
                      "sensitivity":sensitivity}
    return results

def benchmark(city,archives):
    if city not in CITIES:raise ValueError("Unsupported city")
    reqs={year:reference_request(city,archives.get(year)) for year in YEARS}
    availability=[{"year":year,"status":"ready" if reqs[year] else "not_loaded" if archives.get(year) is None else "incomplete",
                   "coverage":(archives.get(year) or {}).get("coverage",{})} for year in YEARS]
    output={"city":city,"selection_year":2024,"evaluation_years":[2025,2026],"windows":availability,
            "status":"incomplete","policies":None,"results":[],"seed":SEED,"samples":SAMPLES,
            "method":"Fixed-budget portfolios selected on 2024; evaluated unchanged on later archived windows. All outputs are modeled.",
            "uncertainty":"Scenario percentiles across assumed perturbations (visibility ×0.5–1.5, temperature ±3°C, US AQI ±30, 50% compound-stress switch). Not confidence intervals or estimated event probabilities.",
            "limitation":"No matched hospital capacity or demand outcomes. No empirical accuracy, clinical validation, or measured benefit claimed."}
    if reqs[2024] is None:return output
    policies=choose(reqs[2024])
    labels={a.id:a.label for a in reqs[2024].plan.actions}
    output["policies"]={key:{**policy,"actions":[labels[i] for i in policy["ids"]]} for key,policy in policies.items()}
    output["budget"]=reqs[2024].budget
    for year in (2025,2026):
        if reqs[year] is None:continue
        output["results"].append({"year":year,"strategies":score(reqs[year],policies)})
    output["status"]="available" if len(output["results"])==2 else "partial" if output["results"] else "incomplete"
    return output
