import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins" / "ai-sdlc" / "scripts"))
import ai_quality_report as q  # noqa: E402


def row(n, ai, risk, hours, reverted=False, bug=False):
    return {"number": n, "ai": ai, "risk": risk, "review_hours": hours, "reverted": reverted, "bug": bug}


class ClassifyTest(unittest.TestCase):
    def test_ai_detection_from_trailers(self):
        self.assertTrue(q.is_ai(["Add X\n\nAI-Assisted: yes"]))
        self.assertTrue(q.is_ai(["Fix\n\nCo-Authored-By: Claude <noreply@anthropic.com>"]))
        self.assertFalse(q.is_ai(["Manual change"]))

    def test_risk_label(self):
        self.assertEqual(q.risk_of(["bug", "risk:high"]), "high")
        self.assertEqual(q.risk_of([]), "unlabelled")

    def test_reverts_and_bugs(self):
        prs = [{"body": "Reverts acme/app#12"}, {"body": "Reverts #7"}, {"body": "no"}]
        self.assertEqual(q.reverted_numbers(prs, "acme/app"), {12, 7})
        issues = [{"title": "Crash on login", "body": "Introduced by #12"}]
        self.assertEqual(q.bug_numbers(issues), {12})


class SummaryTest(unittest.TestCase):
    def setUp(self):
        self.s = q.summarize([
            row(1, True, "low", 2.0), row(2, True, "high", 6.0, reverted=True),
            row(3, False, "high", 10.0), row(4, False, "low", 4.0, bug=True)])

    def test_overall(self):
        self.assertEqual(self.s["total"], 4)
        self.assertEqual(self.s["ai_share"], 50.0)
        self.assertEqual(self.s["ai"]["revert_rate"], 50.0)
        self.assertEqual(self.s["human"]["bug_rate"], 50.0)
        self.assertEqual(self.s["ai"]["median_review_hours"], 4.0)

    def test_by_risk(self):
        high = self.s["by_risk"]["high"]
        self.assertEqual(high["prs"], 2)
        self.assertEqual(high["ai"]["revert_rate"], 100.0)
        self.assertEqual(high["human"]["revert_rate"], 0.0)

    def test_markdown(self):
        md = q.to_markdown(self.s, 30)
        self.assertIn("AI quality report (last 30 days)", md)
        self.assertIn("| high | 2 | 50.0% |", md)

    def test_empty(self):
        self.assertIn("0 merged PRs", q.to_markdown(q.summarize([]), 30))


if __name__ == "__main__":
    unittest.main()
