"""Public facility locations and bounded OSM road-route comparisons."""
from datetime import datetime, timezone
from threading import Lock
from math import radians, sin, cos, asin, sqrt, isfinite
from copy import deepcopy
import time
import httpx

DIRECTORY="https://lucknow.nic.in/public-utility-category/hospitals/"
FACILITIES={
    "kgmu":{"name":"King George’s Medical University","short":"KGMU","lat":26.86703,"lon":80.91594,"locality":"Chowk, Lucknow","directory":DIRECTORY,"coordinate_source":"https://mapcarta.com/W212500773","osm":"https://www.openstreetmap.org/way/212500773"},
    "civil":{"name":"Dr Shyama Prasad Mukherjee Civil Hospital","short":"Civil Hospital","lat":26.8446682,"lon":80.9489809,"locality":"Hazratganj, Lucknow","directory":DIRECTORY,"coordinate_source":"https://www.latlong.net/poi/dr-shyama-prasad-mukherjee-civil-hospital-381815"},
    "balrampur":{"name":"Balrampur Hospital","short":"Balrampur","lat":26.8572923,"lon":80.9259393,"locality":"Golaganj, Lucknow","directory":"https://lucknow.nic.in/health/","coordinate_source":"https://www.latlong.net/poi/balrampur-hospital-lucknow-district-hospital-382038"},
    "sgpgi":{"name":"Sanjay Gandhi Postgraduate Institute of Medical Sciences","short":"SGPGI","lat":26.74908,"lon":80.93746,"locality":"Raebareli Road, Lucknow","directory":DIRECTORY,"coordinate_source":"https://mapcarta.com/W214823970","osm":"https://www.openstreetmap.org/way/214823970"},
}
SOURCE="OSRM / OpenStreetMap (FOSSGIS)"
ENDPOINT="https://routing.openstreetmap.de/routed-car/route/v1/driving/"
TTL=86400
FAIL_TTL=120
# Campus reference points are approximate, not verified vehicle entrance coordinates.
def catalog():
    return {"facilities":[{"id":k,**v} for k,v in FACILITIES.items()],
            "region":"Lucknow, Uttar Pradesh, India","reviewed_on":"2026-12-17",
            "attribution":"© OpenStreetMap contributors · ODbL",
            "limitation":"Public geographic reference points; no verified backup agreement, capacity or service suitability."}

def km(a,b):
    lat1,lat2=radians(a["lat"]),radians(b["lat"])
    dlat=lat2-lat1
    dlon=radians(b["lon"]-a["lon"])
    v=sin(dlat/2)**2+cos(lat1)*cos(lat2)*sin(dlon/2)**2
    return 6371.0088*2*asin(sqrt(min(1,max(0,v))))

def edges(nodes):
    # Direction-independent adjacent OSM node pairs; not a distance-weighted metric.
    return {tuple(sorted((a,b))) for a,b in zip(nodes,nodes[1:]) if a!=b}

def overlap(a,b):
    x,y=edges(a),edges(b)
    if not x or not y:return None
    shared=len(x&y)
    ratio=shared/min(len(x),len(y))
    return {"shared_segments":shared,"a_segments":len(x),"b_segments":len(y),
            "shared_percent_of_shorter":round(100*ratio,1),
            "diversity_index":round(100*(1-ratio),1)}

def parse_routes(payload):
    if payload.get("code")!="Ok":raise ValueError("No route")
    output=[]
    for row in payload["routes"][:3]:
        geometry=row["geometry"]["coordinates"]
        if not 2<=len(geometry)<=20000:raise ValueError("Invalid geometry")
        if any(len(p)!=2 or not all(isinstance(v,(int,float)) and isfinite(v) for v in p) or not (-180<=p[0]<=180 and -90<=p[1]<=90) for p in geometry):raise ValueError("Invalid coordinate")
        distance=float(row["distance"]);duration=float(row["duration"])
        if not (isfinite(distance) and isfinite(duration) and distance>0 and duration>0):raise ValueError("Invalid route metrics")
        # Separate leg boundaries to avoid inventing an adjacency between legs.
        nodes=[]
        for leg in row.get("legs",[]):
            leg_nodes=leg.get("annotation",{}).get("nodes",[])
            if len(row["legs"])!=1:raise ValueError("Expected one route leg")
            nodes.extend(int(n) for n in leg_nodes)
        output.append({"distance_km":round(distance/1000,2),"minutes":round(duration/60,1),
                       "geometry":geometry,"nodes":nodes})
    if not output:raise ValueError("No route")
    return output

class RouteCache:
    def __init__(self,fetch=httpx.get,clock=time.monotonic,sleep=time.sleep):
        self.fetch,self.clock,self.sleep=fetch,clock,sleep
        self.lock=Lock()
        self.cache={}
        self.last_request=None
    def routes(self,origin,destination):
        if origin==destination or origin not in FACILITIES or destination not in FACILITIES:raise ValueError("Distinct known facilities required")
        key=(origin,destination)
        with self.lock:
            now=self.clock()
            cached=self.cache.get(key)
            if cached and now-cached[0]<(TTL if cached[1]["status"]=="available" else FAIL_TTL):
                return deepcopy(cached[1])
            a,b=FACILITIES[origin],FACILITIES[destination]
            result={"origin":origin,"destination":destination,"straight_km":round(km(a,b),2),
                    "source":SOURCE,"status":"unavailable","routes":[],"retrieved_at":None}
            if self.last_request is not None:
                delay=1.1-(now-self.last_request)
                if delay>0:self.sleep(delay)
            self.last_request=self.clock()
            try:
                coord=f'{a["lon"]},{a["lat"]};{b["lon"]},{b["lat"]}'
                response=self.fetch(ENDPOINT+coord,params={"alternatives":"true","overview":"full","geometries":"geojson","annotations":"nodes","steps":"false"},
                    headers={"User-Agent":"BackupProofAI/1.0 (educational prototype; https://github.com/rishi-2005-code/BackupProof-AI)"},timeout=8)
                response.raise_for_status()
                result.update(status="available",routes=parse_routes(response.json()),retrieved_at=datetime.now(timezone.utc).isoformat())
            except (httpx.HTTPError,ValueError,KeyError,TypeError,IndexError,OverflowError):
                pass
            self.cache[key]=(self.clock(),deepcopy(result))
            return result

cache=RouteCache()

def compare(origin,a,b,route_cache=None):
    if len({origin,a,b})!=3 or not all(x in FACILITIES for x in (origin,a,b)):raise ValueError("Choose three distinct facilities")
    route_cache=route_cache or cache
    first,second=route_cache.routes(origin,a),route_cache.routes(origin,b)
    combinations=[]
    for i,x in enumerate(first["routes"]):
        for j,y in enumerate(second["routes"]):
            metric=overlap(x["nodes"],y["nodes"])
            combinations.append({"a":i,"b":j,"overlap":metric,
                                 "total_km":round(x["distance_km"]+y["distance_km"],2),
                                 "total_minutes":round(x["minutes"]+y["minutes"],1)})
    scored=[p for p in combinations if p["overlap"] is not None]
    # Select lower overlap, then shortest combined distance; no inference of real safety.
    suggested=min(scored,key=lambda p:(p["overlap"]["shared_percent_of_shorter"],p["total_km"],p["a"],p["b"])) if scored else None
    for route in (first,second):
        for row in route["routes"]:row.pop("nodes",None)
    return {"origin":origin,"a":first,"b":second,"comparisons":combinations,"suggested":suggested,
            "status":"available" if first["status"]==second["status"]=="available" else "partial" if first["routes"] or second["routes"] else "unavailable",
            "metric":"100 minus shared OSM node-pair count as a percentage of the shorter route's unique node-pair count.",
            "limitation":"Indicative geographic route diversity only. No live traffic, closures, clinical suitability, verified backup agreements or actual independence inferred."}
