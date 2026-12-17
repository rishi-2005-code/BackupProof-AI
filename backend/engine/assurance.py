"""Equity, aggregate validation and operational reporting; no patient records."""
from datetime import date,datetime,timezone
from statistics import mean
from typing import Literal
from math import sqrt
from pydantic import BaseModel,Field,ConfigDict,model_validator
from backend.engine.regional_network import RegionalRequest,optimize,simulate

class EquityRequest(RegionalRequest):
    slot_minutes:int=Field(default=30,ge=15,le=120)

def summarize(run,minutes):
    rows=[]
    for d in run["days"]:
        for x in d["facilities"]:
            rows.append({"day":d["day"],"origin":x["id"],"demand":x["demand"],"covered":x["demand"]-x["uncovered"],
                         "uncovered":x["uncovered"],"coverage":round(100*(x["demand"]-x["uncovered"])/x["demand"],2)})
    by_origin=[]
    for k in sorted({x["origin"] for x in rows}):
        sub=[x for x in rows if x["origin"]==k]
        demand=sum(x["demand"] for x in sub);covered=sum(x["covered"] for x in sub)
        by_origin.append({"origin":k,"demand":demand,"covered":covered,"coverage":round(100*covered/demand,2)})
    return {"coverage":run["coverage"],"covered_slots":run["covered"],"uncovered_slots":run["uncovered"],
            "covered_appointment_hours":round(run["covered"]*minutes/60,2),"uncovered_appointment_hours":round(run["uncovered"]*minutes/60,2),
            "minimum_daily_origin_coverage":min(x["coverage"] for x in rows),
            "maximum_daily_origin_gap":round(max(max(x["coverage"] for x in rows if x["day"]==d)-min(x["coverage"] for x in rows if x["day"]==d) for d in (1,2,3)),2),
            "origins":by_origin,"daily_origins":rows}

def equity(req):
    report=optimize(req)
    ids=[a["id"] for a in report["selected_actions"]]
    normal=report["optimized"]
    fair=simulate(req,req.scenario,ids,equitable=True)
    a,b,c=(summarize(run,req.slot_minutes) for run in (report["baseline"],normal,fair))
    return {"city":req.city,"scenario":req.scenario,"slot_minutes":req.slot_minutes,"budget":req.budget,"cost":report["cost"],
            "baseline":a,"throughput":b,"equitable":c,"selected_actions":report["selected_actions"],
            "additional_appointment_hours":round((fair["covered"]-report["baseline"]["covered"])*req.slot_minutes/60,2),
            "throughput_preserved":normal["covered"]==fair["covered"],
            "policy":"Daily max-min origin coverage at fixed maximum throughput, then minimum fictional transfer cost. Same intervention portfolio.",
            "scope":"Fairness across fictional hospital origins only; no demographic or clinical fairness claim.",
            "hours_limitation":"Appointment-hours are modeled slots multiplied by assumed duration, not measured patient-hours or waiting time.",
            "controls":[{"control":"Budget constraint","status":"model_check_passed" if report["cost"]<=req.budget else "failed"},
                        {"control":"Maximum throughput preserved","status":"model_check_passed" if normal["covered"]==fair["covered"] else "failed"},
                        {"control":"Real provider capacity and agreements","status":"external_verification_required"},
                        {"control":"Clinical suitability and equitable access","status":"external_verification_required"},
                        {"control":"Privacy, legal and procurement approval","status":"external_verification_required"}]}

class AggregateRow(BaseModel):
    model_config=ConfigDict(extra="forbid")
    day:date
    requested:int=Field(gt=0,le=1000000)
    covered:int=Field(ge=0,le=1000000)
    predicted_covered:int=Field(ge=0,le=1000000)
    @model_validator(mode="after")
    def validate_counts(self):
        if self.covered>self.requested or self.predicted_covered>self.requested:
            raise ValueError("Covered and predicted slots cannot exceed requested slots")
        return self

class ValidationRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    source:Literal["user_supplied_aggregate"]
    cutoff:date
    prediction_provenance:Literal["fixed_before_holdout","unverified"]
    rows:list[AggregateRow]=Field(min_length=6,max_length=366)
    @model_validator(mode="after")
    def split(self):
        days=[r.day for r in self.rows]
        if len(set(days))!=len(days):raise ValueError("One aggregate record per day")
        if sum(d<self.cutoff for d in days)<3 or sum(d>=self.cutoff for d in days)<3:
            raise ValueError("At least three earlier and three held-out days required")
        return self

def validate_aggregate(req):
    train=sorted((r for r in req.rows if r.day<req.cutoff),key=lambda r:r.day)
    test=sorted((r for r in req.rows if r.day>=req.cutoff),key=lambda r:r.day)
    naive=sum(r.covered for r in train)/sum(r.requested for r in train)
    rows=[]
    for r in test:
        actual=100*r.covered/r.requested
        predicted=100*r.predicted_covered/r.requested
        rows.append({"day":r.day.isoformat(),"observed_coverage":round(actual,4),"predicted_coverage":round(predicted,4),
                     "naive_coverage":round(100*naive,4),"model_error_pp":predicted-actual,"naive_error_pp":100*naive-actual})
    def metrics(key):
        errors=[r[key] for r in rows]
        return {"mae_pp":round(mean(abs(e) for e in errors),4),"rmse_pp":round(sqrt(mean(e*e for e in errors)),4),"bias_pp":round(mean(errors),4)}
    model=metrics("model_error_pp");baseline=metrics("naive_error_pp")
    return {"status":"user_supplied_evaluation","source":req.source,"prediction_provenance":req.prediction_provenance,
            "cutoff":req.cutoff.isoformat(),"training_days":len(train),"heldout_days":len(test),"model":model,"naive":baseline,
            "mae_improvement_pp":round(baseline["mae_pp"]-model["mae_pp"],4),"heldout":rows,
            "method":"Compare supplied predicted daily coverage to supplied observed daily coverage; naive baseline is demand-weighted mean coverage of earlier days. Errors are percentage points, equally weighted by day.",
            "limitation":"Source authenticity, prediction timing, representativeness and external clinical validity are not independently verified. No model calibration is performed; no real data are bundled. Do not upload identifiers."}
