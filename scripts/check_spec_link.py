#!/usr/bin/env python3
"""CI gate: a PR that changes app code must link an approved spec folder.

The PR description needs a line like:   Spec: specs/2026-12-02-instant-transfer
That folder must have approved intent.md, spec.md and plan.md, and no
[NEEDS CLARIFICATION] left in the spec.

Usage (CI):
    python3 scripts/check_spec_link.py --body-file body.txt --changed-file changed.txt
Exit 0 = OK, 1 = blocked (reasons printed).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc import check_spec_folder  # noqa: E402

SPEC_LINK_RE = re.compile(r"^\s*Spec:\s*(specs/[\w.\-]+)\s*/?\s*$", re.M | re.I)
NEEDS_SPEC = ("lib/",)          # paths that require a spec
EXEMPT_LABEL = "no-spec"        # tiny chores; still needs a reason in the PR


def check(body: str, changed: list[str], root: Path) -> list[str]:
    if not any(p.startswith(NEEDS_SPEC) for p in changed):
        return []
    if EXEMPT_LABEL in body:
        return []
    m = SPEC_LINK_RE.search(body)
    if not m:
        return ["PR changes app code but has no 'Spec: specs/<folder>' line"]
    folder = root / m.group(1)
    if not folder.is_dir():
        return [f"linked spec folder '{m.group(1)}' does not exist"]
    return check_spec_folder(folder)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--body-file", required=True)
    ap.add_argument("--changed-file", required=True, help="one changed path per line")
    ap.add_argument("--root", default=".")
    a = ap.parse_args()

    body = Path(a.body_file).read_text(encoding="utf-8")
    changed = [l.strip() for l in Path(a.changed_file).read_text().splitlines() if l.strip()]
    problems = check(body, changed, Path(a.root))
    if problems:
        print("Spec gate: BLOCKED")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("Spec gate: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
