# Verification evidence and scope

Observed on the developer's MacBook, 17 December 2026 (Terminal screenshots):

- 119/119 automated backend tests passed.
- Full local verification with `--live-agents`: 24 passed, 0 failed, 0 warnings.
- Chromium verified nine advanced modules, sensitivity switching, optimizer, quick War Room, patient impact, PDF review/JSON export, archive retrieval, historical replay, PDF download, genuine Strands and two-agent workflows, mobile overflow and no uncaught page errors.
- DynamoDB Local: table, write, independent read, list and test-record cleanup passed.
- SAM Lambda local execution and parity passed; HTTP 200 for four valid scenarios, HTTP 400 for an invalid scenario. A later QA run checked four-scenario parity.
- Largest JavaScript chunk reduced from 565.78 KB to 487.06 KB. Total JavaScript did not materially shrink; load-time improvement has not been benchmarked.

The full QA script is included at `scripts/verify_local.py`. Its repository hygiene check examines tracked filenames only, not all file contents or Git history. Its security checks are limited to selected local input validation, PDF size/type checks and CORS. These results are not a production security certification, clinical validation or a claim that future executions will pass. No cloud deployment or remote CI execution was verified by these checks.


## Later CI baseline

Commit 813eb776e704aa907a9575a43853dd0d58b12008 passed 168 backend tests (4 warnings), frontend build and Chromium integration in [run 50106091056](https://github.com/rishi-2005-code/BackupProof-AI/actions/runs/50106091056). This is the Step 56 baseline, not evidence that the subsequent production-mode release audit has passed. See [release validation](release_validation.md).
