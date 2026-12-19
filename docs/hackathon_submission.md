# Himweft — Winter hospital resilience intelligence

AWS Winter Hacks 2026 | Short project write-up

**Redundancy without independence is an illusion of safety.**

## Problem and solution
Winter fog, cold and pollution can interrupt travel, staffing and essential hospital services. Backups may share a road, power source or staff pool. Himweft helps an operations planner expose such common failure points and compare preparedness options over 72 hours. Shared-Fate X-Ray uses a dependency graph, minimum upstream availability, constrained network flow and overload propagation. CP-SAT, Monte Carlo, Red/Blue stress tests, budget frontiers and regional routing compare interventions under assumed costs, lead times and correlated constraints. Environmental forecasts, historical replay and predictive alerts connect the decision to winter. The discrete-event operations twin adds patient journeys, departmental queues, occupancy, stock depletion, skill allocation and time-dependent intervention scheduling. Patient/admin views and multilingual guidance support human review.

## AWS and architecture
AWS Strands Agents SDK executes five specialist tools for evidence, dependency, continuity, procurement and assurance review. The optional local model-driven workflow uses Strands with Ollama/Qwen3:4B. DynamoDB Local provides local storage and SAM/Lambda is a separate locally tested simulation adapter. The public React/TypeScript + FastAPI demo runs on Vercel; no deployed Bedrock, Lambda or DynamoDB cloud resource is claimed. Local AWS open-source technology qualifies under the [event brief](https://www.wemakedevs.org/aws/winter).

## Verified evidence
Application release `7f0e383650fa1051b144122064c50dc35a63d244`, [main CI run 50387743679](https://github.com/rishi-2005-code/Himweft-AI/actions/runs/50387743679): 322 backend tests and frontend, Chromium and security jobs passed. The fictional shared-corridor exercise models 33.42% → 83.74% stressed coverage at assumed ₹160,000. The separate operations simulation evaluates 211 schedules and selects an assumed ₹42,000 portfolio: exposure units 444 → 58, unpowered hours 26 → 6, unchanged queues and completed journeys. Published SMIMER aggregate records span 66 overall outpatient months and 18 inpatient months (111,429 admissions, 2,311 chest admissions). These are retrospective aggregate benchmarks, not prospective clinical or operational validation. No measured intervention savings, clinical effectiveness or hospital endorsement.

## AI tools and credits
OpenAI ChatGPT was used extensively for ideation, architecture, code generation and revision, debugging, tests, research, documentation and demo production. The video has synthesized English narration. Ollama/Qwen3:4B is an optional runtime model, not hosted coding inference. See [AI disclosure](ai_use_disclosure.md) and [third-party attribution](third_party_attribution.md). The team must confirm any additional tools/contributors and reused material.

[Live demo](https://backup-proof-ai.vercel.app/?demo=lucknow#judge-demo) | [Public repository](https://github.com/rishi-2005-code/Himweft-AI) | [Rules](https://www.wemakedevs.org/aws/winter/rules)

The official narrated video is 2:55.25; its public/unlisted YouTube URL must be supplied after upload. The existing WebM is supplementary. Vercel reports success for the tested application; independent public endpoint smoke testing remains pending.
