#!/usr/bin/env python3
"""AI quality report: is AI-written code as safe as human code, and where is it not?

Built from GitHub data for merged PRs in a time window:
  - AI-assisted  : any commit carries `AI-Assisted: yes` or `Co-Authored-By: Claude`
  - risk level   : the risk:low|medium|high label set by CI
  - review time  : PR opened → first human review
  - reverted     : a later merged PR "Reverts #N" (GitHub's Revert button writes this)
  - bug traced   : an issue labelled `bug` says "Introduced by #N"

Usage:
  python3 scripts/ai_quality_report.py --days 30            # markdown to stdout
  python3 scripts/ai_quality_report.py --days 30 --json
Env: GH_TOKEN, GITHUB_REPOSITORY (owner/repo)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import statistics
import subprocess
import sys

AI_RX = re.compile(r"^(AI-Assisted:\s*yes|Co-Authored-By:\s*Claude\b)", re.I | re.M)
RISKS = ("low", "medium", "high")


# ---------- pure logic (unit tested) ----------

def is_ai(commit_messages: list[str]) -> bool:
    return any(AI_RX.search(m or "") for m in commit_messages)


def risk_of(labels: list[str]) -> str:
    for l in labels:
        if l.startswith("risk:") and l[5:] in RISKS:
            return l[5:]
    return "unlabelled"


def reverted_numbers(prs: list[dict], repo: str) -> set[int]:
    out = set()
    for p in prs:
        body = p.get("body") or ""
        for m in re.finditer(r"Reverts (?:" + re.escape(repo) + r")?#(\d+)", body):
            out.add(int(m.group(1)))
    return out


def bug_numbers(issues: list[dict]) -> set[int]:
    out = set()
    for i in issues:
        text = (i.get("title") or "") + "\n" + (i.get("body") or "")
        out |= {int(n) for n in re.findall(r"Introduced by #(\d+)", text, re.I)}
    return out


def summarize(rows: list[dict]) -> dict:
    def stats(rs: list[dict]) -> dict:
        n = len(rs)
        times = [r["review_hours"] for r in rs if r["review_hours"] is not None]
        return {
            "prs": n,
            "median_review_hours": round(statistics.median(times), 1) if times else None,
            "revert_rate": round(100 * sum(r["reverted"] for r in rs) / n, 1) if n else None,
            "bug_rate": round(100 * sum(r["bug"] for r in rs) / n, 1) if n else None,
        }

    out = {"total": len(rows),
           "ai_share": round(100 * sum(r["ai"] for r in rows) / len(rows), 1) if rows else None,
           "ai": stats([r for r in rows if r["ai"]]),
           "human": stats([r for r in rows if not r["ai"]]),
           "by_risk": {}}
    for risk in RISKS + ("unlabelled",):
        rs = [r for r in rows if r["risk"] == risk]
        if rs:
            out["by_risk"][risk] = {"prs": len(rs),
                                    "ai_share": round(100 * sum(r["ai"] for r in rs) / len(rs), 1),
                                    "ai": stats([r for r in rs if r["ai"]]),
                                    "human": stats([r for r in rs if not r["ai"]])}
    return out


def fmt(v, unit=""):
    return "–" if v is None else f"{v}{unit}"


def to_markdown(s: dict, days: int) -> str:
    lines = [f"# AI quality report (last {days} days)", "",
             f"**{s['total']} merged PRs · {fmt(s['ai_share'], '%')} AI-assisted**", "",
             "| | AI-assisted | Human |", "|---|---|---|",
             f"| PRs | {s['ai']['prs']} | {s['human']['prs']} |",
             f"| Median review time | {fmt(s['ai']['median_review_hours'], 'h')} | {fmt(s['human']['median_review_hours'], 'h')} |",
             f"| Reverted after merge | {fmt(s['ai']['revert_rate'], '%')} | {fmt(s['human']['revert_rate'], '%')} |",
             f"| Bugs traced to a PR | {fmt(s['ai']['bug_rate'], '%')} | {fmt(s['human']['bug_rate'], '%')} |",
             "", "## By risk level", "",
             "| Risk | PRs | AI share | Reverted (AI / human) | Median review (AI / human) |",
             "|---|---|---|---|---|"]
    for risk, r in s["by_risk"].items():
        lines.append(f"| {risk} | {r['prs']} | {fmt(r['ai_share'], '%')} | "
                     f"{fmt(r['ai']['revert_rate'], '%')} / {fmt(r['human']['revert_rate'], '%')} | "
                     f"{fmt(r['ai']['median_review_hours'], 'h')} / {fmt(r['human']['median_review_hours'], 'h')} |")
    lines += ["", "_Reverts: merged PRs saying \"Reverts #N\". Bugs: issues labelled `bug` saying \"Introduced by #N\"._"]
    return "\n".join(lines)


# ---------- GitHub data ----------

def gh_json(path: str) -> list | dict:
    out = subprocess.run(["gh", "api", "--paginate", "--slurp", path],
                         capture_output=True, text=True, check=True).stdout
    pages = json.loads(out)
    if pages and isinstance(pages[0], list):
        return [x for page in pages for x in page]
    return pages[0] if pages else {}


def iso(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def collect(repo: str, days: int) -> list[dict]:
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    prs = [p for p in gh_json(f"repos/{repo}/pulls?state=closed&per_page=100")
           if p.get("merged_at") and iso(p["merged_at"]) >= since]
    reverted = reverted_numbers(prs, repo)
    bugs = bug_numbers(gh_json(f"repos/{repo}/issues?labels=bug&state=all&per_page=100"))
    rows = []
    for p in prs:
        n = p["number"]
        commits = gh_json(f"repos/{repo}/pulls/{n}/commits?per_page=100")
        reviews = gh_json(f"repos/{repo}/pulls/{n}/reviews?per_page=100")
        human = [r for r in reviews if r.get("submitted_at") and r["user"]["type"] != "Bot"
                 and r["user"]["login"] != p["user"]["login"]]
        first = min((iso(r["submitted_at"]) for r in human), default=None)
        rows.append({
            "number": n,
            "ai": is_ai([c["commit"]["message"] for c in commits]),
            "risk": risk_of([l["name"] for l in p.get("labels", [])]),
            "review_hours": round((first - iso(p["created_at"])).total_seconds() / 3600, 1) if first else None,
            "reverted": n in reverted,
            "bug": n in bugs,
        })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        print("Set GITHUB_REPOSITORY=owner/repo", file=sys.stderr)
        return 1
    s = summarize(collect(repo, a.days))
    print(json.dumps(s, indent=2) if a.json else to_markdown(s, a.days))
    return 0


if __name__ == "__main__":
    sys.exit(main())
