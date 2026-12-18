from fastapi import APIRouter, HTTPException
from typing import Literal
import httpx
from backend.engine.hospital_operations import Request as OperationsRequest
from backend.engine.advanced import Assessment, Failure, assess, demo_plan, iphs_reference_plan, demo_signals, weather_signals

router=APIRouter(prefix="/api/advanced",tags=["Advanced planning"])

@router.get("/demo")
def demo(profile: Literal['fictional','iphs']='fictional'):
    return Assessment(plan=iphs_reference_plan() if profile=='iphs' else demo_plan(),signals=demo_signals(),failures=[Failure(resource="road",start=8,end=12)]).model_dump(mode="json")

@router.get("/forecast")
def forecast(city: Literal["lucknow","delhi","shimla","mumbai"]="lucknow"):
    try:
        rows=weather_signals(city)
        return {"signals":[s.model_dump(mode="json") for s in rows],"source":"Open-Meteo / CAMS model forecast","aqi_standard":"US AQI","calibrated":False}
    except (httpx.HTTPError,ValueError,KeyError,TypeError):
        raise HTTPException(503,"Forecast unavailable or incomplete. Use the explicitly synthetic demo instead.")

@router.post("/assess")
def run(body: Assessment):
    return assess(body)

from io import BytesIO
from fastapi.responses import Response
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

@router.post("/report")
def report(body: Assessment):
    result=assess(body)
    buffer=BytesIO()
    c=canvas.Canvas(buffer,pagesize=A4)
    c.setTitle("Himweft advanced preparedness brief")
    c.setFillColorRGB(.07,.15,.24)
    c.rect(0,740,595,102,fill=1,stroke=0)
    c.setFillColorRGB(1,1,1)
    c.setFont("Helvetica-Bold",24)
    c.drawString(40,790,"Himweft")
    c.setFont("Helvetica",12)
    c.drawString(40,765,"Winter continuity / executive planning brief")
    c.setFillColorRGB(.07,.15,.24)
    y=710
    def line(s,bold=False):
        nonlocal y
        c.setFont("Helvetica-Bold" if bold else "Helvetica",11)
        c.drawString(40,y,s.encode("latin-1","replace").decode("latin-1")[:90])
        y-=21
    line("Synthetic planning estimates - not clinical validation",True)
    line("Original coverage: "+str(result["baseline"]["coverage"])+"%")
    line("Optimized coverage: "+str(result["improved"]["coverage"])+"%")
    line("Stressed coverage: "+str(result["selected"]["stress_coverage"])+"%")
    line("Budget INR "+str(body.budget)+" / spent INR "+str(result["selected"]["cost"]))
    line("Preparation days: "+str(body.prep_days))
    line("Selected interventions",True)
    for action in body.plan.actions:
        if action.id in result["selected"]["ids"]:
            line(action.label+" / INR "+str(action.cost))
    line("Shared dependency risks",True)
    for item in result["shared"][:5]:
        line(item["resource"]+" -> "+", ".join(item["providers"]))
    line("Assumptions",True)
    line("Forecast-to-capacity rules are uncalibrated; costs are user assumptions.")
    line("72-hour exercise; operating hours 08:00-16:00 IST.")
    line("Independent validation and human approval are required.")
    c.save()
    return Response(buffer.getvalue(),media_type="application/pdf",headers={"Content-Disposition":"attachment; filename=himweft-advanced-brief.pdf","Cache-Control":"no-store"})

import asyncio
import json
import sys
from threading import Lock
from fastapi.responses import StreamingResponse

AGENT_PROCESS_LOCK=Lock()

@router.post("/agent/stream")
async def agent_stream(body: Assessment):
    async def events():
        if not AGENT_PROCESS_LOCK.acquire(blocking=False):
            yield json.dumps({"event":"error","message":"An advanced review is already running."})+"\n"
            return
        process=None
        try:
            process=await asyncio.create_subprocess_exec(sys.executable,"-m","backend.agents.advanced",
                stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
            process.stdin.write(body.model_dump_json().encode())
            await process.stdin.drain()
            process.stdin.close()
            deadline=asyncio.get_running_loop().time()+330
            while True:
                remaining=deadline-asyncio.get_running_loop().time()
                if remaining<=0: raise TimeoutError
                task=asyncio.create_task(process.stdout.readline())
                try:
                    while not task.done():
                        remaining=deadline-asyncio.get_running_loop().time()
                        if remaining<=0: raise TimeoutError
                        done,_=await asyncio.wait({task},timeout=min(15,remaining))
                        if not done:
                            # Transport keepalive only: never claims tool progress.
                            yield json.dumps({"event":"heartbeat"})+"\n"
                    line=task.result()
                finally:
                    if not task.done():
                        task.cancel()
                        await asyncio.gather(task,return_exceptions=True)
                if not line: break
                try:
                    event=json.loads(line)
                    if event.get("event") in {"progress","result","error"}:
                        yield json.dumps(event)+"\n"
                except (ValueError,AttributeError):
                    continue
            if await process.wait()!=0:
                yield json.dumps({"event":"error","message":"Live review did not finish. Use deterministic calculations."})+"\n"
        except (TimeoutError,OSError):
            yield json.dumps({"event":"error","message":"Live review timed out or could not start."})+"\n"
        finally:
            if process is not None and process.returncode is None:
                process.kill()
                await process.wait()
            AGENT_PROCESS_LOCK.release()
    return StreamingResponse(events(),media_type="application/x-ndjson",headers={"Cache-Control":"no-store","X-Accel-Buffering":"no"})

@router.get("/regional-context")
def regional_context():
    from backend.engine.regional_evidence import regional_context
    return regional_context()

@router.get("/event-replay")
def event_replay():
    from backend.engine.imd_replay import replay
    return replay()

@router.get("/historical-fog")
def historical_fog():
    from datetime import datetime,timedelta,timezone
    from backend.engine.advanced import Signal
    from backend.engine.historical_events import EVENTS
    start=datetime(2024,1,14,tzinfo=timezone(timedelta(hours=5,minutes=30)))
    # The two half-hour observations are assigned to the containing hourly bins.
    # Unobserved hours are unknown, not fabricated observations.
    rows=[Signal(time=start+timedelta(hours=h),visibility_m={5:50,8:25}.get(h)) for h in range(72)]
    return {"signals":[s.model_dump(mode="json") for s in rows],
            "source":"IMD observations 14 Jan 2024; 2 observed bins, 70 unknown; missing inputs use neutral planning assumptions",
            "event":EVENTS["lucknow_fog_2024"],"calibrated":False}


from threading import Lock as SpecialistLock
SPECIALIST_LOCK=SpecialistLock()

@router.post("/specialists")
def specialists(body: Assessment):
    from backend.agents.specialists import review_specialists
    if not SPECIALIST_LOCK.acquire(blocking=False):
        raise HTTPException(429,"Specialist review busy; retry shortly.")
    try:
        return review_specialists(body)
    finally:
        SPECIALIST_LOCK.release()

from backend.engine.winter_impact import respiratory, severity, compound
from pydantic import BaseModel, Field

@router.get("/winter-impact/respiratory")
def respiratory_impact(region: Literal["17","25","36"]="36"):
    try:
        return respiratory(region)
    except (OSError, ValueError) as exc:
        raise HTTPException(503,"Observed respiratory snapshot unavailable or invalid; no synthetic fallback.") from exc

@router.get("/winter-impact/history")
def winter_history(city: Literal["lucknow","delhi","shimla","mumbai"]="lucknow",year: Literal[2024,2025,2026]=2024):
    from backend.engine.historical_archive import cache
    data=cache.get(city,year)
    return {"city":city,"year":year,"archive_status":data["status"],"sources":data["sources"],**severity(data["rows"])}

class CompoundWinterRequest(BaseModel):
    temperature_c: float = Field(ge=-20,le=35,allow_inf_nan=False)
    visibility_m: float = Field(ge=0,le=10000,allow_inf_nan=False)
    us_aqi: float = Field(ge=0,le=500,allow_inf_nan=False)
    budget: int = Field(default=200000,ge=0,le=2000000)
    prep_days: int = Field(default=14,ge=0,le=90)
    cascade: bool = False
    base_minutes: float = Field(default=30,gt=0,le=1440,allow_inf_nan=False)

@router.post("/winter-impact/compound")
def compound_winter(body: CompoundWinterRequest):
    return compound(body.temperature_c,body.visibility_m,body.us_aqi,body.budget,body.prep_days,body.cascade,body.base_minutes)

@router.get("/winter-impact/india-opd")
def india_opd_impact():
    from backend.engine.india_opd import DATA, benchmark
    try:
        return benchmark(DATA.read_bytes())
    except (OSError,ValueError) as exc:
        raise HTTPException(503,"Indian OPD snapshot unavailable or invalid; no synthetic fallback.") from exc

@router.get("/winter-impact/empirical-validation")
def empirical_validation(include_weather: bool=False):
    from backend.engine.empirical_validation import retrieve
    try:
        return retrieve(include_weather)
    except (OSError, ValueError) as exc:
        raise HTTPException(503,"Observed Indian OPD snapshot invalid or unavailable.") from exc

@router.get("/science-lab")
def science_lab(include_environment: bool=False):
    from backend.engine.science_lab import report
    try:return report(include_environment)
    except (OSError,ValueError) as exc:raise HTTPException(503,"Evidence unavailable or invalid.") from exc

@router.get("/robust-lab")
def robust_lab(budget: int=160000,prep_days: int=14):
    from backend.engine.robust_lab import robust
    if not 0<=budget<=2000000 or not 0<=prep_days<=90:raise HTTPException(422,"Budget or preparation days outside bounds.")
    return robust(budget,prep_days)


@router.get("/additional-temporal-validation")
def additional_temporal_validation():
    from backend.engine.additional_temporal_validation import report
    return report()


@router.get("/operations-profile")
def operations_profile():
    from backend.engine.hospital_operations import Request
    return Request().model_dump()

@router.get("/inpatient-evidence")
def inpatient_evidence():
    from backend.engine.inpatient_evidence import report
    return report()

@router.post("/hospital-operations")
def hospital_operations(body: OperationsRequest):
    from backend.engine.hospital_operations import assess
    return assess(body)
