# BackupProof AI

**Winter resilience intelligence for healthcare appointment continuity**  
Winter Hacks 2026 · Local AWS-powered prototype

> Redundancy without independence is an illusion of safety.

Winter fog, pollution and seasonal demand can disrupt outpatient service delivery. Two apparently independent backup providers may share a staff pool or transportation resource. BackupProof AI helps a hospital operations planner identify shared dependencies, compare contingency plans and allocate a limited preparedness budget before a disruption.

## Try the full application

**[Open BackupProof AI — full dashboard](https://powder-guestbook-filter-grow.trycloudflare.com/)**

**Judge access (public mode):**

| Login field | Value |
|---|---|
| Username | Not required |
| Password | Not required |

If a login dialog appears, the host is still running private mode and must switch to public mode, or provide temporary private demo credentials directly to the judges. See [Judge access guide](docs/judge_access.md).

Temporary HTTPS preview of the actual React dashboard and Python APIs, served from the developer's Mac using Cloudflare Quick Tunnel. Tunnel creation was observed on 17 December 2026; independent external end-to-end availability has not yet been verified. The address works only while the local services and tunnel are running, and may change after a restart.

The host can run the no-login public mode (`python -m scripts.serve_full_demo --public`) or the private mode (username `judge`, password supplied privately). Public mode provides the full dashboard with deterministic simulations, sample PDF extraction and session-only archive; guided live Strands review is rate limited; arbitrary uploads and shared database access are restricted. Never publish passwords in this repository. Use fictional planning inputs only; do not upload patient records. No AWS cloud resources are required.

If the temporary preview is offline, use the [portable static demonstration](https://rishi-2005-code.github.io/BackupProof-AI/) (subject to Pages deployment availability), or follow the [full local setup and sharing instructions](docs/full_site.md). The static demonstration is not the full live application.

## Guided advanced demonstration

The main branch includes a single workflow: load a fictional hospital plan, inspect shared resource dependencies, simulate 72-hour winter disruptions, optimize within budget, compare stressed outcomes, and export a report. Review text-based PDF relationships before adding them to an editable planning model. Environmental forecast inputs remain uncalibrated operational assumptions.

See [advanced setup, evidence boundaries and cloud staging notes](docs/advanced_upgrade.md). A portable read-only HTML demo can be generated with python -m scripts.build_judge_demo; verified workflow artifacts and browser screenshots are available from the [GitHub Actions workflow](https://github.com/rishi-2005-code/BackupProof-AI/actions/workflows/verification.yml) when its checks pass. The advanced integration passed 133 backend tests, frontend compilation and Chromium checks before merging; the 119 backend and 24 QA results below describe the earlier local baseline.

**Free judge-site hosting:** see [GitHub Pages publishing instructions](docs/judge_site.md). No AWS account or paid AWS resources are required. The static site is a precomputed, synthetic demonstration, not the full live backend. To share the entire interactive dashboard and actual local APIs without AWS charges, follow [the temporary authenticated full-stack preview instructions](docs/full_site.md).

## What makes it different

- Shared-Fate X-Ray: graph-based inspection of common dependencies and overlapping commitments.
- Independence Score and 72-hour winter simulation: compare nominal and improved service capacity.
- Monte Carlo and sensitivity analysis: explore uncertainty and the consequences of changing assumptions.
- OR-Tools CP-SAT: optimize modeled covered slots subject to budget and lead-time constraints.
- AWS Strands Agents: genuine local model tool calls; numerical outputs come from the computational tools, not generated guesses.
- Winter Crisis War Room: Red Team challenges the plan; Blue Team evaluates robust defenses under four stress conditions.
- Patient Impact Intelligence: modeled appointment-capacity and cost metrics, not clinical outcomes.
- PDF-to-graph: extract explicit dependencies from text-based plans, review evidence by page and export approved relationships.
- DynamoDB Local: save and retrieve synthetic assessments; historical winter evidence and executive PDF reports support the demonstration.

## Demonstration result

Example: synthetic Lucknow cold/fog scenario, 72 hours, INR 200,000 budget and 14 preparation days.

| Metric | Result |
|---|---:|
| Original coverage | 46.23% |
| Improved plan coverage | 73.97% |
| Nominal optimized coverage | 88.27% |
| Optimized expenditure | INR 160,000 |
| Unspent budget | INR 40,000 |
| Original worst-case coverage | 30.82% |
| Robust worst-case coverage | 59.79% |

These are simulation outputs, not measured hospital outcomes. Nominal and stressed scenarios are distinct. The optimizer's recommendations assume fictional costs and capacity estimates.

## Architecture

```mermaid
flowchart TD
    UI[React / TypeScript dashboard] --> API[FastAPI]
    API --> Engine[Graph, simulation and optimization engines]
    API --> Strands[AWS Strands Agents]
    Strands --> Ollama[Ollama / Qwen3 4B]
    Strands --> Engine
    API --> DB[(DynamoDB Local)]
    API --> PDF[PDF extraction / reporting]
    Client[HTTP test client] --> SAM[AWS SAM local API Gateway]
    SAM --> Lambda[Lambda Python 3.12 local container]
    Lambda --> Copy[Packaged simulation engine]
```

The Lambda/SAM endpoint is a separate local simulation adapter, not the hosting layer for the full React app. No Bedrock inference or AWS cloud deployment was performed. See [architecture](docs/architecture.md), [local runbook](docs/local_runbook.md) and [historical sources](docs/historical_evidence.md).

## Quick start (macOS Apple Silicon)

Prerequisites: Python 3.12, Node.js compatible with the lockfile/Vite, Git, Docker Desktop, Ollama, AWS SAM CLI and AWS CLI. Commands assume the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
(cd frontend && npm ci)
```

Start the local dependencies and both servers using the [runbook](docs/local_runbook.md). For the core dashboard, open http://127.0.0.1:5173. API docs: http://127.0.0.1:8080/docs. The agent and archive modules additionally need Ollama and DynamoDB Local. The separate SAM endpoint is on port 3001.

## Verification

Local run reported on 17 December 2026: **119 backend tests, 24 QA checks, zero failures and zero QA warnings**, including genuine single-agent and two-agent Chromium workflows. Largest JavaScript chunk: 487.06 KB. These are observed local results, not a CI badge or a promise that future runs will pass.

```bash
python -m pytest tests/ -q
(cd frontend && npm run build)
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python scripts/verify_local.py --live-agents
```

Start all local services before running full QA. Omit `--live-agents` for shorter non-LLM verification. See [verification scope](docs/verification.md).

## Demo walkthrough

1. Select a winter scenario and compare baseline vs improved coverage.
2. Inspect shared provider dependencies and change the preparedness budget.
3. Run a quick stress test, then demonstrate the genuine Strands workflows and recorded computational tool outputs.
4. Upload the fictional [sample plan](data/sample_contingency_plan.pdf), review candidates and export JSON.
5. Save a synthetic assessment, retrieve the archive and download an executive PDF.

## Limitations and responsible use

This is a hackathon research prototype for fictional operational planning, not a medical device, clinical decision aid or production hospital system. Historical IMD and government AQI observations establish scenario relevance only; no hospital records calibrate demand, availability or outcome estimates. Extracted PDF candidates require human review and do not automatically modify the simulator. Local QA is not a penetration test, security certification or clinical validation. Do not upload identifiable patient records. Authentication, authorization, deployment security, real-world validation and public hosting require additional work.


### Live public workflow

The command centre shows actual connection checks, a clock, current environmental estimates refreshed every five minutes, and an explicit 72-hour forecast assessment. The advanced guided review invokes genuine local Strands tools with a global concurrency limit and two-minute request cooldown; stream heartbeats are transport signals, not agent progress. The scripted winter exercise remains selectable. Facility data and capacity outcomes are planning assumptions, not measured hospital operations. Public file uploads and shared database writes remain blocked. No paid AWS services are required.


## Autonomous forecast monitoring

The full preview starts a host-side forecast monitor automatically. See [Step 50 monitoring architecture and verification](docs/live_monitor.md). Current environmental model forecasts feed the reference-plan solver, with a live risk timeline, data freshness and threshold transition history. No paid AWS services are required.


## Regional geographic intelligence

Step 51 adds 15 sourced facilities across Lucknow, Delhi, Shimla and Mumbai, an optional OpenStreetMap basemap, real road-network comparisons through OSRM, alternative routes and a transparent geographic route-diversity index. See [data sources and limitations](docs/geographic_intelligence.md). All candidate backup relationships are hypothetical; no AWS purchase is needed.


## Historical environmental evidence

Step 52 adds on-demand 72-hour winter archives for all four cities, source-separated ERA5/archived visibility/CAMS inputs, missing-data coverage, CSV/JSON exports, published healthcare statistics and a gated reference-plan replay. See [historical datasets and provenance](docs/historical_datasets.md). No paid AWS services.


## Scientific robustness laboratory

Step 53 evaluates 2024-selected fixed preparedness strategies on held-out 2025–26 environmental windows. Seeded scenario perturbations and explicit sensitivity cases quantify modeled robustness; incomplete data are excluded. See [methodology](docs/scientific_evaluation.md). This is not empirical hospital validation.


## Independent hosted workspace

Vercel Hobby configuration and a request-based public FastAPI application are provided in app.py and vercel.json. See [hosted workspace](docs/hosted_workspace.md). A verified hosted URL will be listed after deployment. Local live Strands and continuously running monitor remain available in the Mac edition; the hosted version runs actual deterministic tools without requiring the Mac.
