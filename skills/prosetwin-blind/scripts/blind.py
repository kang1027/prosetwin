#!/usr/bin/env python3
"""prosetwin 블라인드 테스트. 내 견본 문단과 클론이 쓴 문단을 섞어 내가 가려낼 수 있는지 본다.

사용:
  python3 blind.py pick  --pack 팩폴더 --register apply [--n 5] [--seed 값] --out 작업폴더
  python3 blind.py make  --dir 작업폴더            (작업폴더/clones.json을 읽어 quiz.md와 key.json을 만듦)
  python3 blind.py score --dir 작업폴더 --answers "me,clone,..." [--pack 팩폴더]

pick은 voice가 own이나 edited인 견본(또는 blind: true)에서 문단을 2n개 고른다.
절반은 그대로 보여 주고(mine), 절반은 주제만 빌려 클론이 새로 쓴다(seeds).
같은 문단을 둘 다 쓰면 클론이 원문을 바꿔 말하기만 하고, 짝끼리 비교하는 문제가 된다.
통과는 클론을 내 글로 본 비율이 50% 이상일 때다. 정답률로 재면 내 글을 기억해서 맞힌 것까지 클론 탓이 된다.
"""
import argparse
import json
import os
import random
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import textkit as tk  # noqa: E402

N_EACH = 5
MIN_CHARS, MAX_CHARS = 120, 450
PASS_RATE = 0.5
OWN_VOICES = ("own", "edited")


def _paragraphs(body):
    if "\n## 원문\n" in "\n" + body:
        body = ("\n" + body).split("\n## 원문\n", 1)[1]
    out, first = [], True
    for block in re.split(r"\n\s*\n", body):
        block = block.strip()
        if not block:
            continue
        if block.startswith("#"):
            first = True
            continue
        if block.startswith(("-", "|", ">", "---", "•", "(")):
            continue
        joined = " ".join(line.strip() for line in block.splitlines())
        if MIN_CHARS <= len(joined) <= MAX_CHARS:
            out.append({"text": joined, "first": first})
        first = False
    return out


def candidates(pack, register):
    """블라인드에 쓸 내 문단. AI가 쓰고 승인만 한 견본(voice: approved)은 내 글로 치지 않는다."""
    out = []
    folder = Path(pack).expanduser() / "exemplars"
    for path in sorted(folder.glob("%s-*.md" % register)) if folder.is_dir() else []:
        meta, body = tk.split_frontmatter(path.read_text(encoding="utf-8"))
        if meta.get("voice") not in OWN_VOICES and meta.get("blind") != "true":
            continue
        for p in _paragraphs(body):
            out.append(dict(p, source="exemplars/" + path.name))
    return out


def pick(cands, n, seed=None):
    """첫 문단(기억하기 쉬움)은 뒤로 미루고, 견본마다 돌아가며 고른다."""
    rng = random.Random(seed)
    by_source = {}
    for c in cands:
        by_source.setdefault(c["source"], []).append(c)
    for items in by_source.values():
        rng.shuffle(items)
        items.sort(key=lambda c: c["first"])
    order = sorted(by_source)
    rng.shuffle(order)
    picked = []
    for want_first in (False, True):
        progress = True
        while len(picked) < n and progress:
            progress = False
            for src in order:
                pool = [c for c in by_source[src] if c["first"] == want_first and c not in picked]
                if pool and len(picked) < n:
                    picked.append(pool[0])
                    progress = True
    return picked


def cmd_pick(pack, register, n, seed, out):
    picked = pick(candidates(pack, register), 2 * n, seed)
    if len(picked) < 2 * n:
        raise SystemExit("고를 내 문단이 모자람 (%d/%d). voice: own|edited 견본을 더 넣거나 --n을 줄일 것"
                         % (len(picked), 2 * n))
    mine, seeds = picked[0::2], picked[1::2]
    data = {"register": register, "seed": seed, "created": date.today().isoformat(),
            "mine": [{"id": "m%d" % i, "text": p["text"], "source": p["source"]} for i, p in enumerate(mine)],
            "seeds": [{"id": "p%d" % i, "text": p["text"], "source": p["source"], "length": len(p["text"])}
                      for i, p in enumerate(seeds)]}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "picked.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return out / "picked.json"


def cmd_make(folder):
    folder = Path(folder)
    picked = json.loads((folder / "picked.json").read_text(encoding="utf-8"))
    clones = json.loads((folder / "clones.json").read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in clones if isinstance(c, dict) and str(c.get("text", "")).strip()}
    missing = [s["id"] for s in picked["seeds"] if s["id"] not in by_id]
    if missing:
        raise SystemExit("clones.json에 없는 문단: %s" % ", ".join(missing))
    items = [{"text": m["text"], "truth": "me", "source": m["source"]} for m in picked["mine"]]
    items += [{"text": " ".join(by_id[s["id"]]["text"].split()), "truth": "clone", "source": s["source"],
               "brief": by_id[s["id"]].get("brief", "")} for s in picked["seeds"]]
    random.Random(str(picked.get("seed")) + picked["created"]).shuffle(items)
    (folder / "key.json").write_text(json.dumps({"register": picked["register"], "items": items},
                                                ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# 블라인드 테스트 (%s)" % picked["register"], "",
             "문단마다 내가 쓴 글이면 me, 클론이 쓴 글이면 clone으로 답한다. 내 글 %d개, 클론 %d개가 섞여 있다."
             % (len(picked["mine"]), len(picked["seeds"])), ""]
    for i, item in enumerate(items):
        lines += ["## %d" % (i + 1), "", item["text"], ""]
    (folder / "quiz.md").write_text("\n".join(lines), encoding="utf-8")
    return folder / "quiz.md"


def result(items, answers):
    pairs = list(zip(items, answers))
    clones = [i + 1 for i, (item, _) in enumerate(pairs) if item["truth"] == "clone"]
    fooled = [i + 1 for i, (item, a) in enumerate(pairs) if item["truth"] == "clone" and a == "me"]
    doubted = [i + 1 for i, (item, a) in enumerate(pairs) if item["truth"] == "me" and a == "clone"]
    n_clone, n_me = len(clones), len(items) - len(clones)
    return {"correct": sum(1 for item, a in pairs if item["truth"] == a), "n": len(items), "clones": clones,
            "fooled": fooled, "doubted": doubted, "n_clone": n_clone, "n_me": n_me, "clone_as_me": len(fooled),
            "me_as_me": n_me - len(doubted), "pass_rate": PASS_RATE,
            "passed": n_clone > 0 and len(fooled) / n_clone >= PASS_RATE}


def parse_answers(text, n):
    words = [w for w in re.split(r"[\s,]+", text.strip().lower()) if w]
    norm = {"me": "me", "m": "me", "나": "me", "내": "me", "clone": "clone", "c": "clone", "클론": "clone"}
    out = []
    for w in words:
        w = w.split(":", 1)[-1]
        if w not in norm:
            raise SystemExit("답은 me 또는 clone: %r" % w)
        out.append(norm[w])
    if len(out) != n:
        raise SystemExit("문항 %d개인데 답이 %d개" % (n, len(out)))
    return out


def report_note(register, items, answers, r, day):
    verdict = "통과" if r["passed"] else "미달"
    lines = ["---", "type: blind-test", "register: %s" % register, "date: %s" % day, "items: %d" % r["n"],
             "correct: %d" % r["correct"], "clone_as_me: %d/%d" % (r["clone_as_me"], r["n_clone"]),
             "me_as_me: %d/%d" % (r["me_as_me"], r["n_me"]), "passed: %s" % ("true" if r["passed"] else "false"),
             "---", "", "# 블라인드 테스트 %s (%s)" % (day, register), "",
             "클론을 내 글로 본 것 %d/%d, 내 글을 내 글로 본 것 %d/%d, 정답 %d/%d. %s (통과선: 클론을 내 글로 본 비율 %d%% 이상)."
             % (r["clone_as_me"], r["n_clone"], r["me_as_me"], r["n_me"], r["correct"], r["n"], verdict,
                round(PASS_RATE * 100)), ""]
    for i, (item, a) in enumerate(zip(items, answers)):
        truth = "내 글" if item["truth"] == "me" else "클론"
        guess = "내 글" if a == "me" else "클론"
        lines += ["## %d. %s · 고른 답 %s · %s" % (i + 1, truth, guess, "맞힘" if item["truth"] == a else "틀림"), "",
                  "- 견본: %s" % item["source"]]
        if item.get("brief"):
            lines.append("- 브리프: %s" % item["brief"])
        lines += ["", "> " + item["text"], ""]
    return "\n".join(lines)


def cmd_score(folder, answers_text, pack=None):
    folder = Path(folder)
    key = json.loads((folder / "key.json").read_text(encoding="utf-8"))
    answers = parse_answers(answers_text, len(key["items"]))
    r = result(key["items"], answers)
    if pack:
        day = date.today().isoformat()
        out_dir = Path(pack).expanduser() / "blind"
        out_dir.mkdir(parents=True, exist_ok=True)
        path, n = out_dir / ("%s-%s.md" % (day, key["register"])), 1
        while path.exists():
            n += 1
            path = out_dir / ("%s-%s-%d.md" % (day, key["register"], n))
        path.write_text(report_note(key["register"], key["items"], answers, r, day), encoding="utf-8")
        r["note"] = str(path)
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(prog="blind.py", description="prosetwin 블라인드 테스트")
    sub = ap.add_subparsers(dest="cmd", required=True)
    default_pack = os.environ.get("PROSETWIN_PACK") or str(Path.home() / "prosetwin")
    p = sub.add_parser("pick")
    p.add_argument("--pack", default=default_pack)
    p.add_argument("--register", required=True)
    p.add_argument("--n", type=int, default=N_EACH)
    p.add_argument("--seed")
    p.add_argument("--out", required=True)
    m = sub.add_parser("make")
    m.add_argument("--dir", required=True)
    s = sub.add_parser("score")
    s.add_argument("--dir", required=True)
    s.add_argument("--answers", required=True)
    s.add_argument("--pack")
    args = ap.parse_args(argv)
    if args.cmd == "pick":
        print(cmd_pick(args.pack, args.register, args.n, args.seed, args.out))
    elif args.cmd == "make":
        print(cmd_make(args.dir))
    else:
        print(json.dumps(cmd_score(args.dir, args.answers, args.pack), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
