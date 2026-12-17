"""Optional genuine local model-selected tool workflow, no cloud model calls."""
import argparse,json
from time import perf_counter
from backend.engine.advanced import Assessment,demo_plan,demo_signals,Failure,assess
from backend.engine.assurance import EquityRequest,equity
from backend.agents.resilience_agent import HOST,MODEL

def local_runner(prompt,functions):
    from strands import Agent,tool
    from strands.models.ollama import OllamaModel
    class Bounded(OllamaModel):
        def format_request(self,*args,**kwargs):
            self.count=getattr(self,"count",0)+1
            if self.count>6:raise RuntimeError("Model turn limit")
            request=super().format_request(*args,**kwargs)
            request["think"]=False
            return request
    model=Bounded(host=HOST,model_id=MODEL,temperature=0,max_tokens=1536,additional_args={"think":False},options={"num_ctx":8192})
    agent=Agent(model=model,tools=[tool(fn) for fn in functions],callback_handler=None,
        system_prompt="Read-only fictional hospital planning. First inspect exposure. Choose either stress review or equity review based on the findings; you may call both. Then call assurance gate. Never prescribe medical care, dispatch or make purchases. Do not invent findings.")
    agent(prompt+"\n/no_think")
    return model.count

def review(body,runner=None):
    result=assess(body)
    trace=[];outputs={}
    def record(key,fn):
        if key not in outputs:
            t=perf_counter();outputs[key]=fn()
            trace.append({"tool":key,"duration_ms":round((perf_counter()-t)*1000,3),"output":outputs[key]})
        return json.dumps(outputs[key])
    def inspect_exposure()->str:
        """Inspect common dependencies and baseline exposure before choosing specialist reviews."""
        return record("inspect_exposure",lambda:{"shared":result["shared"],"baseline":result["baseline"]["coverage"],"stress":result["baseline_stress"]})
    def stress_review()->str:
        """Inspect exact submitted plan stress and budget results."""
        if "inspect_exposure" not in outputs:return "Call inspect_exposure first."
        return record("stress_review",lambda:{"selected":result["selected"],"counterfactuals":result["counterfactuals"]})
    def equity_review()->str:
        """Review a separate illustrative regional fairness scenario using the submitted budget."""
        if "inspect_exposure" not in outputs:return "Call inspect_exposure first."
        return record("equity_review",lambda:equity(EquityRequest(budget=min(body.budget,500000),prep_days=body.prep_days,scenario="compound")))
    def assurance_gate()->str:
        """Record the human approval gate only after exposure and at least one specialist review."""
        if "inspect_exposure" not in outputs or not ({"stress_review","equity_review"}&outputs.keys()):return "Complete exposure and a specialist review first."
        return record("assurance_gate",lambda:{"human_approval_required":True,"external_actions":0,"clinical_validation":False})
    calls=(runner or local_runner)("Review the fictional winter plan using the tools. Choose the specialist path based on the exposure output, then finish with the assurance gate.",[inspect_exposure,stress_review,equity_review,assurance_gate])
    if not {"inspect_exposure","assurance_gate"}<=outputs.keys() or not ({"stress_review","equity_review"}&outputs.keys()):raise RuntimeError("Incomplete agent workflow")
    if trace[-1]["tool"]!="assurance_gate":raise RuntimeError("Assurance gate must be last")
    return {"framework":"AWS Strands Agents","mode":"local_llm" if runner is None else "test_runner",
            "model":MODEL if runner is None else None,"model_requests":calls,"trace":trace,
            "status":"tools_verified","limitation":"Tool outputs are computed; local model chooses the route. Not clinical validation or hosted inference."}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--budget",type=int,default=200000)
    a=p.parse_args()
    print(json.dumps(review(Assessment(plan=demo_plan(),signals=demo_signals(),budget=a.budget,failures=[Failure(resource="road",start=8,end=12)])),indent=2))
