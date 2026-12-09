#!/usr/bin/env python3
"""prosetwin 소스 가져오기. 팩에 넣기 전에 글마다 본문을 떼고 문체를 재고, 승인된 글만 코퍼스에 넣는다.

사용:
  python3 intake.py scan [--json] 경로 [경로 ...]
  python3 intake.py add --pack 팩폴더 --register mail [--style formal] [--force] 경로 [경로 ...]
  python3 intake.py hold --pack 팩폴더 --reason "반말 채팅" 경로 [경로 ...]

scan은 아무것도 쓰지 않는다. 경로가 폴더면 그 안의 .md와 .txt를 모두 본다.
메일 답장 인용(-----Original Message----- 아래)과 맨 끝 서명은 떼고 잰다. add도 뗀 본문을 넣으므로,
scan의 숫자와 measure.py가 코퍼스에서 잰 숫자가 같다.
용도(지원서, 메일, 메시지, 블로그)는 이 스크립트가 정하지 않는다. 에이전트가 정하고 사용자가 확인한다.
"""
import argparse
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import textkit as tk  # noqa: E402

ASSETS = Path(__file__).resolve().parent.parent / "assets"
# 지원하는 글 종류와 쓸 수 있는 문체. 첫 문체가 기본값이다. 이 밖의 글은 보류한다.
REGISTERS = {"apply": ("formal",), "mail": ("formal", "polite"), "message": ("formal", "polite"),
             "blog": ("plain", "polite")}
STYLES = ("formal", "polite", "plain")
STYLE_NAME = {"formal": "습니다체", "polite": "해요체", "plain": "~다체"}
STYLE_SHARE = 0.8
SUFFIXES = (".md", ".txt")
QUOTE_START = re.compile(r"^\s*(-{2,}\s*(Original Message|원본 메시지|Forwarded message|전달된 메시지)\s*-{2,}"
                         r"|(보낸 사람|From)\s*:|On .+ wrote:$|20\d\d.{0,30}(작성|님이 씀)\s*:?$)", re.I)
SIGN_OFF = re.compile(r"(드림|올림|배상)\s*$|^--\s*$")
CHAT_LINE = re.compile(r"^\s*(\[[^\]]{1,20}\]|\d{4}[.\-/]\s?\d{1,2}[.\-/]|[^\s:：]{1,12}\s?[:：]\s)")


def _home(path):
    p, home = str(path), str(Path.home())
    return "~" + p[len(home):] if p == home or p.startswith(home + os.sep) else p


def strip_mail(text):
    """(본문, 인용을 뗐는지, 서명을 뗐는지). 답장 인용은 표지 줄부터 끝까지, 서명은 맨 끝 짧은 줄 묶음."""
    lines = text.splitlines()
    quote = False
    for i, line in enumerate(lines):
        if QUOTE_START.search(line):
            lines, quote = lines[:i], True
            break
    while lines and not lines[-1].strip():
        lines.pop()
    signature = False
    if lines:
        end = len(lines)
        start = end
        while start > 0 and lines[start - 1].strip():
            start -= 1
        block = [x.strip() for x in lines[start:end]]
        short = all(len(x) <= 25 and not re.search(r"[.!?。]$", x) and not x.startswith(("#", "|", "-", "*"))
                    for x in block)
        if start > 0 and len(block) <= 4 and short and any(SIGN_OFF.search(x) for x in block):
            lines, signature = lines[:start], True
            while lines and not lines[-1].strip():
                lines.pop()
    return "\n".join(lines) + ("\n" if lines else ""), quote, signature


def is_chat(text):
    rows = [x for x in tk.split_frontmatter(text)[1].splitlines() if x.strip()]
    return len(rows) >= 3 and sum(1 for x in rows if CHAT_LINE.match(x)) / len(rows) >= 0.6


def detect_style(rows):
    """끝맺음 비율로 문체를 고른다. 줄을 이어 붙여 나누므로 한 문장을 여러 줄로 쓴 글도 된다."""
    ends = tk.counted_sentences(rows, "plain")
    kinds = {}
    for e in ends:
        k = tk.ending_kind(e)
        kinds[k] = kinds.get(k, 0) + 1
    counted = {k: v for k, v in kinds.items() if k in ("formal", "polite", "plain", "noun")}
    total = sum(counted.values())
    if not total:
        return "unknown", {}
    share = {k: round(v / total, 2) for k, v in sorted(counted.items(), key=lambda kv: -kv[1])}
    raw = {k: v / total for k, v in counted.items()}
    for style in ("plain", "formal"):
        if raw.get(style, 0) >= STYLE_SHARE:
            return style, share
    # 해요체로 쓰는 사람도 인사와 감사는 습니다체로 쓴다. 둘을 합쳐 80%면 해요체 글로 본다.
    if raw.get("polite", 0) and raw.get("polite", 0) + raw.get("formal", 0) >= STYLE_SHARE:
        return "polite", share
    return "mixed", share


def ai_phrases(rows, phrases):
    """measure.py의 absent_phrases와 같은 본문(따옴표 밖)에서 센다."""
    body = tk.unquote(" ".join(t for _, raw, t in rows))
    return {p: body.count(p) for p in phrases if p in body}


def load_phrases():
    path = ASSETS / "ai-phrases.json"
    return json.loads(path.read_text(encoding="utf-8"))["phrases"] if path.is_file() else []


def fits_for(style, pack_registers=None):
    """이 문체의 글을 넣을 수 있는 레지스터 이름.
    pack_registers(pack.json의 registers)를 주면 문체가 같은 기존 레지스터를 먼저 들고,
    같은 용도의 레지스터가 다른 문체로 이미 있으면 '<용도>-<문체>' 새 레지스터를 제안한다."""
    if style not in STYLES:
        return []
    if pack_registers is None:
        return [r for r, s in REGISTERS.items() if style in s]
    out = [name for name, reg in pack_registers.items() if reg.get("style") == style]
    for base, allowed in REGISTERS.items():
        if style not in allowed or pack_registers.get(base, {}).get("style") == style:
            continue
        name = base if base not in pack_registers else "%s-%s" % (base, style)
        if name not in out and name not in pack_registers:
            out.append(name)
    return out


def scan_text(text, phrases=(), pack_registers=None):
    """글 하나를 잰다. 파일을 읽지 않는 순수 함수."""
    if is_chat(text):
        return {"kind": "chat", "style": "chat", "share": {}, "sentences": None, "chars": None, "endings": {},
                "mail_quote": False, "signature": False, "ai_phrases": {}, "ai_phrase_hits": 0, "fits": []}
    body, quote, signature = strip_mail(text)
    rows = tk.body_rows(body) or []
    style, share = detect_style(rows)
    st = tk.stats(rows, style if style in STYLES else "formal")
    found = ai_phrases(rows, phrases)
    return {"kind": "text", "style": style, "share": share, "sentences": st["sentences"],
            "chars": st["prose_chars"], "endings": st["endings"], "mail_quote": quote, "signature": signature,
            "ai_phrases": found, "ai_phrase_hits": sum(found.values()),
            "fits": fits_for(style, pack_registers)}


def sources(paths):
    out = []
    for p in paths:
        p = Path(p).expanduser()
        if p.is_dir():
            out += sorted(x for x in p.rglob("*") if x.is_file() and x.suffix in SUFFIXES
                          and not any(part.startswith(".") for part in x.relative_to(p).parts))
        elif p.is_file():
            out.append(p)
        else:
            raise SystemExit("없는 경로: %s" % p)
    return out


def scan(paths, pack=None):
    phrases = load_phrases()
    regs = read_pack(Path(pack).expanduser()).get("registers", {}) if pack else None
    results = []
    for p in sources(paths):
        r = scan_text(p.read_text(encoding="utf-8"), phrases, regs)
        results.append(dict({"source": _home(p.resolve()), "name": p.name}, **r))
    return results


def _style_label(r):
    names = {"formal": "습니다체", "polite": "해요체", "plain": "~다체", "noun": "명사형"}
    if r["kind"] == "chat":
        return "채팅"
    if r["style"] == "unknown":
        return "알 수 없음"
    parts = ", ".join("%s %d%%" % (names.get(k, k), round(v * 100)) for k, v in r["share"].items())
    return ("섞임 (%s)" % parts) if r["style"] == "mixed" else parts


def format_table(results):
    lines = ["소스\t문체\t문장\t글자\t메모"]
    for r in results:
        memo = []
        if r["mail_quote"]:
            memo.append("답장 인용 뗌")
        if r["signature"]:
            memo.append("서명 뗌")
        if r["ai_phrase_hits"]:
            memo.append("AI 상투어 %d회 (%s)" % (r["ai_phrase_hits"], ", ".join(list(r["ai_phrases"])[:3])))
        memo.append("넣을 수 있는 곳: %s" % (", ".join(r["fits"]) if r["fits"] else "없음, 보류"))
        lines.append("\t".join([r["name"], _style_label(r), "-" if r["sentences"] is None else str(r["sentences"]),
                                "-" if r["chars"] is None else str(r["chars"]), "; ".join(memo)]))
    return "\n".join(lines)


# --- 팩에 쓰기 ---

def read_pack(pack):
    path = pack / "pack.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"format": 1, "name": "", "language": "ko", "registers": {}, "facts": ["facts"]}


def write_pack(pack, data):
    (pack / "pack.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _free(folder, stem):
    path, n = folder / (stem + ".md"), 1
    while path.exists():
        n += 1
        path = folder / ("%s-%d.md" % (stem, n))
    return path


def add(pack, register, paths, style=None, force=False):
    """뗀 본문을 corpus/<레지스터>/에 넣는다. 문체가 레지스터와 다르면 force 없이는 넣지 않는다."""
    pack = Path(pack).expanduser()
    data = read_pack(pack)
    reg = data.setdefault("registers", {}).get(register)
    files, phrases = sources(paths), load_phrases()
    scanned = [(p, p.read_text(encoding="utf-8")) for p in files]
    want = (reg or {}).get("style") or style
    if not want:
        # 새 레지스터는 넣는 글의 문체를 따른다. 글마다 다르면 정하라고 한다.
        found = {scan_text(t)["style"] for _, t in scanned} & set(REGISTERS.get(register, STYLES))
        if len(found) != 1:
            raise SystemExit("%s의 문체를 정할 수 없음. --style %s 중 하나를 줄 것"
                             % (register, "|".join(REGISTERS.get(register, STYLES))))
        want = found.pop()
    if want not in REGISTERS.get(register, STYLES):
        raise SystemExit("%s에는 %s 문체를 쓸 수 없음. --style %s 중 하나를 줄 것"
                         % (register, want, "|".join(REGISTERS.get(register, STYLES))))
    plan = []
    for p, text in scanned:
        r = scan_text(text, phrases)
        if r["style"] != want and not force:
            raise SystemExit("%s: 문체(%s)가 %s 레지스터(%s)와 다름. 보류하거나, 사용자가 원하면 --force"
                             % (p.name, _style_label(r), register, STYLE_NAME[want]))
        plan.append((p, strip_mail(text)[0]))
    pack.mkdir(parents=True, exist_ok=True)
    if reg is None or not (pack / "pack.json").is_file():
        data["registers"].setdefault(register, {"style": want})
        write_pack(pack, data)
    folder = pack / "corpus" / register
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for p, body in plan:
        dest = _free(folder, p.stem)
        dest.write_text(body, encoding="utf-8")
        written.append(dest)
    return written


HELD_HEAD = ("---\ntype: held\n---\n\n# 보류한 글\n\n"
             "prosetwin이 아직 지원하지 않는 종류라 코퍼스에 넣지 않은 내 글이다. 원문은 원래 자리에 있고, 여기에는 경로와 이유만 적는다.\n\n")


def hold(pack, reason, paths, day=None):
    pack = Path(pack).expanduser()
    pack.mkdir(parents=True, exist_ok=True)
    path = pack / "held.md"
    text = path.read_text(encoding="utf-8") if path.is_file() else HELD_HEAD
    day = day or date.today().isoformat()
    added = []
    for p in sources(paths):
        key = "`%s`" % _home(p.resolve())
        if key in text:
            continue
        text += "- %s %s: %s\n" % (day, key, reason)
        added.append(p)
    path.write_text(text, encoding="utf-8")
    return added


def main(argv=None):
    ap = argparse.ArgumentParser(prog="intake.py", description="prosetwin 소스 가져오기")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="글마다 문체와 숫자를 잼. 아무것도 쓰지 않음")
    s.add_argument("--json", action="store_true")
    s.add_argument("--pack", help="이 팩의 레지스터 문체를 보고 fits를 냄")
    s.add_argument("paths", nargs="+")
    default_pack = os.environ.get("PROSETWIN_PACK") or str(Path.home() / "prosetwin")
    a = sub.add_parser("add", help="승인된 글의 본문을 corpus/<레지스터>/에 넣음")
    a.add_argument("--pack", default=default_pack)
    a.add_argument("--register", required=True)
    a.add_argument("--style", choices=STYLES)
    a.add_argument("--force", action="store_true")
    a.add_argument("paths", nargs="+")
    h = sub.add_parser("hold", help="지원하지 않는 종류의 글을 held.md에 경로와 이유만 적음")
    h.add_argument("--pack", default=default_pack)
    h.add_argument("--reason", required=True)
    h.add_argument("--date")
    h.add_argument("paths", nargs="+")
    args = ap.parse_args(argv)
    if args.cmd == "scan":
        results = scan(args.paths, args.pack)
        print(json.dumps(results, ensure_ascii=False, indent=2) if args.json else format_table(results))
    elif args.cmd == "add":
        for p in add(args.pack, args.register, args.paths, args.style, args.force):
            print(_home(p))
    else:
        for p in hold(args.pack, args.reason, args.paths, args.date):
            print("보류: %s" % _home(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
