"""Two genuine, read-only role agents review the exact submitted model."""
import json
import os
from threading import Lock
from backend.engine.advanced import assess
from backend.agents.tabletop_agents import role_runner

LOCK=Lock()

def configured_runner(role,prompt,fn):
    model_id=os.getenv("BACKUPPROOF_BEDROCK_MODEL_ID")
    if not model_id:
        return role_runner(role,prompt,fn)
    from strands import Agent,tool
    from strands.models import BedrockModel
    model=BedrockModel(model_id=model_id,region_name=os.getenv("AWS_REGION","us-east-1"),max_tokens=512)
    agent=Agent(model=model,tools=[tool(fn)],callback_handler=None,
                system_prompt="Read-only fictional operational planning. Call the only tool once and stop. No clinical guidance.")
    agent(prompt)
    return "completed"

def review(body,runner=None,on_event=None):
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
        execute=runner or configured_runner
        notify=on_event or (lambda *args: None)
        notify("Red Team","running")
        red=execute("Red Team","Call challenge_plan now.",challenge_plan)
        if "red" not in records:
            raise RuntimeError("Incomplete red review")
        notify("Red Team","tool verified")
        notify("Blue Team","running")
        blue=execute("Blue Team","Call defend_plan now.",defend_plan)
        if "blue" not in records:
            raise RuntimeError("Incomplete blue review")
        notify("Blue Team","tool verified")
        return {"framework":"AWS Strands Agents","status":"completed","tools":records,
                "role_status":{"red":red,"blue":blue},"mode":"bedrock" if os.getenv("BACKUPPROOF_BEDROCK_MODEL_ID") else "local",
                "limitation":"Model results only; no clinical validation. Roles use read-only computational tools."}
    finally:
        LOCK.release()

if __name__=="__main__":
    import sys
    from backend.engine.advanced import Assessment
    def emit(role,status):
        print(json.dumps({"event":"progress","role":role,"status":status}),flush=True)
    try:
        body=Assessment.model_validate_json(sys.stdin.read())
        result=review(body,on_event=emit)
        print(json.dumps({"event":"result","result":result}),flush=True)
    except Exception:
        print(json.dumps({"event":"error","message":"Live tool review failed or was incomplete."}),flush=True)
        sys.exit(1)
