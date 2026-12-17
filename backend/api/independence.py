from fastapi import APIRouter
from backend.engine.independence import calculate_independence

router = APIRouter()


@router.get("/api/independence")
def independence():
    baseline = calculate_independence("baseline")
    improved = calculate_independence("improved")

    return {
        "baseline": baseline,
        "improved": improved,
        "score_improvement": round(
            improved["independence_score"]
            - baseline["independence_score"], 2
        )
    }
