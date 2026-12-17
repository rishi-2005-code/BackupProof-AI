"""Tool-grounded Strands review of the exact submitted model."""
import json
from threading import Lock
from backend.engine.advanced import assess
from backend.agents.resilience_agent import strands_runner

LOCK=Lock()

def review(body,runner=None):
    if not LOCK.acquire(blocking=False):
        raise RuntimeError("Review already running")
    try:
        result=assess(body)
        records={}
        def challenge_plan() -> str:
            """Inspect modeled failure exposure and stressed baseline coverage."""
            records["red"]={"shared":result["shared"],"stressed_coverage":result["baseline_stress"]}
            return json.dumps(records["red"])
        def defend_plan() -> str:
            """Inspect robust intervention selection and counterfactuals."""
            records["blue"]={"selected":result["selected"],"counterfactuals":result["counterfactuals"]}
            return json.dumps(records["blue"])
        (runner or strands_runner)("Call challenge_plan and defend_plan on the submitted fictional model.",[challenge_plan,defend_plan])
        if set(records)!={"red","blue"}:
            raise RuntimeError("Incomplete tool review")
        return {"framework":"AWS Strands Agents","status":"completed","tools":records,"limitation":"Model results only; no clinical validation. One agent executes two role tools."}
    finally:
        LOCK.release()
