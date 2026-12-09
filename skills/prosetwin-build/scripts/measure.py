#!/usr/bin/env python3
"""prosetwin 코퍼스 측정. 내가 쓴 글을 재서 가이드에 적을 숫자와 규칙 초안을 낸다.

사용:
  python3 measure.py --pack 팩폴더 --register apply [--style formal] [--signature 정규식] [--json] [--draft-rules 출력.json]
  python3 measure.py --style plain 글.md [글.md ...]

--pack을 주면 corpus/<레지스터>/*.md를 읽고, 문체는 pack.json의 registers.<레지스터>.style을 쓴다.
점검기(check.py)와 같은 textkit.stats로 잰다. 가이드의 숫자와 점검 기준이 같은 자에서 나오게 하기 위해서다.
"""
import json
import math
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import textkit as tk  # noqa: E402

ASSETS = Path(__file__).resolve().parent.parent / "assets"
MIN_SENTENCES = {"plain": 8, "formal": 6, "polite": 6}
FIRST_WORD = re.compile(r"^[^\s,.]+")


def quartiles(values):
    """(아래 사분위, 중앙값, 위 사분위). 값이 하나면 셋 다 그 값."""
    if not values:
        return None
    if len(values) == 1:
        return (values[0],) * 3
    q = statistics.quantiles(values, n=4, method="inclusive")
    return (q[0], q[1], q[2])


def measure_docs(docs, style, signature=None):
    """docs: [(이름, 글)]. 문서마다 잰 값과 묶음 요약을 돌려준다."""
    per_doc, endings, starters, all_lens, linked, n_sent = [], Counter(), Counter(), [], 0, 0
    prose_chars = sig_hits = 0
    for name, text in docs:
        rows = tk.body_rows(text) or []
        st = tk.stats(rows, style, signature)
        per_doc.append({"name": name, "sentences": st["sentences"], "avg_len": round(st["avg_len"], 1),
                        "linked_ratio": round(st["linked_ratio"], 3),
                        "thing_per_1000": round(st["thing_per_1000"], 2),
                        "signature_per_1000": round(st.get("signature_per_1000", 0.0), 2),
                        "prose_chars": st["prose_chars"]})
        endings.update(st["endings"])
        all_lens += st["sentence_lengths"]
        linked += st["linked"]
        n_sent += st["sentences"]
        prose_chars += st["prose_chars"]
        sig_hits += st.get("signature_hits", 0)
        for _, raw, line in rows:
            if tk.is_prose_row(raw, style):
                for s in tk.sentences(tk.unquote(line)):
                    m = FIRST_WORD.match(s.lstrip("-*+> "))
                    if m and tk.LINK_START.fullmatch(m.group(0)):
                        starters[m.group(0)] += 1
    enough = [d for d in per_doc if d["sentences"] >= MIN_SENTENCES[style]]
    summary = {
        "style": style,
        "documents": len(per_doc),
        "documents_counted": len(enough),
        "sentences": n_sent,
        "prose_chars": prose_chars,
        "avg_len_all": round(sum(all_lens) / len(all_lens), 1) if all_lens else 0,
        "linked_ratio_all": round(linked / n_sent, 3) if n_sent else 0,
        "avg_len_doc": _q([d["avg_len"] for d in enough]),
        "linked_ratio_doc": _q([d["linked_ratio"] for d in enough], 3),
        "thing_per_1000_doc": _q([d["thing_per_1000"] for d in enough], 2),
        "endings": dict(endings.most_common()),
        "link_starters": dict(starters.most_common(15)),
    }
    if signature:
        summary["signature_per_1000_all"] = round(sig_hits / prose_chars * 1000, 2) if prose_chars else 0
        summary["signature_per_1000_doc"] = _q([d["signature_per_1000"] for d in per_doc if d["prose_chars"] >= 500], 2)
    summary["warnings"] = _warnings(summary)
    return {"summary": summary, "documents": per_doc}


def _q(values, nd=1):
    """[최소, 아래 사분위, 중앙값, 위 사분위, 최대]."""
    values = sorted(values)
    q = quartiles(values)
    return [round(x, nd) for x in (values[0],) + q + (values[-1],)] if q else None


def _warnings(s):
    out = []
    if s["documents_counted"] < 3:
        out.append("문장이 충분한 글이 %d개뿐임. 숫자를 기준으로 쓰기엔 적음" % s["documents_counted"])
    main = max(s["endings"], key=s["endings"].get) if s["endings"] else None
    want = s["style"]
    # 해요체 글에는 습니다체 문장이 섞여도 된다.
    if main and main != want and not (want == "polite" and main == "formal"):
        out.append("가장 많은 종결이 %s임. style(%s)이 이 글들과 맞는지 볼 것" % (main, s["style"]))
    return out


def absent_phrases(docs, phrases):
    """코퍼스에 한 번도 안 나온 표현. AI가 자주 쓰는데 이 사람은 안 쓰는 말의 후보다."""
    body = " ".join(tk.unquote(" ".join(t for _, raw, t in (tk.body_rows(text) or []))) for _, text in docs)
    return [p for p in phrases if p not in body]


def draft_rules(summary, register, absent=(), signature=None):
    """측정값으로 규칙 초안을 만든다. 숫자는 출발점이고, 사용자가 보고 고친다."""
    style = summary["style"]
    rules = {"format": 1, "register": register, "style": style, "rules": [],
             "limits": {"em_dash": "ERROR" if style == "plain" else "WARN"},
             "measured": {"documents": summary["documents_counted"], "sentences": summary["sentences"]}}
    lim = rules["limits"]
    if style == "plain":
        lim.update({"bold_label": "ERROR", "hedge": {"max": 1}, "commas": {"max": 2},
                    "emoji": {"max_lines": 1}, "bold": {"max": 5}})
    else:
        lim.update({"long_sentence": {"max": 120}, "contrast": {"word": "아니라", "max": 3}})
    # 기준선은 내 글 중 가장 끝 값보다 여유를 두고 긋는다. 내 글이 내 규칙에 걸리면 안 된다.
    # typical(보통 범위)은 사분위로, 가이드와 점검 메시지에 적는 숫자다.
    q = summary["avg_len_doc"]
    if q:
        margin = max(3, round((q[3] - q[1]) / 2))
        rhythm = {"min_sentences": MIN_SENTENCES[style], "min": math.floor(q[0]) - margin,
                  "typical": [round(q[1]), round(q[3])]}
        if style != "plain":
            rhythm["max"] = math.ceil(q[4]) + margin
        lim["rhythm"] = rhythm
    lq = summary["linked_ratio_doc"]
    if lq and style != "plain":
        lim["linking"] = {"min_sentences": 8, "min_ratio": round(max(0.0, math.floor(lq[0] * 100) / 100 - 0.05), 2),
                          "level": "ERROR", "typical": [round(lq[1], 2), round(lq[3], 2)]}
        lim["flat_run"] = {"run": 3, "level": "ERROR"}
    tq = summary["thing_per_1000_doc"]
    if tq and style != "plain":
        lim["thing"] = {"min_chars": 300, "max_per_1000": round(max(tq[4] * 1.25, 3.0), 1)}
    sq = summary.get("signature_per_1000_doc")
    if signature and sq:
        lim["signature"] = {"regex": signature, "label": "말버릇", "min_chars": 500,
                            "low": math.floor(sq[0] * 0.8 * 10) / 10, "high": math.ceil(sq[4] * 1.25 * 10) / 10,
                            "high_min_chars": 1000, "typical": [round(sq[1], 1), round(sq[3], 1)]}
    if style == "plain":
        # ~다체 글에는 습니다체 표현이 나올 수 없으니 후보에서 뺀다.
        absent = [p for p in absent if not p.endswith("니다")]
    if absent:
        rules["rules"].append({"code": "not-mine", "level": "WARN", "words": list(absent),
                               "message": "'{match}': 내 글에 한 번도 안 나온 표현"})
    return rules


# --- 명령줄 ---

def parse_args(argv):
    opts = {"pack": None, "register": None, "style": None, "signature": None, "json": False,
            "draft": None, "paths": []}
    keys = {"--pack": "pack", "--register": "register", "--style": "style", "--signature": "signature",
            "--draft-rules": "draft"}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--json":
            opts["json"], i = True, i + 1
        elif a.split("=", 1)[0] in keys:
            key = keys[a.split("=", 1)[0]]
            if "=" in a:
                opts[key], i = a.split("=", 1)[1], i + 1
            elif i + 1 < len(argv):
                opts[key], i = argv[i + 1], i + 2
            else:
                return None
        elif a.startswith("--"):
            return None
        else:
            opts["paths"].append(a)
            i += 1
    return opts


def load_docs(opts):
    if opts["pack"]:
        pack = Path(opts["pack"]).expanduser()
        if not opts["register"]:
            raise SystemExit("--pack에는 --register가 필요함")
        if not opts["style"]:
            meta_path = pack / "pack.json"
            meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
            opts["style"] = meta.get("registers", {}).get(opts["register"], {}).get("style")
        paths = sorted((pack / "corpus" / opts["register"]).glob("*.md"))
    else:
        paths = [Path(p) for p in opts["paths"]]
    if opts["style"] not in MIN_SENTENCES:
        raise SystemExit("--style plain|formal|polite를 주거나 pack.json에 적을 것")
    if not paths:
        raise SystemExit("잴 글이 없음")
    return [(p.name, p.read_text(encoding="utf-8")) for p in paths]


def main(argv):
    opts = parse_args(argv)
    if opts is None or not (opts["pack"] or opts["paths"]):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    docs = load_docs(opts)
    result = measure_docs(docs, opts["style"], opts["signature"])
    phrases_path = ASSETS / "ai-phrases.json"
    phrases = json.loads(phrases_path.read_text(encoding="utf-8"))["phrases"] if phrases_path.is_file() else []
    result["summary"]["absent_ai_phrases"] = absent_phrases(docs, phrases)
    if opts["draft"]:
        rules = draft_rules(result["summary"], opts["register"] or "draft",
                            result["summary"]["absent_ai_phrases"], opts["signature"])
        draft = Path(opts["draft"])
        draft.parent.mkdir(parents=True, exist_ok=True)
        draft.write_text(json.dumps(rules, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if opts["json"]:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(report(result))
    return 0


def report(result):
    s = result["summary"]
    lines = ["글 %d개(문장 충분 %d개), 문장 %d개, 본문 %d자" % (s["documents"], s["documents_counted"], s["sentences"],
                                                        s["prose_chars"]),
             "문장 평균 %.1f자, 글마다 평균 [최소, 사분위 셋, 최대] %s" % (s["avg_len_all"], s["avg_len_doc"]),
             "문장 안에서 이은 비율 %.0f%%, 글마다 [최소, 사분위 셋, 최대] %s" % (s["linked_ratio_all"] * 100, s["linked_ratio_doc"]),
             "종결 %s" % s["endings"],
             "앞 문장을 받는 첫마디 %s" % s["link_starters"]]
    if "signature_per_1000_all" in s:
        lines.append("말버릇 1,000자당 %.1f번, 글마다 [최소, 사분위 셋, 최대] %s" % (s["signature_per_1000_all"], s["signature_per_1000_doc"]))
    lines.append("코퍼스에 없는 AI 표현 %d개: %s" % (len(s["absent_ai_phrases"]), ", ".join(s["absent_ai_phrases"][:20])))
    lines += ["주의: " + w for w in s["warnings"]]
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
