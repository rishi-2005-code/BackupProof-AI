# Step 55 — hosted specialist tool review

The Red Team challenge step provides five specialized deterministic reviews of the submitted plan using the installed AWS Strands Agents SDK @tool decorator and direct tool calls. Evidence, dependency, continuity, procurement and assurance tools return real solver findings. The workflow does not instantiate an LLM or pretend to be an autonomous language-model agent. The existing genuine local Strands red/blue Agent loop remains unchanged. No cloud model endpoint or paid AWS service is required.

The service recomputes the bounded assessment, then runs each specialist in fixed order, checks outputs and returns tool names, elapsed times, SDK version, input and output SHA-256 hashes, and an explicit human review gate. Hashes identify content; they are not digital signatures or proof of clinical validity. Results are read-only and can be downloaded as JSON. The public endpoint is allowlisted, subject to request size/concurrency limits, and has a per-instance nonblocking review lock. Human authorization and independent facility verification remain necessary. No external notifications, purchasing or dispatch.

The hosted workflow can be accessed in Start Winter Crisis Demonstration → 4. Red Team challenge → Run five specialist tools. No MacBook required. Full local LLM-based review remains a separate optional workflow.

Regression tests cover actual SDK tool calls, numeric agreement, missing inputs, budget constraints, hosted route access and Chromium interaction/download. Production verification is separate.
