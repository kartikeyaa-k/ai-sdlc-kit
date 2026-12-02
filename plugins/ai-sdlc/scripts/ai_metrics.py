#!/usr/bin/env python3
"""Report how much merged work is AI-assisted, from git commit trailers.

A commit counts as AI-assisted if it carries one of these trailers:
    AI-Assisted: yes
    Co-Authored-By: Claude ...

Usage:
    python3 scripts/ai_metrics.py --since "30 days ago"
    git log --format='%H%x1f%an%x1f%B%x1e' | python3 scripts/ai_metrics.py --stdin

This is the audit trail: for any line in production you can tell whether
AI helped write it, who owned it, and (via the PR) who reviewed it.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import Counter

AI_TRAILERS = [
    re.compile(r"^AI-Assisted:\s*yes\s*$", re.I | re.M),
    re.compile(r"^Co-Authored-By:\s*Claude\b", re.I | re.M),
]


def parse_log(raw: str) -> list[tuple[str, str, str]]:
    commits = []
    for rec in raw.split("\x1e"):
        rec = rec.strip()
        if not rec:
            continue
        parts = rec.split("\x1f")
        if len(parts) == 3:
            commits.append((parts[0], parts[1], parts[2]))
    return commits


def is_ai(body: str) -> bool:
    return any(p.search(body) for p in AI_TRAILERS)


def report(commits: list[tuple[str, str, str]]) -> dict:
    total = len(commits)
    ai = [c for c in commits if is_ai(c[2])]
    by_author = Counter(c[1] for c in ai)
    return {
        "commits": total,
        "ai_assisted": len(ai),
        "ai_share_pct": round(100 * len(ai) / total, 1) if total else 0.0,
        "ai_by_author": dict(by_author.most_common()),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--since", default="30 days ago")
    ap.add_argument("--stdin", action="store_true", help="read git log output from stdin")
    args = ap.parse_args()

    if args.stdin:
        raw = sys.stdin.read()
    else:
        raw = subprocess.run(
            ["git", "log", f"--since={args.since}", "--format=%H%x1f%an%x1f%B%x1e"],
            capture_output=True, text=True, check=True,
        ).stdout

    r = report(parse_log(raw))
    print(f"commits: {r['commits']}")
    print(f"AI-assisted: {r['ai_assisted']} ({r['ai_share_pct']}%)")
    for author, n in r["ai_by_author"].items():
        print(f"  {author}: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
