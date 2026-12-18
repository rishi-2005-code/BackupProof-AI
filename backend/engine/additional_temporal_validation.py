"""Separate additional temporal holdout; preserve original 50-month benchmark unchanged."""
from calendar import monthrange
from pathlib import Path
from hashlib import sha256
from math import ceil
import csv,io,json
from statistics import mean
from backend.engine.empirical_validation import DATA,load,OPD_SOURCE,CHEST_SOURCE,DEPARTMENT
from backend.engine.forecast_assurance import selection,fit_models,score,POLICY

ROOT=Path(__file__).resolve().parents[2]
EXTRA=ROOT/"data/india_smimer_additional_holdout.csv"
DELHI=ROOT/"data/lok_nayak_casualty_2025.csv"
FROZEN_RELEASE="605e5e7c6994357370fd6c6fce3eeb59d661f0d9"
OLD_SHA="7c70e9a2a37c411f3b8aa6b2c35ef4f1c8c7d425f9f944bba62783bcf138b03f"
SOURCES={"overall":OPD_SOURCE,"department":CHEST_SOURCE,"department_definition":DEPARTMENT,
         "delhi":"https://lnjp.delhi.gov.in/lnjp/annual-report-opd-jan-2025-dec-2025",
         "sanjay_gandhi":"https://sgmh.delhi.gov.in/sgmh/hospital-statistics"}
def additional(raw):
    rows=[]
    expected=[f"2025-{i:02}" for i in range(3,13)]+[f"2026-{i:02}" for i in range(1,7)]
    for r in csv.DictReader(io.StringIO(raw.decode())):
        month=r["month"];y,m=map(int,month.split("-"))
        n=int(r["total_opd"]);d=r["department_grand_total"];a=r["chest_new"];b=r["chest_followup"]
        if n<=0:raise ValueError("Invalid overall total")
        if month=="2026-06":
            if d or a or b:raise ValueError("June chest values not available in captured source")
            chest=None;new=None;old=None
        else:
            if int(d)!=n:raise ValueError("Overall and department totals disagree")
            new,old=int(a),int(b);chest=new+old
            if min(new,old)<0 or chest>n:raise ValueError("Invalid department counts")
        rows.append({"month":month,"days":monthrange(y,m)[1],"total":n,"chest":chest,"new":new,"followup":old})
    if [r["month"] for r in rows]!=expected:raise ValueError("Expected unique contiguous months")
    return rows

def validate(original,extra):
    if sha256(original).hexdigest()!=OLD_SHA:raise ValueError("Frozen dataset changed")
    history=[r for r in load(original) if r["month"]>="2022-01"]
    new=additional(extra);out={}
    for field in ("chest","total"):
        frozen=selection(history,field)
        if frozen["selected"]!="persistence":raise ValueError("Unexpected frozen selection")
        predict=fit_models(history[:24],field)
        combined=history+[r for r in new if r[field] is not None]
        cal=sorted(abs(history[i][field]-history[i-1][field]/history[i-1]["days"]*history[i]["days"]) for i in range(12,24))
        rows=[]
        for i in range(len(history),len(combined)):
            r=combined[i]
            p=predict(combined[:i],r["month"],r["days"])
            rows.append({"month":r["month"],"actual":r[field],"prediction":round(p[frozen["selected"]],2),
                         "candidates":{k:round(float(v),2) for k,v in p.items()}})
        metrics={k:score([{"actual":r["actual"],"prediction":r["candidates"][k]} for r in rows]) for k in POLICY["candidates"]}
        bands=[]
        for nominal in POLICY["interval_levels"]:
            rank=ceil((len(cal)+1)*nominal)
            if rank>len(cal):
                bands.append({"nominal":nominal,"status":"insufficient_calibration","rank":rank,"calibration_n":len(cal)});continue
            q=cal[rank-1]
            # Coverage based on unrounded baseline, same as frozen implementation.
            covered=sum(max(0.,combined[i-1][field]/combined[i-1]["days"]*combined[i]["days"]-q)<=combined[i][field]<=combined[i-1][field]/combined[i-1]["days"]*combined[i]["days"]+q for i in range(len(history),len(combined)))
            bands.append({"nominal":nominal,"status":"evaluated","rank":rank,"calibration_n":len(cal),"half_width":round(q,2),"covered":covered,"n":len(rows),"coverage":round(covered/len(rows),4)})
        # Perturbing a target observation cannot alter its forecast; subsequent forecasts may legitimately change.
        altered=[dict(r) for r in combined]
        altered[-1][field]+=999999
        last=combined[-1]
        sentinel=predict(altered[:-1],last["month"],last["days"])==predict(combined[:-1],last["month"],last["days"])
        if not sentinel:raise ValueError("Target leakage detected")
        out[field]={"frozen_selected":frozen["selected"],"previous_2024":frozen["primary"],"previous_2025_two_month":frozen["fresh"],"additional_metrics":metrics,"selected_metrics":metrics[frozen["selected"]],
                    "bands":bands,"rows":rows,"last_target_sentinel_passed":sentinel}
    return {"frozen_release":FROZEN_RELEASE,"frozen_dataset_sha256":sha256(original).hexdigest(),"additional_sha256":sha256(extra).hexdigest(),
            "sources":SOURCES,"matched_months":15,"overall_only_months":1,"new_total_visits":sum(r["total"] for r in new),"new_chest_visits":sum(r["chest"] or 0 for r in new),
            "outcomes":out,"limitations":["Additional retrospective one-step temporal evaluation, not prospective or independent site validation. Source tables transcribed and cross-checked; prior month observed attendance assumed available at forecast time.","Frozen training, selection and calibration retained; no tuning on these additional outcomes. Other frozen candidate scores are descriptive, not grounds to switch.","Published overall OPD includes the department grand total as reported, without subtracting casualty; do not interpret as unique persons. June 2026 department counts absent in the captured table, never imputed.","No causal environmental inference, intervention impact, or calibrated staff/fog delays."]}

def external(raw):
    rows=list(csv.DictReader(io.StringIO(raw.decode())))
    if [r["month"] for r in rows]!=[f"2025-{i:02}" for i in range(1,13)]:raise ValueError("Invalid Delhi months")
    counts=[int(r["casualty_attendance"]) for r in rows]
    if min(counts)<=0 or sum(counts)!=217349:raise ValueError("Delhi published annual total mismatch")
    # Separate descriptive workload, not pooled with Surat OPD.
    return {"lok_nayak":{"months":12,"casualty_total":sum(counts),"monthly_counts":rows,"annual_opd":1368355,"chest_clinic_tb":14302,"pulmonary_medicine":10292,"source":SOURCES["delhi"]},
            "sanjay_gandhi":{"year":2025,"annual_opd":850930,"admissions":39289,"casualty":432564,"reported_bed_occupancy":138.56,"source":SOURCES["sanjay_gandhi"]},
            "status":"descriptive_external_context_only","limitation":"Different sites and outcomes; no geographic forecast validation, occupancy inference or pooling. Reported bed occupancy retained as published."}

def report():
    result=validate(DATA.read_bytes(),EXTRA.read_bytes())
    result["external_context"]=external(DELHI.read_bytes())
    result["external_context"]["delhi_csv_sha256"]=sha256(DELHI.read_bytes()).hexdigest()
    result["source_capture_date"]="2026-12-18"
    result["cpcb_station_matching"]={"status":"not_verified","reason":"Complete comparable measured station series was not obtained; existing CAMS evidence remains modeled."}
    return result

if __name__=="__main__":
    result=report()
    p=ROOT/"artifacts/additional-temporal-validation.json"
    p.parent.mkdir(exist_ok=True);p.write_text(json.dumps(result,indent=2,allow_nan=False))
    print("ADDITIONAL TEMPORAL VALIDATION",json.dumps({k:v for k,v in result.items() if k!="outcomes"}))
    for field,r in result["outcomes"].items():
        print("FROZEN HOLDOUT",field,json.dumps({k:v for k,v in r.items() if k!="rows"}))
