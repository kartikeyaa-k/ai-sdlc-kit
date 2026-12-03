import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins" / "ai-sdlc" / "scripts"))

import secrets_scan  # noqa: E402

HOOK = ROOT / "plugins" / "ai-sdlc" / "hooks" / "block_secrets.py"
PROTECT = ROOT / "plugins" / "ai-sdlc" / "hooks" / "protect_paths.py"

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
        self.assertIn("your message contains sensitive data", p.stderr)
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
            p = subprocess.run([sys.executable, str(ROOT / "plugins" / "ai-sdlc" / "scripts" / "secrets_scan.py"), "--staged"],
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


# Personal-data samples, assembled at runtime (test card = Luhn-valid public test number).
EID = "784" + "-1990-" + "1234567" + "-1"
IBAN = "AE" + "07" + "0331234567890123456"
CARD = "4111 " + " ".join(["1111"] * 3)


class PersonalDataTest(unittest.TestCase):
    def test_detects_emirates_id_iban_and_card(self):
        kinds = {k for k, _ in secrets_scan.find_secrets(f"id {EID} iban {IBAN} card {CARD}")}
        self.assertEqual(kinds, {"Emirates ID", "IBAN (UAE)", "Payment card number"})

    def test_random_long_number_is_not_a_card(self):
        self.assertEqual(secrets_scan.find_secrets("timestamp 1733150000000123 id 4111111111111112"), [])

    def test_prompt_with_customer_data_blocked(self):
        p = run_hook({"hook_event_name": "UserPromptSubmit",
                      "prompt": f"debug this failing payment for card {CARD}"})
        self.assertEqual(p.returncode, 2)
        self.assertIn("sensitive data", p.stderr)


class GenericSkKeyTest(unittest.TestCase):
    def test_generic_sk_key_found(self):
        from secrets_scan import find_secrets
        key = "sk-" + "api-" + "FAKEkeyForTestingOnly1234567890abcd"
        self.assertTrue(find_secrets(f"use this key {key}"))

    def test_plain_words_not_flagged(self):
        from secrets_scan import find_secrets
        self.assertFalse(find_secrets("see the sk-learn-pipeline docs"))


class AllowTestValuesTest(unittest.TestCase):
    def test_allowlisted_value_skipped_only_when_exact(self):
        from secrets_scan import find_secrets
        fake = "784-1990-" + "1234567-1"
        other = "784-1985-" + "7654321-2"
        self.assertFalse(find_secrets(f"id {fake}", frozenset({fake})))
        self.assertTrue(find_secrets(f"id {other}", frozenset({fake})))

    def test_chat_hook_ignores_allowlist(self):
        fake = "784-1990-" + "1234567-1"
        event = {"hook_event_name": "UserPromptSubmit", "prompt": f"customer {fake}", "cwd": str(ROOT)}
        p = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event), capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
