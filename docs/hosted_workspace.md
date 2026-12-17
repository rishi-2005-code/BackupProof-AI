# Independent judge hosting (Vercel Hobby)

**Public dashboard: [https://backup-proof-ai.vercel.app/](https://backup-proof-ai.vercel.app/)**

The presenter confirmed the dashboard opens on 17 December 2026. Complete independent smoke tests are still required.

Root app.py is a public FastAPI application with an allowlist of existing deterministic endpoints. Vercel builds the full React dashboard using VITE_PUBLIC_DEMO and VITE_HOSTED_DEMO; the same origin serves the API. No AWS resources, payment setup, secrets, local Ollama, DynamoDB, or SAM are required. Intended for non-commercial educational demonstration within Hobby limits. Keep local scripts intact.

Hosted monitoring is request driven and instance-local, with five-minute refresh targets while visitors poll; no continuous worker or persistent alert history is guaranteed. Scientific evaluation retrieves all three windows within the same invocation. Unavailable external data is not invented. Local Strands execution, uploads and shared storage are excluded; the local Mac version continues to support them. Hosted PDF export and sample ingestion use the actual deterministic tools. Public limits are per instance, not a production DDoS guarantee. No patient records.

Deployment must be verified before sharing. Inspect build logs and test the public root, /api/health, /api/advanced/demo, actual assessment and PDF, geographic and archive endpoints. Test in a private browser window with Mac server off. If free quotas are exhausted, availability may be restricted; do not upgrade plans. GitHub Pages portable fallback remains separate.

## Static build isolation

The production traceback reported `RuntimeError: StaticFiles directory '/var/task/public' does not exist.` The deployment now uses two explicit builders: a standalone React static build in root `dist/`, served by Vercel's filesystem/CDN routes, and an independent Python function for `/api/*` and API documentation. The React build is validated and copied by `scripts/stage_hosted_frontend.cjs`. The Python app no longer redirects or mounts a missing static directory. Existing local server scripts are unaffected. Production smoke testing remains required; the explicit `builds`/`routes` configuration intentionally overrides framework autodetection.


The hosted Red Team challenge includes the five-specialist direct Strands SDK tool review. It does not call an LLM. See [specialist review](specialist_review.md).
