import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tests.helpers import PACK, load

ms = load("prosetwin-build", "measure")
ck = load("prosetwin-check", "check")


def docs(register):
    return [(p.name, p.read_text(encoding="utf-8")) for p in sorted((PACK / "corpus" / register).glob("*.md"))]


class MeasureTest(unittest.TestCase):
    def test_quartiles(self):
        self.assertIsNone(ms.quartiles([]))
        self.assertEqual(ms.quartiles([5.0]), (5.0, 5.0, 5.0))
        self.assertEqual(ms.quartiles([1.0, 2.0, 3.0, 4.0, 5.0]), (2.0, 3.0, 4.0))

    def test_summary_shape(self):
        s = ms.measure_docs(docs("apply"), "formal")["summary"]
        self.assertEqual(s["documents"], 3)
        self.assertEqual(set(s["endings"]), {"formal"})
        self.assertEqual(len(s["avg_len_doc"]), 5)
        self.assertLessEqual(s["avg_len_doc"][0], s["avg_len_doc"][4])

    def test_style_mismatch_warns(self):
        s = ms.measure_docs(docs("blog"), "formal")["summary"]
        self.assertTrue(any("style" in w for w in s["warnings"]))

    def test_draft_rules_let_own_corpus_pass(self):
        sig = r"((?<![가-힣])사실(?!상)|(?:^|\s)즉,|\([^()]{2,60}[.?!]\))"
        for register, style, signature in (("apply", "formal", None), ("blog", "plain", sig)):
            d = docs(register)
            s = ms.measure_docs(d, style, signature)["summary"]
            rules = ms.draft_rules(s, register, ms.absent_phrases(d, ["다양한", "반납", "할 수 있었습니다"]), signature)
            ck.validate_rules(rules)
            want = ["다양한", "할 수 있었습니다"] if style == "formal" else ["다양한"]
            self.assertEqual(rules["rules"][0]["words"], want)
            for name, text in d:
                self.assertEqual(ck.check_text(text, rules), [], name)

    def test_polite_draft_lets_own_corpus_pass(self):
        d = docs("message")
        s = ms.measure_docs(d, "polite")["summary"]
        self.assertEqual(s["warnings"], [])
        self.assertEqual(set(s["endings"]), {"polite", "formal"})
        rules = ms.draft_rules(s, "message", ms.absent_phrases(d, ["다양한", "할 수 있었습니다"]))
        ck.validate_rules(rules)
        self.assertIn("linking", rules["limits"])
        self.assertEqual(rules["rules"][0]["words"], ["다양한", "할 수 있었습니다"])
        for name, text in d:
            self.assertEqual(ck.check_text(text, rules), [], name)

    def test_cli_writes_draft(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d, "registers", "apply.rules.json")
            with redirect_stdout(io.StringIO()) as buf:
                self.assertEqual(ms.main(["--pack", str(PACK), "--register", "apply", "--json",
                                          "--draft-rules", str(out)]), 0)
            self.assertIn("summary", json.loads(buf.getvalue()))
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["style"], "formal")


if __name__ == "__main__":
    unittest.main()
