from fastapi.testclient import TestClient
from backend.engine.geography import FACILITIES, km, overlap, RouteCache, compare, catalog
from backend.main import app
import httpx

def fixture(nodes, distance=4500):
    return {"code":"Ok","routes":[{"distance":distance,"duration":600,"geometry":{"coordinates":[[80.91594,26.86703],[80.94898,26.84466]]},"legs":[{"annotation":{"nodes":nodes}}]}]}

def test_catalog_and_distances():
    assert len(catalog()["facilities"])==4
    assert 3 < km(FACILITIES["kgmu"],FACILITIES["civil"]) < 5
    assert km(FACILITIES["kgmu"],FACILITIES["kgmu"])==0
    assert all(f["directory"] and f["coordinate_source"] for f in FACILITIES.values())

def test_overlap_direction_and_unavailable():
    assert overlap([1,2,3],[3,2,4])["shared_percent_of_shorter"]==50
    assert overlap([1,2],[2,1])["diversity_index"]==0
    assert overlap([1,2],[3,4])["diversity_index"]==100
    assert overlap([], [1,2]) is None

def test_route_comparison_cache_and_privacy():
    calls=[]
    def fetch(url,**kwargs):
        calls.append(url)
        data=fixture([1,2,3] if len(calls)==1 else [1,2,4])
        return httpx.Response(200,json=data,request=httpx.Request("GET",url))
    clock=[0.0]
    def sleep(s):clock[0]+=s
    c=RouteCache(fetch=fetch,clock=lambda:clock[0],sleep=sleep)
    result=compare("kgmu","civil","sgpgi",c)
    assert result["status"]=="available"
    assert result["suggested"]["overlap"]["diversity_index"]==50
    assert "nodes" not in result["a"]["routes"][0]
    assert clock[0]>=1
    compare("kgmu","civil","sgpgi",c)
    assert len(calls)==2
    assert "routing.openstreetmap.de" in calls[0]

def test_routing_failure_no_fabrication():
    def fetch(url,**kwargs):raise httpx.ConnectError("offline")
    c=RouteCache(fetch=fetch,sleep=lambda _:None)
    r=compare("kgmu","civil","sgpgi",c)
    assert r["status"]=="unavailable" and r["suggested"] is None
    assert r["a"]["straight_km"]>0 and not r["a"]["routes"]

def test_public_geo_routes(tmp_path):
    from scripts.serve_full_demo import create_app
    (tmp_path/"index.html").write_text("dashboard")
    with TestClient(create_app(None,tmp_path,public=True)) as c:
        assert c.get("/api/geo/facilities").status_code==200
        assert c.get("/api/geo/compare?origin=kgmu&a=kgmu&b=civil").status_code==422
        assert c.get("/api/geo/compare?origin=unknown").status_code==422
        assert c.post("/api/geo/compare").status_code==403

def test_all_city_catalogs_and_cross_city_rejection():
    from backend.engine.geography import REGIONS
    assert len(FACILITIES)==15
    for city,region in REGIONS.items():
        data=catalog(city)
        ids={f["id"] for f in data["facilities"]}
        assert len(ids)>=3 and set(region["defaults"])<=ids
        assert all(f["city"]==city and f["coordinate_note"] for f in data["facilities"])
    client=TestClient(app)
    for city in REGIONS:
        assert client.get("/api/geo/facilities",params={"city":city}).json()["city"]==city
    assert client.get("/api/geo/facilities?city=unknown").status_code==422
    assert client.get("/api/geo/compare?city=delhi&origin=kgmu").status_code==422
    assert client.get("/api/geo/compare?origin=kgmu&a=aiims&b=civil").status_code==422

def test_default_city_comparisons_no_live_network(monkeypatch):
    from backend.engine.geography import REGIONS
    import backend.api.geography as geo
    monkeypatch.setattr(geo,"compare",lambda origin,a,b:{"ids":[origin,a,b]})
    client=TestClient(app)
    for city,region in REGIONS.items():
        r=client.get("/api/geo/compare",params={"city":city})
        assert r.status_code==200 and r.json()["ids"]==region["defaults"]
