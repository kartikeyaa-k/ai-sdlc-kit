import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins" / "ai-sdlc" / "scripts"))

import check_spec_link  # noqa: E402
import incident_to_intent  # noqa: E402

PLAN_GATE = ROOT / "plugins" / "ai-sdlc" / "hooks" / "plan_gate.py"


def write_spec(root: Path, slug: str, intent="approved", spec="approved", plan="approved",
               branch="feature/x", clarify=False):
    d = root / "specs" / slug
    d.mkdir(parents=True)
    (d / "intent.md").write_text(f"# Intent\nStatus: {intent}\n")
    extra = "\n[NEEDS CLARIFICATION: daily limit?]\n" if clarify else ""
    (d / "spec.md").write_text(f"# Spec\nStatus: {spec}\n{extra}")
    (d / "plan.md").write_text(f"# Plan\nBranch: {branch}\nStatus: {plan}\n")
    return d


class SpecLinkTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_non_app_change_needs_no_spec(self):
        self.assertEqual(check_spec_link.check("", ["docs/a.md", "test/x_test.dart"], self.root), [])

    def test_app_change_without_link_blocked(self):
        self.assertTrue(check_spec_link.check("fix", ["lib/a.dart"], self.root))

    def test_approved_spec_passes(self):
        write_spec(self.root, "2026-12-02-transfer")
        body = "Adds transfer\n\nSpec: specs/2026-12-02-transfer\n"
        self.assertEqual(check_spec_link.check(body, ["lib/a.dart"], self.root), [])

    def test_draft_plan_blocked(self):
        write_spec(self.root, "s1", plan="draft")
        problems = check_spec_link.check("Spec: specs/s1", ["lib/a.dart"], self.root)
        self.assertTrue(any("plan.md" in p for p in problems))

    def test_open_clarification_blocked(self):
        write_spec(self.root, "s2", clarify=True)
        problems = check_spec_link.check("Spec: specs/s2", ["lib/a.dart"], self.root)
        self.assertTrue(any("NEEDS CLARIFICATION" in p for p in problems))

    def test_missing_folder_blocked(self):
        self.assertTrue(check_spec_link.check("Spec: specs/nope", ["lib/a.dart"], self.root))

    def test_no_spec_label_exempts(self):
        self.assertEqual(check_spec_link.check("chore no-spec: bump copyright", ["lib/a.dart"], self.root), [])


class IncidentTest(unittest.TestCase):
    INC = {"title": "Crash in TransferPage.onConfirm", "source": "Crashlytics",
           "severity": "high", "count": 412, "first_seen": "2026-12-01",
           "link": "https://example.com/issue/1", "stacktrace": "Null check operator..."}

    def test_creates_intent(self):
        with tempfile.TemporaryDirectory() as t:
            p = incident_to_intent.create(self.INC, Path(t), "2026-12-02")
            text = p.read_text()
            self.assertEqual(p.parent.name, "2026-12-02-crash-in-transferpage-onconfirm")
            self.assertIn("Origin: production incident (Crashlytics, severity high)", text)
            self.assertIn("Status: draft", text)
            self.assertIn("412 occurrences", text)

    def test_never_overwrites(self):
        with tempfile.TemporaryDirectory() as t:
            a = incident_to_intent.create(self.INC, Path(t), "2026-12-02")
            b = incident_to_intent.create(self.INC, Path(t), "2026-12-02")
            self.assertNotEqual(a, b)
            self.assertTrue(a.exists() and b.exists())

    def test_requires_keys(self):
        with tempfile.TemporaryDirectory() as t, self.assertRaises(ValueError):
            incident_to_intent.create({"title": "x"}, Path(t), "2026-12-02")


class PlanGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git = lambda *a: subprocess.run(["git", "-C", str(self.repo), *a], check=True,
                                        capture_output=True)
        git("init", "-q", "-b", "main")
        git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "init")
        git("checkout", "-q", "-b", "feature/x")

    def tearDown(self):
        self.tmp.cleanup()

    def run_hook(self, rel_path, env_extra=None):
        event = {"cwd": str(self.repo), "tool_name": "Edit",
                 "tool_input": {"file_path": str(self.repo / rel_path)}}
        env = dict(os.environ)
        env.pop("SDLC_PLAN_GATE", None)
        env.update(env_extra or {})
        return subprocess.run([sys.executable, str(PLAN_GATE)], input=json.dumps(event),
                              capture_output=True, text=True, env=env).returncode

    def test_blocks_lib_without_plan(self):
        self.assertEqual(self.run_hook("lib/features/home/home_page.dart"), 2)

    def test_allows_specs_and_tests_without_plan(self):
        self.assertEqual(self.run_hook("specs/s/spec.md"), 0)
        self.assertEqual(self.run_hook("test/home_test.dart"), 0)

    def test_draft_plan_still_blocks(self):
        write_spec(self.repo, "s", plan="draft")
        self.assertEqual(self.run_hook("lib/a.dart"), 2)

    def test_approved_plan_for_other_branch_blocks(self):
        write_spec(self.repo, "s", branch="feature/other")
        self.assertEqual(self.run_hook("lib/a.dart"), 2)

    def test_approved_plan_allows(self):
        write_spec(self.repo, "s")
        self.assertEqual(self.run_hook("lib/a.dart"), 0)

    def test_escape_hatch(self):
        self.assertEqual(self.run_hook("lib/a.dart", {"SDLC_PLAN_GATE": "off"}), 0)


if __name__ == "__main__":
    unittest.main()


class BashWriteGateTest(unittest.TestCase):
    """The agent must not get around the gates by writing files from Bash."""

    def setUp(self):
        self.t = PlanGateTest("test_escape_hatch")
        self.t.setUp()
        self.repo = self.t.repo

    def tearDown(self):
        self.t.tearDown()

    def bash(self, hook, command):
        event = {"cwd": str(self.repo), "tool_name": "Bash", "tool_input": {"command": command}}
        env = dict(os.environ)
        env.pop("SDLC_PLAN_GATE", None)
        return subprocess.run([sys.executable, str(hook)], input=json.dumps(event),
                              capture_output=True, text=True, env=env).returncode

    def test_python_heredoc_write_to_lib_blocked(self):
        cmd = ("python3 - <<'EOF'\np='lib/features/home/presentation/home_page.dart'\n"
               "s=open(p).read()\nopen(p,'w').write(s+'x')\nEOF")
        self.assertEqual(self.bash(PLAN_GATE, cmd), 2)

    def test_redirect_sed_cp_into_lib_blocked(self):
        for cmd in ("cat > lib/a.dart <<EOF\nx\nEOF", "echo x >> ./lib/a.dart",
                    "sed -i '' 's/a/b/' lib/a.dart", "cp /tmp/x.dart lib/a.dart",
                    f"echo x > {self.repo}/lib/a.dart"):
            self.assertEqual(self.bash(PLAN_GATE, cmd), 2, cmd)

    def test_reading_lib_allowed(self):
        for cmd in ("cat lib/main.dart", "flutter analyze 2>&1", "grep -rn Transfer lib/ > /dev/null",
                    "find lib -name '*.dart'", "dart format --output=none lib"):
            self.assertEqual(self.bash(PLAN_GATE, cmd), 0, cmd)

    def test_writes_outside_lib_allowed(self):
        self.assertEqual(self.bash(PLAN_GATE, "echo x > test/a_test.dart"), 0)

    def test_approved_plan_allows_bash_write(self):
        write_spec(self.repo, "s", branch="feature/x")
        self.assertEqual(self.bash(PLAN_GATE, "echo x > lib/a.dart"), 0)

    def test_protected_path_blocked_from_bash(self):
        protect = ROOT / "plugins" / "ai-sdlc" / "hooks" / "protect_paths.py"
        self.assertEqual(self.bash(protect, "sed -i '' 's/1/2/' lib/features/kyc/id_check.dart"), 2)
        self.assertEqual(self.bash(protect, "cat lib/features/kyc/id_check.dart"), 0)


class SelfApprovalTest(unittest.TestCase):
    """The agent can draft specs but never approve them."""

    def run_hook(self, event):
        return subprocess.run([sys.executable, str(PLAN_GATE)], input=json.dumps(event),
                              capture_output=True, text=True).returncode

    def test_edit_to_approved_blocked(self):
        ev = {"cwd": str(ROOT), "tool_name": "Edit", "tool_input": {
            "file_path": f"{ROOT}/specs/x/plan.md", "old_string": "Status: draft", "new_string": "Status: approved"}}
        self.assertEqual(self.run_hook(ev), 2)

    def test_write_approved_plan_blocked(self):
        ev = {"cwd": str(ROOT), "tool_name": "Write", "tool_input": {
            "file_path": "specs/x/plan.md", "content": "# Plan\nStatus: approved\nBranch: x\n"}}
        self.assertEqual(self.run_hook(ev), 2)

    def test_bash_sed_approval_blocked(self):
        ev = {"cwd": str(ROOT), "tool_name": "Bash", "tool_input": {
            "command": "sed -i '' 's/Status: draft/Status: approved/' specs/x/plan.md"}}
        self.assertEqual(self.run_hook(ev), 2)

    def test_drafting_allowed(self):
        ev = {"cwd": str(ROOT), "tool_name": "Write", "tool_input": {
            "file_path": "specs/x/intent.md", "content": "# Intent\nStatus: draft   <!-- draft | approved -->\n"}}
        self.assertEqual(self.run_hook(ev), 0)
