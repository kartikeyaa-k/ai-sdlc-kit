#!/usr/bin/env bash
# One-time setup for a new developer, run from the repo root:  ./scripts/setup.sh
set -euo pipefail
ok()   { printf "  ✅ %s\n" "$1"; }
fail() { printf "  ❌ %s\n" "$1"; exit 1; }

echo "AI SDLC kit: laptop setup"
command -v git     >/dev/null || fail "git not found"
command -v python3 >/dev/null || fail "python3 not found (the Claude Code hooks need it)"; ok "python3 $(python3 -V | cut -d' ' -f2)"
command -v flutter >/dev/null && ok "flutter found" || echo "  ⚠️  flutter not found: install it before building the app"
command -v claude  >/dev/null && ok "Claude Code CLI found" || echo "  ⚠️  Claude Code CLI not found: the VS Code extension still works"

git config core.hooksPath .githooks && ok "git pre-commit secret check on"
python3 -m unittest discover -s tests -q 2>/dev/null && ok "hooks and gates self-test passed" || fail "self-test failed"
command -v flutter >/dev/null && flutter pub get >/dev/null && ok "flutter packages fetched" || true

cat <<'MSG'

Next:
  1. Open the folder in VS Code → Claude Code panel → sign in with the company account
  2. Trust the folder, then /plugin → Install ai-sdlc (once)
  3. git checkout -b feature/<name>  →  ask Claude for the change  →  /ai-sdlc:intent → /ai-sdlc:spec → /ai-sdlc:plan
MSG
