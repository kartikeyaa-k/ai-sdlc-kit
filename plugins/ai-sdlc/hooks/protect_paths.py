#!/usr/bin/env python3
"""Claude Code PreToolUse hook: stop the agent changing protected files
(through Edit/Write or a shell command).

Claude Code sends the tool call as JSON on stdin. Exit code 2 blocks the
call and shows stderr to the agent, so it explains and asks a human instead.
Protected paths come from the repo's .ai-sdlc.json (defaults in kit_config.py):
regulated code, secrets, CI and review rules.
"""
import fnmatch
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import kit_config  # noqa: E402
from bash_writes import tool_paths  # noqa: E402



def main() -> int:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0  # never break the session on bad input
    cwd = event.get("cwd", "")
    patterns = kit_config.load(cwd or None)["protected_paths"]
    for path in tool_paths(event):
        for pattern in patterns:
            if fnmatch.fnmatch(path, pattern) or fnmatch.fnmatch(path, pattern.rstrip("*") + "**"):
                print(
                    f"Blocked: '{path}' is protected ({pattern}). "
                    "Propose the change in chat and ask a code owner to apply it.",
                    file=sys.stderr,
                )
                return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
