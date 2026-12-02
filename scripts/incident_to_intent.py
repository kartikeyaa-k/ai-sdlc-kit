#!/usr/bin/env python3
"""Ops loop: turn a production alert / crash export into a draft intent.

Input JSON keys: title, source, severity, count, first_seen, link, stacktrace
Usage:
    python3 scripts/incident_to_intent.py crash.json [--root .] [--date 2026-12-02]
Prints the created intent path. Never overwrites an existing folder.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

REQUIRED = ("title", "source", "severity")


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:40].rstrip("-") or "incident"


def render(inc: dict) -> str:
    stack = (inc.get("stacktrace") or "").strip()
    stack_block = f"\n```\n{stack[:1500]}\n```\n" if stack else "\n_No stacktrace provided._\n"
    return f"""# Intent: Fix {inc['title']}

Status: draft
Owner: <assign>
Origin: production incident ({inc['source']}, severity {inc['severity']})

## Problem
{inc.get('count', '?')} occurrences since {inc.get('first_seen', '?')}.
Alert: {inc.get('link', 'n/a')}
{stack_block}
## Desired outcome
The error stops occurring and users complete the affected flow.

## Success metric
Occurrences drop to zero for 7 days after release.

## Non-goals
- Unrelated refactors

## Compliance & risk flags
- [ ] Touches money movement
- [ ] Touches identity / KYC / auth
- [ ] Stores or shows personal data
- [ ] Needs regulator-facing wording (fees, limits, disclosures)
"""


def create(inc: dict, root: Path, date: str) -> Path:
    missing = [k for k in REQUIRED if not inc.get(k)]
    if missing:
        raise ValueError(f"missing keys: {', '.join(missing)}")
    folder = root / "specs" / f"{date}-{slugify(inc['title'])}"
    n = 2
    while folder.exists():
        folder = folder.with_name(f"{folder.name.rsplit('-v', 1)[0]}-v{n}")
        n += 1
    folder.mkdir(parents=True)
    path = folder / "intent.md"
    path.write_text(render(inc), encoding="utf-8")
    return path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file")
    ap.add_argument("--root", default=".")
    ap.add_argument("--date", default=dt.date.today().isoformat())
    a = ap.parse_args()
    try:
        path = create(json.loads(Path(a.file).read_text()), Path(a.root), a.date)
    except (ValueError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
