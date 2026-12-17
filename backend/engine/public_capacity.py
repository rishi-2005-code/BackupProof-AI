"""Independent reported inpatient occupancy benchmark; never outpatient calibration."""
from datetime import date,timedelta,datetime,timezone
from statistics import mean
from hashlib import sha256
import json
from math import sqrt
from typing import Literal
import httpx

Region=Literal["NY","MA","IL"]
SOURCE="https://healthdata.gov/Hospital/COVID-19-Reported-Patient-Impact-and-Hospital-Capa/sgxm-t72h"
API="https://healthdata.gov/resource/sgxm-t72h.json"
START=date(2024,1,1)
END=date(2024,1,31)
CUTOFF=date(2024,1,22)
LIMITATION="Reported US state-level inpatient occupancy, not Indian outpatient demand, unmet appointments or a measure of BackupProof intervention effectiveness. This separate forecasting benchmark does not validate the resilience simulator."

def benchmark_rows(raw,region):
    rows={}
    rejected=0
    for row in raw:
        try:
            d=date.fromisoformat(str(row["date"])[:10])
            if row["state"]!=region or not START<=d<=END:raise ValueError("out of scope")
            n=int(row["inpatient_beds"]);used=int(row["inpatient_beds_used"])
            a=int(row["inpatient_beds_coverage"]);b=int(row["inpatient_beds_used_coverage"])
            if n<=0 or not 0<=used<=n or a<=0 or a!=b:raise ValueError("invalid reporting coverage")
            if d in rows:raise ValueError("duplicate date")
            rows[d]={"date":d.isoformat(),"staffed_beds":n,"occupied_beds":used,"reporting_facilities":a,"occupancy_percent":100*used/n}
        except (ValueError,TypeError,KeyError,OverflowError):rejected+=1
    train=[v for d,v in sorted(rows.items()) if d<CUTOFF]
    test=[v for d,v in sorted(rows.items()) if d>=CUTOFF]
    result={"source":SOURCE,"state":region,"period":"2024-01-01 to 2024-01-31","cutoff":CUTOFF.isoformat(),
            "retrieved_at":datetime.now(timezone.utc).isoformat(),"valid_days":len(rows),"missing_days":31-len(rows),
            "rejected_rows":rejected,"status":"incomplete","training_days":len(train),"heldout_days":len(test),
            "rows":list(v for _,v in sorted(rows.items())),"metrics":None,"limitation":LIMITATION,
            "method":"Fixed earlier-period mean and weekday means versus reported held-out occupancy; no test-period fitting. Equal reporting counts do not prove identical reporting hospitals."}
    if len(train)<14 or len(test)<7 or rejected:return result
    avg=mean(v["occupancy_percent"] for v in train)
    weekday={}
    for k in range(7):
        v=[x["occupancy_percent"] for x in train if date.fromisoformat(x["date"]).weekday()==k]
        weekday[k]=mean(v) if v else avg
    scored=[]
    for x in test:
        actual=x["occupancy_percent"];p=weekday[date.fromisoformat(x["date"]).weekday()]
        scored.append({"date":x["date"],"actual":round(actual,4),"mean_prediction":round(avg,4),"weekday_prediction":round(p,4)})
    def metrics(pred):
        e=[v[pred]-v["actual"] for v in scored]
        return {"mae_pp":round(mean(abs(x) for x in e),4),"rmse_pp":round(sqrt(mean(x*x for x in e)),4),"bias_pp":round(mean(e),4)}
    result.update(status="available",metrics={"mean":metrics("mean_prediction"),"weekday":metrics("weekday_prediction")},heldout=scored,
                  data_sha256=sha256(json.dumps(result["rows"],sort_keys=True,separators=(",",":")).encode()).hexdigest())
    return result

def retrieve(region:Region,fetch=httpx.get):
    if region not in ("NY","MA","IL"):raise ValueError("Unsupported region")
    try:
        res=fetch(API,params={"$select":"date,state,inpatient_beds,inpatient_beds_used,inpatient_beds_coverage,inpatient_beds_used_coverage",
            "$where":f"state='{region}' AND date between '2024-01-01T00:00:00' and '2024-01-31T23:59:59'",
            "$order":"date","$limit":31},timeout=12,follow_redirects=False)
        res.raise_for_status()
        raw=res.json()
        if not isinstance(raw,list) or len(raw)>31:raise ValueError("Unexpected source format")
        return benchmark_rows(raw,region)
    except (httpx.HTTPError,ValueError,TypeError,KeyError):
        return {"source":SOURCE,"state":region,"status":"unavailable","metrics":None,"rows":[],"limitation":LIMITATION,
                "message":"Official data retrieval failed. No synthetic replacement or numerical result was produced."}
