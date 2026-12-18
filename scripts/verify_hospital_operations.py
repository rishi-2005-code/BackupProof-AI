import json
from pathlib import Path
from backend.engine.hospital_operations import Request,assess
from backend.engine.inpatient_evidence import report
def main():
    result={"operations":assess(Request()),"observed_inpatient_benchmark":report()}
    path=Path("artifacts/hospital-operations-evidence.json");path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(result,indent=2,allow_nan=False))
    r=result["operations"];e=result["observed_inpatient_benchmark"]
    print("OPERATIONS EVIDENCE",json.dumps({"baseline":{k:r["baseline"][k] for k in ("arrivals","initial_patients","discharged","remaining","queue_patient_hours","care_risk_exposure_units","unpowered_hours","invariant_checks")},"optimized":{k:r["optimized"][k] for k in ("arrivals","initial_patients","discharged","remaining","queue_patient_hours","care_risk_exposure_units","unpowered_hours","invariant_checks")},"actions":r["actions"],"economics":r["economics"],"candidates":r["candidate_schedules"],"observed_months":e["months"],"admissions":e["total_admissions"],"chest_admissions":e["chest_admissions"],"benchmark":{k:v["mae"] for k,v in e["benchmark"].items()}}))
if __name__=="__main__":main()
