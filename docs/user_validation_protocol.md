# External validation protocol (not yet conducted)

Invite a hospital operations administrator or outpatient service planner to review the fictional workflow. Ask for explicit consent before collecting feedback or quoting names. Do not upload identifiable patient records.

1. Which backup providers or resources are usually shared? Which dependency types are missing?
2. Can you identify an assumption in the graph that would be operationally wrong?
3. Are the appointment-capacity units and lead times reasonable? What aggregate fields can be provided safely?
4. Compare the original and recommended plans: what would prevent implementation?
5. Rate usability, usefulness and confidence separately, each 1–5. Record the sample size and role, not fabricated testimonials.

For empirical calibration, obtain non-identifiable daily aggregate requested slots, offered capacity and actual available capacity, aligned to dated environmental observations. Attendance alone is not unmet demand. Fit parameters using earlier dates, evaluate on held-out winter episodes, compare MAE against a naive seasonal baseline and report uncertainty/missingness. Do not infer hospital failure rates from statewide OPD counts or from the two IMD observations. The current repository contains no hospital outcomes or completed interviews.

## Demo recording outline (2–3 minutes)

0:00–0:25 — show why two backup providers can share the same winter transport dependency.
0:25–0:55 — select the guided demo and inject a road outage; inspect the dependency graph.
0:55–1:25 — change the budget; compare nominal and stressed portfolios and explain selected interventions.
1:25–1:55 — show the approved document workflow and genuine Strands tool milestones (record separately if slow, clearly label the run).
1:55–2:20 — export the report, show historical and official source context and distinguish modeled from measured outcomes.
2:20–2:40 — show AWS local integration evidence, repository checks, and describe what is not deployed or validated.


The Validation & equity workspace now supports the administrator review form and local JSON export. Reviewers must provide their own feedback and consent; exported records are self-reported and do not establish independently verified approval. The aggregate validation tab accepts only four daily fields and evaluates supplied predictions; provenance and authorization must be confirmed outside the tool.


A reviewer invitation draft and concise demo are available in [judge_pitch.md](judge_pitch.md). Public HHS inpatient data are evaluated separately; they are not matched outpatient outcomes. No invitation has been sent.
