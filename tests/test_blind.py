import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import PACK, load

bl = load("prosetwin-blind", "blind")


class BlindTest(unittest.TestCase):
    def test_candidates_skip_approved_exemplars(self):
        sources = {c["source"] for c in bl.candidates(PACK, "apply")}
        self.assertIn("exemplars/apply-검색-품질.md", sources)
        self.assertNotIn("exemplars/apply-협업-구성.md", sources)

    def test_pick_spreads_sources_and_defers_first_paragraphs(self):
        cands = [{"text": "a%d" % i, "first": i == 0, "source": "s1"} for i in range(3)] + \
                [{"text": "b%d" % i, "first": i == 0, "source": "s2"} for i in range(3)]
        picked = bl.pick(cands, 4, seed=1)
        self.assertEqual({p["source"] for p in picked[:2]}, {"s1", "s2"})
        self.assertFalse(any(p["first"] for p in picked))

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            bl.cmd_pick(PACK, "apply", 2, "t", d)
            picked = json.loads(Path(d, "picked.json").read_text(encoding="utf-8"))
            self.assertEqual(len(picked["mine"]), 2)
            self.assertFalse({m["text"] for m in picked["mine"]} & {s["text"] for s in picked["seeds"]})
            with self.assertRaises(SystemExit):
                Path(d, "clones.json").write_text("[]", encoding="utf-8")
                bl.cmd_make(d)
            clones = [{"id": s["id"], "text": "클론 문단 %s입니다." % s["id"], "brief": "주제"} for s in picked["seeds"]]
            Path(d, "clones.json").write_text(json.dumps(clones, ensure_ascii=False), encoding="utf-8")
            quiz = bl.cmd_make(d).read_text(encoding="utf-8")
            self.assertNotIn("clone", quiz.split("\n## 1", 1)[1])
            key = json.loads(Path(d, "key.json").read_text(encoding="utf-8"))
            answers = ",".join("me" for _ in key["items"])
            pack = Path(d, "pack")
            r = bl.cmd_score(d, answers, pack)
            self.assertEqual(r["clone_as_me"], 2)
            self.assertTrue(r["passed"])
            self.assertTrue(Path(r["note"]).is_file())

    def test_result_and_answers(self):
        items = [{"truth": "me"}, {"truth": "clone"}, {"truth": "clone"}]
        r = bl.result(items, ["clone", "me", "clone"])
        self.assertEqual((r["correct"], r["clone_as_me"], r["me_as_me"], r["passed"]), (1, 1, 0, True))
        self.assertEqual(bl.parse_answers("1:me, 2:clone 3:c", 3), ["me", "clone", "clone"])
        with self.assertRaises(SystemExit):
            bl.parse_answers("me,me", 3)


if __name__ == "__main__":
    unittest.main()
