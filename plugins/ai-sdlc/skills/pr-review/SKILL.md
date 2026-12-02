---
name: pr-review
description: Review the current branch's diff against main before opening a PR, using the team checklist. Use when asked to review changes, self-review, or check a branch is ready.
---

# PR self-review

Plugin files (templates/, scripts/) sit two folders above this skill's base directory.

1. Run `git diff origin/main...HEAD --stat`, then read the full diff.
2. Run `git diff --numstat origin/main...HEAD | python3 <plugin>/scripts/risk_score.py` and report the risk level.
3. Check every item. Report only real problems, each with file:line and a concrete fix.

## Checklist
- **Correctness**: edge cases, null handling, async errors, `mounted` checks after `await`
- **Money & compliance**: amounts as integers/decimals (never `double`), no hard-coded limits, rules match the ticket
- **Security**: no PII/tokens in logs, secure storage for secrets, no new permissions without reason
- **Tests**: behaviour changes have tests, tests assert outcomes (not just "no crash")
- **Architecture**: matches the feature's existing layers and state approach, no cross-feature imports
- **Size**: over 400 lines → suggest how to split

## Output
```
Risk: <low|medium|high> (<reasons>)
Blockers: <list or "none">
Suggestions: <list or "none">
Ready for PR: yes | no
```
