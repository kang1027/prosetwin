#!/usr/bin/env python3
"""prosetwin 수정 기록. AI 초안과 내가 고친 최종본을 비교해 수정률과 바뀐 문장을 남긴다.

사용:
  python3 edits.py record --pack 팩폴더 --register apply --target "이름" --draft 초안.md --final 최종.md [--date 2026-12-07]
  python3 edits.py diff --draft 초안.md --final 최종.md          (기록하지 않고 JSON으로 보기)
  python3 edits.py summary --pack 팩폴더 [--register apply]       (기록마다 수정률, 레지스터별 흐름)

수정률은 공백과 마크다운 기호를 뺀 글자 기준이다. 0이면 그대로, 1이면 전부 다시 쓴 것이다.
"""
import argparse
import json
import os
import re
import sys
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import textkit as tk  # noqa: E402

MAX_PAIRS = 60
SIMILAR = 0.5


def _norm(text):
    return re.sub(r"[\s`*#>|-]", "", text)


def change_rate(draft, final):
    a, b = _norm(draft), _norm(final)
    if not a and not b:
        return 0.0
    return round(1 - SequenceMatcher(None, a, b, autojunk=False).ratio(), 2)


def _sentences(text):
    out = []
    for line in tk.split_frontmatter(text)[1].splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line == "---":
            continue
        out += [s.strip() for s in re.split(r"(?<=[.!?])\s+", line) if s.strip()]
    return out


def _pair(olds, news):
    pairs, used = [], set()
    for old in olds:
        best, score = None, SIMILAR
        for k, new in enumerate(news):
            if k in used:
                continue
            r = SequenceMatcher(None, old, new, autojunk=False).ratio()
            if r > score:
                best, score = k, r
        if best is None:
            pairs.append((old, ""))
        else:
            used.add(best)
            pairs.append((old, news[best]))
    return pairs + [("", new) for k, new in enumerate(news) if k not in used]


def changed_sentences(draft, final):
    """바뀐 문장 (전, 후). 지운 문장은 후가 "", 새로 쓴 문장은 전이 ""."""
    a, b = _sentences(draft), _sentences(final)
    pairs = []
    for op, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "equal":
            pairs += _pair(a[i1:i2], b[j1:j2])
    return pairs[:MAX_PAIRS]


def slug(target):
    return re.sub(r"[^0-9A-Za-z가-힣]+", "-", target).strip("-")[:40] or "edit"


def note(register, target, draft, final, day):
    rate = change_rate(draft, final)
    lines = ["---", "type: edit", "register: %s" % register, "target: %s" % json.dumps(target, ensure_ascii=False),
             "date: %s" % day, "draft_chars: %d" % len(draft.strip()), "final_chars: %d" % len(final.strip()),
             "change_rate: %.2f" % rate, "---", "", "# %s: 초안 → 최종본" % target, "",
             "수정률 %d%% (공백 제외 글자 기준)." % round(rate * 100), "", "## 바뀐 문장", ""]
    for old, new in changed_sentences(draft, final):
        if old and new:
            lines += ["- 전: %s" % old, "  후: %s" % new]
        elif old:
            lines.append("- 삭제: %s" % old)
        else:
            lines.append("- 추가: %s" % new)
    lines += ["", "## 규칙 후보", "", "(prosetwin-learn이 채우고, 사용자가 승인한 것만 규칙에 넣는다)", ""]
    return "\n".join(lines)


def record(pack, register, target, draft, final, day=None):
    day = day or date.today().isoformat()
    folder = Path(pack).expanduser() / "edits"
    folder.mkdir(parents=True, exist_ok=True)
    base = "%s-%s" % (day, slug(target))
    path, n = folder / (base + ".md"), 1
    while path.exists():
        n += 1
        path = folder / ("%s-%d.md" % (base, n))
    path.write_text(note(register, target, draft, final, day), encoding="utf-8")
    return path


def _order(path):
    """같은 날 같은 이름이면 record가 붙인 -2, -3 순서대로."""
    m = re.match(r"^(.*?)(?:-(\d+))?$", path.stem)
    return (m.group(1), int(m.group(2) or 1)) if not re.match(r"^\d{4}-\d{2}-\d{2}$", path.stem) else (path.stem, 1)


def summary(pack, register=None):
    rows = []
    for path in sorted((Path(pack).expanduser() / "edits").glob("*.md"), key=_order):
        meta, body = tk.split_frontmatter(path.read_text(encoding="utf-8"))
        if meta.get("type") != "edit" or (register and meta.get("register") != register):
            continue
        try:
            rate = float(meta.get("change_rate", ""))
        except ValueError:
            continue
        rows.append({"file": path.name, "date": meta.get("date", ""), "register": meta.get("register", ""),
                     "target": meta.get("target", ""), "change_rate": rate,
                     "changed": len(re.findall(r"^- (전|삭제|추가):", body, re.M))})
    by_reg = {}
    for r in rows:
        by_reg.setdefault(r["register"], []).append(r["change_rate"])
    trend = {}
    for reg, rates in by_reg.items():
        half = len(rates) // 2
        trend[reg] = {"count": len(rates), "mean": round(sum(rates) / len(rates), 2),
                      "first_half_mean": round(sum(rates[:half]) / half, 2) if half else None,
                      "second_half_mean": round(sum(rates[half:]) / (len(rates) - half), 2)}
    return {"edits": rows, "by_register": trend}


def main(argv=None):
    p = argparse.ArgumentParser(prog="edits.py", description="prosetwin 수정 기록")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record", help="초안과 최종본을 팩의 edits/에 남김")
    r.add_argument("--pack", default=os.environ.get("PROSETWIN_PACK") or str(Path.home() / "prosetwin"))
    r.add_argument("--register", required=True)
    r.add_argument("--target", required=True)
    r.add_argument("--draft", required=True)
    r.add_argument("--final", required=True)
    r.add_argument("--date")
    d = sub.add_parser("diff", help="기록하지 않고 수정률과 바뀐 문장을 JSON으로")
    d.add_argument("--draft", required=True)
    d.add_argument("--final", required=True)
    s = sub.add_parser("summary", help="수정 기록 목록과 레지스터별 수정률 흐름")
    s.add_argument("--pack", default=os.environ.get("PROSETWIN_PACK") or str(Path.home() / "prosetwin"))
    s.add_argument("--register")
    args = p.parse_args(argv)
    if args.cmd == "summary":
        print(json.dumps(summary(args.pack, args.register), ensure_ascii=False, indent=2))
        return 0
    draft = Path(args.draft).read_text(encoding="utf-8")
    final = Path(args.final).read_text(encoding="utf-8")
    if args.cmd == "diff":
        print(json.dumps({"change_rate": change_rate(draft, final),
                          "changed": [{"before": a, "after": b} for a, b in changed_sentences(draft, final)]},
                         ensure_ascii=False, indent=2))
        return 0
    path = record(args.pack, args.register, args.target, draft, final, args.date)
    print("%s (수정률 %d%%)" % (path, round(change_rate(draft, final) * 100)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
