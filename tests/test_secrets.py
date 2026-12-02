import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import secrets_scan  # noqa: E402

HOOK = ROOT / ".claude" / "hooks" / "block_secrets.py"
PROTECT = ROOT / ".claude" / "hooks" / "protect_paths.py"

# Fake keys are assembled at runtime, so this file never contains one literally.
FAKE = {
    "anthropic": "sk-" + "ant-" + "api03-" + "A1b2C3d4" * 4,
    "github": "gh" + "p_" + "Z9y8X7w6" * 5,
    "aws": "AK" + "IA" + "ABCDEFGH" + "IJKLMNOP",
    "private": "-----BEGIN " + "RSA PRIVATE KEY-----",
}


def run_hook(event: dict) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event),
                          capture_output=True, text=True)


class ScannerTest(unittest.TestCase):
    def test_finds_each_kind(self):
        for name, key in FAKE.items():
            with self.subTest(name):
                self.assertTrue(secrets_scan.find_secrets(f"key = '{key}'"))

    def test_clean_text(self):
        self.assertEqual(secrets_scan.find_secrets("balanceInFils = 1234550; sk-short"), [])

    def test_masks_output(self):
        (_, preview), = secrets_scan.find_secrets(FAKE["anthropic"])
        self.assertNotIn(FAKE["anthropic"], preview)
        self.assertTrue(preview.endswith("…"))

    def test_only_added_lines_count(self):
        diff = f"--- a/x\n+++ b/x\n-old {FAKE['aws']}\n+new line\n"
        self.assertEqual(secrets_scan.find_secrets(secrets_scan.added_lines(diff)), [])


class PromptHookTest(unittest.TestCase):
    def test_blocks_key_pasted_in_chat(self):
        p = run_hook({"hook_event_name": "UserPromptSubmit",
                      "prompt": f"use this key {FAKE['anthropic']} for the API"})
        self.assertEqual(p.returncode, 2)
        self.assertIn("your message contains a secret", p.stderr)
        self.assertNotIn(FAKE["anthropic"], p.stderr)

    def test_allows_normal_prompt(self):
        p = run_hook({"hook_event_name": "UserPromptSubmit", "prompt": "add a Transfer button"})
        self.assertEqual(p.returncode, 0)


class WriteHookTest(unittest.TestCase):
    def test_blocks_key_written_to_file(self):
        p = run_hook({"hook_event_name": "PreToolUse", "tool_name": "Write",
                      "tool_input": {"file_path": "/r/lib/api.dart",
                                     "content": f"const key = '{FAKE['github']}';"}})
        self.assertEqual(p.returncode, 2)

    def test_blocks_key_in_multiedit(self):
        p = run_hook({"hook_event_name": "PreToolUse", "tool_name": "MultiEdit",
                      "tool_input": {"edits": [{"new_string": FAKE["private"]}]}})
        self.assertEqual(p.returncode, 2)

    def test_blocks_key_in_shell_command(self):
        p = run_hook({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                      "tool_input": {"command": f"export AWS_KEY={FAKE['aws']}"}})
        self.assertEqual(p.returncode, 2)

    def test_allows_normal_edit(self):
        p = run_hook({"hook_event_name": "PreToolUse", "tool_name": "Edit",
                      "tool_input": {"new_string": "final hidden = true;"}})
        self.assertEqual(p.returncode, 0)


class PreCommitTest(unittest.TestCase):
    def test_staged_key_blocks_commit(self):
        with tempfile.TemporaryDirectory() as t:
            git = lambda *a: subprocess.run(["git", "-C", t, *a], capture_output=True, text=True)
            git("init", "-q")
            Path(t, "config.dart").write_text(f"const k = '{FAKE['anthropic']}';\n")
            git("add", ".")
            p = subprocess.run([sys.executable, str(ROOT / "scripts" / "secrets_scan.py"), "--staged"],
                               cwd=t, capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            self.assertIn("Anthropic API key", p.stdout)


class ProtectedPathsTest(unittest.TestCase):
    def run_protect(self, rel):
        e = {"cwd": "/repo", "tool_name": "Edit", "tool_input": {"file_path": f"/repo/{rel}"}}
        return subprocess.run([sys.executable, str(PROTECT)], input=json.dumps(e),
                              capture_output=True, text=True).returncode

    def test_auth_and_kyc_are_locked(self):
        self.assertEqual(self.run_protect("lib/features/auth/login.dart"), 2)
        self.assertEqual(self.run_protect("lib/features/kyc/id_check.dart"), 2)


if __name__ == "__main__":
    unittest.main()
