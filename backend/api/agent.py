import json
import subprocess
import sys
from pathlib import Path
from threading import Lock
from typing import Literal
from fastapi import APIRouter, HTTPException, Query

router = APIRouter()
ROOT = Path(__file__).resolve().parents[2]
LOCK = Lock()
Scenario = Literal["cold_fog", "air_pollution", "mountain_winter", "festive"]


def execute_local_agent(scenario, budget_inr, prep_days):
    command = [sys.executable, "-m", "backend.agents.resilience_agent",
               "--scenario", scenario, "--budget", str(budget_inr),
               "--prep-days", str(prep_days)]
    process = subprocess.run(command, cwd=ROOT, capture_output=True,
                             text=True, check=True, timeout=180)
    return json.loads(process.stdout.strip().splitlines()[-1])


@router.post("/api/agent/assess")
def assess(scenario: Scenario = "cold_fog",
           budget_inr: int = Query(200000, ge=0, le=2000000),
           prep_days: int = Query(14, ge=0, le=90)):
    if not LOCK.acquire(blocking=False):
        raise HTTPException(429, "An agent assessment is already running")
    try:
        return execute_local_agent(scenario, budget_inr, prep_days)
    except subprocess.TimeoutExpired:
        raise HTTPException(504, "Local agent timed out; no verified result")
    except (subprocess.CalledProcessError, ValueError, IndexError, OSError):
        raise HTTPException(503, "Local agent failed or did not complete both tools. Check Ollama and the CLI smoke test.")
    finally:
        LOCK.release()
