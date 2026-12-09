#!/usr/bin/env python3
"""prosetwin 말투 점검. 팩의 규칙 파일(registers/<레지스터>.rules.json)대로 글을 본다.

사용:
  python3 check.py --register apply [--pack 팩폴더] [--section 제목] [--json] 글.md [글.md ...]
  python3 check.py --rules 규칙.json 글.md

팩 폴더는 --pack, 없으면 PROSETWIN_PACK 환경 변수, 없으면 ~/prosetwin.
ERROR는 고치고, WARN은 읽고 판단한다. ERROR가 하나라도 있으면 종료 코드 1, 사용법이 틀리면 2.
"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import textkit as tk  # noqa: E402

ERROR, WARN = tk.ERROR, tk.WARN
STYLES = ("plain", "formal", "polite")
STYLE_NAME = {"formal": "습니다체", "polite": "해요체", "plain": "~다체"}
# 해요체 글에서 반말로 보이는 끝맺음. 판정이 어려워 WARN만 낸다.
BANMAL_END = re.compile(r"([았었였했됐쳤웠겼렸셨갔왔졌]어|[해돼봐줘와워]|[맞좋같괜찮]아|이야|거든|잖아|는데|(?<!누)구나|더라"
                        r"|[할볼줄갈]게|[할볼줄갈]래|했지|냐)$")


class RulesError(Exception):
    pass


# --- 규칙 읽기 ---

def pack_dir(pack=None):
    return Path(pack or os.environ.get("PROSETWIN_PACK") or Path.home() / "prosetwin").expanduser()


def rules_path(register, pack=None):
    return pack_dir(pack) / "registers" / ("%s.rules.json" % register)


def load_rules(register=None, pack=None, path=None):
    p = Path(path) if path else rules_path(register, pack)
    if not p.is_file():
        raise RulesError("규칙 파일이 없음: %s" % p)
    try:
        rules = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise RulesError("규칙 파일 JSON 오류 %s: %s" % (p, e)) from None
    validate_rules(rules)
    return rules


def validate_rules(rules):
    """규칙 파일 모양을 본다. 틀리면 RulesError."""
    if not isinstance(rules, dict) or rules.get("format") != 1:
        raise RulesError("format: 1인 객체여야 함")
    if rules.get("style") not in STYLES:
        raise RulesError("style은 %s 중 하나" % ", ".join(STYLES))
    for i, r in enumerate(rules.get("rules", [])):
        where = "rules[%d]" % i
        if not isinstance(r, dict) or not r.get("code") or r.get("level") not in (ERROR, WARN):
            raise RulesError("%s: code와 level(ERROR|WARN)이 있어야 함" % where)
        kinds = [k for k in ("words", "regex", "case") if k in r]
        if len(kinds) != 1:
            raise RulesError("%s: words, regex, case 중 하나만" % where)
        if r.get("on", "line") not in ("line", "sentence_end", "sentence_start"):
            raise RulesError("%s: on은 line, sentence_end, sentence_start 중 하나" % where)
        if "regex" in r:
            try:
                re.compile(r["regex"])
            except re.error as e:
                raise RulesError("%s: 정규식 오류 %s" % (where, e)) from None
    for key in ("signature",):
        spec = rules.get("limits", {}).get(key)
        if spec and spec.get("regex"):
            try:
                re.compile(spec["regex"])
            except re.error as e:
                raise RulesError("limits.%s: 정규식 오류 %s" % (key, e)) from None


# --- 규칙 적용 ---

def _fmt(template, **kw):
    try:
        return template.format(**kw)
    except (KeyError, IndexError, ValueError):
        return template


def _typical(spec, unit=""):
    t = spec.get("typical")
    if not t:
        return ""
    return " 내 글은 %s~%s%s." % (_num(t[0]), _num(t[1]), unit)


def _num(x):
    return ("%d" % x) if float(x).is_integer() else ("%g" % x)


def _pct(t):
    return " 내 글은 %d~%d%%." % (round(t[0] * 100), round(t[1] * 100)) if t else ""


class Rules:
    def __init__(self, rules):
        self.raw = rules
        self.style = rules["style"]
        self.limits = rules.get("limits", {})
        self.line_rules, self.start_rules, self.end_rules = [], [], []
        for r in rules.get("rules", []):
            on = r.get("on", "line")
            {"line": self.line_rules, "sentence_start": self.start_rules,
             "sentence_end": self.end_rules}[on].append(r)
        self._compiled = {}

    def limit(self, key):
        return self.limits.get(key)

    def _regex(self, r):
        key = id(r)
        if key not in self._compiled:
            if "case" in r:
                words = sorted(r["case"], key=len, reverse=True)
                self._compiled[key] = re.compile(r"(?<![A-Za-z0-9_./@-])(" + "|".join(re.escape(w) for w in words)
                                                 + r")(?![A-Za-z0-9_/-])")
            else:
                self._compiled[key] = re.compile(r["regex"])
        return self._compiled[key]

    def apply(self, rules, text, add, line_no, snippet, match_start=False):
        for r in rules:
            level, code = r["level"], r["code"]
            if "words" in r:
                items = r["words"]
                pairs = items.items() if isinstance(items, dict) else ((w, "") for w in items)
                for word, hint in pairs:
                    if word in text:
                        add(level, line_no, code, _fmt(r.get("message", "'{match}'"), match=word, hint=hint), snippet)
            elif "case" in r:
                for m in self._regex(r).finditer(text):
                    want = r["case"][m.group(1)]
                    add(level, line_no, code, _fmt(r.get("message", "'{match}' → '{hint}'"), match=m.group(1),
                                                   hint=want), snippet)
            else:
                rx = self._regex(r)
                m = rx.match(text) if match_start else rx.search(text)
                if m:
                    add(level, line_no, code, _fmt(r.get("message", "'{match}'"), match=m.group(0), hint=""), snippet)


def check_text(text, rules, section=None):
    """(등급, 줄 번호, 코드, 설명, 문장 조각) 목록. rules는 규칙 사전 또는 Rules."""
    if not isinstance(rules, Rules):
        validate_rules(rules)
        rules = Rules(rules)
    rows = tk.body_rows(text, section)
    if rows is None:
        return [(ERROR, 0, "section", "'%s' 제목이 없음" % section, "")]
    if rules.style == "plain":
        return _check_plain(rows, rules)
    return _check_formal(rows, rules)  # formal과 polite


def _adder(issues):
    def add(level, line_no, code, msg, snippet=""):
        issues.append((level, line_no, code, msg, snippet.strip()[:70]))
    return add


def _check_plain(rows, R):
    """~다체 글(블로그 등)."""
    issues = []
    add = _adder(issues)
    L = R.limit
    headings, emoji_lines, para, para_start = [], [], [], None
    totals = {"bold": 0, "hanja": 0}
    word_counts = {w["word"]: 0 for w in (L("word_counts") or [])}
    conn = L("connectors") or {}
    connector_count = {c: 0 for c in conn.get("words", [])}

    def flush_paragraph():
        if not para:
            return
        text = " ".join(t for _, t in para)
        hedge = L("hedge")
        if hedge:
            n = len(tk.HEDGE.findall(tk.unquote(text)))
            if n > hedge.get("max", 1):
                add(hedge.get("level", WARN), para_start, "hedge",
                    "추측형 끝맺음이 한 문단에 %d번. %d번까지" % (n, hedge.get("max", 1)), text)
        short = L("short_run")
        if short:
            run = 0
            for s in tk.sentences(tk.unquote(text)):
                run = run + 1 if len(tk.tail(s)) <= short.get("chars", 20) else 0
                if run == short.get("run", 3):
                    add(short.get("level", WARN), para_start, "short-run",
                        "짧은 단문이 %d개 이상 연달아 나옴. '~하며', '~인데'로 잇기" % short.get("run", 3), text)
        para.clear()

    for line_no, raw, text in rows:
        stripped = raw.strip()
        if not stripped:
            flush_paragraph()
            para_start = None
            continue
        if stripped.startswith("#"):
            flush_paragraph()
            headings.append((line_no, stripped.lstrip("#").strip()))
            continue
        if L("em_dash") and tk.EM_DASH.search(text):
            add(L("em_dash"), line_no, "em-dash", "긴 줄표(—, –) 대신 쉼표나 두 문장", raw)
        if L("bold_label") and tk.BOLD_LABEL.search(raw):
            add(L("bold_label"), line_no, "bold-label", "굵은 라벨+콜론 목록. 문단으로 풀기", raw)
        totals["bold"] += len(re.findall(r"\*\*[^*]+\*\*", raw))
        if tk.EMOJI.search(text):
            emoji_lines.append(line_no)
        if stripped.startswith(">") or stripped.startswith("|"):
            continue
        prose = tk.unquote(text)
        totals["hanja"] += len(tk.HANJA.findall(prose))
        for w in word_counts:
            word_counts[w] += prose.count(w)
        for c in connector_count:
            connector_count[c] += len(re.findall(r"(?:^|[\s(])" + re.escape(c), prose))
        R.apply(R.line_rules, prose, add, line_no, raw)
        is_list = tk.LIST_ITEM.match(raw) is not None
        for s in tk.sentences(prose):
            end = tk.tail(s)
            if not re.search(r"[가-힣]$", end):
                continue
            if tk.is_formal(end):
                add(ERROR, line_no, "formal", "습니다체 종결. ~다로", s)
            elif tk.POLITE_END.search(end):
                add(ERROR, line_no, "polite", "해요체 종결. ~다로", s)
            elif tk.NOUN_END.search(end) and not is_list:
                add(WARN, line_no, "noun-end", "본문 문장이 '~함/~임/~됨'으로 끝남. ~다로", s)
            commas = L("commas")
            if commas and s.count(",") > commas.get("max", 2):
                add(commas.get("level", WARN), line_no, "long",
                    "쉼표 %d개. %d개 넘으면 끊기" % (s.count(","), commas.get("max", 2)), s)
            R.apply(R.start_rules, s, add, line_no, s, match_start=True)
            R.apply(R.end_rules, end, add, line_no, s)
        if para_start is None:
            para_start = line_no
        para.append((line_no, prose))
    flush_paragraph()

    sig = L("signature") or {}
    st = tk.stats(rows, "plain", sig.get("regex"))
    if sig and st["prose_chars"] >= sig.get("min_chars", 500):
        density = st["signature_per_1000"]
        label = sig.get("label", "말버릇")
        typ = sig.get("typical")
        typ_txt = " 원문은 %s~%s번" % (_num(typ[0]), _num(typ[1])) if typ else ""
        if density < sig.get("low", 1.5):
            add(sig.get("level", WARN), 0, "signature", "%s이 1,000자당 %.1f번.%s" % (label, density, typ_txt))
        elif density > sig.get("high", 6.0) and st["prose_chars"] >= sig.get("high_min_chars", 1000):
            add(sig.get("level", WARN), 0, "signature-high",
                "%s이 1,000자당 %.1f번.%s. 문단마다 연결어로 시작하지 않기" % (label, density, typ_txt))
    _rhythm(add, L("rhythm"), st)
    last = L("last_heading")
    if last and headings and headings[-1][1] != last["text"]:
        add(last.get("level", WARN), headings[-1][0], "last-heading",
            "마지막 소제목이 '%s'. '%s' 권장" % (headings[-1][1], last["text"]))
    emoji = L("emoji")
    if emoji and len(emoji_lines) > emoji.get("max_lines", 1):
        add(emoji.get("level", WARN), emoji_lines[0], "emoji", "이모지가 %d줄에 있음. 글 끝 하나까지" % len(emoji_lines))
    bold = L("bold")
    if bold and totals["bold"] > bold.get("max", 5):
        add(bold.get("level", WARN), 0, "bold", "굵게가 %d번. 숫자나 핵심어 몇 개만" % totals["bold"])
    hanja = L("hanja")
    if hanja and totals["hanja"] > hanja.get("max", 2):
        add(hanja.get("level", WARN), 0, "hanja", "한자 병기 %d번. 글당 한두 번" % totals["hanja"])
    for w in L("word_counts") or []:
        if word_counts[w["word"]] > w.get("max", 2):
            add(w.get("level", WARN), 0, w.get("code", "word-count"),
                _fmt(w.get("message", "'{word}' {n}번."), word=w["word"], n=word_counts[w["word"]]))
    for c, k in connector_count.items():
        if k > conn.get("max", 4):
            add(conn.get("level", WARN), 0, "connector", "'%s'가 %d번. 한 글에 %d번까지" % (c, k, conn.get("max", 4)))
    return issues


def _rhythm(add, spec, st):
    if not spec or st["sentences"] < spec.get("min_sentences", 6):
        return
    avg = st["avg_len"]
    lo, hi = spec.get("min"), spec.get("max")
    if (lo is not None and avg < lo) or (hi is not None and avg > hi):
        add(spec.get("level", WARN), 0, "rhythm", "문장 평균 %.0f자.%s" % (avg, _typical(spec, "자")))


def _check_formal(rows, R):
    """습니다체 글(지원서·메시지·메일 등)과 해요체 글(polite). 해요체 글에서는 습니다체 문장도 허용한다."""
    polite = R.style == "polite"
    want = STYLE_NAME[R.style]
    issues = []
    add = _adder(issues)
    L = R.limit
    contrast = L("contrast")
    flat = L("flat_run")
    long_spec = L("long_sentence")
    conn = L("connectors") or {}
    connector_count = {c: 0 for c in conn.get("words", [])}
    section_start, first_prose = 0, None
    state = {"contrast": 0}

    def flush_section():
        if contrast and state["contrast"] > contrast.get("max", 3):
            add(contrast.get("level", WARN), section_start, "contrast",
                "'~%s' 대비가 한 섹션에 %d번. 한두 번까지" % (contrast.get("word", "아니라"), state["contrast"]))

    for line_no, raw, text in rows:
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            flush_section()
            state["contrast"], section_start = 0, line_no
            continue
        if not tk.is_prose_row(raw, R.style):
            continue
        prose = tk.unquote(text)
        if first_prose is None:
            first_prose = (line_no, raw)
        if contrast:
            state["contrast"] += prose.count(contrast.get("word", "아니라"))
        if L("em_dash") and tk.EM_DASH.search(prose):
            add(L("em_dash"), line_no, "em-dash", "긴 줄표(—) 대신 쉼표나 두 문장", raw)
        R.apply(R.line_rules, prose, add, line_no, raw)
        for c in connector_count:
            connector_count[c] += prose.count(c)
        is_list = tk.LIST_ITEM.match(raw) is not None
        is_label = tk.is_label_line(raw)
        counted = not is_list and not is_label
        flat_run = 0
        for k, s in enumerate(tk.sentences(prose)):
            end = tk.tail(s)
            if not re.search(r"[가-힣]", end):
                continue
            if counted and flat:
                if k > 0 and not tk.is_linked(end) and not tk.LINK_START.match(s):
                    flat_run += 1
                    if flat_run == flat.get("run", 3) - 1:
                        add(flat.get("level", ERROR), line_no, "flat",
                            "이어 주는 말 없는 문장이 %d개 연달아 붙음. '그래서', '~했는데'로 잇기" % flat.get("run", 3), s)
                else:
                    flat_run = 0
            if long_spec and len(end) > long_spec.get("max", 120):
                add(long_spec.get("level", WARN), line_no, "long",
                    "%d자 문장. %d자 넘으면 끊기" % (len(end), long_spec.get("max", 120)), s)
            R.apply(R.start_rules, s, add, line_no, s, match_start=True)
            R.apply(R.end_rules, end, add, line_no, s)
            if not re.search(r"[가-힣]$", end) or is_label:
                continue
            if re.search(r"(니까요|걸요|안녕하세요)$", end) or tk.is_formal(end):
                continue
            if tk.POLITE_END.search(end):
                if not polite:
                    add(ERROR, line_no, "polite", "해요체 종결. 습니다체로", s)
            elif end.endswith("다"):
                add(ERROR, line_no, "plain-end", "~다체 종결. %s로" % want, s)
            elif tk.NOUN_END.search(end):
                # '~임'은 게임·프레임 같은 명사와 구분이 안 되고, '포함'은 명사다. 그런 건 WARN만.
                if is_list or end.endswith(("임", "포함")):
                    add(WARN, line_no, "noun-end", "'~함/~임/~됨'으로 끝남. 명사가 아니면 %s로" % want, s)
                else:
                    add(ERROR, line_no, "plain-end", "'~함/~됨' 종결. %s로" % want, s)
            elif polite and not is_list and BANMAL_END.search(end):
                add(WARN, line_no, "banmal", "반말 종결로 보임. 해요체로", s)
    flush_section()

    st = tk.stats(rows, R.style)
    _rhythm(add, L("rhythm"), st)
    link = L("linking")
    if link and st["sentences"] >= link.get("min_sentences", 8) and st["linked_ratio"] < link.get("min_ratio", 0.55):
        add(link.get("level", ERROR), 0, "linking",
            "문장 안에서 두 생각을 이은 문장이 %d/%d.%s '~했는데', '~했고,', '~지만,'으로 잇기"
            % (st["linked"], st["sentences"], _pct(link.get("typical"))))
    thing = L("thing")
    if thing and st["chars_nospace"] >= thing.get("min_chars", 300) and st["thing_per_1000"] > thing.get("max_per_1000", 6):
        add(thing.get("level", WARN), 0, "thing",
            "'것'이 1,000자당 %.1f번. 줄이되 범위를 부풀리는 말로 바꾸지 않기" % st["thing_per_1000"])
    for c, k in connector_count.items():
        if k > conn.get("max", 2):
            add(conn.get("level", WARN), 0, "connector", "'%s'가 %d번. 한 글에 %d번까지" % (c, k, conn.get("max", 2)))
    greet = L("greeting")
    if greet and (first_prose is None or greet["text"] not in first_prose[1]):
        add(greet.get("level", WARN), first_prose[0] if first_prose else 0, "greeting",
            greet.get("message", "첫 줄에 '%s'" % greet["text"]))
    return issues


# --- 명령줄 ---

def parse_args(argv):
    opts = {"register": None, "pack": None, "rules": None, "section": None, "json": False, "paths": []}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--json":
            opts["json"] = True
            i += 1
            continue
        name = a[2:].split("=", 1)[0] if a.startswith("--") else None
        if name in ("register", "pack", "rules", "section"):
            if "=" in a:
                opts[name], i = a.split("=", 1)[1], i + 1
            elif i + 1 < len(argv):
                opts[name], i = argv[i + 1], i + 2
            else:
                return None
            continue
        if a.startswith("--"):
            return None
        opts["paths"].append(a)
        i += 1
    if not opts["paths"] or not (opts["rules"] or opts["register"]):
        return None
    return opts


def main(argv):
    opts = parse_args(argv)
    if opts is None:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        rules = Rules(load_rules(opts["register"], opts["pack"], opts["rules"]))
    except RulesError as e:
        print("prosetwin-check: %s" % e, file=sys.stderr)
        return 2
    errors, report = 0, []
    for path in opts["paths"]:
        text = Path(path).read_text(encoding="utf-8")
        issues = check_text(text, rules, opts["section"])
        n_err = sum(1 for i in issues if i[0] == ERROR)
        errors += n_err
        issues = sorted(issues, key=lambda i: (i[0] != ERROR, i[1]))
        if opts["json"]:
            report.append({"path": path, "errors": n_err, "warnings": len(issues) - n_err,
                           "chars": tk.text_chars(text, opts["section"]),
                           "issues": [{"level": l, "line": n, "code": c, "message": m, "snippet": s}
                                      for l, n, c, m, s in issues]})
            continue
        print("== %s: ERROR %d, WARN %d, 글자 %d" % (path, n_err, len(issues) - n_err,
                                                   tk.text_chars(text, opts["section"])))
        for level, line_no, code, msg, snippet in issues:
            loc = "%d" % line_no if line_no else "-"
            print("%-5s %4s [%s] %s%s" % (level, loc, code, msg, (" | " + snippet) if snippet else ""))
    if opts["json"]:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
