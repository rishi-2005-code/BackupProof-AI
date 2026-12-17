"""Create a portable, read-only offline judge demo from the actual model."""
from pathlib import Path
import json
import base64
from fastapi.testclient import TestClient
from backend.main import app
from backend.engine.advanced import Assessment, Failure, demo_plan, demo_signals, assess

ROOT=Path(__file__).resolve().parents[1]
def build(output):
    body=Assessment(plan=demo_plan(),signals=demo_signals(),failures=[Failure(resource="road",start=8,end=12)])
    result=assess(body)
    pdf=TestClient(app).post("/api/advanced/report",json=body.model_dump(mode="json"))
    pdf.raise_for_status()
    payload={"input":body.model_dump(mode="json"),"result":result,
             "pdf":base64.b64encode(pdf.content).decode("ascii")}
    template=(ROOT/"scripts/judge_demo_template.html").read_text()
    data=json.dumps(payload,ensure_ascii=True,allow_nan=False).replace("<",r"\u003c")
    target=Path(output)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(template.replace("__DEMO_PAYLOAD__",data))
    return target

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--output",default=str(ROOT/"frontend/public/judge-demo.html"))
    args=p.parse_args()
    print("Generated offline judge demo:",build(args.output))
