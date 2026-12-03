#!/usr/bin/env python3
"""Find API keys, tokens, private keys and customer personal data in text.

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
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_config  # noqa: E402

PATTERNS: list[tuple[str, re.Pattern]] = [
    ("Anthropic API key", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("OpenAI API key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{32,}")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}")),
    ("Stripe live key", re.compile(r"\b[sr]k_live_[A-Za-z0-9]{20,}")),
    ("API key (sk-…)", re.compile(r"\bsk-(?!ant-)[A-Za-z0-9]+-[A-Za-z0-9_\-]{20,}")),
    ("Private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY")),
]


# Customer personal data that must never reach an AI model, code or git.
PII_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("Emirates ID", re.compile(r"\b784[- ]?\d{4}[- ]?\d{7}[- ]?\d\b")),
    ("IBAN (UAE)", re.compile(r"\bAE\d{2}(?:[ ]?\d){19}\b")),
]
CARD_RX = re.compile(r"\b(?:\d[ -]?){14,18}\d\b")


def luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


def card_numbers(text: str) -> list[str]:
    out = []
    for m in CARD_RX.finditer(text or ""):
        digits = re.sub(r"[ -]", "", m.group(0))
        if len(digits) in (15, 16) and digits[0] in "3456" and luhn_ok(digits):
            out.append(m.group(0))
    return out


def mask(s: str) -> str:
    return s[:8] + "…" if len(s) > 8 else "…"


def find_secrets(text: str, allow: frozenset[str] = frozenset()) -> list[tuple[str, str]]:
    """Hits as (kind, masked preview). `allow` = exact known-fake test values to skip."""
    hits = []
    for name, rx in PATTERNS + PII_PATTERNS:
        for m in rx.finditer(text or ""):
            if m.group(0) not in allow:
                hits.append((name, mask(m.group(0))))
    hits += [("Payment card number", mask(c)) for c in card_numbers(text) if c not in allow]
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

    # Files in git may contain documented fake test values, listed exactly in
    # .ai-sdlc.json (owned by code owners). Chat and agent edits get no allowlist.
    allow = frozenset() if a.stdin else frozenset(kit_config.load().get("allow_test_values", []))
    hits = find_secrets(text, allow)
    if hits:
        print("Secret scan: BLOCKED")
        for name, preview in hits:
            print(f"  - {name}: {preview}")
        print("Remove it. Keys: rotate and keep them in a vault / CI secrets. Customer data: use synthetic test data.")
        return 1
    print("Secret scan: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
