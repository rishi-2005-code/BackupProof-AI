from datetime import date,timedelta
from backend.engine.public_capacity import benchmark_rows,retrieve
import httpx

def fixture():
    return [{"date":(date(2024,1,1)+timedelta(days=i)).isoformat(),"state":"NY","inpatient_beds":"100","inpatient_beds_used":str(70+i%7),"inpatient_beds_coverage":"5","inpatient_beds_used_coverage":"5"} for i in range(31)]

def test_heldout_and_source_integrity():
    r=benchmark_rows(fixture(),"NY")
    assert r["status"]=="available" and r["training_days"]==21 and r["heldout_days"]==10
    assert r["metrics"]["weekday"]["mae_pp"]==0 and len(r["data_sha256"])==64
    rows=fixture();rows[0]["inpatient_beds_used"]="101"
    assert benchmark_rows(rows,"NY")["status"]=="incomplete"

def test_unavailable_no_fake():
    def fail(*a,**k):raise httpx.ConnectError("offline")
    r=retrieve("NY",fail)
    assert r["status"]=="unavailable" and r["metrics"] is None and r["rows"]==[]
