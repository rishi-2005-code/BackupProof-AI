# Advanced winter resilience branch

This branch adds an editable dependency DAG, hourly resource failure propagation, capacity-constrained network flow, CP-SAT selection of pre-evaluated feasible intervention portfolios, a Pareto frontier and per-action removal counterfactuals. The guided demo supports explicit PDF-edge approval, 72-hour environmental forecasts, a sparse historical fog replay, two read-only Strands roles and PDF/JSON export. The original demonstration and its tests remain available.

## Local use

Use the existing runbook, then visit the dashboard and choose Start Winter Crisis Demonstration. The editable plan distinguishes resource, provider and service nodes. A provider's daily slots are shared across its eligible services, and operational priority breaks ties among maximum-throughput allocations. Resource edges are required dependencies; the minimum upstream availability is propagated in topological order. Capacity costs, lead times and forecast thresholds are assumptions.

Alternatively, with Docker Desktop and ports available, run docker compose up --build. Open http://127.0.0.1:5173. Initialize the ephemeral demo archive with docker compose exec backend python -m backend.engine.assessment_store. For optional agents, run Ollama on the host with qwen3:4b installed and accessible from Docker; do not expose its unauthenticated API to the internet. The Compose database is in memory and intentionally loses data on restart.

## Evidence and limitations

The forecast endpoint queries Open-Meteo and CAMS; missing weather or air-quality inputs are not measurements of safe conditions. The historical replay uses two IMD visibility observations (14 January 2024) and leaves other hours unknown. The default neutral rule for unknown values can be optimistic. This is not a hospital outcome backtest. No hospital OPD dataset or user interview has been obtained. The fictional plan is not a real facility. Operational service priorities are not patient-level triage.

## Cloud staging (not deployed or verified)

The full app is not suitable for anonymous public access. First create a private authenticated deployment, limit API requests and LLM usage, review data handling, and set an AWS budget alarm. A deployment approach is a private ECS/Fargate service behind an authenticated HTTPS load balancer or equivalent managed hosting; use a task role rather than long-lived access keys. Set VITE_API_BASE_URL to the actual API origin at frontend build time (or empty for same-origin proxy). Create a real DynamoDB table with workspace (string partition key) and assessment_id (string sort key), then set BACKUPPROOF_DYNAMODB_MODE=aws, BACKUPPROOF_DYNAMODB_TABLE, and AWS_REGION. Grant only the required table read/write permissions. For the advanced role agents only, BACKUPPROOF_BEDROCK_MODEL_ID enables a supported tool-capable Bedrock model via the task role. Bedrock and real DynamoDB are optional code paths, not verified services. The original agent workflows still require Ollama. Do not enable paid services or expose the archive publicly without a security review.

A separate existing SAM template provides the simulation Lambda; cloud deployment of that adapter is not the same as deployment of the full product. No resources are created by this branch.

## Video and validation checklist

Record a 2–3 minute guided demonstration showing the shared transport failure, capacity loss, feasible intervention choice, stress comparison and report export. Use the deterministic calculation if the optional LLM is slow and label it as such. Do not describe a recorded fallback as live model inference. For external validation, ask a hospital operations planner to review the dependency types, capacity units and intervention assumptions; record feedback only with permission. Use aggregate non-identifiable data if available. Document any empirical calibration and evaluate against a held-out disruption before claiming prediction accuracy.


## Regional context and alerts

The official Lucknow district directory identifies several actual facilities; these names are context only. The UP DGMH first total OPD table reports 219,789,312 attendances in 2024–25; this is statewide aggregate context, not a count for Lucknow or a calibration of our model. Enter confirmed coordinates in the plan for the regional exposure plot. Demo coordinates and providers are fictional. No route network or verified shared contracts have been sourced.

For a forecast-based planning alert, run python -m scripts.check_preparedness --city lucknow --threshold 70 (dry run). An authenticated scheduled ECS task or equivalent may invoke this command with --publish and BACKUPPROOF_ALERT_TOPIC_ARN after configuring IAM restricted to sns:Publish on that topic and confirming subscribers. EventBridge scheduling, SNS delivery and deduplication must be configured and tested in the AWS account; no messages are sent by default and no services have been provisioned.

The advanced role workflow streams actual role start/completion events over NDJSON, with a 330-second subprocess bound. It does not stream model private reasoning. The deterministic model is available without agent calls.


## Portable judge demo and AWS static hosting

Generate a self-contained HTML file: python -m scripts.build_judge_demo --output artifacts/index.html. The same file is uploaded by GitHub Actions as portable-judge-demo. Open the generated file directly in a browser without Docker or Ollama. It uses actual precomputed deterministic model output, not live inference. It contains an embedded default-budget PDF and an interactive portfolio selector.

Optional AWS hosting: infrastructure/judge-site.yaml creates a private S3 origin with a public read-only CloudFront distribution. This is a paid-resource template and has not been deployed. Review charges and configure billing alerts first. With your own authenticated AWS CLI and explicit approval to incur charges, deploy a uniquely named stack with aws cloudformation deploy --template-file infrastructure/judge-site.yaml --stack-name backupproof-judge-site, retrieve the Bucket and URL outputs using aws cloudformation describe-stacks, and upload the generated index.html to that bucket using aws s3 cp. Verify the returned HTTPS URL. The distribution exposes only the precomputed demo, not uploads, LLM calls or the full application. Empty the bucket before deleting the stack when no longer required. The full authenticated cloud product remains separate and unverified.
