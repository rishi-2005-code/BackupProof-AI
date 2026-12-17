from typing import Literal
from fastapi import APIRouter
from backend.engine.digital_twin import build_digital_twin

router = APIRouter()


@router.get("/api/twin")
def get_digital_twin(
    plan: Literal["baseline", "improved"] = "baseline"
):
    return build_digital_twin(plan)
