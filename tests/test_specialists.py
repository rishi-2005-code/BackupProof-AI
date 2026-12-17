from backend.engine.advanced import Assessment,demo_plan,demo_signals,assess
from backend.agents.specialists import review_specialists,digest
from fastapi.testclient import TestClient

def test_real_strands_tools_and_provenance():
    body=Assessment(plan=demo_plan(),signals=demo_signals())
    result=review_specialists(body)
    expected=assess(body)
    assert result["sdk_version"] and result["llm_used"] is False
    assert result["input_sha256"]==digest(body.model_dump(mode="json"))
    assert [r["id"] for r in result["records"]]==["evidence","dependency","continuity","procurement","assurance"]
    for row in result["records"]:
        assert row["status"]=="completed" and row["output_sha256"]==digest(row["findings"])
    assert result["records"][2]["findings"]["optimized"]==expected["improved"]["coverage"]
    assert result["records"][3]["findings"]["selected_cost"]==expected["selected"]["cost"]
    assert not result["records"][4]["findings"]["approval_granted"]

def test_incomplete_and_zero_budget():
    signals=demo_signals()
    signals[0].us_aqi=None
    body=Assessment(plan=demo_plan(),signals=signals,budget=0,prep_days=0)
    result=review_specialists(body)
    assert result["records"][0]["findings"]["status"]=="incomplete"
    assert result["records"][3]["findings"]["selected_cost"]==0
    assert "Environmental inputs incomplete." in result["records"][4]["findings"]["flags"]
