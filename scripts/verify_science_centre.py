"""Run real-source scientific evidence evaluation in CI, not a synthetic benchmark."""
import json
from pathlib import Path
import os
from backend.engine.science_lab import report
from backend.engine.robust_lab import robust
def main():
    r=report(True)
    r["release_sha"]=os.getenv("GITHUB_SHA","local_untracked")
    r["robust"]=robust()
    p=Path("artifacts/science-centre.json");p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(r,indent=2),encoding="utf-8")
    print("SCIENCE SOURCE STATUS",json.dumps({k:{a:v for a,v in x.items() if a!="monthly_values"} for k,x in r["environment"].items()}))
    for k,s in r["outcomes"].items():
        print("SCIENCE METRICS",k,json.dumps({a:s[a] for a in ("primary","fresh","drift","paired_error_difference","ablation")}))
        print("SCIENCE COVERAGE",k,json.dumps({a:v for a,v in s["uncertainty"].items() if a!="intervals"}))
    from scripts.reproduce_forecast_assurance import write_package
    write_package(r,Path("artifacts/forecast-assurance-package.zip"))
    for k,s in r["forecast_assurance"]["outcomes"].items():
        print("FORECAST ASSURANCE",k,json.dumps({"selection":{a:v for a,v in s["selection"].items() if a not in ("folds","heldout")},"intervals":[{a:v for a,v in b.items() if a!="rows"} for b in s["intervals"]],"extremes":s["extremes"],"missing_sensitivity":s["missing_sensitivity"]}))
    print("ROBUST",json.dumps({k:r["robust"][k] for k in ("selected","reference_only","no_action","enumeration_agrees")}))
if __name__=="__main__":main()
