---
name: ci-triage
description: Diagnose a failed CI run and post the likely cause and fix on the PR. Used by the ci-triage workflow; also usable locally on a failed run.
---

# Triage a failed CI run

1. Read the failed logs: `gh run view <run-id> --log-failed`.
2. Classify: real test failure | lint/format | flaky (passes on rerun, timing, network) | infra (runner, cache, secrets).
3. For real failures, find the commit and line most likely responsible.
4. Post one PR comment:
   ```
   CI triage: <class>
   Cause: <one line, file:line if known>
   Fix: <concrete suggestion>
   Confidence: low | medium | high
   ```
5. Never push fixes, rerun jobs, or change workflow files. Suggest only.
