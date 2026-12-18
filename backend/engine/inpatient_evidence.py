"""Published aggregate inpatient benchmark, not an operational twin calibration."""
import csv,io
from pathlib import Path
from hashlib import sha256
from calendar import monthrange
from statistics import mean
from backend.engine.empirical_validation import load,DATA
from backend.engine.additional_temporal_validation import additional,EXTRA

FILE=Path(__file__).resolve().parents[2]/"data/smimer_inpatient_2025_2026.csv"
SOURCES={"inpatient":"https://www.suratmunicipal.gov.in/smimer/Hospital/SHIPDStatistics","overall":"https://www.suratmunicipal.gov.in/smimer/Hospital/SHOverallStatistics","beds":"https://www.suratmunicipal.gov.in/smimer/Hospital/HospitalLayout","standards":"https://nhm.gov.in/index1.php?lang=1&level=1&lid=154&sublinkid=248"}
# Independently transcribed overall Admission (new) row for the same months.
TOTALS=[5970,5393,5895,6220,5730,5894,7140,7248,7085,6131,5500,5870,6165,5674,6054,6393,6634,6433]
def report(raw=None):
    raw=FILE.read_bytes() if raw is None else raw
    rows=[]
    for r in csv.DictReader(io.StringIO(raw.decode())):
        m=r["month"];y,n=map(int,m.split("-"))
        row={"month":m,"days":monthrange(y,n)[1],**{k:int(r[k]) for k in ("total_admissions","chest_admissions")},**{k:float(r[k]) for k in ("total_occupancy_percent","chest_occupancy_percent")}}
        if not 0<row["chest_admissions"]<=row["total_admissions"] or not all(0<=row[k]<=100 for k in ("total_occupancy_percent","chest_occupancy_percent")):raise ValueError("Invalid scoped inpatient row")
        rows.append(row)
    if [r["month"] for r in rows]!=[f"2025-{i:02}" for i in range(1,13)]+[f"2026-{i:02}" for i in range(1,7)] or [r["total_admissions"] for r in rows]!=TOTALS:raise ValueError("Month or independent overall admission mismatch")
    results={}
    for field in ("total_admissions","chest_admissions","total_occupancy_percent","chest_occupancy_percent"):
        is_count=field.endswith("admissions")
        avg=sum(r[field] for r in rows[:12])/sum(r["days"] for r in rows[:12]) if is_count else mean(r[field] for r in rows[:12])
        held=[]
        for i in range(12,18):
            r=rows[i];p=avg*r["days"] if is_count else avg
            prior=rows[i-12];seasonal=prior[field]*r["days"]/prior["days"] if is_count else prior[field]
            held.append({"month":r["month"],"actual":r[field],"fixed_mean":round(p,4),"seasonal_naive":round(seasonal,4)})
        results[field]={"heldout":held,"mae":{k:round(mean(abs(r[k]-r["actual"]) for r in held),2) for k in ("fixed_mean","seasonal_naive")}}
    return {"sources":SOURCES,"snapshot_sha256":sha256(raw).hexdigest(),"months":18,"matched_overall_admissions_months":18,"train_months":12,"heldout_months":6,"total_admissions":sum(r["total_admissions"] for r in rows),"chest_admissions":sum(r["chest_admissions"] for r in rows),"published_teaching_beds":{"total":1120,"icu_reported_separately":125,"pulmonary":40,"respiratory_icu":5},"rows":rows,"benchmark":results,"limitations":["Published monthly aggregates, not patient trajectories. Fixed 2025 mean and prior-year baseline scored on Jan–Jun 2026; retrospective, no model tuning. Reported occupancy retained, not inferred from ambiguous Remaining column. Teaching bed count is not verified staffed capacity or contemporaneous occupancy denominator.","This independent aggregate benchmark does not validate simulated queues, LOS, staffing, power, oxygen, inventory, costs or interventions. No hospital endorsement. All operational twin parameters are fictional or user assumptions."]}
