"""Run the actual observed attendance benchmark and optionally retrieve real historical archive data."""
from pathlib import Path
import json
from backend.engine.empirical_validation import retrieve

def main():
    result=retrieve(True)
    out=Path("artifacts/empirical-validation.json")
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print("EMPIRICAL SOURCE STATUS",json.dumps({k:result.get(k) for k in ("observed_months","training_months","primary_holdout_months","fresh_holdout_months","weather_status","weather_error","weather_provenance")},ensure_ascii=False),flush=True)
    for target in ("chest","total"):
        series=result[target]
        print("EMPIRICAL METRICS",target,json.dumps({k:series[k] for k in ("primary_metrics","fresh_metrics","primary_best_mae","cold_association_visits_per_day_per_10c","weather_mae_gain_vs_seasonal_ar","weather_beats_all_baselines")}),flush=True)
    # Remote archive availability is reported rather than conflated with deterministic regression tests.
    # When unavailable, no temperature model or coefficient is produced; the actual OPD benchmark remains usable.

if __name__=="__main__":main()
