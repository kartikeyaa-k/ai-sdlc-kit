#!/usr/bin/env python3
"""Claude Code PreToolUse hook: no app code before an approved plan.

Edits under lib/ (through Edit/Write or a shell command) are allowed only when specs/*/plan.md has
`Branch: <current branch>` and `Status: approved`.
Specs, tests and docs can always be edited, so the agent can still help
write the intent, spec, plan and failing tests.

Escape hatch for spikes: export SDLC_PLAN_GATE=off
"""
import json
import re
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import kit_config  # noqa: E402
from sdlc import approved_plan_for_branch  # noqa: E402
from bash_writes import tool_paths  # noqa: E402



def current_branch(cwd: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", cwd, "rev-parse", "--abbrev-ref", "HEAD"],
                             capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return None
    b = out.stdout.strip()
    return b if out.returncode == 0 and b and b != "HEAD" else None


APPROVE_RE = re.compile(r"^\s*Status:\s*approved\b", re.M | re.I)


def agent_self_approves(event: dict) -> bool:
    """True if the agent tries to mark an intent/spec/plan as approved.

    Approval is a human decision: a person edits the file, the agent never does.
    """
    ti = event.get("tool_input") or {}
    if event.get("tool_name") == "Bash":
        cmd = ti.get("command", "")
        return "specs" in cmd and bool(re.search(r"Status:\s*approved", cmd, re.I))
    if "specs/" not in (ti.get("file_path") or "").replace("\\", "/"):
        return False
    texts = [ti.get("content", ""), ti.get("new_string", "")]
    texts += [e.get("new_string", "") for e in ti.get("edits") or []]
    return any(APPROVE_RE.search(t or "") for t in texts)


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    if agent_self_approves(event):
        print(
            "Blocked: only a human can approve. Ask the product owner (intent, spec) "
            "or tech lead (plan) to set 'Status: approved' themselves.",
            file=sys.stderr,
        )
        return 2
    if os.environ.get("SDLC_PLAN_GATE", "").lower() == "off":
        return 0
    cwd = event.get("cwd") or os.getcwd()
    gated = tuple(kit_config.load(cwd)["plan_gated_paths"])
    hits = [p for p in tool_paths(event) if p.startswith(gated)]
    if not hits:
        return 0
    branch = current_branch(cwd)
    if branch is None:
        return 0  # not a git repo / detached: don't block
    if approved_plan_for_branch(Path(cwd), branch):
        return 0
    print(
        f"Blocked: no approved plan for branch '{branch}' (would change {hits[0]}). "
        "Run /ai-sdlc:intent → /ai-sdlc:spec → /ai-sdlc:plan, then a human sets 'Status: approved' in plan.md. "
        "You can still edit specs/ and test/.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
