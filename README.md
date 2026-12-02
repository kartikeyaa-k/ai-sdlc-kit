# AI SDLC Kit: agent speed with bank-grade control

![AI SDLC overview](docs/overview.svg)

A working setup for a mobile team of ~100 Flutter developers using Claude Code across the **whole lifecycle**, from requirement to production and back, without lowering the bar a regulated bank needs.

**The problem.** AI made writing code cheap. The bottleneck moved to what surrounds it: unclear requirements going in, and review, release and audit coming out. Dropping a coding agent into an old process creates more code and less control.

**The idea.** Agents do the work at every stage. Humans set intent and own each gate. Every stage leaves a file in git, so the trail is complete.

![How a developer works with this repo](docs/developer-flow.svg)

![The loop](docs/loop.svg)

## The lifecycle, stage by stage

| Stage | AI does | Artifact | Control |
|---|---|---|---|
| **Plan** | `/intent` drafts it from a ticket, feedback or incident | `specs/<slug>/intent.md` | Product owner sets `Status: approved` |
| **Design** | `/spec` writes Given/When/Then behaviours, marks unknowns `[NEEDS CLARIFICATION]` | `spec.md` | Tech lead approves; open questions block merge |
| **Build** | `/plan` lists tests first, files, risk, flag, rollback; then code | `plan.md` + code | **Plan gate hook**: no edits in `lib/` until the plan is approved. **Protect hook**: AI can't edit payments / security / CI |
| **Test** | Writes tests from the spec (`/write-tests`), runs them, fixes | tests | CI: format, analyze, tests: same bar for human and AI code |
| **Review** | `/pr-review` locally; AI reviewer comments on every PR | PR | **Spec gate**: PR must link an approved spec. **Approval rule**: every PR needs a human approval; code owners must approve regulated paths. Risk label tells reviewers how hard to look |
| **Deploy** | Triages failed CI runs and comments the likely cause | tag | `production` environment: a named human approves; staged rollout; rehearsed rollback |
| **Maintain** | Codebase scan (on demand, or weekly with a cron); `/incident` turns a crash into a new draft intent | issue / intent | Findings restart at Plan; no hotfix bypass |

## What's in the box

```
CLAUDE.md                              team rules every Claude session reads
specs/_template/{intent,spec,plan}.md  the three artifacts before code
.claude/skills/                        intent · spec · plan · write-tests · pr-review · ci-triage · incident
.claude/hooks/plan_gate.py             no app code before an approved plan
.claude/hooks/protect_paths.py         AI can't edit payments / auth / KYC / security / CI
.claude/hooks/block_secrets.py         blocks keys pasted into chat or written by the agent
.githooks/pre-commit                   blocks commits containing keys
scripts/setup.sh                       one-time laptop setup for a new developer
.claude/settings.json                  allowed commands, denied files, hooks
.github/workflows/ai-pr-pipeline.yml   quality · spec-gate · secrets · agent-config · risk
.github/workflows/ai-review.yml        Claude reviews every PR: summary + inline comments (never approves)
.github/workflows/ci-triage.yml        Claude explains failed runs on the PR
.github/workflows/release.yml          build → named approver → staged rollout
.github/workflows/weekly-scan.yml      codebase scan → one issue of draft intents (manual; add a cron for weekly)
.github/CODEOWNERS                     owners for regulated paths, specs and the rules themselves
scripts/risk_score.py                  touched paths → low / medium / high
scripts/check_spec_link.py             spec gate used by CI
scripts/incident_to_intent.py          ops loop: alert JSON → draft intent
scripts/ai_metrics.py                  share of AI-assisted commits (audit trail)
scripts/ai_review.py                   the PR reviewer: diff + checklist + rules → one Claude API call → comment
scripts/secrets_scan.py                one secret scanner used by the hooks, pre-commit and CI
org/managed-settings.json              org-wide policy pushed from the admin console
docs/rollback.md                       the rollback runbook
tests/                                 46 tests for every gate, hook and script
```

## New developer: day 1

```
1. git clone <repo> && cd <repo>
2. ./scripts/setup.sh                      → checks tools, turns on the secret pre-commit, self-tests the gates
3. Open in VS Code → Claude Code → sign in with the company account
   (org policy arrives automatically from the admin console: org/managed-settings.json)
4. Accept "trust this project's hooks" once → CLAUDE.md, skills and hooks are active
```

Nothing to configure by hand: the rules live in the repo, so every `git pull` updates every laptop.

## A developer's day

```
git checkout -b feature/x
"add X"            → Claude: blocked until there's an approved plan
/intent  /spec  /plan  → Claude drafts; product owner + tech lead approve (Status: approved)
"implement it"     → Claude codes + /write-tests; hooks keep it out of payments/auth/KYC and block secrets
/pr-review         → self-review before the PR
git push → PR      → CI: quality · spec · secrets · risk  +  AI review with inline comments
human approves     → merge (ruleset blocks it otherwise)
```

## Try it in 5 minutes

```bash
python3 -m unittest discover -s tests -v          # 46 tests
git config core.hooksPath .githooks               # turn on the pre-commit secret check

# Risk scoring
printf '12\t3\tlib/features/payments/transfer.dart\n' | python3 scripts/risk_score.py
# risk: high (score 50)

# Ops loop: a crash becomes a draft intent
echo '{"title":"Crash in TransferPage","source":"Crashlytics","severity":"high","count":412,"first_seen":"2026-12-01"}' > crash.json
python3 scripts/incident_to_intent.py crash.json
# specs/<today>-crash-in-transferpage/intent.md
```

In Claude Code, on a feature branch:
1. `/intent` → `/spec` → `/plan`: the agent writes the three files
2. Ask it to edit `lib/...` → **blocked** until you set `Status: approved` in `plan.md`
3. Approve → it builds, `/write-tests`, `/pr-review`
4. Open the PR with `Spec: specs/<slug>` → CI runs every gate

## Reading the checks on a PR

- **AI PR pipeline** green = the code meets the bar (format, analyze, tests, spec, risk).
- **Review required** (GitHub ruleset) = waiting for a human approval; code owners must approve payments, auth, KYC and security paths.
- **AI review** runs on every PR when the secret `ANTHROPIC_PR_REVIEW_KEY` is set; without it, it's skipped with a notice.
- CI triage and the codebase scan run Claude Code agents; turn them on with the repo variable `AI_AGENTS=on`.

## Secrets never leave the laptop

| Where | What stops it |
|---|---|
| Developer pastes a key into Claude | `UserPromptSubmit` hook blocks and erases the message |
| Agent writes a key into code or a command | `PreToolUse` hook blocks the edit / command |
| Key staged for commit | `.githooks/pre-commit` blocks the commit |
| Key reaches a PR | `secrets` CI job fails the PR; turn on GitHub push protection as well |

The agent also can't read `.env`, keystores or signing files (`.claude/settings.json`, `org/managed-settings.json`).

## Rolling it out

1. **Week 1**: org settings + `CLAUDE.md` + CI quality job. One bar, no new process.
2. **Week 2**: intent/spec/plan on one pilot team; gates in report-only mode.
3. **Week 3–4**: plan gate + spec gate + risk gate on for the pilot; tune `RULES` with feature leads.
4. **Then**: expand team by team. Track cycle time, review time, AI share and escaped defects per risk level.

## Design choices

- **Humans above the loop.** AI never approves a spec, a PR or a release.
- **Rules are data.** Risk paths, protected paths and owners are lists changed by PR.
- **The rules guard themselves.** Changes to `CLAUDE.md`, `.claude/` or CI are owned by staff engineers and re-run the gate tests.
- **No bypass.** Incidents and hotfixes go through the same loop, faster, not around it.

## Before production

- Set `ANTHROPIC_PR_REVIEW_KEY` as a repo secret (or use keyless OIDC federation); pin action versions.
- Ruleset on `main`: 1 approval + code-owner review (already on in this repo); add `quality` and `spec-gate` as required checks.
- Add required reviewers to the `production` environment.
- Replace `@org/...` teams and the release upload step with real ones.
