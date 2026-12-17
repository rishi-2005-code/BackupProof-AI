from datetime import datetime,timedelta,timezone
from backend.engine.alert_intelligence import build_alerts,severity

NOW=datetime(2026,12,17,3,tzinfo=timezone.utc)
def point(h,value,visibility=80,temperature=3,aqi=170):
    return {"time":(NOW+timedelta(hours=h)).isoformat(),"baseline":value,"optimized":min(100,value+15),
            "visibility_m":visibility,"temperature_c":temperature,"us_aqi":aqi}
def snap(points,missing=0):
    return {"points":points,"missing_hours":{"visibility_m":missing,"temperature_c":0,"us_aqi":0}}

def test_severity_boundaries():
    assert [severity(x) for x in (49.9,50,69.9,70,89.9,90)]==["critical","high","high","watch","watch","normal"]

def test_alert_windows_grouping_and_expired_filter():
    s=snap([point(-2,20),point(1,60),point(2,65),point(3,95),point(4,62),point(8,40)])
    r=build_alerts("delhi",s,"available",NOW)
    assert r["level"]=="critical" and r["escalation"]=="urgent_review"
    assert len(r["windows"])==3 and r["windows"][0]["hours"]==2
    assert r["windows"][0]["minimum_coverage"]==60
    assert r["windows"][0]["lead_hours"]==1
    assert set(r["windows"][0]["drivers"])=={"low_visibility","cold_staffing","aqi_demand"}
    assert r["windows"][0]["id"]==build_alerts("delhi",s,"available",NOW+timedelta(minutes=5))["windows"][0]["id"]

def test_stale_missing_and_expired_not_all_clear():
    s=snap([point(1,95)],1)
    assert build_alerts("lucknow",s,"available",NOW)["level"]=="unknown"
    assert build_alerts("shimla",s,"stale",NOW)["windows"]==[]
    assert build_alerts("mumbai",snap([point(-3,95)]),"available",NOW)["quality"]=="expired"
    assert build_alerts("lucknow",snap([point(1,95)]),"available",NOW)["level"]=="normal"
    assert build_alerts("lucknow",snap([point(1,60)],1),"available",NOW)["quality"]=="incomplete"

def test_all_cities_and_local_api():
    from fastapi.testclient import TestClient
    from backend.main import app
    with TestClient(app) as c:
        for city in ("lucknow","delhi","shimla","mumbai"):
            response=c.get("/api/live/monitor",params={"city":city})
            assert response.status_code==200
            assert response.json()["alert_intelligence"]["city"]==city
