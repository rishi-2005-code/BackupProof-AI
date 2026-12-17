from typing import Literal
from fastapi import APIRouter, HTTPException
from backend.engine.geography import catalog, compare, REGIONS, FACILITIES

City=Literal["lucknow","delhi","shimla","mumbai"]
router=APIRouter(prefix="/api/geo",tags=["Geographic intelligence"])

@router.get("/facilities")
def facilities(city:City="lucknow"):
    return catalog(city)

@router.get("/compare")
def comparison(city:City="lucknow",origin:str|None=None,a:str|None=None,b:str|None=None):
    defaults=REGIONS[city]["defaults"]
    ids=[value if value is not None else default for value,default in zip((origin,a,b),defaults)]
    if not all(x in FACILITIES and FACILITIES[x]["city"]==city for x in ids):
        raise HTTPException(422,"Choose facilities from the selected city")
    try:
        return compare(*ids)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
