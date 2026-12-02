# Rollback runbook

Rehearse this once a quarter. Time it.

1. **Flag off first.** Every user-visible change ships behind the flag named in its `plan.md`. Turning it off is the fastest rollback.
2. **Halt the rollout.** Pause the staged rollout in Play Console / App Store Connect.
3. **Revert.** `git revert <merge-commit>`, then a normal PR with the `risk:high` gate. No direct pushes, even in an incident.
4. **Re-release.** New tag → `release.yml` → named approver.
5. **Close the loop.** Export the alert/crash → `python3 scripts/incident_to_intent.py crash.json` → the fix goes intent → spec → plan like any change.
