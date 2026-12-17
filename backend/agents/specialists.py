"""Read-only specialist workflow using real Strands tools, without model inference."""
from datetime import datetime, timezone
from hashlib import sha256
from time import perf_counter
import json
from importlib.metadata import version
from backend.engine.advanced import assess

def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def review_specialists(body):
    from strands import tool
    result=assess(body)
    selected=result["selected"]
    labels={n.id:n.label for n in body.plan.nodes}
    records=[]
    findings={}

    @tool
    def evidence_review() -> dict:
        """Check hourly environmental input completeness and provenance."""
        missing={k:sum(getattr(s,k) is None for s in body.signals) for k in ("visibility_m","temperature_c","us_aqi")}
        return {"missing_hours":missing,"input_hours":len(body.signals),"manual_outages":len(body.failures),
                "status":"incomplete" if any(missing.values()) else "complete",
                "note":"Inputs may be synthetic or forecast estimates; completeness is not validation."}

    @tool
    def dependency_review() -> dict:
        """Identify modeled common dependencies across backup providers."""
        return {"shared_dependencies":[{"resource":labels[s["resource"]],"providers":[labels[p] for p in s["providers"]]} for s in result["shared"]],
                "status":"review_required" if result["shared"] else "no_shared_dependency_identified",
                "note":"Graph relationships are assumptions, not verified contracts."}

    @tool
    def continuity_review() -> dict:
        """Compare service continuity and compound stress outcomes."""
        services=[]
        for sid,base in result["baseline"]["services"].items():
            after=result["improved"]["services"][sid]
            services.append({"service":labels[sid],"demand":base["demand"],"baseline_uncovered":round(base["demand"]-base["covered"],2),
                             "optimized_uncovered":round(after["demand"]-after["covered"],2)})
        return {"baseline":result["baseline"]["coverage"],"optimized":result["improved"]["coverage"],
                "baseline_stress":result["baseline_stress"],"optimized_stress":selected["stress_coverage"],
                "services":services,"status":"review_required" if selected["stress_coverage"]<90 else "modeled_target_met",
                "note":"90% is an illustrative review target, not a safety threshold."}

    @tool
    def procurement_review() -> dict:
        """Audit affordability, preparation time and marginal coverage."""
        actions=[a for a in body.plan.actions if a.id in selected["ids"]]
        loss={a["action"]:a["coverage_loss_pp"] for a in result["counterfactuals"]}
        cost=sum(a.cost for a in actions)
        valid=cost==selected["cost"] and cost<=body.budget and all(a.lead_days<=body.prep_days for a in actions)
        return {"budget":body.budget,"selected_cost":cost,"remaining_budget":body.budget-cost,"prep_days":body.prep_days,
                "actions":[{"label":a.label,"cost":a.cost,"lead_days":a.lead_days,"coverage_loss_if_removed_pp":loss[a.id]} for a in actions],
                "status":"within_constraints" if valid else "constraint_violation",
                "note":"Verify costs, lead times and vendor feasibility before procurement."}

    @tool
    def assurance_review() -> dict:
        """Consolidate preceding findings and require human approval."""
        flags=[]
        if findings["evidence"]["status"]!="complete":flags.append("Environmental inputs incomplete.")
        if findings["dependency"]["status"]=="review_required":flags.append("Shared dependencies require verification.")
        if findings["continuity"]["status"]=="review_required":flags.append("Residual modeled stress coverage below 90% review target.")
        if findings["procurement"]["status"]!="within_constraints":flags.append("Portfolio constraint violation.")
        flags.append("Confirm real capacity, costs and facility agreements before action.")
        return {"status":"human_approval_required","flags":flags,"approval_granted":False,"external_actions_executed":0,
                "note":"Read-only planning review; no clinical or procurement authorization."}

    stages=[("evidence","Evidence specialist",evidence_review),("dependency","Dependency specialist",dependency_review),
            ("continuity","Continuity specialist",continuity_review),("procurement","Procurement specialist",procurement_review),
            ("assurance","Assurance specialist",assurance_review)]
    for key,role,fn in stages:
        started=perf_counter()
        output=fn()
        if not isinstance(output,dict):raise RuntimeError("Unexpected tool output")
        findings[key]=output
        records.append({"id":key,"role":role,"tool":fn.tool_name,"status":"completed","duration_ms":round((perf_counter()-started)*1000,3),
                        "output_sha256":digest(output),"findings":output})
    return {"framework":"AWS Strands Agents SDK","sdk_version":version("strands-agents"),"mode":"deterministic_direct_tool_execution",
            "llm_used":False,"status":"completed","input_sha256":digest(body.model_dump(mode="json")),
            "generated_at":datetime.now(timezone.utc).isoformat(),"records":records,"approval_required":True,"external_actions_executed":0,
            "limitation":"Direct SDK tool calls, not autonomous LLM agents. Model estimates only; no clinical validation."}
