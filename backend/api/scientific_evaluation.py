from threading import Lock
from typing import Literal
from fastapi import APIRouter, HTTPException
from backend.engine.historical_archive import cache, YEARS
from backend.engine.scientific_evaluation import benchmark
from copy import deepcopy
import hashlib
import json

router=APIRouter(prefix="/api/evaluation",tags=["Scientific scenario evaluation"])
lock=Lock()
results={}
City=Literal["lucknow","delhi","shimla","mumbai"]

@router.get("/benchmark")
def run(city:City="lucknow"):
    # One evaluation at a time; at most one cached result per city.
    if not lock.acquire(blocking=False):
        raise HTTPException(429,"Evaluation engine busy; retry shortly.")
    try:
        archives={year:cache.peek(city,year) for year in YEARS}
        key=hashlib.sha256(json.dumps(archives,sort_keys=True).encode()).hexdigest()
        previous=results.get(city)
        if previous and previous[0]==key:return deepcopy(previous[1])
        result=benchmark(city,archives)
        results[city]=(key,result)
        return deepcopy(result)
    finally:
        lock.release()
