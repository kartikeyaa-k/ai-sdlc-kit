"""Per-repo settings for the ai-sdlc plugin.

Each app repo may add `.ai-sdlc.json` at its root to say where its regulated
code lives. Anything not set falls back to these defaults.
"""
from __future__ import annotations

import json
from pathlib import Path

DEFAULTS = {
    # The agent may never edit these (humans propose, code owners apply).
    "protected_paths": [
        "lib/core/security/*", "lib/features/payments/*", "lib/features/auth/*",
        "lib/features/kyc/*", ".github/workflows/*", ".github/CODEOWNERS",
        "*.env", "*.jks", "*.keystore",
        "ios/Runner/GoogleService-Info.plist", "android/app/google-services.json",
    ],
    # App code that needs an approved plan before the agent may edit it.
    "plan_gated_paths": ["lib/"],
    # Exact fake values that may appear in committed files (docs, demos).
    # Only the commit / CI scan honours this; chat and agent edits never do.
    "allow_test_values": [],
    # Path prefix (or glob) -> risk points, used by the risk score.
    "risk_rules": [
        ["lib/features/payments/**", 50, "touches payments"],
        ["lib/features/auth/**", 50, "touches authentication"],
        ["lib/features/kyc/**", 50, "touches KYC / identity"],
        ["lib/core/security/**", 50, "touches security / crypto"],
        ["lib/core/network/**", 25, "touches networking layer"],
        ["lib/core/storage/**", 25, "touches local storage"],
        ["pubspec.yaml", 20, "changes dependencies"],
        ["android/**", 15, "touches native Android"],
        ["ios/**", 15, "touches native iOS"],
        [".github/**", 20, "changes CI / review rules"],
        [".claude/**", 20, "changes AI agent rules"],
        [".ai-sdlc.json", 20, "changes AI agent rules"],
        ["CLAUDE.md", 20, "changes AI agent rules"],
    ],
}


def load(root: str | Path | None = None) -> dict:
    cfg = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()}
    path = Path(root or ".") / ".ai-sdlc.json"
    if path.is_file():
        try:
            cfg.update(json.loads(path.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            pass  # a broken config never disables the defaults
    return cfg
