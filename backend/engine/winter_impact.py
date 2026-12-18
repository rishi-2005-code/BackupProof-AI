"""Winter intelligence: observed influenza admissions, archive severity, explicitly modeled operational stress."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from hashlib import sha256
from statistics import mean
from math import sin,cos,pi,sqrt,isfinite
from functools import lru_cache
import csv
import io
import numpy as np
from backend.engine.advanced import Assessment, Signal, assess, demo_plan, evaluate, compound_factors

DATA=Path(__file__).resolve().parents[2]/"data/flu_admissions_snapshot.csv"
SOURCE="https://github.com/cdcepi/FluSight-forecast-hub/blob/main/target-data/target-hospital-admissions.csv"
BLOB="61fe81af17a3b867bd4d01a2fd8a665999c0926a"
REGIONS={"17":"Illinois","25":"Massachusetts","36":"New York"}
START=date(2024,11,2)
END=date(2026,8,29)
CUTOFF=date(2025,11,1)
LIMITATION="Reported US weekly confirmed influenza inpatient admissions, not Indian OPD demand, all respiratory illness, or proof of a cold-temperature causal effect. Retrospective revised counts; no archived as-of reporting delay simulation. No intervention effectiveness established."

def load_snapshot(raw,region):
    if region not in REGIONS:raise ValueError("Unsupported region")
    rows={}
    for item in csv.DictReader(io.StringIO(raw.decode("utf-8"))):
        if item["location"]!=region:continue
        day=date.fromisoformat(item["date"])
        value=float(item["value"])
        if day.weekday()!=5 or not START<=day<=END or day in rows or not isfinite(value) or value<0 or not value.is_integer() or item["location_name"]!=REGIONS[region]:
            raise ValueError("Invalid admission observation")
        rows[day]=int(value)
    expected=[START+timedelta(weeks=i) for i in range((END-START).days//7+1)]
    if sorted(rows)!=expected:raise ValueError("Missing weeks: no interpolation or synthetic substitution")
    return [(d,rows[d]) for d in expected]

def season(day):
    return "winter" if day.month in (12,1,2) else "summer" if day.month in (6,7,8) else "other"

def seasonal_comparison(rows):
    out=[]
    for year in (2025,2026):
        # Calendar-year DJF and JJA: January, February, December in the same year
        # would mix winters. Use December of preceding year, then Jan/Feb.
        cold=[v for d,v in rows if (d.year==year-1 and d.month==12) or (d.year==year and d.month in (1,2))]
        warm=[v for d,v in rows if d.year==year and d.month in (6,7,8)]
        if not cold or not warm:continue
        w,s=mean(cold),mean(warm)
        out.append({"winter":f"Dec {year-1}–Feb {year}","summer":f"Jun–Aug {year}","winter_weeks":len(cold),"summer_weeks":len(warm),
                    "winter_total":sum(cold),"summer_total":sum(warm),"winter_mean":round(w,2),"summer_mean":round(s,2),
                    "winter_vs_summer_percent":round((w/s-1)*100,2) if s else None})
    return out

def features(day,lag):
    phase=2*pi*(day.timetuple().tm_yday-1)/365.2425
    return [1.,float(np.log1p(lag)),sin(phase),cos(phase)]

def benchmark(raw,region):
    rows=load_snapshot(raw,region)
    train=[(d,v) for d,v in rows if d<CUTOFF]
    test=[(d,v) for d,v in rows if d>=CUTOFF]
    x=np.array([features(d,train[i-1][1]) for i,(d,_) in enumerate(train) if i])
    y=np.log1p([v for _,v in train[1:]])
    # Fixed ridge penalty; intercept unpenalized. No held-out model selection.
    beta=np.linalg.solve(x.T@x+np.diag([0.,.25,.25,.25]),x.T@y)
    def predict(day,lag):
        return max(0.,float(np.expm1(np.clip(np.dot(features(day,lag),beta),0,20))))
    scored=[]
    lag=train[-1][1]
    for d,v in test:
        scored.append({"date":d.isoformat(),"actual":v,"seasonal_ar":round(predict(d,lag),2),"persistence":lag})
        lag=v
    def metrics(k,subset):
        errors=[r[k]-r["actual"] for r in subset]
        return {"mae":round(mean(abs(e) for e in errors),2),"rmse":round(sqrt(mean(e*e for e in errors)),2),"bias":round(mean(errors),2)} if errors else None
    winter=[r for r in scored if season(date.fromisoformat(r["date"]))=="winter"]
    all_metrics={k:metrics(k,scored) for k in ("seasonal_ar","persistence")}
    winter_metrics={k:metrics(k,winter) for k in ("seasonal_ar","persistence")}
    # Training residual quantiles are descriptive, not calibrated prediction intervals.
    residuals=[float(np.log1p(v))-float(np.dot(features(d,train[i-1][1]),beta)) for i,(d,v) in enumerate(train) if i]
    next_date=rows[-1][0]+timedelta(weeks=1)
    log_pred=float(np.dot(features(next_date,rows[-1][1]),beta))
    lower,upper=np.quantile(residuals,[.1,.9])
    return {"status":"available","source":SOURCE,"source_blob_sha":BLOB,"snapshot_sha256":sha256(raw).hexdigest(),"region":REGIONS[region],
            "target":"Weekly laboratory-confirmed influenza admissions","start":START.isoformat(),"end":END.isoformat(),"cutoff":CUTOFF.isoformat(),
            "train_weeks":len(train),"heldout_weeks":len(test),"winter_heldout_weeks":len(winter),"seasonal_comparison":seasonal_comparison(rows),
            "observations":[{"date":d.isoformat(),"actual":v} for d,v in rows],"heldout":scored,"metrics":all_metrics,"winter_metrics":winter_metrics,
            "snapshot_forecast":{"date":next_date.isoformat(),"point":round(predict(next_date,rows[-1][1]),2),
                "lower":round(max(0.,float(np.expm1(np.clip(log_pred+lower,0,20)))),2),
                "upper":round(max(0.,float(np.expm1(np.clip(log_pred+upper,0,20)))),2)},
            "method":"Chronological fixed 2024–25 training, 2025–26 held-out one-week-ahead replay. Ridge regression on log(1+previous weekly admissions) plus annual sine/cosine, compared with previous-week persistence. Previous realized count used at each forecast origin; revised observations and no live reporting delay. Residual band is descriptive training error, not a calibrated interval.",
            "limitation":LIMITATION}

@lru_cache(maxsize=3)
def respiratory(region):
    return benchmark(DATA.read_bytes(),region)

def severity(rows):
    groups={}
    for row in rows:
        day=str(row["time"])[:10]
        groups.setdefault(day,[]).append(row)
    days=[]
    for day,items in sorted(groups.items()):
        complete=[r for r in items if all(isinstance(r.get(k),(int,float)) and isfinite(r[k]) for k in ("visibility","temperature_2m","us_aqi"))]
        result={"day":day,"complete_hours":len(complete),"expected_hours":24,"score":None,"fog":None,"cold":None,"pollution":None,"persistence":None}
        if len(items)==len(complete)==24 and len({r["time"] for r in complete})==24:
            fs=[compound_factors(Signal(time=r["time"],visibility_m=r["visibility"],temperature_c=r["temperature_2m"],us_aqi=r["us_aqi"])) for r in complete]
            fog,cold,pollution=(mean(f[k] for f in fs) for k in ("fog","cold","pollution"))
            persistent=mean(r["visibility"]<500 or r["temperature_2m"]<5 or r["us_aqi"]>=150 for r in complete)
            result.update(score=round(100*(.30*fog+.25*cold+.25*pollution+.20*persistent),2),fog=round(fog*100,2),cold=round(cold*100,2),pollution=round(pollution*100,2),persistence=round(persistent*100,2))
        days.append(result)
    return {"days":days,"method":"30% low visibility, 25% cold, 25% US AQI, 20% fraction of hours with visibility <500m, temperature <5°C or US AQI ≥150. All 24 hours required per daily score.","limitation":"Derived illustrative index; not official IMD warning or empirically calibrated health-risk score. Archive visibility is model output, not confirmed fog. Missing hours are never filled."}

def mobility(base_minutes,visibility):
    # Keep identical visibility scaling to compound transport availability.
    fog=max(0.,min(1.,(1000-visibility)/1000))
    speed=1-.55*fog
    return {"normal_minutes":round(base_minutes,2),"modeled_minutes":round(base_minutes/speed,2),
            "additional_minutes":round(base_minutes/speed-base_minutes,2),"delay_percent":round((1/speed-1)*100,2),"speed_fraction":round(speed,4),
            "limitation":"Illustrative fog-speed factor, not observed ambulance response time, actual staff arrival, navigation advice or route safety estimate."}

def compound(temperature,visibility,aqi,budget,prep_days,cascade,base_minutes):
    start=datetime(2025,1,14,tzinfo=timezone(timedelta(hours=5,minutes=30)))
    neutral=[Signal(time=start+timedelta(hours=h),temperature_c=15,visibility_m=2000,us_aqi=50) for h in range(72)]
    signals=[Signal(time=s.time,temperature_c=temperature,visibility_m=visibility,us_aqi=aqi) for s in neutral]
    req=Assessment(plan=demo_plan(),signals=signals,budget=budget,prep_days=prep_days,cascade=cascade,winter_compound=True)
    baseline= evaluate(req.model_copy(update={"signals":neutral}),detail=False)
    result=assess(req)
    return {"factors":compound_factors(signals[0]),"neutral":baseline,"hazard_original":result["baseline"],"hazard_optimized":result["improved"],
            "hazard_stressed_original":result["baseline_stress"],"selected":result["selected"],"benchmark":result["benchmark"],
            "mobility":mobility(base_minutes,visibility),"scenario":{"temperature_c":temperature,"visibility_m":visibility,"us_aqi":aqi,"budget":budget,"prep_days":prep_days,"cascade":cascade},
            "limitation":"Constant 72-hour illustrative compound scenario, not historical observations or a clinical forecast. Weather-demand and transport/staff factors are assumed, not fitted from US influenza counts. Coverage is counterfactual. No direct transplant of US admissions into Indian OPD."}
