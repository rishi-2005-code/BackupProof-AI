from backend.engine.advanced import Assessment,Failure,assess,demo_plan,demo_signals,Plan
from pydantic import ValidationError
import pytest

def plan_with(rows):
    p=demo_plan().model_dump()
    p["input_evidence"]=rows
    return Plan.model_validate(p)

def row(target,field,lower,reference,upper,**kwargs):
    return dict(target=target,field=field,lower=lower,reference=reference,upper=upper,**kwargs)

def test_range_assessment_and_fixed_portfolio():
    p=plan_with([row("a","slots",30,50,60),row("diagnostics","slots",35,40,60),row("contract","cost",40000,40000,200000)])
    result=assess(Assessment(plan=p,signals=demo_signals(),failures=[Failure(resource="road",start=8,end=12)]))
    data=result["input_sensitivity"]
    assert data["tracked_fields"]==3
    cases={c["case"]:c for c in data["cases"]}
    assert cases["reference"]["stress_coverage"]==result["selected"]["stress_coverage"]
    assert cases["conservative"]["status"]=="infeasible"
    assert cases["conservative"]["stress_coverage"] is None
    assert cases["favorable"]["status"]=="feasible"
    assert data["source_counts"]["assumption"]==3

@pytest.mark.parametrize("rows",[
 [row("a","slots",60,50,70)],
 [row("a","slots",20,51,70)],
 [row("a","slots",20,50,70,source_type="site_supplied")],
 [row("road","slots",0,0,1)],
 [row("contract","cost",0,40000,40000),row("contract","cost",0,40000,40000)],
 [row("contract","extra_slots",0,40,50)],
 [row("contract","lead_days",0,7,91)],
])
def test_invalid_evidence_rejected(rows):
    with pytest.raises(ValidationError):plan_with(rows)

def test_site_metadata_is_explicitly_user_declared():
    p=plan_with([row("a","slots",40,50,55,source_type="site_supplied",source_reference="synthetic test fixture",observation_period="test only")])
    out=assess(Assessment(plan=p,signals=demo_signals()))
    assert out["input_sensitivity"]["source_counts"]["site_supplied"]==1
    assert "independently verified" in out["input_sensitivity"]["limitation"]

def test_iphs_normative_plan_is_separate():
    from backend.engine.advanced import iphs_reference_plan
    p=iphs_reference_plan()
    assert {n.id:n.slots for n in p.nodes}["a"]==75
    assert {n.id:n.slots for n in p.nodes}["b"]==60
    assert {n.id:n.slots for n in demo_plan().nodes}["a"]==50
    assert len(p.input_evidence)==2
    assert all(r.source_type=="published_reference" for r in p.input_evidence)
    assert "Hypothetical" in p.name
    assert all("diagnostic" not in n.label.lower() for n in p.nodes if n.kind=="service")
