"""Approval bot: a GitHub PR review sets 'Status: approved' in the spec files.

Who approves what comes from .ai-sdlc.json, e.g.
  "approvers": {"intent": ["po-login"], "spec": ["po-login"], "plan": ["techlead-login"]}

So nobody edits the status line by hand, and the approval is tied to the
reviewer's real GitHub identity (GitHub never lets PR authors approve their own PR).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_config  # noqa: E402

STATUS_RE = re.compile(r"^(Status:\s*)\w+", re.M | re.I)


def approve_text(text: str) -> str:
    return STATUS_RE.sub(r"\1approved", text, count=1)


def files_to_approve(reviewer: str, changed: list[str], approvers: dict) -> list[str]:
    out = []
    for path in changed:
        p = Path(path)
        if len(p.parts) == 3 and p.parts[0] == "specs" and p.suffix == ".md":
            role = p.stem  # intent | spec | plan
            if reviewer in approvers.get(role, []):
                out.append(path)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reviewer", required=True)
    ap.add_argument("--changed-file", required=True, help="file listing paths changed in the PR")
    a = ap.parse_args()
    changed = [l.strip() for l in open(a.changed_file) if l.strip()]
    approvers = kit_config.load().get("approvers", {})
    done = []
    for path in files_to_approve(a.reviewer, changed, approvers):
        f = Path(path)
        if f.is_file():
            new = approve_text(f.read_text(encoding="utf-8"))
            if new != f.read_text(encoding="utf-8"):
                f.write_text(new, encoding="utf-8")
                done.append(path)
    print("\n".join(done) if done else "nothing to approve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
