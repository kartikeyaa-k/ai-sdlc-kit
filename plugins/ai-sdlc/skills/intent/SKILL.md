---
name: intent
description: Turn a ticket, idea, customer feedback or incident into specs/<slug>/intent.md. Use at the start of any feature or fix, before writing a spec or code.
---

# Draft an intent

Plugin files (templates/, scripts/) sit two folders above this skill's base directory.

1. Pick a slug: `YYYY-MM-DD-short-name`. Copy the plugin's `templates/intent.md` to `specs/<slug>/intent.md`.
2. Fill it from the source (ticket text, pasted feedback, incident). Keep it about the user's problem, not the solution.
3. Ask the human the questions you can't answer from the source. Never invent the success metric or business rules.
4. Tick every compliance flag that might apply. When unsure, tick it.
5. Leave `Status: draft`. Only the product owner sets `approved`.
6. Next step: `/ai-sdlc:spec <slug>` once approved.
