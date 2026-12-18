"""Predeclared retrospective forecast acceptance protocol (hackathon research only).

The previous holdout is already known; none of these comparisons is prospective.
No extrapolation from Surat to Delhi/Lucknow or hospital operational decisions.
"""
from hashlib import sha256
from math import ceil, cos, sin, pi
from statistics import mean
import numpy as np
from backend.engine.empirical_validation import load

POLICY={"version":"forecast-assurance-v1","training_end":"2023-12","first_origin_months":12,
        "minimum_relative_mae_gain":0.05,"worst_error_tolerance":1.0,
        "interval_levels":[.8,.9,.95],"minimum_extreme_months":2,
        "missing_pattern":"every third holdout month, each environmental feature separately",
        "candidates":["persistence","seasonal_naive","seasonal_ridge","poisson_glm","gradient_boosted_stumps"]}
FEATURES=("temperature","pm2_5","pm10","nitrogen_dioxide")

def score(rows):
    if not rows:return None
    e=[r["prediction"]-r["actual"] for r in rows]
    return {"n":len(e),"mae":round(mean(abs(x) for x in e),2),"rmse":round(mean(x*x for x in e)**.5,2),
            "bias":round(mean(e),2),"max_absolute_error":round(max(abs(x) for x in e),2)}

def feature(month,lag_rate,scale):
    phase=2*pi*(int(month[-2:])-1)/12
    return np.array([1.,lag_rate/scale,sin(phase),cos(phase)])

def fit_models(history,field):
    # Local import avoids cycle when integrated into science_lab.report.
    from backend.engine.science_lab import ridge,poisson,boost
    if len(history)<12:raise ValueError("At least twelve past months required")
    rates=np.array([r[field]/r["days"] for r in history]);scale=float(mean(rates))
    if scale<=0:raise ValueError("No historical attendance")
    x=np.array([feature(r["month"],rates[i-1],scale) for i,r in enumerate(history) if i])
    y=rates[1:]/scale
    b=ridge(x,y)
    p=poisson(x,np.array([r[field] for r in history[1:]]),np.array([r["days"] for r in history[1:]]))
    g=boost(x,y)
    def predict(past,month,days):
        if not past or past[-1]["month"]>=month:raise ValueError("Temporal boundary violation")
        f=feature(month,past[-1][field]/past[-1]["days"],scale)
        same=[r for r in past if r["month"]==str(int(month[:4])-1)+month[4:]]
        if not same:raise ValueError("Missing seasonal lag")
        return {"persistence":past[-1][field]/past[-1]["days"]*days,
                "seasonal_naive":same[-1][field]/same[-1]["days"]*days,
                "seasonal_ridge":max(0.,float(f@b)*scale*days),
                "poisson_glm":float(np.exp(np.clip(f@p,-20,20)))*days,
                "gradient_boosted_stumps":max(0.,g(f)*scale*days)}
    return predict

def predictions(rows,field,i,fit_end=None):
    if fit_end is None:fit_end=i
    if not 12<=fit_end<=i<len(rows):raise ValueError("Invalid chronological split")
    target=rows[i]
    # Fitting receives only prefix. Prediction gets only known earlier attendance and target calendar metadata.
    return fit_models(rows[:fit_end],field)(rows[:i],target["month"],target["days"])

def selection(rows,field):
    folds=[]
    for i in range(12,24):
        p=predictions(rows,field,i)
        folds.append({"origin":rows[i-1]["month"],"target":rows[i]["month"],"training_months":i,"actual":rows[i][field],
                      "predictions":{k:round(v,2) for k,v in p.items()}})
    val={k:score([{"actual":r["actual"],"prediction":r["predictions"][k]} for r in folds]) for k in POLICY["candidates"]}
    base=val["persistence"]
    ranked=sorted(val,key=lambda k:(val[k]["mae"],k))
    accepted=[k for k in ranked if k!="persistence" and val[k]["mae"]<=base["mae"]*(1-POLICY["minimum_relative_mae_gain"])
              and val[k]["max_absolute_error"]<=base["max_absolute_error"]*POLICY["worst_error_tolerance"]]
    chosen=accepted[0] if accepted else "persistence"
    predict=fit_models(rows[:24],field)
    held=[]
    for i in range(24,len(rows)):
        r=rows[i];p=predict(rows[:i],r["month"],r["days"])
        held.append({"month":r["month"],"actual":r[field],"prediction":round(p[chosen],2),"baseline":round(p["persistence"],2)})
    # Counterfactual sentinel: changing all evaluation labels must not alter training-only selection or first forecast.
    altered=[dict(r,**{field:r[field]+999999}) if i>=24 else dict(r) for i,r in enumerate(rows)]
    # A second fit from the perturbed full collection still receives precisely the prefix.
    a=predictions(rows,field,24,24);b=predictions(altered,field,24,24)
    leakage_ok=all(abs(a[k]-b[k])<1e-9 for k in a)
    if not leakage_ok:raise ValueError("Future-label sentinel failed")
    return {"folds":folds,"training_scores":val,"selected":chosen,"accepted_candidates":accepted,
            "decision":"accepted_research_candidate" if accepted else "baseline_fallback",
            "primary":score(held[:12]),"fresh":score(held[12:]),"heldout":held,
            "leakage":{"future_label_sentinel_passed":leakage_ok,"all_training_targets_before_holdout":all(f["target"]<"2024-01" and f["origin"]<f["target"] for f in folds),
                       "scope":"Fitting prefix and first evaluation forecast; later one-step forecasts legitimately use earlier realized attendance."}}

def intervals(rows,field,selected):
    # Baseline-only calibration uses a model fixed in advance, not selected-model residuals.
    def baseline(i):return rows[i-1][field]/rows[i-1]["days"]*rows[i]["days"]
    cal=sorted(abs(rows[i][field]-baseline(i)) for i in range(12,24))
    out=[]
    for nominal in POLICY["interval_levels"]:
        rank=ceil((len(cal)+1)*nominal)
        if rank>len(cal):
            out.append({"nominal":nominal,"rank":rank,"calibration_n":len(cal),"status":"insufficient_calibration",
                        "reason":"Finite-sample rank exceeds available calibration errors; no finite interval asserted."})
            continue
        q=cal[rank-1];rr=[]
        for i in range(24,len(rows)):
            p=baseline(i);a=rows[i][field];lo=max(0.,p-q);hi=p+q
            rr.append({"month":rows[i]["month"],"actual":a,"lower":round(lo,2),"upper":round(hi,2),"covered":bool(lo<=a<=hi)})
        out.append({"nominal":nominal,"rank":rank,"calibration_n":len(cal),"status":"evaluated","half_width":round(q,2),
                    "primary_covered":sum(r["covered"] for r in rr[:12]),"primary_n":12,
                    "fresh_covered":sum(r["covered"] for r in rr[12:]),"fresh_n":2,"rows":rr})
    return out

def extreme(rows,held,weather,air):
    # Same-month environment used ONLY to label retrospective evaluation subsets,
    # never as a forecast feature. Thresholds are defined on 2023.
    out={}
    for label,source,key,q,low in (("cold",weather,"min_temperature_mean_c",.25,True),
                                   ("high_pm2_5",air,"pm2_5",.75,False)):
        if source is None:
            out[label]={"status":"unavailable","reason":"Required archive not retrieved"};continue
        try:
            train=[source[r["month"]][key] for r in rows[12:24]]
            threshold=float(np.quantile(train,q))
            matched=[r for r in held[:12] if (source[r["month"]][key]<=threshold if low else source[r["month"]][key]>=threshold)]
        except (KeyError,TypeError,ValueError):
            out[label]={"status":"unavailable","reason":"Incomplete archive for retrospective subset"};continue
        out[label]={"status":"evaluated" if len(matched)>=POLICY["minimum_extreme_months"] else "insufficient_events",
                    "threshold":round(threshold,4),"unit":"°C" if low else "μg/m³","months":[r["month"] for r in matched],
                    "selected":score(matched),"baseline":score([{**r,"prediction":r["baseline"]} for r in matched]),
                    "limitation":"Retrospective monthly proxy, not individual fog episodes or measured disruption outcomes."}
    return out

def missing_sensitivity(rows,field,weather,air):
    from backend.engine.science_lab import ridge
    names=(("temperature",) if weather is not None else ())+(FEATURES[1:] if air is not None else ())
    if not names:return {"status":"unavailable","reason":"No real environmental archive retrieved"}
    start=9 if air is not None else 1
    scale=mean(r[field]/r["days"] for r in rows[:24])
    def vector(i,env):
        prev=rows[i-1];f=list(feature(rows[i]["month"],prev[field]/prev["days"],scale))
        for k in env:
            f.append((20-weather[prev["month"]]["min_temperature_mean_c"])/10 if k=="temperature" else air[prev["month"]][k]/50)
        return np.array(f)
    try:
        y=np.array([r[field]/r["days"]/scale for r in rows[start:24]])
        b=ridge(np.array([vector(i,names) for i in range(start,24)]),y)
        fallback=ridge(np.array([vector(i,()) for i in range(start,24)]),y)
        complete=[];base=[]
        for i in range(24,36):
            r=rows[i]
            complete.append({"month":r["month"],"actual":r[field],"prediction":round(max(0.,float(vector(i,names)@b)*scale*r["days"]),2)})
            base.append({"month":r["month"],"actual":r[field],"prediction":round(max(0.,float(vector(i,())@fallback)*scale*r["days"]),2)})
    except (KeyError,TypeError,ValueError):
        return {"status":"unavailable","reason":"Incomplete source; no imputation"}
    # Missing any required covariate triggers same-window non-environment model, not artificial values.
    variants=[]
    for k in names:
        rr=[base[j] if j%3==0 else r for j,r in enumerate(complete)]
        variants.append({"missing_feature":k,"masked_months":[r["month"] for j,r in enumerate(complete) if j%3==0],
                         "fallback_count":4,"score":score(rr)})
    return {"status":"evaluated","features":list(names),"training_rows":24-start,"complete":score(complete),"all_missing":score(base),"variants":variants,
            "limitation":"Deterministic fault injection into real archived features, not observed missingness. Identical variants are expected because any missing feature triggers the same fallback."}

def build_assurance(raw,weather=None,air=None):
    rows=[r for r in load(raw) if r["month"]>="2022-01"]
    if len(rows)!=38:raise ValueError("Unexpected cohort")
    out={}
    for field in ("chest","total"):
        s=selection(rows,field)
        out[field]={"selection":s,"intervals":intervals(rows,field,s["selected"]),
                    "extremes":extreme(rows,s["heldout"],weather,air),
                    "missing_sensitivity":missing_sensitivity(rows,field,weather,air)}
    return {"policy":POLICY,"dataset_sha256":sha256(raw).hexdigest(),"outcomes":out,
            "model_card":{"intended_use":"Retrospective aggregate attendance research and judge demonstration only",
                          "excluded_use":"Clinical decisions, staffing changes, hospital safety certification or cross-city extrapolation",
                          "cohort":"SMIMER Surat, Jan 2022–Feb 2025; 2021 excluded from fitting",
                          "evaluation":"12 expanding origins in 2023; freeze candidate before 2024; 12 primary and two additional holdout months",
                          "risks":"Small single-centre sample, examined holdout, temporal dependence, modeled environmental inputs, no independent validation",
                          "release_gate":"Research candidate only; no automatic optimizer coupling or operational authorization",
                          "interval_scope":"Persistence baseline only; 95% finite band withheld when rank exceeds calibration size",
                          "evidence":"Official aggregate attendance and retrieved ERA5/CAMS, not patient-level or station measurements"}}
