# Himweft

*Formerly BackupProof AI. The original repository and public deployment URLs remain valid during the brand transition.*
**Winter resilience intelligence for Indian hospital operations**  
Winter Hacks 2026 · AWS Strands SDK prototype; cloud deployment optional

> **Redundancy without independence is an illusion of safety.**

Winter fog, pollution and seasonal demand can disrupt outpatient service delivery. Two apparently independent backup providers may share a staff pool or transportation resource. Himweft helps a hospital operations planner identify shared dependencies, compare contingency plans and allocate a limited preparedness budget before a disruption.

[![Himweft verification](https://github.com/rishi-2005-code/Himweft-AI/actions/workflows/verification.yml/badge.svg?branch=main)](https://github.com/rishi-2005-code/Himweft-AI/actions/workflows/verification.yml)

## AWS Winter Hacks 2026 — submission documents

- [Short project write-up](docs/hackathon_submission.md) · [AI usage and originality disclosure](docs/ai_use_disclosure.md) · [Third-party credits and source terms](docs/third_party_attribution.md) · [Dependency inventory](docs/dependency_inventory.csv)
- [Verified application release CI](https://github.com/rishi-2005-code/Himweft-AI/actions/runs/50387743679) — 322 backend tests passed plus frontend, Chromium and security audit; Vercel reports successful deployment for application commit `7f0e383650fa1051b144122064c50dc35a63d244`. External production smoke testing remains separate.
- [Judge demo](https://backup-proof-ai.vercel.app/?demo=lucknow#judge-demo) · [Hospital operations twin](https://backup-proof-ai.vercel.app/#hospital-operations) · [Science Centre](https://backup-proof-ai.vercel.app/#science-centre).
- Official narrated video is 2:55.25; public/unlisted YouTube URL to be added after upload. The browser WebM below is supplementary.

AWS Strands executes five specialist tools; optional local model-driven Strands, DynamoDB Local and SAM/Lambda integrations are separate, not deployed AWS cloud resources. OpenAI ChatGPT assisted extensively with code, tests, research, documentation and demo production (synthesized voice-over). All modeled outcomes remain fictional; published aggregate data are evaluated separately. See the source register for attribution and unresolved permissions.

## Live screenshots and demo video

**[Launch the public dashboard](https://backup-proof-ai.vercel.app/?demo=lucknow#judge-demo)** — React frontend + hosted Python API, no local setup or AWS purchase required.

**[Download the recorded walkthrough and screenshots from the verified premium release](https://github.com/rishi-2005-code/Himweft-AI/actions/runs/50124062445/artifacts/17148747102)** (GitHub login may be required; contains the actual captioned WebM recording and screenshots, not generated mockups).

The main-branch verification pipeline publishes the current screenshots and WebM to the dedicated [judge-media branch](https://github.com/rishi-2005-code/Himweft-AI/tree/judge-media) **after the required backend, frontend and browser checks succeed**. The following embeds become available after the first successful media publishing job; until then use the verified artifact above.

| Shared-Fate X-Ray | Explainable Pareto frontier |
| --- | --- |
| ![Actual X-Ray screenshot](https://raw.githubusercontent.com/rishi-2005-code/Himweft-AI/judge-media/screenshots/shared-fate.png) | ![Actual Pareto screenshot](https://raw.githubusercontent.com/rishi-2005-code/Himweft-AI/judge-media/screenshots/pareto.png) |
| **Live scenario copilot** | **Red vs Blue War Room** |
| ![Actual what-if chat screenshot](https://raw.githubusercontent.com/rishi-2005-code/Himweft-AI/judge-media/screenshots/what-if.png) | ![Actual War Room screenshot](https://raw.githubusercontent.com/rishi-2005-code/Himweft-AI/judge-media/screenshots/war-room.png) |

[▶ Watch or download the current captioned demo (WebM)](https://raw.githubusercontent.com/rishi-2005-code/Himweft-AI/judge-media/demo.webm). GitHub README embeds images but does not reliably play repository-hosted video inline; the link opens the actual video file. Media is recorded from the tested hosted-mode build on loopback, not independently captured from the external production URL.

## Baseline benchmark and live what-if copilot

The same 72-hour scenario, eligible actions, budget and lead-time constraint are used for a capacity-first heuristic, marginal stressed-gain-per-rupee greedy heuristic, and exact CP-SAT selection. The API returns all three portfolios, feasible count and percentage-point differences. Ties are reported. The comparison measures modeled solution quality rather than algorithm runtime or measured clinical benefit.

Open Judge demo → What-if planning copilot, initialize, enter `budget 1.2 lakh`, approve the proposed change, and inspect the actual solver response and trace. This free hosted interface is a bounded deterministic tool orchestrator, not LLM inference. Optional genuine local Strands model-driven agents remain separate.

**Data grounding:** the NHS [2024–25 outpatient summary](https://digital.nhs.uk/data-and-information/publications/statistical/hospital-outpatient-activity/2024-25/summary-reports) reports did-not-attend proportions of 6.2% (2019–20), 5.9% (2023–24) and 5.6% (2024–25). A selectable sensitivity applies these external rates to expected attendance demand and attended covered/uncovered slots; reserved capacity is unchanged. These England statistics are not Indian facility calibration. The CAG evidence module and blank input calibration register support further site-specific work.

## Source-aware planning and uncertainty

Open **Guided crisis demo → Load IPHS reference OPD scenario** for an explicitly hypothetical consultation-only scenario anchored to [IPHS 2022 SDH/DH, printed p. 50](https://nhm.gov.in/images/pdf/guidelines/iphs/iphs-revised-guidlines-2022/01-SDH_DH_IPHS_Guidelines-2022.pdf#page=80). The published workload norms are 75 outpatients/day for a medical officer and 60/day for a general medicine specialist; the mapping to available slots is a planning assumption, not a measurement. Staffing, contracts, demand, weather and prices remain hypothetical.

Expand **Evidence-based input calibration and uncertainty** to enter reference values and ranges for every provider/service slot count and intervention cost, capacity increment and lead time. Record source and observation period for non-assumed inputs; the server checks references against the submitted plan. The fixed selected portfolio is evaluated at reference, conservative and favorable corners; infeasible cases are withheld rather than pretending an over-budget plan can run. This is scenario sensitivity, not a probabilistic confidence interval, robust optimum, or independently calibrated hospital outcome.

[Actual verified benchmark/copilot recording and screenshots](https://github.com/rishi-2005-code/Himweft-AI/actions/runs/50125452093/artifacts/17148148487) — browser-recorded release artifact; GitHub sign-in may be needed. 

## Scientific Evidence Centre

Open the **Evidence & reports → Scientific Evidence Centre** workspace. It compares fixed-holdout attendance models, measures 80% nominal interval coverage, reports drift and matched-window environmental ablations, and verifies a bounded robust fictional portfolio against exhaustive objective ordering. A local cached report is explicitly dated and never represented as live. CI publishes actual source status, model metrics, 100-client loopback health testing, and dependency audit reports. No external hospital validation, causal environmental effect, or production SLA is claimed. [Reproduction and limitations](docs/science_centre.md).

## Empirical validation laboratory

**50 consecutive monthly SMIMER observations (Jan 2021–Feb 2025)** supplement the preserved original 36-month benchmark. 2021 is pandemic context; 2022–23 is fixed training; 2024 and Jan–Feb 2025 are separate holdouts. Optional historical ERA5 temperature retrieval compares lagged-temperature AR against three baselines without inventing missing weather. Scores are visits/month; no causal or north-India transfer claim. The controlled pilot evaluator supports hospital-authorized paired intervention/comparison records, prospective protocol, whole-week observation windows and difference-in-differences, but **no actual independently validated pilot or measured intervention improvement exists yet**. [Full method, acceptance criteria and limits](docs/empirical_validation.md). The actual source-status and evaluation JSON is published by the backend verification job.

## Winter impact intelligence

[Open Winter Impact Intelligence](https://backup-proof-ai.vercel.app/#winter-impact) (requires this revision to be deployed). Primary dataset: **36 real monthly records of SMIMER Surat, Gujarat, India, January 2022–December 2024**, sourced from official [overall OPD](https://www.suratmunicipal.gov.in/smimer/Hospital/SHOverallStatistics) and [department OPD](https://www.suratmunicipal.gov.in/smimer/Hospital/SHOPDStatistics) tables. Total hospital and T.B. & Chest new/old outpatient attendance drive the seasonal comparison and chronological forecasts (24 training months, 12 held-out months). The US influenza benchmark remains an independent supplementary research endpoint, not the primary UI or an Indian calibration source. The Indian data represent visits, not diagnosis-specific cold-related disease, unmet demand or measured intervention benefit. Historical severity, fog mobility and compound winter CP-SAT remain explicitly modeled. [Methodology](docs/winter_impact.md).

### Northern India OPD evidence and visual identity

The Winter Impact workspace includes **12 monthly Chest Clinic totals from DDU Hospital, Delhi (2024; 17,802 visits)** and **six hospital-published daily-average observations from Career Institute, Lucknow**. Their units are deliberately separate and gaps are never filled. SMIMER remains the chronological forecast cohort; the northern datasets are descriptive, not causal or intervention validation. [Sources and limitations](docs/north_india_opd.md).

The dashboard uses a warm editorial visual system: aubergine ink, parchment text, muted olive and copper/rust accents, serif headings and preserved semantic danger/success states. It replaces the earlier navy/cyan styling.

### Editorial typography

The warm visual system now includes a print-inspired, system-native type hierarchy: Baskerville/Palatino for headings, Trebuchet/Candara for readable controls and prose, and Menlo/Consolas for numerical metrics and evidence identifiers. The stylesheet is loaded last for consistent treatment across workspaces. Local system availability determines the exact fallback face; no external font CDN, new package or paid service is required. Browser checks verify computed font stacks and desktop/mobile overflow.

## Two hero features

- **Shared-Fate X-Ray** — expose when redundant providers depend on the same resource.
- **Winter Crisis War Room** — attack the original plan, compare robust alternatives, inspect trade-offs and secondary overloads.

**Who uses this?** A fictional district hospital operations administrator preparing for a 72-hour winter disruption. Load the Lucknow plan, verify shared resources, adjust the outage, choose an affordable portfolio, review residual risks and export evidence for human approval.

**[Open pre-loaded Lucknow judge demo](https://backup-proof-ai.vercel.app/?demo=lucknow#judge-demo)** (auto-load requires the upgraded revision to be deployed).

[Three-minute demo script](docs/judge_pitch.md) · [CI browser evidence and screenshots](https://github.com/rishi-2005-code/Himweft-AI/actions/workflows/verification.yml) · [Judge proof guide](docs/judge_proof.md).

**New advanced judge reference:** 33.42% → 83.74% modeled stressed coverage (+50.32 pp) in the observed Chromium run of the fixed 72-hour shared-corridor exercise, at ₹160,000 preparation spend. This is distinct from the older tabletop example below.

**One-command demo:** `make demo` (Python 3.12 and Node). See [AWS deployment runbook](docs/aws_hosted.md) for optional actual cloud deployment; not yet deployed. CI captures the captioned video and screenshots in `advanced-browser-evidence/judge-recording/` after successful browser checks on pull requests or manual runs. No video is claimed until the artifact exists.

## Premium judge experience

[Final pitch, Q&A and release checklist](docs/final_judge_release.md). Explore the command centre, synchronized historical charts, cascade playback, interactive Pareto inspector and guided judge path. All graphical values come from the solver or returned datasets; published input, model output and planning assumptions are distinguished. External feedback is still pending. No paid AWS deployment.

## Try the full application

**[🚀 Open Himweft — live Vercel dashboard](https://backup-proof-ai.vercel.app/)**

Public judge access: no username or password required. The hosted React dashboard and Python API run independently of the presenter's MacBook, within Vercel Hobby usage limits. The presenter confirmed the dashboard opens on 17 December 2026; complete external API and laptop-off smoke testing remains a separate verification step.

The hosted edition supports deterministic simulations, optimization, environmental and geographic data retrieval, historical scenario evaluation, the fictional sample PDF and session-only archive. Monitoring refreshes on request; live Ollama/Strands inference and continuous background monitoring remain in the local edition. No patient records or paid AWS resources are required.

See [Judge access guide](docs/judge_access.md), [hosted workspace](docs/hosted_workspace.md) or [local setup](docs/full_site.md). If the hosted service is temporarily unavailable, use the [portable static demonstration](https://rishi-2005-code.github.io/BackupProof-AI/) (subject to Pages deployment availability). The portable demonstration is not the full live backend.

## Guided advanced demonstration

The main branch includes a single workflow: load a fictional hospital plan, inspect shared resource dependencies, simulate 72-hour winter disruptions, optimize within budget, compare stressed outcomes, and export a report. Review text-based PDF relationships before adding them to an editable planning model. Environmental forecast inputs remain uncalibrated operational assumptions.

See [advanced setup, evidence boundaries and cloud staging notes](docs/advanced_upgrade.md). A portable read-only HTML demo can be generated with python -m scripts.build_judge_demo; verified workflow artifacts and browser screenshots are available from the [GitHub Actions workflow](https://github.com/rishi-2005-code/Himweft-AI/actions/workflows/verification.yml) when its checks pass. The advanced integration passed 133 backend tests, frontend compilation and Chromium checks before merging; the 119 backend and 24 QA results below describe the earlier local baseline.

**Free judge-site hosting:** see [GitHub Pages publishing instructions](docs/judge_site.md). No AWS account or paid AWS resources are required. The static site is a precomputed, synthetic demonstration, not the full live backend. For the full hosted dashboard, use [Vercel](https://backup-proof-ai.vercel.app/); for live local Strands inference, follow [local setup](docs/full_site.md).

## Also included — supporting intelligence

- Shared-Fate X-Ray: graph-based inspection of common dependencies and overlapping commitments.
- Independence Score and 72-hour winter simulation: compare nominal and improved service capacity.
- Monte Carlo and sensitivity analysis: explore uncertainty and the consequences of changing assumptions.
- OR-Tools CP-SAT: optimize modeled covered slots subject to budget and lead-time constraints.
- AWS Strands Agents: genuine local model tool calls; numerical outputs come from the computational tools, not generated guesses.
- Winter Crisis War Room: Red Team challenges the plan; Blue Team evaluates robust defenses under four stress conditions.
- Patient Impact Intelligence: modeled appointment-capacity and cost metrics, not clinical outcomes.
- PDF-to-graph: extract explicit dependencies from text-based plans, review evidence by page and export approved relationships.
- DynamoDB Local: save and retrieve synthetic assessments; historical winter evidence and executive PDF reports support the demonstration.

## Earlier tabletop demonstration result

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

Vercel Hobby configuration and a request-based public FastAPI application are provided in app.py and vercel.json. See [hosted workspace](docs/hosted_workspace.md). [Open the deployed dashboard](https://backup-proof-ai.vercel.app/). Local live Strands and continuously running monitor remain available in the Mac edition; the hosted version runs actual deterministic tools without requiring the Mac.


## Predictive alert intelligence

Step 54 adds severity-classified future operating-hour risk windows, lead times, actionable preparedness guidance, stale-data safeguards and browser-local alert transition history for all four cities. See [alert policy and limitations](docs/predictive_alerts.md). No external notifications or paid AWS services are enabled.


## Specialist assurance workflow

Step 55 adds a hosted five-specialist AWS Strands SDK direct-tool review with solver evidence, execution provenance, human approval gate and JSON export. It is deterministic, not hosted LLM inference. See [specialist review](docs/specialist_review.md).


## Regional hospital network

Step 56 adds fictional three-hospital shared-resource cascades, bounded appointment redistribution, robust regional portfolio selection and separate public geographic context for four cities. See [regional network methodology](docs/regional_network.md). No real referrals or validated hospital capacities.


## Release verification

Step 57 adds production-mode React/ASGI integration checks and a manually triggered public production smoke test. See [release validation](docs/release_validation.md). External forecast availability is reported separately; no test results are invented.


## Workspace navigation

The dashboard uses six grouped workspaces with dedicated module views, deep-link-compatible hash navigation and browser Back/Forward support. Only the active module mounts, so unrelated tools do not poll the backend. Unsaved in-memory scenario inputs reset when leaving a module; existing download and archive functions are preserved. Browser-local predictive alert history persists.


## Equity and operational assurance

The Validation & equity workspace compares fixed-throughput max-min allocation, modeled appointment-hours and control evidence; evaluates supplied aggregate historical outcomes on a held-out period against an earlier-coverage baseline; and provides a consent-based administrator feedback export. No real hospital outcome data or completed external reviews are bundled. See [assurance methodology](docs/assurance.md).


## Judge-ready evidence and reliability

The historical datasets workspace includes an event-anchored counterfactual for the official IMD bulletin of 6 January 2025 ([source](https://internal.imd.gov.in/press_release/20250106_pr_3530.pdf), page 1), using fixed interventions and explicit 1/4/8-hour duration assumptions, not measured hospital outcomes. The War Room offers a separate optional overload model; the advanced Blue Team shows intervention-removal explanations and cost/coverage/lead-time Pareto portfolios.

[Focused judge demo](https://backup-proof-ai.vercel.app/#judge-demo) runs the real solver. Independent public inpatient occupancy evidence, bounded CI reliability testing, and optional genuine local adaptive Strands review are described in [reliability and evidence](docs/reliability_and_evidence.md). See [three-minute pitch and reviewer invitation](docs/judge_pitch.md). No hospital outcome calibration or completed interviews claimed.


### Forecast acceptance and reproducibility

The Scientific Evidence Centre includes training-only expanding-origin model selection, leakage sentinels, environmental extreme subsets, finite-sample interval checks, missing-source sensitivity, model cards and an offline-verifiable research ZIP. See [the protocol](docs/forecast_assurance.md). These are retrospective research results, not operational or clinical validation.


### User and administrator perspectives

Open **Overview → User & admin perspectives** to see a shared fictional 72-hour scenario in patient/caregiver and hospital operations views. Both use the same existing patient-impact endpoint. Administrators can explore simulated budget and preparation constraints, inspect interventions and export a local demo review. The switch is not authentication or real authorization; no patient records, booking, dispatch, spending or operational action occurs. Existing backend access controls remain unchanged.


Additional real-world validation is available in Scientific Evidence Centre → Additional real-world validation. It evaluates the unchanged frozen models on 15 additional chest and 16 additional overall OPD months, explicitly reports poorer total OPD calibration, and separates other hospitals' descriptive workload from validation. See [protocol](docs/additional_temporal_validation.md).


### Hospital operations twin

Explore the discrete-event hospital exercise, time-dependent supply depletion, scheduled interventions, staffing, queues and separate observed inpatient evidence under Resilience planning → Hospital operations twin. [Protocol and limitations](docs/hospital_operations.md). This is a research-only fictional operations simulation; the new public inpatient benchmark is aggregate and not operational validation.
