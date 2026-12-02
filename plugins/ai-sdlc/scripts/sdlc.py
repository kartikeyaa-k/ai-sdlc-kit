"""Shared helpers for reading spec folders (intent / spec / plan)."""
from __future__ import annotations

import re
from pathlib import Path

STATUS_RE = re.compile(r"^Status:\s*(\w+)", re.M | re.I)
BRANCH_RE = re.compile(r"^Branch:\s*(\S+)", re.M | re.I)
CLARIFY = "[NEEDS CLARIFICATION"


def status(path: Path) -> str:
    if not path.is_file():
        return "missing"
    m = STATUS_RE.search(path.read_text(encoding="utf-8"))
    return m.group(1).lower() if m else "unknown"


def plan_branch(path: Path) -> str | None:
    if not path.is_file():
        return None
    m = BRANCH_RE.search(path.read_text(encoding="utf-8"))
    return m.group(1) if m else None


def approved_plan_for_branch(root: Path, branch: str) -> Path | None:
    """Return the approved plan.md whose Branch: matches, if any."""
    for plan in sorted((root / "specs").glob("*/plan.md")):
        if plan.parent.name.startswith("_"):
            continue
        if plan_branch(plan) == branch and status(plan) == "approved":
            return plan
    return None


def check_spec_folder(folder: Path) -> list[str]:
    """Problems that should block a merge. Empty list = OK."""
    problems = []
    for name in ("intent.md", "spec.md", "plan.md"):
        s = status(folder / name)
        if s == "missing":
            problems.append(f"{folder.name}/{name} is missing")
        elif s != "approved":
            problems.append(f"{folder.name}/{name} is '{s}', needs 'approved'")
    spec = folder / "spec.md"
    if spec.is_file() and CLARIFY in spec.read_text(encoding="utf-8"):
        problems.append(f"{folder.name}/spec.md still has [NEEDS CLARIFICATION] items")
    return problems
