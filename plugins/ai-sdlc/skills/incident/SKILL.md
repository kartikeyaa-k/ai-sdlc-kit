---
name: incident
description: Turn a production alert or crash report into a draft intent so the fix re-enters the normal lifecycle. Use when given a crash, alert or incident export.
---

# Incident → intent

Plugin files (templates/, scripts/) sit two folders above this skill's base directory.

1. Save the alert/crash as JSON with keys: `title, source, severity, count, first_seen, link, stacktrace`.
2. Run `python3 <plugin>/scripts/incident_to_intent.py <file.json>`. It creates `specs/<date>-<slug>/intent.md` with `Origin: production incident`.
3. Read the stacktrace and the code it points to. Add a short "Likely cause" note under Problem, marked as a hypothesis.
4. Severity high → tell the human right away; suggest the feature flag or rollback from the original plan.
5. The fix then goes intent → spec → plan → code like any other change. No hotfix bypass without a named approver.
