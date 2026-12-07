import tempfile
import unittest
from pathlib import Path

from tests.helpers import load

ed = load("prosetwin-learn", "edits")

DRAFT = "# 지원 동기\n\n열정을 가지고 기여하고 싶습니다. 사서로 5년 일했습니다.\n"
FINAL = "# 지원 동기\n\n사서로 5년 일했습니다. 이용자가 막히는 곳을 검색 결과까지 고쳐 보고 싶습니다.\n"


class EditsTest(unittest.TestCase):
    def test_change_rate_bounds(self):
        self.assertEqual(ed.change_rate("같은 글입니다.", "같은 글입니다."), 0.0)
        self.assertEqual(ed.change_rate("", ""), 0.0)
        self.assertEqual(ed.change_rate("가나다", "라마바"), 1.0)
        self.assertEqual(ed.change_rate("**굵게** 썼습니다.", "굵게 썼습니다."), 0.0)

    def test_changed_sentences(self):
        pairs = ed.changed_sentences(DRAFT, FINAL)
        self.assertIn(("열정을 가지고 기여하고 싶습니다.", ""), pairs)
        self.assertIn(("", "이용자가 막히는 곳을 검색 결과까지 고쳐 보고 싶습니다."), pairs)
        self.assertNotIn("사서로 5년 일했습니다.", [a for a, _ in pairs])

    def test_record_and_summary(self):
        with tempfile.TemporaryDirectory() as d:
            p1 = ed.record(d, "apply", "지원 동기", DRAFT, FINAL, "2026-11-01")
            p2 = ed.record(d, "apply", "지원 동기", DRAFT, DRAFT, "2026-11-01")
            self.assertEqual(p1.name, "2026-11-01-지원-동기.md")
            self.assertEqual(p2.name, "2026-11-01-지원-동기-2.md")
            text = p1.read_text(encoding="utf-8")
            self.assertIn("- 삭제: 열정을 가지고 기여하고 싶습니다.", text)
            self.assertIn("## 규칙 후보", text)
            s = ed.summary(d, "apply")
            self.assertEqual(len(s["edits"]), 2)
            self.assertEqual(s["by_register"]["apply"]["second_half_mean"], 0.0)


if __name__ == "__main__":
    unittest.main()
