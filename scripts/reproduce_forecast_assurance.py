"""Build and reproduce the versioned forecast research package offline."""
import json
import sys
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile,ZIP_DEFLATED
from backend.engine.empirical_validation import DATA
from backend.engine.forecast_assurance import build_assurance

def encoded(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2).encode()

def write_package(report,path):
    assurance=report["forecast_assurance"]
    environment=report["environment"]
    weather=environment["temperature"].get("monthly_values") if environment["temperature"]["status"]=="available" else None
    air=environment["pollution"].get("monthly_values") if environment["pollution"]["status"]=="available" else None
    files={"attendance.csv":DATA.read_bytes(),"environment.json":encoded(environment),
           "inputs.json":encoded({"weather":weather,"air":air}),
           "forecast-assurance.json":encoded(assurance),"model-card.json":encoded(assurance["model_card"]),
           "protocol.json":encoded(assurance["policy"]),
           "requirements.txt":Path("requirements.txt").read_bytes()}
    manifest={"release_sha":report["release_sha"],"files":{k:sha256(v).hexdigest() for k,v in files.items()},
              "reproduction":"Check out release_sha; install requirements; python -m scripts.reproduce_forecast_assurance PATH",
              "scope":"Offline internal reproduction of archived inputs, not independent external review or raw weather-source reproduction."}
    files["manifest.json"]=encoded(manifest)
    path.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(path,"w",ZIP_DEFLATED) as z:
        for k,v in files.items():z.writestr(k,v)

def reproduce(path):
    with ZipFile(path) as z:
        manifest=json.loads(z.read("manifest.json"))
        files={k:z.read(k) for k in manifest["files"]}
        for k,v in files.items():
            if sha256(v).hexdigest()!=manifest["files"][k]:raise ValueError("Hash mismatch: "+k)
        inputs=json.loads(files["inputs.json"])
        actual=build_assurance(files["attendance.csv"],inputs["weather"],inputs["air"])
        if encoded(actual)!=files["forecast-assurance.json"]:raise ValueError("Reproduction mismatch")
        print("FORECAST PACKAGE VERIFIED",json.dumps({"release_sha":manifest["release_sha"],"files":len(files),"dataset_sha256":actual["dataset_sha256"]}))

if __name__=="__main__":
    reproduce(Path(sys.argv[1]))
