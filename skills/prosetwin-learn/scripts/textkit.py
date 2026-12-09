# 이 파일은 src/textkit.py의 복사본이다. 고칠 때는 원본을 고치고 tools/sync_shared.py를 돌린다.
"""prosetwin 공용 코드: 마크다운 본문 줄 고르기, 문장 나누기, 한국어 종결·문장 잇기 판정.

원본은 저장소의 src/textkit.py 하나다. tools/sync_shared.py가 각 스킬의 scripts/로 복사한다.
Python 3.9 표준 라이브러리만 쓴다.
"""
import json
import re
from pathlib import Path

ERROR, WARN = "ERROR", "WARN"

# 합니다·습니다·입니까처럼 앞 글자에 ㅂ 받침이 있는 '니다/니까'. '아니다'는 ~다체다.
FORMAL_END = re.compile(r"([가-힣])(니다|니까)$")
POLITE_END = re.compile(r"(?<![필중개수주소긴])(요|죠)$")
NOUN_END = re.compile(r"(함|임|됨)$")
EM_DASH = re.compile(r"[—–]")
BOLD_LABEL = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+\*\*[^*]+?[:：]\s*\*\*|^\s*(?:[-*+]|\d+\.)\s+\*\*[^*]+?\*\*\s*[:：]")
EMOJI = re.compile("[\U0001F300-\U0001FAFF]")
HANJA = re.compile(r"[一-鿿]+")
HEDGE = re.compile(r"(지 않을까|지 않았나|않나 싶|까 싶다|것 같다|것 같았다|것 같네)")
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.)\s")
LABEL_LINE = re.compile(r"^\S[^:：.!?]{0,20}[:：]")
# 문장 잇기: 문장 안에서 두 생각을 잇는 연결어미, 앞 문장을 받는 첫마디.
LINK_START = re.compile(r"^(그래서|그런데|그래도|그러다|그러나|하지만|다만|결국|이에|즉|사실|또한|특히|반대로|동시에"
                        r"|결과적으로|따라서|오히려|지금은|당시|처음|이후|그|이)")
LINK_INSIDE = re.compile(r"(는데|[었였했았갔왔됐]고|(?<![공최참광])고[ ,]|며[ ,]|면서|지만|해서|[아어]서 |으니|,)")
COMMA_AFTER_ENDING = re.compile(r"(는데|고|며|면서|지만|해서|[아어]서|으니|니까),")
TAIL = re.compile(r"[\s.!?…)\]\"'”’~*_" + "\U0001F300-\U0001FAFF☀-➿" + r"]+$")


def clean(line):
    """인용 코드·링크 주소·HTML처럼 내 문장이 아닌 부분을 지운다."""
    line = re.sub(r"`[^`]*`", " ", line)
    line = re.sub(r"!\[\[[^\]]*\]\]", " ", line)
    line = re.sub(r"\[\[([^\]|]*\|)?([^\]]*)\]\]", r"\2", line)
    line = re.sub(r"\]\([^)]*\)", "]", line)
    line = re.sub(r"https?://\S+", " ", line)
    line = re.sub(r"<[^>]+>", " ", line)
    line = re.sub(r"%%.*?%%", " ", line)
    return line


def unquote(text):
    """따옴표 안(남의 말, 인용)을 지운다."""
    return re.sub(r"\"[^\"]*\"|“[^”]*”|'[^']*'|‘[^’]*’", " ", text)


def sentences(text):
    for s in re.split(r"(?<=[.!?])\s+", text):
        s = s.strip()
        if s:
            yield s


def tail(s):
    """문장 끝의 문장부호·괄호·이모지를 떼어 종결을 보이게 한다."""
    return TAIL.sub("", s)


def is_formal(end):
    m = FORMAL_END.search(end)
    return bool(m) and (ord(m.group(1)) - 0xAC00) % 28 == 17


def split_frontmatter(text):
    """(frontmatter 사전, 본문). 값은 문자열 그대로, 따옴표만 벗긴다."""
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines()
    meta, i = {}, 1
    while i < len(lines) and lines[i].strip() != "---":
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", lines[i])
        if m:
            meta[m.group(1)] = m.group(2).strip().strip("\"'")
        i += 1
    return meta, "\n".join(lines[i + 1:])


def body_rows(text, section=None):
    """(줄 번호, 원문, 정리된 줄) 중 본문 줄만. frontmatter와 코드 블록은 뺀다.
    section이 있으면 그 제목 아래만 돌려주고, 제목이 없으면 None."""
    lines = text.splitlines()
    i, out, fence = 0, [], False
    if lines and lines[0].strip() == "---":
        i = 1
        while i < len(lines) and lines[i].strip() != "---":
            i += 1
        i += 1
    for n in range(i, len(lines)):
        raw = lines[n]
        if raw.lstrip().startswith(("```", "~~~")):
            fence = not fence
            continue
        if fence:
            continue
        out.append((n + 1, raw, clean(raw)))
    return out if section is None else only_section(out, section)


def only_section(rows, section):
    picked, level = [], None
    for row in rows:
        m = re.match(r"^(#{1,6})\s+(.*?)\s*$", row[1])
        if m and level is not None and len(m.group(1)) <= level:
            break
        if level is not None:
            picked.append(row)
        elif m and m.group(2) == section:
            level = len(m.group(1))
    return picked if level is not None else None


def is_prose_row(raw, style):
    """문장 통계에 넣을 줄인가. 제목·표·그림·괄호 메모 줄(formal·polite), plain 문체의 인용 줄은 뺀다."""
    s = raw.strip()
    if not s or s.startswith(("#", "|", "!")):
        return False
    if style != "plain" and s.startswith("(") and s.endswith(")"):
        return False
    if style == "plain" and s.startswith(">"):
        return False
    return True


def is_counted_line(raw, style):
    """문장 길이·문장 잇기 비율에 넣을 줄인가. formal·polite 문체는 목록과 '라벨:' 줄을 뺀다."""
    if style == "plain":
        return True
    return LIST_ITEM.match(raw) is None and not is_label_line(raw)


def is_label_line(raw):
    """'기간: 3주'처럼 짧은 라벨과 콜론으로 시작하고 문장부호로 끝나지 않는 줄."""
    stripped = raw.strip()
    return LABEL_LINE.match(stripped.lstrip("-*+ ")) is not None and not re.search(r"[.!?]$", stripped)


def counted_sentences(rows, style):
    """문장 길이·문장 잇기 비율에 넣는 문장. 끝을 뗀 문장 목록.
    formal·polite는 줄마다 나누고 목록·라벨 줄을 뺀다. plain은 본문을 한데 이어 붙여 나눈다."""
    if style == "plain":
        return [tail(x) for x in sentences(prose_text(rows, style)) if re.search(r"[가-힣]", x)]
    out = []
    for _, raw, text in rows:
        if not is_prose_row(raw, style) or not is_counted_line(raw, style):
            continue
        for s in sentences(unquote(text)):
            end = tail(s)
            if re.search(r"[가-힣]", end):
                out.append(end)
    return out


def prose_text(rows, style):
    """본문 문장만 이어 붙인 글. 말버릇 밀도와 '것' 밀도를 여기서 잰다."""
    return " ".join(unquote(text) for _, raw, text in rows if is_prose_row(raw, style))


def stats(rows, style, signature=None):
    """측정(measure.py)과 점검(check.py)이 같이 쓰는 숫자. 가이드의 숫자와 점검 기준이 어긋나지 않게 한 곳에서 잰다."""
    ends = counted_sentences(rows, style)
    prose = prose_text(rows, style)
    nows = len(re.sub(r"\s", "", prose))
    out = {
        "sentences": len(ends),
        "sentence_lengths": [len(e) for e in ends],
        "avg_len": sum(len(e) for e in ends) / len(ends) if ends else 0.0,
        "linked": sum(1 for e in ends if is_linked(e)),
        "linked_ratio": sum(1 for e in ends if is_linked(e)) / len(ends) if ends else 0.0,
        "prose_chars": len(prose),
        "chars_nospace": nows,
        "thing_per_1000": prose.count("것") / nows * 1000 if nows else 0.0,
        "endings": {},
    }
    for e in ends:
        kind = ending_kind(e)
        out["endings"][kind] = out["endings"].get(kind, 0) + 1
    if signature:
        hits = len(re.findall(signature, prose))
        out["signature_hits"] = hits
        out["signature_per_1000"] = hits / len(prose) * 1000 if prose else 0.0
    return out


def ending_kind(end):
    """formal(습니다체) · polite(해요체) · plain(~다) · noun(~함/~임/~됨) · other."""
    if not re.search(r"[가-힣]$", end):
        return "other"
    if is_formal(end):
        return "formal"
    if POLITE_END.search(end):
        return "polite"
    if end.endswith("다"):
        return "plain"
    if NOUN_END.search(end):
        return "noun"
    return "other"


def is_linked(end):
    return LINK_INSIDE.search(end) is not None


def text_chars(text, section=None):
    """입력창에 붙여 넣을 글자 수(공백 포함). 제목과 줄 전체가 괄호인 메모 줄은 뺀다."""
    rows = body_rows(text, section) or []
    keep = [raw for _, raw, _ in rows
            if not raw.strip().startswith("#") and not (raw.strip().startswith("(") and raw.strip().endswith(")"))]
    return len(re.sub(r"\n{3,}", "\n\n", "\n".join(keep)).strip())


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
