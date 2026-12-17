from fastapi import APIRouter, HTTPException
from typing import Literal
import httpx
from backend.engine.advanced import Assessment, Failure, assess, demo_plan, demo_signals, weather_signals

router=APIRouter(prefix="/api/advanced",tags=["Advanced planning"])

@router.get("/demo")
def demo():
    return Assessment(plan=demo_plan(),signals=demo_signals(),failures=[Failure(resource="road",start=8,end=12)]).model_dump(mode="json")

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
    c.setTitle("BackupProof AI advanced preparedness brief")
    c.setFillColorRGB(.07,.15,.24)
    c.rect(0,740,595,102,fill=1,stroke=0)
    c.setFillColorRGB(1,1,1)
    c.setFont("Helvetica-Bold",24)
    c.drawString(40,790,"BackupProof AI")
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
    return Response(buffer.getvalue(),media_type="application/pdf",headers={"Content-Disposition":"attachment; filename=backupproof-advanced-brief.pdf","Cache-Control":"no-store"})

@router.post("/agent")
def agent_review(body: Assessment):
    from backend.agents.advanced import review
    try:
        return review(body)
    except Exception:
        raise HTTPException(503,"Live Strands review unavailable. Deterministic assessment remains available.")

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
