#!/usr/bin/env python3
"""AI pull-request reviewer: one Claude API call, one PR comment.

Reads the PR diff, applies the team checklist (.claude/skills/pr-review/SKILL.md)
and rules (CLAUDE.md), and posts a GitHub review: a summary plus inline comments
on the exact lines. The review is "COMMENT" only, never approve: humans decide.

Env: ANTHROPIC_API_KEY, GH_TOKEN, GITHUB_REPOSITORY
Usage: python3 scripts/ai_review.py --pr 1 [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import re
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]   # plugin root
REPO = Path.cwd()                           # the app repo being reviewed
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

Reply with ONLY a JSON object, no code fences:
{{
  "summary": "<GitHub markdown review using the checklist's output format>",
  "comments": [
    {{"path": "<file path from the diff>", "line": <line number in the NEW file>, "body": "<problem + concrete fix>"}}
  ]
}}
Put each real problem as an inline comment on the exact added line it concerns (max 8).
Only use lines that appear in the diff. Never approve or reject: humans decide. Be concise."""


def diff_lines(diff: str) -> dict[str, set[int]]:
    """New-file line numbers GitHub accepts for inline comments, per path."""
    valid: dict[str, set[int]] = {}
    path, line = None, 0
    for raw in diff.splitlines():
        if raw.startswith("+++ "):
            path = raw[6:] if raw.startswith("+++ b/") else None
            continue
        if raw.startswith("@@"):
            m = re.search(r"\+(\d+)", raw)
            line = int(m.group(1)) if m else 0
            continue
        if path is None or raw.startswith(("---", "\\")):
            continue
        if raw.startswith("+") or raw.startswith(" "):
            valid.setdefault(path, set()).add(line)
            line += 1
    return valid


def parse_review(text: str) -> tuple[str, list[dict]]:
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        data = json.loads(t)
    except json.JSONDecodeError:
        return text, []
    comments = [c for c in data.get("comments", []) if isinstance(c, dict)]
    return str(data.get("summary", "")), comments


def split_comments(comments: list[dict], valid: dict[str, set[int]]) -> tuple[list[dict], list[str]]:
    inline, other = [], []
    for c in comments:
        path, line, body = c.get("path"), c.get("line"), str(c.get("body", "")).strip()
        if not body:
            continue
        if isinstance(line, int) and line in valid.get(path, set()):
            inline.append({"path": path, "line": line, "side": "RIGHT", "body": body})
        else:
            other.append(f"- `{path}:{line}`: {body}")
    return inline, other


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

    meta = json.loads(gh("pr", "view", a.pr, "--json", "title,body,files,headRefOid"))
    numstat = "\n".join(f"{f['additions']}\t{f['deletions']}\t{f['path']}" for f in meta.get("files", []))
    risk = subprocess.run([sys.executable, str(KIT / "scripts/risk_score.py")], input=numstat,
                          capture_output=True, text=True).stdout.strip()
    diff = gh("pr", "diff", a.pr)
    prompt = build_prompt(
        diff,
        (KIT / "skills/pr-review/SKILL.md").read_text(encoding="utf-8"),
        ((REPO / "CLAUDE.md").read_text(encoding="utf-8") if (REPO / "CLAUDE.md").is_file() else ""),
        meta.get("title", ""), meta.get("body") or "", risk,
    )
    summary, comments = parse_review(call_claude(prompt, key))
    inline, other = split_comments(comments, diff_lines(diff))
    body = f"{HEADER}\n\n{summary.strip()}"
    if other:
        body += "\n\n**Other notes**\n" + "\n".join(other)
    body += f"\n\n<sub>Model: {MODEL} · checklist: ai-sdlc plugin /pr-review · {len(inline)} inline comment(s)</sub>"

    if a.dry_run:
        print(body)
        print(json.dumps(inline, indent=2))
        return 0
    payload = {"commit_id": meta["headRefOid"], "event": "COMMENT", "body": body, "comments": inline}
    repo = os.environ["GITHUB_REPOSITORY"]
    subprocess.run(["gh", "api", "-X", "POST", f"repos/{repo}/pulls/{a.pr}/reviews", "--input", "-"],
                   input=json.dumps(payload), text=True, check=True, capture_output=True)
    print(f"Posted AI review on PR #{a.pr} with {len(inline)} inline comment(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
