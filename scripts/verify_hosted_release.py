"""Read-only/synthetic public release smoke checks. No local or paid cloud services."""
import argparse
import json
import re
import sys
from datetime import datetime,timezone
from pathlib import Path
from time import perf_counter
from urllib.parse import urljoin,urlsplit
import httpx

PRODUCTION="https://backup-proof-ai.vercel.app"
CITIES=("lucknow","delhi","shimla","mumbai")

def verify(base,external=False):
    checks=[]
    with httpx.Client(base_url=base,timeout=90,follow_redirects=False) as c:
        def check(name,fn,optional=False):
            start=perf_counter()
            try:
                detail=fn()
                status="pass"
            except Exception as e:
                detail=f"{type(e).__name__}: {e}"
                status="unverified" if optional else "fail"
            checks.append({"check":name,"status":status,"detail":detail,"elapsed_ms":round((perf_counter()-start)*1000)})
            print(status.upper(),name,detail,flush=True)
        def get(path):
            r=c.get(path);r.raise_for_status();return r.json()
        def post(path,body):
            r=c.post(path,json=body);r.raise_for_status();return r.json()
        def static():
            r=c.get("/");r.raise_for_status()
            assert "text/html" in r.headers["content-type"]
            assets=re.findall(r'(?:src|href)="(/assets/[^"]+)"',r.text)
            assert any(a.endswith(".js") for a in assets) and any(a.endswith(".css") for a in assets)
            for a in assets:
                x=c.get(a);x.raise_for_status()
                assert "text/html" not in x.headers.get("content-type","")
                assert len(x.content)>0
            return f"{len(assets)} entry assets served"
        def health():
            h=get("/api/health");assert h["status"]=="healthy" and h["mode"]=="hosted"
            return "independent hosted API"
        def assessment():
            body=get("/api/advanced/demo")
            assert len(body["signals"])==72
            r=post("/api/advanced/assess",body)
            assert r["selected"]["cost"]<=body["budget"]
            assert 0<=r["improved"]["coverage"]<=100
            return {"baseline":r["baseline"]["coverage"],"optimized":r["improved"]["coverage"],"stress":r["selected"]["stress_coverage"]}
        def specialist():
            body=get("/api/advanced/demo")
            r=post("/api/advanced/specialists",body)
            assert len(r["records"])==5 and r["llm_used"] is False and r["approval_required"]
            assert all(x["status"]=="completed" and len(x["output_sha256"])==64 for x in r["records"])
            return {"sdk":r["sdk_version"],"tools":len(r["records"])}
        def pdf():
            r=c.post("/api/advanced/report",json=get("/api/advanced/demo"))
            r.raise_for_status();assert r.content.startswith(b"%PDF-")
            return f"{len(r.content)} PDF bytes"
        def sample():
            r=get("/api/public/sample-plan");assert isinstance(r,dict) and r
            return "bundled fictional PDF parsed"
        def region(city):
            r=post("/api/regional/optimize",{"city":city,"scenario":"compound","budget":200000})
            assert r["city"]==city and r["cost"]<=200000 and r["optimized_worst"]>=r["baseline_worst"]
            for d in r["optimized"]["days"]:
                assert d["covered"]+d["uncovered"]==d["demand"]
                assert d["transferred"]<=d["transfer_limit"]
                assert all(x["local_covered"]+x["transferred_in"]<=x["capacity"] for x in d["facilities"])
            return {"worst":r["optimized_worst"],"cost":r["cost"]}
        def directory(city):
            r=get("/api/geo/facilities?city="+city);assert r["city"]==city and r["facilities"]
            return f'{len(r["facilities"])} geographic references'
        def restrictions():
            for path in ("/api/assessment-archive","/api/unknown"):
                assert c.get(path).status_code==403
            assert c.post("/api/plan-ingestion",json={}).status_code==403
            assert c.post("/api/advanced/agent/stream",json={}).status_code==403
            assert c.post("/api/regional/optimize",json={"budget":-1}).status_code==422
            assert c.post("/api/regional/optimize",json={},headers={"Origin":"https://invalid.example","Sec-Fetch-Site":"cross-site"}).status_code==403
            return "restricted routes, invalid budget and cross-origin request rejected"
        def live(city):
            r=get("/api/live/monitor?city="+city)
            assert r["mode"]=="request_driven" and "alert_intelligence" in r
            assert r["status"]=="available",r["status"]
            assert r["snapshot"] and r["snapshot"]["points"]
            return {"forecast_status":r["status"],"alert_level":r["alert_intelligence"]["level"]}
        check("React root and assets",static)
        check("Hosted health",health)
        check("Numerical assessment",assessment)
        check("Five Strands specialist tools",specialist)
        check("Executive PDF",pdf)
        check("Sample plan",sample)
        for city in CITIES:
            check("Regional network "+city,lambda city=city:region(city))
            check("Geographic directory "+city,lambda city=city:directory(city))
        check("Public safety restrictions",restrictions)
        if external:
            for city in CITIES:check("Live forecast "+city,lambda city=city:live(city),optional=True)
    return {"target":base,"timestamp":datetime.now(timezone.utc).isoformat(),"checks":checks,
            "passed":sum(x["status"]=="pass" for x in checks),"failed":sum(x["status"]=="fail" for x in checks),
            "unverified":sum(x["status"]=="unverified" for x in checks)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",default=PRODUCTION)
    p.add_argument("--aws-cloudfront",action="store_true",help="permit explicit CloudFront deployment smoke target")
    p.add_argument("--external",action="store_true",help="also retrieve actual live forecasts; unavailable feeds reported separately")
    p.add_argument("--output",default="artifacts/hosted-release.json")
    args=p.parse_args()
    u=urlsplit(args.base)
    import re
    root_only=not u.username and not u.password and not u.path.strip("/") and not u.query and not u.fragment
    aws_target=args.aws_cloudfront and root_only and u.scheme=="https" and u.port in (None,443) and bool(re.fullmatch(r"[a-z0-9]+\\.cloudfront\\.net",u.hostname or ""))
    if args.base.rstrip("/")!=PRODUCTION and not aws_target and not (u.scheme=="http" and u.hostname=="127.0.0.1" and root_only):
        p.error("Only the project production URL, loopback HTTP, or explicit CloudFront target is supported")
    result=verify(args.base.rstrip("/"),args.external)
    out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!="checks"}),flush=True)
    return int(result["failed"]>0)
if __name__=="__main__":sys.exit(main())
