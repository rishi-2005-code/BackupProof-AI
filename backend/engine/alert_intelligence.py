"""Forecast-based planning alerts, not emergency or clinical recommendations."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256

RANK={"normal":0,"watch":1,"high":2,"critical":3}
POLICY_VERSION="planning-alerts-v1"
LIMITATION="Illustrative capacity thresholds, not official emergency alerts or calibrated probabilities. Confirm actual conditions and staffing with the facility."

def severity(value):
    if value<50:return "critical"
    if value<70:return "high"
    if value<90:return "watch"
    return "normal"

def drivers(point):
    # Match the existing capacity model's explicit thresholds, not causal attribution.
    result=[]
    v,t,a=(point.get(k) for k in ("visibility_m","temperature_c","us_aqi"))
    if v is not None and v<500:result.append("low_visibility")
    if t is not None and t<5:result.append("cold_staffing")
    if a is not None and a>=150:result.append("aqi_demand")
    return result

ACTIONS={
    "low_visibility":"Check independent transport corridors and confirm alternate staff travel arrangements.",
    "cold_staffing":"Confirm cold-weather staffing and reserve shift coverage with operations staff.",
    "aqi_demand":"Review expected outpatient demand and available appointment capacity with the facility.",
}
def build_alerts(city,snapshot,status,now=None):
    now=now or datetime.now(timezone.utc)
    base={"city":city,"policy":POLICY_VERSION,"evaluated_at":now.isoformat(),"level":"unknown",
          "quality":"unavailable","windows":[],"next_risk":None,"escalation":"verify_data",
          "recommendations":["Retrieve a fresh forecast before interpreting modeled risks."],
          "limitation":LIMITATION}
    if status!="available" or not snapshot:
        return {**base,"quality":"stale" if status=="stale" else "unavailable"}
    quality="incomplete" if any(snapshot.get("missing_hours",{}).values()) else "complete"
    points=[]
    for p in snapshot.get("points",[]):
        t=datetime.fromisoformat(p["time"])
        # A currently active hour is relevant until its end; expired hours are not alerts.
        if t+timedelta(hours=1)<=now:continue
        points.append((t,p))
    points.sort(key=lambda x:x[0])
    if not points:
        return {**base,"quality":"expired","recommendations":["Refresh the forecast; no future operating hours remain."]}
    groups=[]
    for t,p in points:
        s=severity(p["baseline"])
        if s=="normal":continue
        if groups and groups[-1]["level"]==s and groups[-1]["end"]==t:
            g=groups[-1]
            g["end"]=t+timedelta(hours=1)
            g["hours"]+=1
            g["minimum_coverage"]=min(g["minimum_coverage"],p["baseline"])
            g["minimum_optimized"]=min(g["minimum_optimized"],p["optimized"])
            g["drivers"].update(drivers(p))
        else:
            groups.append({"start":t,"end":t+timedelta(hours=1),"level":s,"hours":1,
                           "minimum_coverage":p["baseline"],"minimum_optimized":p["optimized"],
                           "drivers":set(drivers(p))})
    windows=[]
    for g in groups:
        lead=max(0,round((g["start"]-now).total_seconds()/3600,1))
        action="review_schedule"
        if g["level"]=="critical" or (g["level"]=="high" and lead<=6):action="urgent_review"
        elif g["level"]=="high" or lead<=12:action="prioritize_review"
        # Stable identity across polls, no dependence on retrieval timestamp.
        identity=f'{city}|{g["level"]}|{g["start"].isoformat()}'
        windows.append({**g,"id":sha256(identity.encode()).hexdigest()[:20],
                        "start":g["start"].isoformat(),"end":g["end"].isoformat(),
                        "drivers":sorted(g["drivers"]),"lead_hours":lead,"escalation":action})
    if not windows:
        return {**base,"quality":quality,"level":"normal" if quality=="complete" else "unknown",
                "escalation":"routine_review" if quality=="complete" else "verify_data",
                "recommendations":["No modeled operating-hour threshold breach in the available horizon. Continue checking forecasts."] if quality=="complete" else ["Incomplete environmental data: no reliable all-clear can be inferred."]}
    level=max((w["level"] for w in windows),key=RANK.get)
    escalation=max((w["escalation"] for w in windows),key={"review_schedule":0,"prioritize_review":1,"urgent_review":2}.get)
    reasons=sorted({d for w in windows for d in w["drivers"]})
    rec=[ACTIONS[d] for d in reasons]
    rec.append("Review the modeled intervention portfolio and confirm feasibility with the facility.")
    if quality!="complete":rec.append("Missing inputs may understate risk; confirm data before decisions.")
    return {**base,"quality":quality,"level":level,"windows":windows,"next_risk":windows[0]["start"],
            "escalation":escalation,"recommendations":rec}
