#!/usr/bin/env python3
"""Find API keys, tokens and private keys in text.

Used in four places so a secret is stopped before it spreads:
  1. Claude Code prompt hook   (developer pastes a key into the chat)
  2. Claude Code write hook    (agent writes a key into a file or command)
  3. git pre-commit hook       (key staged for commit)      --staged
  4. CI on every PR            (last net)                    --diff BASE...HEAD

Exit 1 and print what was found (masked) when anything matches.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys

PATTERNS: list[tuple[str, re.Pattern]] = [
    ("Anthropic API key", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("OpenAI API key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{32,}")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}")),
    ("Stripe live key", re.compile(r"\b[sr]k_live_[A-Za-z0-9]{20,}")),
    ("Private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY")),
]


def mask(s: str) -> str:
    return s[:8] + "…" if len(s) > 8 else "…"


def find_secrets(text: str) -> list[tuple[str, str]]:
    hits = []
    for name, rx in PATTERNS:
        for m in rx.finditer(text or ""):
            hits.append((name, mask(m.group(0))))
    return hits


def added_lines(diff: str) -> str:
    return "\n".join(l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--staged", action="store_true", help="scan lines staged for commit")
    g.add_argument("--diff", metavar="RANGE", help="scan lines added in a git range, e.g. origin/main...HEAD")
    g.add_argument("--stdin", action="store_true", help="scan text from stdin")
    a = ap.parse_args()

    if a.stdin:
        text = sys.stdin.read()
    else:
        cmd = ["git", "diff", "--cached", "-U0"] if a.staged else ["git", "diff", "-U0", a.diff]
        text = added_lines(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)

    hits = find_secrets(text)
    if hits:
        print("Secret scan: BLOCKED")
        for name, preview in hits:
            print(f"  - {name}: {preview}")
        print("Remove it, rotate the key, and keep secrets in a vault / CI secrets.")
        return 1
    print("Secret scan: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
