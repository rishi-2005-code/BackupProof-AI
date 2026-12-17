from typing import Literal
from fastapi import APIRouter, HTTPException
from backend.engine.geography import catalog, compare

Facility=Literal["kgmu","civil","balrampur","sgpgi"]
router=APIRouter(prefix="/api/geo",tags=["Geographic intelligence"])

@router.get("/facilities")
def facilities():
    return catalog()

@router.get("/compare")
def comparison(origin:Facility="kgmu",a:Facility="civil",b:Facility="sgpgi"):
    try:
        return compare(origin,a,b)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
