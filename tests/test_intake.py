import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tests.helpers import PACK, ROOT, load

ik = load("prosetwin-build", "intake")
ms = load("prosetwin-build", "measure")
ck = load("prosetwin-check", "check")
INBOX = ROOT / "examples" / "inbox"
MAIL = INBOX / "보낸메일-도서관-협조.md"


def corpus(register):
    return [(p.name, p.read_text(encoding="utf-8")) for p in sorted((PACK / "corpus" / register).glob("*.md"))]


class IntakeTest(unittest.TestCase):
    def test_counts_match_measure(self):
        for register, style in (("apply", "formal"), ("blog", "plain")):
            docs = corpus(register)
            for (name, text), m in zip(docs, ms.measure_docs(docs, style)["documents"]):
                r = ik.scan_text(text)
                self.assertEqual(r["style"], style, name)
                self.assertEqual((r["sentences"], r["chars"]), (m["sentences"], m["prose_chars"]), name)
                self.assertEqual(r["fits"], [k for k, v in ik.REGISTERS.items() if style in v])

    def test_corpus_is_not_stripped(self):
        for register in ("apply", "blog"):
            for name, text in corpus(register):
                self.assertEqual(ik.strip_mail(text), (text, False, False), name)

    def test_hard_wrapped_plain_text(self):
        text = "\n".join(["오늘은 반납 알림을", "고쳤다. 사용자 넷이", "같은 곳에서 멈췄고,", "버튼을 옮겼더니 풀렸다.",
                          "다음 주에는 문구를", "다시 볼 생각이다."])
        self.assertEqual(ik.scan_text(text)["style"], "plain")

    def test_mail_quote_and_signature(self):
        r = ik.scan_text(MAIL.read_text(encoding="utf-8"))
        self.assertTrue(r["mail_quote"] and r["signature"])
        self.assertEqual((r["style"], r["sentences"], r["chars"]), ("formal", 9, 324))
        self.assertEqual(r["endings"], {"formal": 9})

    def test_polite_allows_formal(self):
        text = "회의 자료를 보냈습니다.\n일정은 다음 주예요.\n확인 부탁드립니다.\n장소는 3층이에요.\n"
        r = ik.scan_text(text)
        self.assertEqual(r["style"], "polite")
        self.assertEqual(r["fits"], ["mail", "message", "blog"])

    def test_mixed_style(self):
        text = "회의 자료를 보냈다.\n일정은 다음 주예요.\n확인 부탁드립니다.\n장소는 3층이다.\n"
        r = ik.scan_text(text)
        self.assertEqual(r["style"], "mixed")
        self.assertEqual(r["fits"], [])

    def test_chat_and_ai_draft(self):
        chat = ik.scan_text((INBOX / "카톡-스터디방.txt").read_text(encoding="utf-8"))
        self.assertEqual((chat["kind"], chat["sentences"], chat["fits"]), ("chat", None, []))
        gpt = ik.scan_text((INBOX / "자소서-초안-gpt.md").read_text(encoding="utf-8"), ik.load_phrases())
        self.assertEqual(gpt["ai_phrase_hits"], 6)
        absent = ms.absent_phrases([("gpt", (INBOX / "자소서-초안-gpt.md").read_text(encoding="utf-8"))],
                                   ik.load_phrases())
        self.assertEqual(set(gpt["ai_phrases"]), set(ik.load_phrases()) - set(absent))

    def test_add_then_measure_matches_scan(self):
        with tempfile.TemporaryDirectory() as d:
            pack = Path(d, "p")
            shutil.copytree(PACK, pack)
            [dest] = ik.add(pack, "mail", [MAIL])
            self.assertEqual(json.loads((pack / "pack.json").read_text(encoding="utf-8"))["registers"]["mail"],
                             {"style": "formal"})
            self.assertNotIn("Original Message", dest.read_text(encoding="utf-8"))
            [m] = ms.measure_docs([(dest.name, dest.read_text(encoding="utf-8"))], "formal")["documents"]
            self.assertEqual((m["sentences"], m["prose_chars"]), (9, 324))
            s = ms.measure_docs([(dest.name, dest.read_text(encoding="utf-8"))], "formal")["summary"]
            rules = ms.draft_rules(s, "mail")
            self.assertEqual(ck.check_text(dest.read_text(encoding="utf-8"), rules), [])
            self.assertEqual(ik.add(pack, "mail", [MAIL])[0].name, "보낸메일-도서관-협조-2.md")

    def test_add_creates_new_pack(self):
        with tempfile.TemporaryDirectory() as d:
            pack = Path(d, "new", "pack")
            ik.add(pack, "mail", [MAIL])
            self.assertEqual(json.loads((pack / "pack.json").read_text(encoding="utf-8"))["registers"],
                             {"mail": {"style": "formal"}})
            self.assertTrue((pack / "corpus" / "mail" / "보낸메일-도서관-협조.md").is_file())

    def test_add_takes_style_from_sources(self):
        with tempfile.TemporaryDirectory() as d:
            msgs = sorted((PACK / "corpus" / "message").glob("*.md"))
            ik.add(d, "message", msgs)
            reg = json.loads(Path(d, "pack.json").read_text(encoding="utf-8"))["registers"]["message"]
            self.assertEqual(reg, {"style": "polite"})
            with self.assertRaises(SystemExit):
                ik.add(Path(d, "x"), "message", [msgs[0], MAIL])
            with self.assertRaises(SystemExit):
                ik.add(Path(d, "y"), "apply", msgs, style="polite")

    def test_fits_follow_pack_styles(self):
        msg = (PACK / "corpus" / "message" / "2026-07-커피챗-요청.md").read_text(encoding="utf-8")
        formal_msg = {"apply": {"style": "formal"}, "message": {"style": "formal"}}
        self.assertEqual(ik.scan_text(msg, pack_registers=formal_msg)["fits"],
                         ["mail", "message-polite", "blog"])
        both = dict(formal_msg, **{"message-polite": {"style": "polite"}})
        self.assertEqual(ik.scan_text(msg, pack_registers=both)["fits"], ["message-polite", "mail", "blog"])
        self.assertEqual(ik.scan_text(MAIL.read_text(encoding="utf-8"), pack_registers=formal_msg)["fits"],
                         ["apply", "message", "mail"])
        with tempfile.TemporaryDirectory() as d:
            Path(d, "pack.json").write_text(json.dumps({"registers": formal_msg}), encoding="utf-8")
            r = ik.scan([PACK / "corpus" / "message"], d)
            self.assertTrue(all("message-polite" in x["fits"] for x in r))
            ik.add(d, "message-polite", [PACK / "corpus" / "message"])
            regs = json.loads(Path(d, "pack.json").read_text(encoding="utf-8"))["registers"]
            self.assertEqual(regs["message-polite"], {"style": "polite"})
            self.assertEqual(regs["message"], {"style": "formal"})

    def test_add_refuses_other_style(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):
                ik.add(d, "apply", [INBOX / "카톡-스터디방.txt"])
            self.assertFalse(Path(d, "corpus").exists())
            self.assertFalse(Path(d, "pack.json").exists())

    def test_hold_keeps_path_and_reason_only(self):
        with tempfile.TemporaryDirectory() as d:
            chat = INBOX / "카톡-스터디방.txt"
            ik.hold(d, "반말 채팅", [chat], day="2026-12-09")
            ik.hold(d, "반말 채팅", [chat], day="2026-12-10")
            held = Path(d, "held.md").read_text(encoding="utf-8")
            self.assertEqual(held.count("카톡-스터디방.txt"), 1)
            self.assertIn("2026-12-09", held)
            self.assertNotIn("스터디 8시", held)

    def test_cli_scan_json(self):
        with redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(ik.main(["scan", "--json", str(INBOX)]), 0)
        names = [r["name"] for r in json.loads(buf.getvalue())]
        self.assertEqual(sorted(names), sorted(p.name for p in INBOX.iterdir()))


if __name__ == "__main__":
    unittest.main()
