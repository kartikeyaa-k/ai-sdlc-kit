---
name: plan
description: Write specs/<slug>/plan.md from an approved spec, listing tests first, files to change, risk, rollout and rollback. Use after /spec and before writing any code.
---

# Write a plan

Plugin files (templates/, scripts/) sit two folders above this skill's base directory.

1. Read `specs/<slug>/spec.md`. If it isn't approved, or still has `[NEEDS CLARIFICATION]`, stop and say so.
2. Copy the plugin's `templates/plan.md`. Set `Branch:` to the current git branch.
3. Steps start with failing tests for each spec behaviour, then the smallest code changes, naming exact files.
4. Estimate risk with the path rules in the plugin's `scripts/risk_score.py`. If high, propose a split.
5. Rollout: a feature flag for anything user-visible. Rollback: the exact flag or revert.
6. Leave `Status: draft`. **Write no code.** The plan-gate hook blocks edits under `lib/` until a human sets `Status: approved`.
