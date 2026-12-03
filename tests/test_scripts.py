import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins" / "ai-sdlc" / "scripts"))

import ai_metrics  # noqa: E402
import risk_score  # noqa: E402

HOOK = ROOT / "plugins" / "ai-sdlc" / "hooks" / "protect_paths.py"


class RiskScoreTest(unittest.TestCase):
    def level(self, numstat: str) -> str:
        return risk_score.score(risk_score.parse_numstat(numstat)).level

    def test_ui_change_is_low(self):
        self.assertEqual(self.level("10\t2\tlib/features/home/home_page.dart"), "low")

    def test_payments_is_high(self):
        self.assertEqual(self.level("5\t1\tlib/features/payments/transfer.dart"), "high")

    def test_network_is_medium(self):
        self.assertEqual(self.level("5\t1\tlib/core/network/client.dart"), "medium")

    def test_tests_and_docs_do_not_add_risk(self):
        numstat = "50\t0\ttest/payments/transfer_test.dart\n3\t0\tdocs/notes.md"
        self.assertEqual(self.level(numstat), "low")

    def test_big_diff_bumps_risk(self):
        self.assertEqual(self.level("300\t200\tlib/features/home/home_page.dart"), "medium")

    def test_same_rule_counted_once(self):
        numstat = "1\t1\tlib/core/network/a.dart\n1\t1\tlib/core/network/b.dart"
        self.assertEqual(risk_score.score(risk_score.parse_numstat(numstat)).score, 25)

    def test_binary_files_parse(self):
        self.assertEqual(risk_score.parse_numstat("-\t-\tassets/logo.png"), [("assets/logo.png", 0)])


class AiMetricsTest(unittest.TestCase):
    def test_counts_trailers(self):
        raw = (
            "a\x1fSara\x1fAdd login\n\nAI-Assisted: yes\x1e"
            "b\x1fOmar\x1fFix bug\n\nCo-Authored-By: Claude <noreply@anthropic.com>\x1e"
            "c\x1fOmar\x1fManual change\x1e"
        )
        r = ai_metrics.report(ai_metrics.parse_log(raw))
        self.assertEqual(r["commits"], 3)
        self.assertEqual(r["ai_assisted"], 2)
        self.assertEqual(r["ai_share_pct"], 66.7)


class HookTest(unittest.TestCase):
    def run_hook(self, path: str) -> int:
        event = {"cwd": "/repo", "tool_name": "Edit", "tool_input": {"file_path": path}}
        p = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event),
                           capture_output=True, text=True)
        return p.returncode

    def test_blocks_payments(self):
        self.assertEqual(self.run_hook("/repo/lib/features/payments/transfer.dart"), 2)

    def test_blocks_nested_security(self):
        self.assertEqual(self.run_hook("/repo/lib/core/security/crypto/aes.dart"), 2)

    def test_blocks_ci(self):
        self.assertEqual(self.run_hook("/repo/.github/workflows/ci.yml"), 2)

    def test_allows_ui(self):
        self.assertEqual(self.run_hook("/repo/lib/features/home/home_page.dart"), 0)


if __name__ == "__main__":
    unittest.main()


class RepoConfigTest(unittest.TestCase):
    def test_repo_config_adds_protected_path(self):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            Path(t, ".ai-sdlc.json").write_text(json.dumps({"protected_paths": ["lib/pay/*"]}))
            event = {"cwd": t, "tool_name": "Edit", "tool_input": {"file_path": f"{t}/lib/pay/transfer.dart"}}
            p = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event), capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)
            event["tool_input"]["file_path"] = f"{t}/lib/features/payments/x.dart"  # default replaced by repo list
            p = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event), capture_output=True, text=True)
            self.assertEqual(p.returncode, 0)


class ApproveSpecsTest(unittest.TestCase):
    def test_roles(self):
        from approve_specs import files_to_approve, approve_text
        changed = ["specs/s/intent.md", "specs/s/spec.md", "specs/s/plan.md", "lib/a.dart"]
        appr = {"intent": ["po"], "spec": ["po"], "plan": ["lead"]}
        self.assertEqual(files_to_approve("po", changed, appr), ["specs/s/intent.md", "specs/s/spec.md"])
        self.assertEqual(files_to_approve("lead", changed, appr), ["specs/s/plan.md"])
        self.assertEqual(files_to_approve("dev", changed, appr), [])
        self.assertIn("Status: approved", approve_text("# Plan\nStatus: draft\nBranch: x\n"))
