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
for entry in FACILITIES.values():
    entry.update(city="lucknow",coordinate_note="Approximate campus reference point; not verified vehicle entrance.")
FACILITIES.update({
    "aiims": {
        "name": "AIIMS New Delhi",
        "short": "AIIMS",
        "lat": 28.56478,
        "lon": 77.21217,
        "locality": "Ansari Nagar, Delhi",
        "directory": "https://delhi.gov.in/page/hospitals-delhi",
        "coordinate_source": "https://mapcarta.com/34821086",
        "osm": "https://www.openstreetmap.org/way/1413244686",
        "city": "delhi",
        "coordinate_note": "Approximate campus reference point; not verified vehicle entrance."
    },
    "safdarjung": {
        "name": "Safdarjung Hospital",
        "short": "Safdarjung",
        "lat": 28.56725,
        "lon": 77.20509,
        "locality": "Ring Road, Delhi",
        "directory": "https://vmmc-sjh.mohfw.gov.in/location-citizens-charter",
        "coordinate_source": "https://mapcarta.com/W454523330",
        "osm": "https://www.openstreetmap.org/way/454523330",
        "city": "delhi",
        "coordinate_note": "Approximate campus reference point; not verified vehicle entrance."
    },
    "rml": {
        "name": "Dr Ram Manohar Lohia Hospital",
        "short": "RML",
        "lat": 28.62606,
        "lon": 77.20075,
        "locality": "Baba Kharak Singh Marg, Delhi",
        "directory": "https://hospital.iitd.ac.in/content/government-hospitals-0",
        "coordinate_source": "https://mapcarta.com/W34404757",
        "osm": "https://www.openstreetmap.org/way/34404757",
        "city": "delhi",
        "coordinate_note": "Approximate campus reference point; not verified vehicle entrance."
    },
    "gtb": {
        "name": "Guru Tegh Bahadur Hospital",
        "short": "GTB",
        "lat": 28.6855,
        "lon": 77.30801,
        "locality": "Dilshad Garden, Delhi",
        "directory": "https://gtbh.delhi.gov.in/gtbh/location",
        "coordinate_source": "https://mapcarta.com/W479716409",
        "osm": "https://www.openstreetmap.org/way/479716409",
        "city": "delhi",
        "coordinate_note": "Approximate campus reference point; not verified vehicle entrance."
    },
    "igmc": {
        "name": "Indira Gandhi Medical College and Hospital",
        "short": "IGMC",
        "lat": 31.10742,
        "lon": 77.183,
        "locality": "Snowdon, Shimla",
        "directory": "https://www.igmcshimla.edu.in/meta/contact.html",
        "coordinate_source": "https://mapcarta.com/N6896397677",
        "osm": "https://www.openstreetmap.org/node/6896397677",
        "city": "shimla",
        "coordinate_note": "Mapped campus-area blood bank reference point; not hospital entrance."
    },
    "ddu": {
        "name": "Deen Dayal Upadhyaya Zonal Hospital",
        "short": "DDU (Ripon)",
        "lat": 31.10357,
        "lon": 77.17165,
        "locality": "Lower Bazaar, Shimla",
        "directory": "https://dduzhshimla.hp.gov.in/rogi-kalyan-samiti/",
        "coordinate_source": "https://mapcarta.com/N1838479423",
        "osm": "https://www.openstreetmap.org/node/1838479423",
        "city": "shimla",
        "coordinate_note": "Approximate campus reference point; not verified vehicle entrance."
    },
    "knh": {
        "name": "Kamla Nehru State Hospital for Women and Children",
        "short": "Kamla Nehru",
        "lat": 31.09663,
        "lon": 77.1752,
        "locality": "Shimla",
        "directory": "https://www.igmcshimla.edu.in/citizen_charter.jsp",
        "coordinate_source": "https://mapcarta.com/N6896397679",
        "osm": "https://www.openstreetmap.org/node/6896397679",
        "city": "shimla",
        "coordinate_note": "Mapped campus-area blood bank reference point; specialty hospital; not a verified general-service substitute."
    },
    "kem": {
        "name": "King Edward Memorial Hospital",
        "short": "KEM",
        "lat": 19.0009926,
        "lon": 72.8421403,
        "locality": "Parel, Mumbai",
        "directory": "https://mumbaicity.gov.in/en/public-utility/k-e-m-hospital/",
        "coordinate_source": "https://in.near-place.com/department-of-orthopaedics-6th-floor-new-building-kem-hospital-parel-mumbai",
        "city": "mumbai",
        "coordinate_note": "Orthopaedics building reference point; not hospital entrance."
    },
    "jj": {
        "name": "Grant Medical College and Sir JJ Group of Hospitals",
        "short": "JJ Hospital",
        "lat": 18.96386,
        "lon": 72.83479,
        "locality": "Nagpada, Mumbai",
        "directory": "https://mumbaicity.gov.in/en/public-utility/j-j-hospital/",
        "coordinate_source": "https://mapcarta.com/W803325198",
        "osm": "https://www.openstreetmap.org/way/803325198",
        "city": "mumbai",
        "coordinate_note": "Approximate campus reference point; not verified vehicle entrance."
    },
    "nair": {
        "name": "BYL Nair Charitable Hospital",
        "short": "Nair",
        "lat": 18.97422,
        "lon": 72.82192,
        "locality": "Mumbai Central, Mumbai",
        "directory": "https://www.bmchealth.in/en/health-facilites",
        "coordinate_source": "https://mapcarta.com/N7225067284",
        "osm": "https://www.openstreetmap.org/node/7225067284",
        "city": "mumbai",
        "coordinate_note": "Approximate campus reference point; not verified vehicle entrance."
    },
    "sion": {
        "name": "Lokmanya Tilak Municipal General Hospital",
        "short": "Sion",
        "lat": 19.03636,
        "lon": 72.85921,
        "locality": "Sion, Mumbai",
        "directory": "https://www.bmchealth.in/en/health-facilites",
        "coordinate_source": "https://mapcarta.com/W49681498",
        "osm": "https://www.openstreetmap.org/way/49681498",
        "city": "mumbai",
        "coordinate_note": "Approximate campus reference point; not verified vehicle entrance."
    }
})
REGIONS={
    "lucknow":{"name":"Lucknow, Uttar Pradesh, India","center":[80.94,26.808],"zoom":12,"defaults":["kgmu","civil","sgpgi"],"directory":DIRECTORY},
    "delhi":{"name":"Delhi, India","center":[77.255,28.625],"zoom":11,"defaults":["aiims","rml","gtb"],"directory":"https://delhi.gov.in/page/hospitals-delhi"},
    "shimla":{"name":"Shimla, Himachal Pradesh, India","center":[77.176,31.102],"zoom":14,"defaults":["igmc","ddu","knh"],"directory":"https://www.igmcshimla.edu.in/citizen_charter.jsp"},
    "mumbai":{"name":"Mumbai, Maharashtra, India","center":[72.84,19.001],"zoom":12,"defaults":["kem","jj","sion"],"directory":"https://www.bmchealth.in/en/health-facilites"},
}
SOURCE="OSRM / OpenStreetMap (FOSSGIS)"
ENDPOINT="https://routing.openstreetmap.de/routed-car/route/v1/driving/"
TTL=86400
FAIL_TTL=120
# Campus reference points are approximate, not verified vehicle entrance coordinates.
def catalog(city="lucknow"):
    region=REGIONS[city]
    return {"facilities":[{"id":k,**v} for k,v in FACILITIES.items() if v["city"]==city],
            "city":city,"region":region["name"],"map_center":region["center"],"map_zoom":region["zoom"],
            "defaults":region["defaults"],"directory":region["directory"],
            "reviewed_on":"2026-12-17",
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
        if FACILITIES[origin]["city"]!=FACILITIES[destination]["city"]:raise ValueError("Select facilities in the same city")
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
    if len({FACILITIES[x]["city"] for x in (origin,a,b)})!=1:raise ValueError("Select facilities in the same city")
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
