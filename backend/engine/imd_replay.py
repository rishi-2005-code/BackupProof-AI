"""Sparse official IMD event anchor plus explicit duration sensitivity, not an empirical backtest."""
from datetime import datetime,timedelta,timezone
from backend.engine.advanced import Assessment, Signal, demo_plan, evaluate

SOURCE="https://internal.imd.gov.in/press_release/20250106_pr_3530.pdf"
FIXED_ACTIONS=("contract","staffing","reschedule")

def replay():
    start=datetime(2025,1,6,tzinfo=timezone(timedelta(hours=5,minutes=30)))
    cases=[]
    for duration in (1,4,8):
        # IMD only reports a 24-hour observation summary, not exact timing or duration.
        # Positioning a zero-visibility episode at OPD opening is explicitly hypothetical.
        signals=[Signal(time=start+timedelta(hours=h),visibility_m=0 if 8<=h<8+duration else None)
                 for h in range(72)]
        req=Assessment(plan=demo_plan(),signals=signals)
        base=evaluate(req)
        optimized=evaluate(req,FIXED_ACTIONS)
        cases.append({"assumed_operating_hours":duration,"baseline":base["coverage"],"optimized":optimized["coverage"],
                      "gain_pp":round(optimized["coverage"]-base["coverage"],2),
                      "covered_before":base["covered"],"covered_after":optimized["covered"],"demand":base["demand"]})
    plan=demo_plan()
    return {"event":"Lucknow severe fog, IMD bulletin 6 January 2025","source":SOURCE,
            "reported_visibility_m":0,"report_window_end":"2025-01-06T08:30:00+05:30",
            "observation_scope":"24-hour summary; exact observation hour and episode duration not reported.",
            "assumption":"Sensitivity: place a zero-visibility episode at opening for 1, 4 or 8 hours. All other visibility, temperature and AQI are unknown, not observed; the engine uses its documented neutral fallback.",
            "fixed_actions":list(FIXED_ACTIONS),"cost":sum(a.cost for a in plan.actions if a.id in FIXED_ACTIONS),
            "cases":cases,"limitation":"Event-anchored hypothetical counterfactual, not measured OPD outcomes or a pre-event prediction. No validated intervention effect; no weather values are invented as observations."}
