"""Exploratory fixed-holdout scientific benchmarks; no clinical or causal claims."""
from datetime import date,datetime,timedelta,timezone
from hashlib import sha256
from math import ceil,cos,sin,pi,isfinite
from statistics import mean,median
from pathlib import Path
import csv,io
import numpy as np
import httpx
from backend.engine.empirical_validation import DATA,load,fetch_archive,metrics,OPD_SOURCE,CHEST_SOURCE
from backend.engine.historical_events import historical_events

AIR_URL="https://air-quality-api.open-meteo.com/v1/air-quality"
AIR_DOC="https://open-meteo.com/en/docs/air-quality-api"
AIR_START=date(2022,9,1)
AIR_END=date(2025,1,31)
POLLUTANTS=("pm2_5","pm10","nitrogen_dioxide")
def aggregate_air(payload):
    if payload.get("utc_offset_seconds")!=19800:raise ValueError("Timezone mismatch")
    hourly=payload["hourly"]; units=payload["hourly_units"]
    start=datetime.combine(AIR_START,datetime.min.time())
    n=((AIR_END-AIR_START).days+1)*24
    times=[(start+timedelta(hours=i)).isoformat(timespec="minutes") for i in range(n)]
    if hourly["time"]!=times:raise ValueError("Incomplete or duplicate hourly archive")
    for k in POLLUTANTS:
        if units.get(k)!="μg/m³" or len(hourly[k])!=n:raise ValueError("Pollutant units or lengths invalid")
        if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not isfinite(v) or v<0 for v in hourly[k]):raise ValueError("Missing or invalid pollutant")
    buckets={}
    for i,t in enumerate(times):
        m=t[:7]
        if m not in buckets:buckets[m]={k:[] for k in POLLUTANTS}
        for k in POLLUTANTS:buckets[m][k].append(hourly[k][i])
    return {m:{k:round(mean(v),5) for k,v in b.items()} for m,b in buckets.items()}

def fetch_air(fetch=httpx.get):
    params={"latitude":21.17,"longitude":72.83,"start_date":AIR_START.isoformat(),"end_date":AIR_END.isoformat(),"hourly":",".join(POLLUTANTS),"timezone":"Asia/Kolkata","domains":"cams_global"}
    r=fetch(AIR_URL,params=params,timeout=20,follow_redirects=False);r.raise_for_status()
    raw=r.content
    if len(raw)>4000000:raise ValueError("Archive too large")
    p=r.json()
    return aggregate_air(p),{"source":AIR_DOC,"query":str(r.url),"sha256":sha256(raw).hexdigest(),"retrieved_at":datetime.now(timezone.utc).isoformat(),"model":"CAMS global modeled atmospheric composition; not CPCB station measurements","latitude":p.get("latitude"),"longitude":p.get("longitude")}

def ridge(x,y):
    return np.linalg.solve(x.T@x+np.diag([0.]+[.25]*(x.shape[1]-1)),x.T@y)

def poisson(x,y,days):
    # Penalized Poisson GLM with log(calendar days) offset, fixed penalty, damped Newton.
    beta=np.zeros(x.shape[1]);beta[0]=np.log(y.sum()/days.sum())
    penalty=np.diag([0.]+[1.]*(x.shape[1]-1))
    def loss(b):
        eta=np.clip(x@b+np.log(days),-20,20)
        return float(np.sum(np.exp(eta)-y*eta)+.5*b@penalty@b)
    for _ in range(60):
        mu=np.exp(np.clip(x@beta+np.log(days),-20,20))
        step=np.linalg.solve(x.T@(mu[:,None]*x)+penalty+np.eye(len(beta))*1e-9,x.T@(mu-y)+penalty@beta)
        if np.max(np.abs(step))<1e-8:break
        rate=1.
        while rate>1e-6 and loss(beta-rate*step)>loss(beta):rate*=.5
        if rate<=1e-6:break
        beta-=rate*step
    return beta

def boost(x,y):
    # Squared-loss gradient boosting with depth-one trees; fixed 20 rounds, shrinkage .1.
    base=float(mean(y));pred=np.full(len(y),base);trees=[]
    for _ in range(20):
        residual=y-pred;best=None
        for j in range(1,x.shape[1]):
            values=np.unique(x[:,j])
            for cut in (values[:-1]+values[1:])/2:
                mask=x[:,j]<=cut
                if mask.sum()<3 or (~mask).sum()<3:continue
                left=float(mean(residual[mask]));right=float(mean(residual[~mask]))
                delta=np.where(mask,left,right)
                loss=float(np.sum((residual-delta)**2))
                if best is None or loss<best[0]:best=(loss,j,float(cut),left,right,delta)
        if best is None:break
        _,j,cut,left,right,delta=best
        trees.append((j,cut,left,right));pred+=.1*delta
    def predict(row):return base+.1*sum(l if row[j]<=cut else r for j,cut,l,r in trees)
    return predict

def benchmark(raw,weather=None,air=None):
    rows=load(raw);co=[r for r in rows if r["month"]>="2022-01"]
    results={}
    for field in ("chest","total"):
        rates=np.array([r[field]/r["days"] for r in co]);scale=float(mean(rates[:24]))
        def feat(i,names=()):
            phase=2*pi*(int(co[i]["month"][-2:])-1)/12
            prev=co[i-1]["month"];f=[1.,rates[i-1]/scale,sin(phase),cos(phase)]
            for k in names:
                f.append((20-weather[prev]["min_temperature_mean_c"])/10 if k=="temperature" else air[prev][k]/50)
            return np.array(f)
        def fit_predict(names=(),start=1):
            x=np.array([feat(i,names) for i in range(start,24)])
            b=ridge(x,rates[start:24]/scale)
            return b,lambda i:max(0.,float(feat(i,names)@b)*scale*co[i]["days"])
        x=np.array([feat(i) for i in range(1,24)])
        _,ar=fit_predict()
        b=poisson(x,np.array([r[field] for r in co[1:24]]),np.array([r["days"] for r in co[1:24]]))
        gb=boost(x,rates[1:24]/scale)
        predictors={"persistence":lambda i:rates[i-1]*co[i]["days"],"seasonal_naive":lambda i:rates[i-12]*co[i]["days"],"seasonal_ridge":ar,
                    "poisson_glm":lambda i:float(np.exp(np.clip(feat(i)@b,-20,20)))*co[i]["days"],
                    "gradient_boosted_stumps":lambda i:max(0.,gb(feat(i))*scale*co[i]["days"])}
        held=[{"month":co[i]["month"],"actual":co[i][field],**{k:round(float(f(i)),2) for k,f in predictors.items()}} for i in range(24,len(co))]
        primary=held[:12];fresh=held[12:]
        # Pre-holdout absolute errors, rolling persistence; finite rank nominal 80%.
        cal=[abs(co[i][field]-rates[i-1]*co[i]["days"]) for i in range(12,24)]
        q=sorted(cal)[min(len(cal),ceil((len(cal)+1)*.8))-1]
        intervals=[]
        for r in held:
            lo=max(0,r["persistence"]-q);hi=r["persistence"]+q
            intervals.append({"month":r["month"],"actual":r["actual"],"lower":round(lo,2),"upper":round(hi,2),"covered":bool(lo<=r["actual"]<=hi)})
        # Independent stdlib recomputation of baseline from raw integers, not another reviewer.
        check=[round(co[i-1][field]*co[i]["days"]/co[i-1]["days"],2) for i in range(24,len(co))]
        verified=all(abs(v-r["persistence"])<.011 for v,r in zip(check,held))
        if not verified:raise ValueError("Persistence reproduction mismatch")
        # Compare matched training window for every ablation; no pre-archive imputation.
        ablation=None
        if weather is not None or air is not None:
            names=(("temperature",) if weather is not None else ())+(POLLUTANTS if air is not None else ())
            start=9 if air is not None else 1 # October 2022, lag September
            variants={"matched_no_environment":(),**{"only_"+k:(k,) for k in names},"all_available":names}
            if len(names)>1:variants.update({"without_"+k:tuple(v for v in names if v!=k) for k in names})
            scored={}
            for k,features in variants.items():
                coef,fn=fit_predict(features,start)
                rr=[{"actual":co[i][field],"prediction":round(fn(i),2)} for i in range(24,len(co))]
                scored[k]={"features":list(features),"training_rows":24-start,"primary":metrics(rr[:12],"prediction"),"fresh":metrics(rr[12:],"prediction"),
                           "conditional_coefficients_visits_per_day":{n:round(float(v)*scale,4) for n,v in zip(features,coef[4:])}}
            ablation=scored
        # Descriptive paired moving-block resampling (fixed circular blocks of 3, no p-value).
        delta=np.array([abs(r["seasonal_ridge"]-r["actual"])-abs(r["persistence"]-r["actual"]) for r in primary])
        rng=np.random.default_rng(20261218)
        boot=[float(mean(delta[(rng.integers(0,12,size=4)[:,None]+np.arange(3))%12].ravel())) for _ in range(1000)]
        recent=mean(abs(r["persistence"]-r["actual"]) for r in held[-4:]);base=mean(cal)
        results[field]={"primary":{k:metrics(primary,k) for k in predictors},"fresh":{k:metrics(fresh,k) for k in predictors},"heldout":held,"reproduction_passed":verified,
            "uncertainty":{"nominal":.8,"calibration_n":len(cal),"half_width":round(float(q),2),"primary_covered":sum(r["covered"] for r in intervals[:12]),"primary_n":12,"fresh_covered":sum(r["covered"] for r in intervals[12:]),"fresh_n":2,"intervals":intervals},
            "drift":{"calibration_mae":round(float(base),2),"recent_four_mae":round(float(recent),2),"flag":bool(recent>1.5*base),"threshold_ratio":1.5},
            "paired_error_difference":{"seasonal_minus_persistence_mae":round(float(mean(delta)),2),"exploratory_block_bootstrap_95":[round(float(v),2) for v in np.quantile(boot,[.025,.975])]},
            "ablation":ablation}
    return results

def report(include_environment=False):
    raw=DATA.read_bytes();rows=load(raw)
    weather=air=None; provenance={}
    if include_environment:
        for name,fn in (("temperature",fetch_archive),("pollution",fetch_air)):
            try:
                values,meta=fn()
                if name=="temperature":weather=values
                else:air=values
                provenance[name]={"status":"available",**meta,"monthly_values":values}
            except (httpx.HTTPError,ValueError,KeyError,TypeError,AttributeError,OverflowError):
                provenance[name]={"status":"unavailable","reason":"Archive retrieval or integrity validation failed; no substitution"}
    else:provenance={k:{"status":"not_requested"} for k in ("temperature","pollution")}
    from backend.engine.forecast_assurance import build_assurance
    return {"forecast_assurance":build_assurance(raw,weather,air),"schema":"himweft-science-v1","generated_at":datetime.now(timezone.utc).isoformat(),"dataset":{"hospital":"SMIMER Surat","months":len(rows),"first":rows[0]["month"],"last":rows[-1]["month"],"sha256":sha256(raw).hexdigest(),"sources":[OPD_SOURCE,CHEST_SOURCE],"quality":{"missing_months":0,"duplicate_months":0,"counts_validated":True},"total_visits":sum(r["total"] for r in rows),"chest_visits":sum(r["chest"] for r in rows)},
            "other_cohorts":[{"hospital":"DDU Delhi","months":12,"status":"descriptive_only","source":"https://dduh.delhi.gov.in/sites/default/files/dduh/generic_multiple_files/annual_bulletin_2024_pdf_4_compressed_1.pdf#page=10"},{"hospital":"Career Institute Lucknow","months":6,"status":"nonconsecutive_daily_averages","source":"https://www.careermedical.in/detail-clinical-material.aspx"}],
            "environment":provenance,"outcomes":benchmark(raw,weather,air),"historical":historical_events(),
            "limitations":["One forecasting hospital; other hospitals have different reporting units or insufficient history. No independent external review or hospital intervention outcomes.","2022–23 fit, 2024 fixed holdout and two 2025 observations; candidate families are exploratory because the original holdout has already been examined.","80% persistence bands calibrated on 12 prior errors; temporal dependence prevents guaranteed coverage. Block-bootstrap range is exploratory, not confirmatory significance.","CAMS modeled pollution, ERA5 reanalysis, not station observations. Conditional coefficients are not causal. No calibrated fog-to-delay or staffing relationship. No automatic optimizer coupling.","Poisson GLM and boosted stumps are implemented; full SARIMAX and external replication remain separate work."]}

