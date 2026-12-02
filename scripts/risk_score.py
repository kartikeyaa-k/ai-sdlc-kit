#!/usr/bin/env python3
"""Score a pull request's risk from the files it touches.

Usage:
    git diff --numstat origin/main...HEAD | python3 scripts/risk_score.py
    python3 scripts/risk_score.py --numstat-file changes.txt --json

Output: a risk level (low | medium | high), a score, and the reasons.
CI uses the level to decide how much human review a PR needs.
Rules live in RULES below, so a team can tune them without touching logic.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import sys
from dataclasses import dataclass, field

# Path patterns -> points. Regulated banking code scores highest.
RULES: list[tuple[str, int, str]] = [
    ("lib/features/payments/**", 50, "touches payments"),
    ("lib/features/auth/**", 50, "touches authentication"),
    ("lib/features/kyc/**", 50, "touches KYC / identity"),
    ("lib/core/security/**", 50, "touches security / crypto"),
    ("lib/core/network/**", 25, "touches networking layer"),
    ("lib/core/storage/**", 25, "touches local storage"),
    ("pubspec.yaml", 20, "changes dependencies"),
    ("android/**", 15, "touches native Android"),
    ("ios/**", 15, "touches native iOS"),
    (".github/**", 20, "changes CI / review rules"),
    (".claude/**", 20, "changes AI agent rules"),
    ("CLAUDE.md", 20, "changes AI agent rules"),
]

LOW_RISK_GLOBS = ["test/**", "**/*_test.dart", "docs/**", "specs/**", "*.md"]

MEDIUM_AT = 25
HIGH_AT = 50
BIG_DIFF_LINES = 400  # large diffs are hard to review well, AI or not


@dataclass
class Result:
    score: int = 0
    reasons: list[str] = field(default_factory=list)

    @property
    def level(self) -> str:
        if self.score >= HIGH_AT:
            return "high"
        if self.score >= MEDIUM_AT:
            return "medium"
        return "low"


def _match(path: str, pattern: str) -> bool:
    if pattern.endswith("/**"):
        return path.startswith(pattern[:-3] + "/")
    if pattern.startswith("**/"):
        return fnmatch.fnmatch(path.split("/")[-1], pattern[3:])
    return fnmatch.fnmatch(path, pattern)


def parse_numstat(text: str) -> list[tuple[str, int]]:
    """Parse `git diff --numstat` lines into (path, lines_changed)."""
    files = []
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        added, deleted, path = parts
        n = (int(added) if added.isdigit() else 0) + (int(deleted) if deleted.isdigit() else 0)
        files.append((path.strip(), n))
    return files


def score(files: list[tuple[str, int]]) -> Result:
    res = Result()
    seen: set[str] = set()
    total_lines = 0
    for path, lines in files:
        total_lines += lines
        if any(_match(path, g) for g in LOW_RISK_GLOBS):
            continue
        for pattern, points, reason in RULES:
            if _match(path, pattern) and reason not in seen:
                seen.add(reason)
                res.score += points
                res.reasons.append(f"{reason} ({path})")
    if total_lines > BIG_DIFF_LINES:
        res.score += 25
        res.reasons.append(f"large diff: {total_lines} lines")
    if not res.reasons:
        res.reasons.append("no sensitive paths touched")
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--numstat-file", help="read numstat from file instead of stdin")
    ap.add_argument("--json", action="store_true", help="print JSON")
    args = ap.parse_args()

    text = open(args.numstat_file).read() if args.numstat_file else sys.stdin.read()
    res = score(parse_numstat(text))

    if args.json:
        print(json.dumps({"level": res.level, "score": res.score, "reasons": res.reasons}))
    else:
        print(f"risk: {res.level} (score {res.score})")
        for r in res.reasons:
            print(f"  - {r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
