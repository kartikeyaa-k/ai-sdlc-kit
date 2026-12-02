---
name: spec
description: Write specs/<slug>/spec.md from an approved intent, as testable Given/When/Then behaviours. Use after /intent and before /plan.
---

# Write a spec

Plugin files (templates/, scripts/) sit two folders above this skill's base directory.

1. Read `specs/<slug>/intent.md`. If it isn't `Status: approved`, stop and say so.
2. Read the feature's existing code to learn current behaviour and contracts.
3. Copy the plugin's `templates/spec.md` and fill it in:
   - every behaviour as Given / When / Then (each becomes a test)
   - edge cases: offline, timeout, double tap, expired session
   - contracts: endpoints, payloads, flags
   - data & privacy: what's stored, what must never be logged
4. Anything you'd have to guess (amounts, limits, fees, wording, eligibility) → write `[NEEDS CLARIFICATION: question]`. Do not guess. CI blocks merge while any remain.
5. Leave `Status: draft`. The tech lead approves.
