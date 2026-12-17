"""Small bounded loopback-only mixed-request benchmark. Not a production load test."""
from concurrent.futures import ThreadPoolExecutor
from statistics import median
from time import perf_counter
from datetime import datetime,timezone
from math import ceil
import httpx

def benchmark(base):
    if base!="http://127.0.0.1:8091":raise ValueError("Loopback QA server only")
    def request(path,body=None):
        start=perf_counter()
        try:
            with httpx.Client(base_url=base,timeout=90) as c:
                r=c.get(path) if body is None else c.post(path,json=body)
                return {"path":path,"status":r.status_code,"ms":round(1000*(perf_counter()-start),2)}
        except httpx.HTTPError as e:return {"path":path,"status":0,"ms":round(1000*(perf_counter()-start),2),"error":type(e).__name__}
    requests=[("/api/health",None),("/api/geo/facilities?city=delhi",None),("/api/regional/optimize",{"city":"mumbai","scenario":"compound"}),("/api/assurance/equity",{"scenario":"compound"})]
    samples=[]
    for _ in range(3):
        with ThreadPoolExecutor(max_workers=4) as pool:
            samples.extend(pool.map(lambda x:request(*x),requests))
    invalid=request("/api/regional/optimize",{"budget":-1})
    recovery=request("/api/health")
    times=sorted(x["ms"] for x in samples)
    return {"timestamp":datetime.now(timezone.utc).isoformat(),"target":base,"concurrency":4,"samples":samples,
            "success":sum(x["status"]==200 for x in samples),"count":len(samples),"p50_ms":median(times),"p95_ms":times[ceil(.95*len(times))-1],
            "invalid":invalid,"recovery":recovery,"passed":all(x["status"]==200 for x in samples) and invalid["status"]==422 and recovery["status"]==200,
            "limitation":"Small loopback CI sample, mixed endpoint timings; not Vercel load, cold-start or production SLA evidence."}
