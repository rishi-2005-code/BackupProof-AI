"""Observed monthly Indian hospital OPD attendance, not disease incidence or unmet demand."""
from pathlib import Path
from calendar import monthrange
from statistics import mean
from math import sqrt, sin, cos, pi
from hashlib import sha256
import csv
import io
import numpy as np

DATA=Path(__file__).resolve().parents[2]/"data/india_smimer_opd.csv"
OPD_SOURCE="https://www.suratmunicipal.gov.in/smimer/Hospital/SHOverallStatistics"
CHEST_SOURCE="https://www.suratmunicipal.gov.in/smimer/Hospital/SHOPDStatistics"
DEPARTMENT="https://www.suratmunicipal.gov.in/smimer/Departments/TBAndChest/Introduction"
CUTOFF="2024-01"
LIMITATION="Observed SMIMER Surat attendance (new and old visits), not unique patients, unmet demand, diagnosis-specific cold-related disease incidence or measured backup effectiveness. Surat is not Lucknow and has a different climate. No causal temperature model or clinical prediction is claimed."

def load(raw):
    rows=[]
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8"))):
        month=r["month"]
        year,m=map(int,month.split("-"))
        n,new,old=(int(r[k]) for k in ("total_opd","chest_new","chest_followup"))
        if min(n,new,old)<0 or n==0 or new+old>n:raise ValueError("Invalid attendance")
        rows.append({"date":month,"total_opd":n,"chest_new":new,"chest_followup":old,"chest_opd":new+old,"days":monthrange(year,m)[1]})
    expected=[f"{y}-{m:02d}" for y in (2022,2023,2024) for m in range(1,13)]
    if [r["date"] for r in rows]!=expected:raise ValueError("Missing or duplicate months; no interpolation")
    return rows

def compare_seasons(rows,field):
    result=[]
    for year in (2023,2024):
        winter=[r for r in rows if r["date"] in (f"{year-1}-12",f"{year}-01",f"{year}-02")]
        summer=[r for r in rows if r["date"] in (f"{year}-06",f"{year}-07",f"{year}-08")]
        w=sum(r[field] for r in winter)/sum(r["days"] for r in winter)
        s=sum(r[field] for r in summer)/sum(r["days"] for r in summer)
        result.append({"winter":f"Dec {year-1}–Feb {year}","summer":f"Jun–Aug {year}","winter_daily":round(w,2),"summer_daily":round(s,2),"difference_percent":round(100*(w/s-1),2) if s else None,
                       "winter_total":sum(r[field] for r in winter),"summer_total":sum(r[field] for r in summer)})
    return result

def forecast(rows,field):
    # Daily attendance normalizes month length; prior-month realized rate is
    # available at each historical forecast origin. Model trained before 2024.
    def f(r,lag):
        phase=2*pi*(int(r["date"][-2:])-1)/12
        return [1.,lag,sin(phase),cos(phase)]
    rates=[r[field]/r["days"] for r in rows]
    scale=mean(rates[:24])
    x=np.array([f(rows[i],rates[i-1]/scale) for i in range(1,24)])
    y=np.array([v/scale for v in rates[1:24]])
    beta=np.linalg.solve(x.T@x+np.diag([0.,.25,.25,.25]),x.T@y)
    held=[]
    for i in range(24,36):
        r=rows[i]
        prediction=max(0.,float(np.dot(f(r,rates[i-1]/scale),beta))*scale*r["days"])
        held.append({"date":r["date"],"actual":r[field],"seasonal_ar":round(prediction,2),
                     "persistence":round(rates[i-1]*r["days"],2),"seasonal_naive":round(rates[i-12]*r["days"],2)})
    def metrics(k):
        e=[r[k]-r["actual"] for r in held]
        return {"mae":round(mean(abs(v) for v in e),2),"rmse":round(sqrt(mean(v*v for v in e)),2),"bias":round(mean(e),2)}
    return {"observations":[{"date":r["date"],"actual":r[field]} for r in rows],"heldout":held,
            "metrics":{k:metrics(k) for k in ("seasonal_ar","persistence","seasonal_naive")},
            "seasonal_comparison":compare_seasons(rows,field)}

def benchmark(raw):
    rows=load(raw)
    return {"hospital":"SMIMER, Surat, Gujarat, India","start":"2022-01","end":"2024-12","cutoff":CUTOFF,"training_months":24,"heldout_months":12,
            "snapshot_sha256":sha256(raw).hexdigest(),"sources":[OPD_SOURCE,CHEST_SOURCE,DEPARTMENT],"rows":rows,
            "total":forecast(rows,"total_opd"),"chest":forecast(rows,"chest_opd"),
            "method":"Fixed ridge autoregression with annual seasonal terms, fitted on 2022–23 daily attendance rates and scored on 2024 monthly totals against last-month and same-month-last-year daily-rate baselines. No holdout tuning, no imputation. Winter DJF versus Jun–Aug calendar-day weighted attendance. June–August includes monsoon in Surat; not a pure temperature comparison.",
            "limitation":LIMITATION}
