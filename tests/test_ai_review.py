import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins" / "ai-sdlc" / "scripts"))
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


DIFF = """diff --git a/lib/a.dart b/lib/a.dart
--- a/lib/a.dart
+++ b/lib/a.dart
@@ -10,3 +10,4 @@ class A {
   keep();
-  old();
+  newOne();
+  another();
"""


class InlineCommentsTest(unittest.TestCase):
    def test_diff_lines_maps_new_file_lines(self):
        self.assertEqual(ai_review.diff_lines(DIFF), {"lib/a.dart": {10, 11, 12}})

    def test_parse_review_json_with_fences(self):
        text = '```json\n{"summary": "S", "comments": [{"path": "lib/a.dart", "line": 11, "body": "B"}]}\n```'
        summary, comments = ai_review.parse_review(text)
        self.assertEqual(summary, "S")
        self.assertEqual(comments[0]["line"], 11)

    def test_parse_review_falls_back_to_text(self):
        self.assertEqual(ai_review.parse_review("plain review"), ("plain review", []))

    def test_only_valid_lines_go_inline(self):
        inline, other = ai_review.split_comments(
            [{"path": "lib/a.dart", "line": 11, "body": "ok"},
             {"path": "lib/a.dart", "line": 99, "body": "outside diff"}],
            ai_review.diff_lines(DIFF))
        self.assertEqual([c["line"] for c in inline], [11])
        self.assertEqual(inline[0]["side"], "RIGHT")
        self.assertIn("lib/a.dart:99", other[0])
