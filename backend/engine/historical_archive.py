"""Source-separated historical environmental archive and reference-plan replay."""
from datetime import datetime, timedelta, timezone
from threading import Lock
from copy import deepcopy
from math import isfinite
import time
import httpx
from backend.engine.winter import CITIES
from backend.engine.advanced import Assessment, Signal, demo_plan, assess

IST=timezone(timedelta(hours=5,minutes=30))
YEARS=(2024,2025,2026)
SOURCES={
    "weather":{"url":"https://archive-api.open-meteo.com/v1/archive",
        "docs":"https://open-meteo.com/en/docs/historical-weather-api",
        "label":"ERA5 historical weather reanalysis via Open-Meteo",
        "fields":("temperature_2m","relative_humidity_2m","precipitation"),"params":{"models":"era5"}},
    "visibility":{"url":"https://historical-forecast-api.open-meteo.com/v1/forecast",
        "docs":"https://open-meteo.com/en/docs/historical-forecast-api",
        "label":"Open-Meteo archived model forecasts (visibility; not station observations)",
        "fields":("visibility",),"params":{}},
    "air":{"url":"https://air-quality-api.open-meteo.com/v1/air-quality",
        "docs":"https://open-meteo.com/en/docs/air-quality-api",
        "label":"Copernicus CAMS global archived model data via Open-Meteo",
        "fields":("us_aqi","pm2_5","pm10"),"params":{"domains":"cams_global"}},
}
LIMITS={"temperature_2m":(-100,70),"relative_humidity_2m":(0,100),"precipitation":(0,1000),
        "visibility":(0,1000000),"us_aqi":(0,1000),"pm2_5":(0,100000),"pm10":(0,100000)}
HEALTH={
 "lucknow":{"scope":"KGMU Pediatrics department, not citywide","unit":"OPD attendances","source":"KGMU Pediatrics patient statistics","url":"https://kgmu.org/department_details.php?dept_id=6&dept_type=2&page_type=patient_statistics","period_type":"calendar year","series":[["2023",72890],["2024",75960]]},
 "delhi":{"scope":"Rao Tula Ram Memorial Hospital, not citywide","unit":"OPD cases","source":"Hospital performance data, Government of NCT Delhi","url":"https://rtrmh.delhi.gov.in/rtrmh/annual-report-2012-13","period_type":"financial year","series":[["2021-22",283087],["2022-23",355861],["2023-24",379781],["2024-25",333259],["2025-26",316632]]},
 "shimla":{"scope":"IGMC including Kamla Nehru State Hospital, not citywide","unit":"OPD patients (lakh; rounded as published)","source":"CAG public health infrastructure audit, Chart 3.3, printed page 50","url":"https://saiindia.gov.in/webroot/uploads/download_audit_report/2024/Signed-PHIMS-report-English-0677236427a9b89.40925360.pdf#page=76","period_type":"financial year","series":[["2016-17",7.27],["2017-18",8.22],["2018-19",8.47],["2019-20",8.24],["2020-21",4.68],["2021-22",6.66]]},
 "mumbai":{"scope":"KEM Hospital, Parel, not citywide","unit":"OPD attendances (new and old)","source":"KEM Medical Record Department annual statistical report, 6 Jan 2025, row 8","url":"https://www.kem.edu/wp-content/uploads/2025/03/Annexure5.pdf#page=2","period_type":"calendar year","series":[["2022",1804005],["2023",1792183],["2024",1874120]]},
}
def metadata(city):
    return {"city":city,"city_name":CITIES[city]["name"],"years":list(YEARS),
            "window":"14–16 January, local time (72 hours)","healthcare":deepcopy(HEALTH[city]),
            "health_limitation":"Reported attendance is context only, not unmet demand, available capacity, or matched hourly outcomes."}

def numeric(field,value):
    lo,hi=LIMITS[field]
    return value if isinstance(value,(int,float)) and not isinstance(value,bool) and isfinite(value) and lo<=value<=hi else None

def parse(payload,fields,expected):
    if payload.get("utc_offset_seconds")!=19800:raise ValueError("Unexpected time zone")
    h=payload["hourly"]
    times=h["time"]
    if not isinstance(times,list) or len(times)>96 or len(set(times))!=len(times):raise ValueError("Invalid time index")
    out={field:{} for field in fields}
    for field in fields:
        values=h.get(field)
        if not isinstance(values,list) or len(values)!=len(times):continue
        out[field]={t:numeric(field,v) for t,v in zip(times,values) if t in expected}
    return out

def build_archive(city,year,fetch=httpx.get):
    if city not in CITIES or year not in YEARS:raise ValueError("Unsupported region or period")
    start=datetime(year,1,14,tzinfo=IST)
    hours=[start+timedelta(hours=i) for i in range(72)]
    keys=[t.strftime("%Y-%m-%dT%H:%M") for t in hours]
    point=CITIES[city]
    rows=[{"time":t.isoformat(),**{field:None for field in LIMITS}} for t in hours]
    sources=[]
    for key,source in SOURCES.items():
        params={"latitude":point["latitude"],"longitude":point["longitude"],"timezone":"Asia/Kolkata",
                "start_date":start.date().isoformat(),"end_date":hours[-1].date().isoformat(),
                "hourly":",".join(source["fields"]),**source["params"]}
        info={"id":key,"label":source["label"],"url":source["docs"],"status":"unavailable","retrieved_at":None}
        try:
            response=fetch(source["url"],params=params,timeout=10,
                           headers={"User-Agent":"BackupProofAI educational prototype"})
            response.raise_for_status()
            values=parse(response.json(),source["fields"],set(keys))
            count=0
            for row,t in zip(rows,keys):
                for field in source["fields"]:
                    v=values[field].get(t)
                    row[field]=v
                    count+=v is not None
            info.update(status="available" if count==72*len(source["fields"]) else "partial" if count else "unavailable",
                        retrieved_at=datetime.now(timezone.utc).isoformat())
        except (httpx.HTTPError,ValueError,KeyError,TypeError,AttributeError):
            pass
        sources.append(info)
    coverage={field:sum(row[field] is not None for row in rows) for field in LIMITS}
    # Conservative replay gate: all three model inputs must exist for every hour.
    # Missing archive values are never replaced by synthetic or neutral values.
    replay=None
    required=("temperature_2m","visibility","us_aqi")
    if all(coverage[field]==72 for field in required):
        plan=demo_plan()
        plan.name="Illustrative reference plan for "+point["name"]
        for node in plan.nodes:
            node.latitude=None
            node.longitude=None
        req=Assessment(plan=plan,signals=[Signal(time=row["time"],temperature_c=row["temperature_2m"],
                        visibility_m=row["visibility"],us_aqi=row["us_aqi"]) for row in rows])
        result=assess(req)
        replay={"baseline":result["baseline"]["coverage"],"optimized":result["improved"]["coverage"],
                "stress":result["selected"]["stress_coverage"],"cost":result["selected"]["cost"],
                "risk_hours":len(result["baseline"]["alerts"]),"budget":req.budget}
    vis=[row["visibility"] for row in rows if row["visibility"] is not None]
    aqi=[row["us_aqi"] for row in rows if row["us_aqi"] is not None]
    temps=[row["temperature_2m"] for row in rows if row["temperature_2m"] is not None]
    return {"city":city,"year":year,"status":"available" if all(v==72 for v in coverage.values()) else "partial" if any(coverage.values()) else "unavailable",
            "rows":rows,"coverage":coverage,"sources":sources,"replay":replay,
            "summary":{"min_temperature_c":min(temps) if temps else None,"min_visibility_m":min(vis) if vis else None,
                       "low_visibility_hours":sum(v<1000 for v in vis) if vis else None,"max_us_aqi":max(aqi) if aqi else None},
            "limitation":"Archived model/reanalysis inputs, not station readings. Low visibility is a proxy, not confirmed fog. Replay uses illustrative capacities, not observed healthcare outcomes."}

class ArchiveCache:
    # 12 fixed windows; serialized and cached, no background bulk downloads.
    def __init__(self,loader=build_archive,clock=time.monotonic):
        self.loader,self.clock=loader,clock
        self.lock=Lock()
        self.data={}
    def peek(self,city,year):
        # Do not fetch external data in a benchmark request.
        with self.lock:
            item=self.data.get((city,year))
            return deepcopy(item[1]) if item else None
    def get(self,city,year):
        if city not in CITIES or year not in YEARS:raise ValueError("Unsupported region or period")
        with self.lock:
            key=(city,year)
            item=self.data.get(key)
            if item and self.clock()-item[0]<(86400 if item[1]["status"]=="available" else 300):
                return deepcopy(item[1])
            result=self.loader(city,year)
            self.data[key]=(self.clock(),deepcopy(result))
            return result

cache=ArchiveCache()
