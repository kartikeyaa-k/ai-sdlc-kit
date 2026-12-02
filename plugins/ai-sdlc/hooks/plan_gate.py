#!/usr/bin/env python3
"""Claude Code PreToolUse hook: no app code before an approved plan.

Edits under lib/ are allowed only when specs/*/plan.md has
`Branch: <current branch>` and `Status: approved`.
Specs, tests and docs can always be edited, so the agent can still help
write the intent, spec, plan and failing tests.

Escape hatch for spikes: export SDLC_PLAN_GATE=off
"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import kit_config  # noqa: E402
from sdlc import approved_plan_for_branch  # noqa: E402



def current_branch(cwd: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", cwd, "rev-parse", "--abbrev-ref", "HEAD"],
                             capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return None
    b = out.stdout.strip()
    return b if out.returncode == 0 and b and b != "HEAD" else None


def main() -> int:
    if os.environ.get("SDLC_PLAN_GATE", "").lower() == "off":
        return 0
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    cwd = event.get("cwd") or os.getcwd()
    path = (event.get("tool_input") or {}).get("file_path", "")
    root = cwd.rstrip("/") + "/"
    if path.startswith(root):
        path = path[len(root):]
    if not path.startswith(tuple(kit_config.load(cwd)["plan_gated_paths"])):
        return 0
    branch = current_branch(cwd)
    if branch is None:
        return 0  # not a git repo / detached: don't block
    if approved_plan_for_branch(Path(cwd), branch):
        return 0
    print(
        f"Blocked: no approved plan for branch '{branch}'. "
        "Run /intent → /spec → /plan, then a human sets 'Status: approved' in plan.md. "
        "You can still edit specs/ and test/.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
