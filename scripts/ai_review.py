#!/usr/bin/env python3
"""AI pull-request reviewer: one Claude API call, one PR comment.

Reads the PR diff, applies the team checklist (.claude/skills/pr-review/SKILL.md)
and rules (CLAUDE.md), and posts a single advisory comment. It never approves:
humans decide.

Env: ANTHROPIC_API_KEY, GH_TOKEN, GITHUB_REPOSITORY
Usage: python3 scripts/ai_review.py --pr 1 [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = os.environ.get("AI_REVIEW_MODEL", "claude-sonnet-5-5")
MAX_DIFF_CHARS = 60_000
HEADER = "🤖 **AI review** (Claude, automated: advisory only, humans approve)"


def gh(*args: str) -> str:
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    cmd = ["gh", *args] + (["-R", repo] if repo else [])
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def build_prompt(diff: str, checklist: str, rules: str, title: str, body: str, risk: str = "") -> str:
    truncated = len(diff) > MAX_DIFF_CHARS
    diff = diff[:MAX_DIFF_CHARS]
    note = "\n(Diff truncated: review what is shown and say so.)" if truncated else ""
    return f"""You are reviewing a pull request for a Flutter mobile banking app.

Team rules (CLAUDE.md):
<rules>
{rules}
</rules>

Review checklist and output format (.claude/skills/pr-review/SKILL.md):
<checklist>
{checklist}
</checklist>

Risk score (from scripts/risk_score.py, already computed; use it, don't recompute):
{risk or "not available"}

PR title: {title}
PR description:
<description>
{body}
</description>

Diff:{note}
<diff>
{diff}
</diff>

Write the review in GitHub markdown using the checklist's output format.
Report only real problems, each tied to file:line with a concrete fix.
Never approve or reject: humans decide. Be concise."""


def call_claude(prompt: str, key: str) -> str:
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps({"model": MODEL, "max_tokens": 4000,
                         "messages": [{"role": "user", "content": prompt}]}).encode(),
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        err = json.loads(e.read() or b"{}").get("error", {})
        raise SystemExit(f"Claude API {e.code}: {err.get('type')}: {err.get('message')}")
    return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pr", required=True)
    ap.add_argument("--dry-run", action="store_true", help="print instead of commenting")
    a = ap.parse_args()

    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        print("::notice::No API key: AI review skipped")
        return 0

    meta = json.loads(gh("pr", "view", a.pr, "--json", "title,body,files"))
    numstat = "\n".join(f"{f['additions']}\t{f['deletions']}\t{f['path']}" for f in meta.get("files", []))
    risk = subprocess.run([sys.executable, str(ROOT / "scripts/risk_score.py")], input=numstat,
                          capture_output=True, text=True).stdout.strip()
    diff = gh("pr", "diff", a.pr)
    prompt = build_prompt(
        diff,
        (ROOT / ".claude/skills/pr-review/SKILL.md").read_text(encoding="utf-8"),
        (ROOT / "CLAUDE.md").read_text(encoding="utf-8"),
        meta.get("title", ""), meta.get("body") or "", risk,
    )
    review = call_claude(prompt, key).strip()
    comment = f"{HEADER}\n\n{review}\n\n<sub>Model: {MODEL} · checklist: .claude/skills/pr-review</sub>"

    if a.dry_run:
        print(comment)
        return 0
    Path("review.md").write_text(comment, encoding="utf-8")
    gh("pr", "comment", a.pr, "--body-file", "review.md")
    print(f"Posted AI review on PR #{a.pr}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
