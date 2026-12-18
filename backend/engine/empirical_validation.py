"""Source-backed attendance and lagged-temperature research; no causal or intervention claims."""
from pathlib import Path
from datetime import date,timedelta,datetime,timezone
from calendar import monthrange
from hashlib import sha256
from statistics import mean
from math import sin,cos,pi,sqrt,isfinite
import csv,io
import httpx
import numpy as np
from backend.engine.india_opd import OPD_SOURCE,CHEST_SOURCE,DEPARTMENT

DATA=Path(__file__).resolve().parents[2]/"data/india_smimer_opd_extended.csv"
ARCHIVE="https://archive-api.open-meteo.com/v1/archive"
DOCS="https://open-meteo.com/en/docs/historical-weather-api"
START=date(2021,12,1)
END=date(2025,2,28)
CUTOFF="2024-01"
LATE="2025-01"

def load(raw):
    rows=[]
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8"))):
        month=row["month"]; y,m=map(int,month.split("-"))
        n,new,old=[int(row[k]) for k in ("total_opd","chest_new","chest_followup")]
        if n<=0 or min(new,old)<0 or new+old>n:raise ValueError("Invalid counts")
        rows.append({"month":month,"total":n,"chest":new+old,"new":new,"followup":old,"days":monthrange(y,m)[1]})
    expected=[f"{y}-{m:02d}" for y in range(2021,2026) for m in range(1,13) if y<2025 or m<=2]
    if [r["month"] for r in rows]!=expected:raise ValueError("Missing or duplicate month")
    return rows

def archive_months(payload):
    if payload.get("utc_offset_seconds")!=19800:raise ValueError("Unexpected timezone")
    if payload.get("daily_units",{}).get("temperature_2m_min")!="°C":raise ValueError("Unexpected temperature unit")
    d=payload["daily"]; dates=d["time"]; vals=d["temperature_2m_min"]
    expected=[(START+timedelta(days=i)).isoformat() for i in range((END-START).days+1)]
    if dates!=expected or len(vals)!=len(expected):raise ValueError("Missing or duplicate day")
    months={}
    for day,v in zip(dates,vals):
        if isinstance(v,bool) or not isinstance(v,(float,int)) or not isfinite(v) or not -60<=v<=60:raise ValueError("Invalid or missing temperature")
        months.setdefault(day[:7],[]).append(float(v))
    return {m:{"days":len(v),"min_temperature_mean_c":round(mean(v),4),"days_below_15_c":sum(x<15 for x in v)} for m,v in months.items()}

def fetch_archive(fetch=httpx.get):
    params={"latitude":21.17,"longitude":72.83,"start_date":START.isoformat(),"end_date":END.isoformat(),"daily":"temperature_2m_min","timezone":"Asia/Kolkata","models":"era5","temperature_unit":"celsius"}
    response=fetch(ARCHIVE,params=params,timeout=15,follow_redirects=False)
    response.raise_for_status()
    raw=response.content
    if len(raw)>250000:raise ValueError("Unexpected archive size")
    data=response.json()
    months=archive_months(data)
    return months,{"url":str(response.url),"retrieved_at":datetime.now(timezone.utc).isoformat(),"sha256":sha256(raw).hexdigest(),"source":DOCS,"model":"ERA5 reanalysis via Open-Meteo; not station measurements","latitude":data.get("latitude"),"longitude":data.get("longitude")}

def metrics(rows,key):
    e=[r[key]-r["actual"] for r in rows]
    return {"mae":round(mean(abs(x) for x in e),2),"rmse":round(sqrt(mean(x*x for x in e)),2),"bias":round(mean(e),2)}

def model(rows,field,weather=None):
    # Primary fit excludes 2021 pandemic disruption. No holdout model selection.
    train=[r for r in rows if "2022-01"<=r["month"]<CUTOFF]
    cohort=[r for r in rows if r["month"]>="2022-01"]
    rates=[r[field]/r["days"] for r in cohort]
    scale=mean(rates[:len(train)])
    def prior_month(m):
        y,n=map(int,m.split("-"))
        return f"{y-1 if n==1 else y}-{12 if n==1 else n-1:02d}"
    def feat(i,include_weather):
        r=cohort[i]; phase=2*pi*(int(r["month"][-2:])-1)/12
        f=[1.,rates[i-1]/scale,sin(phase),cos(phase)]
        # Lagged temperature only; no same/future month weather leakage.
        if include_weather:f.append((20-weather[prior_month(r["month"])]["min_temperature_mean_c"])/10)
        return f
    def fit(w):
        x=np.array([feat(i,w) for i in range(1,len(train))]);y=np.array([v/scale for v in rates[1:len(train)]])
        return np.linalg.solve(x.T@x+np.diag([0.]+[.25]*(x.shape[1]-1)),x.T@y)
    beta=fit(False); gamma=fit(True) if weather is not None else None
    held=[]
    for i in range(len(train),len(cohort)):
        r=cohort[i];days=r["days"]
        row={"month":r["month"],"actual":r[field],"seasonal_ar":round(max(0.,float(np.dot(feat(i,False),beta))*scale*days),2),
             "persistence":round(rates[i-1]*days,2),"seasonal_naive":round(rates[i-12]*days,2)}
        if gamma is not None:
            row["weather_ar"]=round(max(0.,float(np.dot(feat(i,True),gamma))*scale*days),2)
            row["lagged_min_temperature_c"]=weather[prior_month(r["month"])]["min_temperature_mean_c"]
        held.append(row)
    keys=["seasonal_ar","persistence","seasonal_naive"]+(["weather_ar"] if gamma is not None else [])
    primary=[r for r in held if r["month"]<LATE]; fresh=[r for r in held if r["month"]>=LATE]
    a={k:metrics(primary,k) for k in keys};b={k:metrics(fresh,k) for k in keys}
    # Weather coefficient is conditional model association, not causal demand elasticity.
    return {"heldout":held,"primary_metrics":a,"fresh_metrics":b,"primary_best_mae":min(a,key=lambda k:a[k]["mae"]),
            "cold_association_visits_per_day_per_10c":round(float(gamma[-1])*scale,4) if gamma is not None else None,
            "weather_mae_gain_vs_seasonal_ar":round(a["seasonal_ar"]["mae"]-a["weather_ar"]["mae"],2) if gamma is not None else None,
            "weather_beats_all_baselines":a["weather_ar"]["mae"]<min(a[k]["mae"] for k in ("seasonal_ar","persistence","seasonal_naive")) if gamma is not None else None}

def evaluate(raw,weather=None,provenance=None):
    rows=load(raw)
    return {"hospital":"SMIMER, Surat, Gujarat, India","sources":[OPD_SOURCE,CHEST_SOURCE,DEPARTMENT],"snapshot_sha256":sha256(raw).hexdigest(),
            "observed_months":len(rows),"rows":rows,"context_months":12,"training_months":24,"primary_holdout_months":12,"fresh_holdout_months":2,
            "weather_status":"available" if weather is not None else "not_retrieved","weather":weather,"weather_provenance":provenance,
            "total":model(rows,"total",weather),"chest":model(rows,"chest",weather),
            "method":"2021 shown as pandemic-era context, excluded from fit. Fixed training 2022–23, fixed 2024 holdout, separate Jan–Feb 2025 check. Prior observed month rates and annual sine/cosine; candidate adds previous month's mean daily minimum temperature, fixed ridge penalty 0.25. Compare MAE/RMSE/bias on same dates; no holdout tuning. Temperature is revised reanalysis; retrospective one-step-ahead replay assumes previous observations available, not a live prospective forecast. Two fresh months cannot establish generalization.",
            "limitation":"Single hospital, aggregate visits rather than unique patients or unmet demand; pandemic-era context differs. No diagnosis-specific cold causation, pollution/fog coefficient, intervention effect or independent hospital pilot. No direct calibration to Lucknow/Delhi. Missing archive data never synthesized."}

def retrieve(include_weather=False,fetch=httpx.get):
    raw=DATA.read_bytes()
    if not include_weather:return evaluate(raw)
    try:
        weather,provenance=fetch_archive(fetch)
        return evaluate(raw,weather,provenance)
    except (httpx.HTTPError,ValueError,TypeError,KeyError,AttributeError,OverflowError):
        out=evaluate(raw)
        out.update(weather_status="unavailable",weather_error="Historical archive retrieval or completeness validation failed. No temperature coefficient or weather-model score produced.")
        return out
