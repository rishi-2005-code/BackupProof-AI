"""Opt-in bounded loopback burst benchmark; never load-test public Vercel."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from statistics import median
from math import ceil
from time import perf_counter
import json
import httpx

def burst(base="http://127.0.0.1:8091",sizes=(10,25,50)):
    if base!="http://127.0.0.1:8091":raise ValueError("Local QA only")
    def hit(_,gate=None):
        if gate is not None:gate.wait(timeout=30)
        start=perf_counter()
        try:
            with httpx.Client(base_url=base,timeout=30) as c:
                r=c.get("/api/health")
                return {"status":r.status_code,"ms":round((perf_counter()-start)*1000,2),"valid":r.status_code==200 and r.json().get("status")=="healthy" or r.status_code==429}
        except (httpx.HTTPError,ValueError):return {"status":0,"ms":round((perf_counter()-start)*1000,2),"valid":False}
    waves=[]
    for size in sizes:
        gate=Barrier(size)
        with ThreadPoolExecutor(max_workers=size) as pool:rows=list(pool.map(lambda i:hit(i,gate),range(size)))
        lat=sorted(x["ms"] for x in rows)
        waves.append({"clients":size,"success":sum(x["status"]==200 for x in rows),"throttled":sum(x["status"]==429 for x in rows),"unexpected":sum(not x["valid"] for x in rows),"p50_ms":median(lat),"p95_ms":lat[ceil(len(lat)*.95)-1]})
    recovery=hit(0)
    return {"waves":waves,"recovery":recovery,"passed":all(w["unexpected"]==0 and w["success"]>0 for w in waves) and recovery["status"]==200,"limitation":"Loopback health endpoint bursts only. Existing mixed-endpoint benchmark tests compute separately; not concurrent solver requests or a production SLA."}
if __name__=="__main__":
    result=burst()
    print(json.dumps(result,indent=2))
    raise SystemExit(not result["passed"])
