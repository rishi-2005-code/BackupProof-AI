from backend.engine.imd_replay import replay

def test_fixed_policy_and_event_duration_sensitivity():
    r=replay()
    assert r["reported_visibility_m"]==0
    assert r["cost"]==160000
    assert [c["assumed_operating_hours"] for c in r["cases"]]==[1,4,8]
    assert all(0<=c["baseline"]<=c["optimized"]<=100 for c in r["cases"])
    assert r["cases"][0]["baseline"]>=r["cases"][-1]["baseline"]
    assert "not measured" in r["limitation"]
