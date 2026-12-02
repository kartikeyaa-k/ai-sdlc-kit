import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ai_review  # noqa: E402


class BuildPromptTest(unittest.TestCase):
    def test_includes_rules_checklist_and_diff(self):
        p = ai_review.build_prompt("+ new line", "CHECKLIST", "RULES", "Title", "Body")
        for part in ("CHECKLIST", "RULES", "+ new line", "Title", "Never approve"):
            self.assertIn(part, p)

    def test_truncates_huge_diff(self):
        p = ai_review.build_prompt("x" * (ai_review.MAX_DIFF_CHARS + 500), "c", "r", "t", "b")
        self.assertIn("Diff truncated", p)
        self.assertLess(len(p), ai_review.MAX_DIFF_CHARS + 3000)


if __name__ == "__main__":
    unittest.main()
