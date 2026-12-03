"""Which files might a shell command write?

The guard hooks see Edit/Write calls directly, but an agent can also change a
file from Bash (`python3 - <<EOF ... open(p,'w')`, `sed -i`, `cat > file`,
`cp`, `mv`, `rm`...). This module returns the paths such a command may write,
so the same plan gate and locked-path rules apply to Bash.

It is deliberately cautious: when a command looks like it writes, every
path-like token in it counts. CI (spec gate, code owners) stays the backstop.
"""
from __future__ import annotations

import re

# `> file` / `>> file` (not `2>&1`, not `>/dev/null`)
_REDIRECT = re.compile(r"(?<![0-9&>])>>?\s*(?!&)([^\s;&|<>()]+)")
_TEE = re.compile(r"\btee\s+(?:-a\s+)?([^\s;&|<>()]+)")
# Commands that write to files named anywhere in their arguments
_WRITERS = re.compile(
    r"(?:^|[\s;&|(])(?:sed\s+(?:-[a-zA-Z]*\s+)*-i|perl\s+-[a-zA-Z]*i|cp|mv|rm|rmdir|touch|truncate|"
    r"install|ln|dd|patch|unzip|tar|rsync|git\s+(?:apply|checkout|restore|mv|rm)|"
    r"dart\s+fix|flutter\s+create)\b"
)
# Interpreters that write files from inline code
_INTERP = re.compile(r"(?:^|[\s;&|(])(?:python3?|node|ruby|perl|deno|bun|dart|php|awk)\b")
_INTERP_WRITE = re.compile(
    r"open\(|\.write|write_text|write_bytes|writeFile|appendFile|File\.write|"
    r"shutil\.|os\.(?:remove|rename|replace)|unlink|copyfile|>"
)
_PATHLIKE = re.compile(r"[A-Za-z0-9_.\-]+(?:/[A-Za-z0-9_.\-*]+)+|[A-Za-z0-9_\-]+\.[A-Za-z0-9]+")


def _clean(token: str, cwd: str) -> str:
    t = token.strip("'\"`")
    root = cwd.rstrip("/") + "/" if cwd else ""
    if root and t.startswith(root):
        t = t[len(root):]
    while t.startswith("./"):
        t = t[2:]
    return t


def write_targets(command: str, cwd: str = "") -> list[str]:
    """Paths (relative to cwd where possible) the command may write."""
    if not command:
        return []
    found: set[str] = set()
    for rx in (_REDIRECT, _TEE):
        for m in rx.finditer(command):
            if m.group(1) != "/dev/null":
                found.add(m.group(1))
    broad = bool(_WRITERS.search(command)) or (
        bool(_INTERP.search(command)) and bool(_INTERP_WRITE.search(command))
    )
    if broad:
        found.update(_PATHLIKE.findall(command))
    return sorted({_clean(t, cwd) for t in found if t})


def tool_paths(event: dict) -> list[str]:
    """Paths a PreToolUse event may write: file_path for Edit/Write, targets for Bash."""
    cwd = event.get("cwd") or ""
    ti = event.get("tool_input") or {}
    if event.get("tool_name") == "Bash":
        return write_targets(ti.get("command", ""), cwd)
    p = ti.get("file_path", "")
    return [_clean(p, cwd)] if p else []
