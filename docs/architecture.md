# Architecture and boundaries

| Layer | Implementation | Purpose |
|---|---|---|
| UI | React, TypeScript, Vite | Interactive decision dashboard |
| HTTP application | FastAPI | Input validation and orchestration |
| Computation | Python, NetworkX, OR-Tools | Dependencies, scenario simulation, uncertainty and constrained optimization |
| Agent orchestration | AWS Strands Agents | Calls local computational tools and records their execution |
| Inference | Ollama Qwen3:4b | Local model, no Bedrock call |
| Persistence | Boto3 and DynamoDB Local | Synthetic assessment archive |
| Serverless adapter | AWS SAM, Python Lambda, local API Gateway | Separate simulation endpoint and parity test |
| Document processing | pypdf, ReportLab | Evidence-backed extraction candidates and report export |

The original model assumes 72 hours of simulated operations, with eight operating hours per day. The nominal optimizer respects budget and intervention lead time; the robust stress test compares four combinations of demand/availability multipliers. Tool outputs are authoritative only within the model. Agent output is not evidence of actual healthcare outcomes. No real patient data is needed.

## Important boundaries

- The imported reviewed graph is exportable JSON and does not silently change the mathematical model.
- Historical observations are curated separately from simulation assumptions.
- The archive stores synthetic assessment results, not uploaded PDF text or patient records.
- The SAM Lambda packages the same simulation code, separate from Strands, DynamoDB and the dashboard.
- The app is a local prototype. Public access needs authentication, authorization, rate limiting, deployment and a dedicated security review.
