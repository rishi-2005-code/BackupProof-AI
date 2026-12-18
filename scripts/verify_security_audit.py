"""Collect dependency audit findings separately from existing regression gates."""
import json,subprocess,sys
from pathlib import Path
OUT=Path("artifacts/security");OUT.mkdir(parents=True,exist_ok=True)
def run(name,cmd,cwd=None):
    try:
        p=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True,timeout=240)
        (OUT/(name+".stderr.txt")).write_text(p.stderr)
        try:
            payload=json.loads(p.stdout)
            (OUT/(name+".json")).write_text(json.dumps(payload,indent=2))
            if name=="npm":
                status="findings" if payload.get("metadata",{}).get("vulnerabilities",{}).get("total",0)>0 else "no_findings_reported" if "metadata" in payload else "unavailable"
            else:
                deps=payload.get("dependencies") if isinstance(payload,dict) else payload
                status=("findings" if any(d.get("vulns") for d in deps) else "no_findings_reported") if isinstance(deps,list) else "unavailable"
                if status=="no_findings_reported" and p.returncode!=0:status="unavailable"
            if name=="npm" and p.returncode!=0 and status!="findings":status="unavailable"
        except (ValueError,AttributeError,TypeError):
            status="unavailable"
            (OUT/(name+".stdout.txt")).write_text(p.stdout)
        return {"status":status,"exit_code":p.returncode}
    except (OSError,subprocess.TimeoutExpired) as exc:return {"status":"unavailable","reason":str(exc)}
def main():
    npm=run("npm",["npm","audit","--json"],cwd="frontend")
    try:
        p=subprocess.run([sys.executable,"-m","pip","install","pip-audit"],capture_output=True,text=True,timeout=120)
        py=run("python",[sys.executable,"-m","pip_audit","-r","requirements.txt","--format","json","--no-deps","--disable-pip"]) if p.returncode==0 else {"status":"unavailable","reason":"pip-audit installation failed"}
    except (OSError,subprocess.TimeoutExpired):py={"status":"unavailable","reason":"pip-audit installation unavailable"}
    summary={"npm":npm,"python":py,"limitation":"Known dependency advisory scan only; findings must be triaged and unavailable is not clean. Does not prove application security."}
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2))
    print("SECURITY AUDIT",json.dumps(summary),flush=True)
    # Findings are published, not disguised as a clean security check.
if __name__=="__main__":main()
