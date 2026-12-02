#!/usr/bin/env python3
"""Claude Code hook: block secrets and customer personal data in prompts and agent writes.

UserPromptSubmit → scans the developer's message; exit 2 blocks and erases it.
PreToolUse (Edit/Write/MultiEdit/Bash) → scans file content and commands.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from secrets_scan import find_secrets  # noqa: E402


def texts(event: dict) -> list[str]:
    if event.get("hook_event_name") == "UserPromptSubmit":
        return [event.get("prompt", "")]
    ti = event.get("tool_input") or {}
    out = [ti.get(k, "") for k in ("content", "new_string", "command")]
    out += [e.get("new_string", "") for e in ti.get("edits", []) if isinstance(e, dict)]
    return [t for t in out if isinstance(t, str)]


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    hits = [h for t in texts(event) for h in find_secrets(t)]
    if not hits:
        return 0
    kinds = ", ".join(sorted({name for name, _ in hits}))
    where = "your message" if event.get("hook_event_name") == "UserPromptSubmit" else "this change"
    print(f"Blocked: {where} contains sensitive data ({kinds}). Never put credentials or customer "
          "data into chat or code: use a vault / CI secrets, and synthetic test data.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
