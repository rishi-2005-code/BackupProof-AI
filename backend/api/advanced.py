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
