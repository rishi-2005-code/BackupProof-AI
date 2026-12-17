"""Invoke the staged Lambda locally and compare against the application engine."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.engine.simulation import simulate_winter


def main():
    env = dict(os.environ)
    for key in ('AWS_PROFILE', 'AWS_DEFAULT_PROFILE', 'AWS_SESSION_TOKEN', 'AWS_SECURITY_TOKEN'):
        env.pop(key, None)
    env.update(AWS_ACCESS_KEY_ID='localdemo', AWS_SECRET_ACCESS_KEY='localdemo',
               AWS_DEFAULT_REGION='us-east-1', AWS_REGION='us-east-1',
               AWS_EC2_METADATA_DISABLED='true', SAM_CLI_TELEMETRY='0')
    base = ROOT / 'infrastructure/serverless'
    # No deploy, no actual AWS service invocation. SAM may download a public runtime image.
    cmd = ['sam', 'local', 'invoke', 'WinterSimulationFunction', '--template', str(base/'template.yaml'),
           '--event', str(base/'event.json'), '--region', 'us-east-1']
    print('Invoking local Lambda through SAM and Docker...', flush=True)
    try:
        run = subprocess.run(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        sys.exit('Local invocation timed out. Inspect Docker/SAM output; no cloud deployment was attempted.')
    print(run.stdout, flush=True)
    if run.returncode:
        sys.exit(run.returncode)
    candidates = []
    for line in run.stdout.splitlines():
        try:
            obj = json.loads(line)
            if isinstance(obj, dict) and 'statusCode' in obj:
                candidates.append(obj)
        except ValueError:
            pass
    if not candidates:
        try:
            obj = json.loads(run.stdout)
            if isinstance(obj, dict) and 'statusCode' in obj:
                candidates.append(obj)
        except ValueError:
            pass
    if not candidates:
        sys.exit('No Lambda proxy response found; inspect output above.')
    reply = candidates[-1]
    if reply['statusCode'] != 200:
        sys.exit('Lambda returned an error.')
    payload = json.loads(reply['body'])
    expected = simulate_winter('cold_fog')
    if (payload.get('summary') != expected['summary'] or payload.get('duration_hours') != 72
            or payload.get('data_type') != 'synthetic' or payload.get('scenario') != 'cold_fog'):
        sys.exit('Lambda output differs from application simulation.')
    print('PASS: AWS SAM local Lambda execution and simulation parity verified.', flush=True)

if __name__ == '__main__':
    main()
