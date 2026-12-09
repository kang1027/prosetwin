import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from tests.helpers import PACK, load

ck = load("prosetwin-check", "check")

FORMAL = {"format": 1, "register": "apply", "style": "formal",
          "rules": [{"code": "cliche", "level": "ERROR", "words": ["열정을 가지고"], "message": "'{match}'"},
                    {"code": "meta", "level": "WARN", "regex": "배울 수 있었습니다$", "on": "sentence_end"}],
          "limits": {"em_dash": "WARN", "long_sentence": {"max": 120}, "contrast": {"word": "아니라", "max": 3},
                     "flat_run": {"run": 3}, "rhythm": {"min_sentences": 6, "min": 45, "max": 75},
                     "linking": {"min_sentences": 8, "min_ratio": 0.55, "typical": [0.6, 0.75]},
                     "connectors": {"words": ["다만"], "max": 2}}}
PLAIN = {"format": 1, "register": "blog", "style": "plain",
         "rules": [{"code": "banned", "level": "ERROR", "words": {"필자": "1인칭은 '나'"}, "message": "'{match}' → {hint}"},
                   {"code": "product-case", "level": "WARN", "case": {"github": "GitHub"}}],
         "limits": {"em_dash": "ERROR", "bold_label": "ERROR", "hedge": {"max": 1}, "short_run": {"run": 3, "chars": 20},
                    "last_heading": {"text": "마무리"}}}


def codes(text, rules=FORMAL, section=None):
    return {(level, code) for level, _, code, _, _ in ck.check_text(text, rules, section)}


def errors(text, rules=FORMAL, section=None):
    return {c for l, c in codes(text, rules, section) if l == ck.ERROR}


def warns(text, rules=FORMAL, section=None):
    return {c for l, c in codes(text, rules, section) if l == ck.WARN}


class FormalEndingTest(unittest.TestCase):
    def test_plain_polite_and_noun_endings_are_errors(self):
        self.assertIn("plain-end", errors("저는 검색 화면을 만들었다.\n"))
        self.assertIn("polite", errors("저는 검색 화면을 만들었어요.\n"))
        self.assertIn("plain-end", errors("검색 화면은 제가 만듦.\n".replace("만듦", "설계함")))

    def test_formal_and_allowed_endings_pass(self):
        text = "사서로 5년 일했습니다. 이용자가 어디서 막히는지 제가 제일 잘 알고 있었으니까요.\n"
        self.assertEqual(errors(text), set())

    def test_nouns_that_look_like_endings(self):
        self.assertEqual(errors("처음 만든 건 퍼즐 게임.\n\n배송비 포함.\n"), set())
        self.assertIn("noun-end", warns("- 반납 알림 기능 개발함\n"))

    def test_skipped_lines(self):
        self.assertEqual(errors("검색 화면을 고쳤습니다.\n\n(약 500자, 수기 추정치)\n"), set())
        self.assertEqual(errors("## 지원 동기\n\n포트폴리오: https://example.com\n"), set())
        self.assertEqual(errors("\"빨리 만들고 자주 고쳐라\"라는 말을 기준으로 삼습니다.\n"), set())


POLITE = dict(FORMAL, register="message", style="polite")


class PoliteEndingTest(unittest.TestCase):
    def test_polite_and_formal_pass(self):
        text = "안녕하세요, 윤하린이에요.\n검색 화면을 만들고 있어요.\n시간 되실까요?\n감사합니다.\n"
        self.assertEqual(errors(text, POLITE), set())

    def test_plain_and_noun_endings_are_errors(self):
        self.assertIn("plain-end", errors("검색 화면을 만들었다.\n", POLITE))
        self.assertIn("plain-end", errors("검색 화면을 설계함.\n", POLITE))

    def test_banmal_warns(self):
        self.assertIn("banmal", warns("어제 그 화면 고쳤어.\n", POLITE))
        self.assertNotIn("banmal", warns("어제 그 화면 고쳤어요.\n", POLITE))
        self.assertNotIn("banmal", warns("어제 그 화면 고쳤어.\n"))
        self.assertNotIn("banmal", warns("자세한 건 페이지.\n\n누구나.\n", POLITE))

    def test_formal_rules_still_flag_polite(self):
        self.assertIn("polite", errors("검색 화면을 만들고 있어요.\n"))


class FormalRuleTest(unittest.TestCase):
    def test_word_and_sentence_end_rules(self):
        self.assertIn("cliche", errors("열정을 가지고 일하겠습니다.\n"))
        self.assertIn("meta", warns("이용자를 먼저 보는 법을 배울 수 있었습니다.\n"))
        self.assertNotIn("meta", warns("배울 수 있었습니다라는 말을 피합니다.\n"))

    def test_flat_run_and_reset(self):
        flat = "저는 검색을 맡았습니다. 화면을 고쳤습니다. 배포도 했습니다.\n"
        self.assertIn("flat", errors(flat))
        self.assertEqual(errors("저는 검색을 맡았고, 화면도 고쳤습니다. 그래서 배포까지 했습니다. 이후 결과를 봤습니다.\n"), set())
        self.assertEqual(errors("저는 검색을 맡았습니다. 화면을 고쳤습니다.\n\n배포도 했습니다.\n"), set())

    def test_linking_ratio_and_rhythm(self):
        self.assertIn("linking", errors("저는 검색을 맡았습니다. 그래서 화면을 고쳤습니다. " * 5 + "\n"))
        long = ("검색 결과가 없을 때 비슷한 검색어를 보여 주는 기능을 맡았는데 배포 뒤 결과 없음 화면을 본 이용자가 "
                "다시 검색하는 비율이 두 배 가까이 늘었고 문의 전화도 눈에 띄게 줄었습니다. ")
        self.assertIn("rhythm", warns(long * 8 + "\n"))
        self.assertIn("rhythm", warns("그래도 갔습니다. " * 8 + "\n"))

    def test_contrast_long_connector_em_dash(self):
        self.assertIn("contrast", warns("## 동기\n\n" + "횟수가 아니라 때였습니다. " * 4 + "\n"))
        self.assertIn("long", warns("저는 " + "검색과 화면과 접근성과 알림이 한 흐름에서 같이 움직이는 구조를 " * 4 + "만들었습니다.\n"))
        self.assertIn("connector", warns("다만 하나. 다만 둘. 다만 셋입니다.\n"))
        self.assertIn("em-dash", warns("검색 화면 — 결과 목록을 고쳤습니다.\n"))

    def test_section_only(self):
        text = "## 메모\n\n원격 3개월 건이다.\n\n## 제안서\n\n검색 화면을 고쳤습니다.\n"
        self.assertEqual(errors(text, section="제안서"), set())
        self.assertIn("plain-end", errors(text))
        self.assertIn("section", errors(text, section="없는 제목"))


class PlainTest(unittest.TestCase):
    def test_endings(self):
        self.assertIn("formal", errors("이 글은 반납 알림을 정리했습니다.\n", PLAIN))
        self.assertIn("polite", errors("이 글은 반납 알림 얘기예요.\n", PLAIN))
        self.assertEqual(errors("이 글은 반납 알림을 정리했다.\n", PLAIN), set())

    def test_rules_and_limits(self):
        self.assertIn("banned", errors("필자는 사서였다.\n", PLAIN))
        self.assertIn("product-case", warns("코드는 github에 올렸다.\n", PLAIN))
        self.assertNotIn("product-case", warns("주소는 example.com/github 이다.\n", PLAIN))
        self.assertIn("em-dash", errors("반납 알림 — 작은 서비스였다.\n", PLAIN))
        self.assertIn("bold-label", errors("- **기간:** 3주였다.\n", PLAIN))
        self.assertIn("hedge", warns("잘 될 것 같다. 아마 그럴 것 같다.\n", PLAIN))
        self.assertIn("short-run", warns("갔다. 봤다. 왔다.\n", PLAIN))
        self.assertIn("last-heading", warns("## 시작\n\n갔다.\n\n## 끝\n\n왔다.\n", PLAIN))


class PersonaPackTest(unittest.TestCase):
    def test_persona_corpus_passes_its_own_rules(self):
        for register in ("blog", "apply", "message"):
            rules = ck.Rules(ck.load_rules(register, pack=str(PACK)))
            for path in sorted((PACK / "corpus" / register).glob("*.md")):
                found = ck.check_text(path.read_text(encoding="utf-8"), rules)
                self.assertEqual(found, [], "%s: %s" % (path.name, found))

    def test_persona_rules_catch_an_ai_draft(self):
        draft = ("저는 이용자 중심의 검색 경험에 깊이 공감합니다. 열정을 가지고 검색 품질 향상에 기여하겠습니다. "
                 "이를 통해 다양한 이용자가 원활한 검색을 할 수 있게 하겠습니다.\n")
        rules = ck.load_rules("apply", pack=str(PACK))
        self.assertIn("cliche", errors(draft, rules))
        self.assertIn("not-mine", warns(draft, rules))
        flat = "저는 검색 화면을 맡았습니다. 결과 목록을 고쳤습니다. 접근성 점검도 했습니다.\n"
        self.assertIn("flat", errors(flat, rules))


class RulesFileTest(unittest.TestCase):
    def test_invalid_rules_are_rejected(self):
        bad = [{}, {"format": 1, "style": "casual"},
               dict(FORMAL, rules=[{"code": "x", "level": "INFO", "words": []}]),
               dict(FORMAL, rules=[{"code": "x", "level": "WARN", "words": [], "regex": "a"}]),
               dict(FORMAL, rules=[{"code": "x", "level": "WARN", "regex": "("}]),
               dict(FORMAL, rules=[{"code": "x", "level": "WARN", "words": [], "on": "paragraph"}])]
        for rules in bad:
            with self.assertRaises(ck.RulesError):
                ck.validate_rules(rules)

    def test_pack_rules_files_are_valid(self):
        for path in (PACK / "registers").glob("*.rules.json"):
            ck.validate_rules(json.loads(path.read_text(encoding="utf-8")))


class CliTest(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = ck.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_exit_codes_and_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "a.md")
            p.write_text("저는 검색 화면을 만들었다.\n", encoding="utf-8")
            code, out, _ = self.run_cli(["--pack", str(PACK), "--register", "apply", str(p)])
            self.assertEqual(code, 1)
            self.assertIn("plain-end", out)
            code, out, _ = self.run_cli(["--pack=%s" % PACK, "--register=blog", "--json", str(p)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)[0]["errors"], 0)

    def test_usage_and_missing_rules(self):
        self.assertEqual(self.run_cli(["x.md", "--register"])[0], 2)
        self.assertEqual(self.run_cli(["--bogus", "x.md"])[0], 2)
        code, _, err = self.run_cli(["--pack", str(PACK), "--register", "chat", "x.md"])
        self.assertEqual(code, 2)
        self.assertIn("규칙 파일이 없음", err)


if __name__ == "__main__":
    unittest.main()
