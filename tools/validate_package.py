#!/usr/bin/env python3
"""prosetwin 패키지 검사. CI와 커밋 전에 돌린다. 의존성 없음.

- SKILL.md frontmatter: 허용 키, name 형식과 폴더 이름, description 길이, metadata.version
- 버전: 모든 SKILL.md, .claude-plugin/plugin.json, marketplace.json, CHANGELOG.md 맨 위 항목이 같은지
- SKILL.md가 부르는 scripts/·references/·assets/ 파일이 그 스킬 안에 있는지, 크기
- 공용 코드 복사본이 src/textkit.py와 같은지
- 개인 정보: 홈 경로, 그리고 .prosetwin-local/private-terms.txt(커밋하지 않음)에 적은 말이 저장소 파일에 없는지
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MAX_SKILL_BYTES = 20000
PRIVATE_LIST = ROOT / ".prosetwin-local" / "private-terms.txt"
HOME_PATH = re.compile(r"/Users/[A-Za-z0-9_.-]+|/home/[A-Za-z0-9_.-]+")


def frontmatter(text):
    """SKILL.md의 단순한 YAML frontmatter를 읽는다. 최상위 키와 한 단계 들여쓴 metadata만."""
    if not text.startswith("---\n"):
        raise ValueError("frontmatter가 없음")
    end = text.find("\n---", 4)
    if end < 0:
        raise ValueError("frontmatter가 닫히지 않음")
    data, parent = {}, None
    for line in text[4:end].splitlines():
        if not line.strip():
            continue
        m = re.match(r"^(\s*)([A-Za-z][\w-]*):\s*(.*)$", line)
        if not m:
            raise ValueError("읽을 수 없는 줄: %s" % line)
        indent, key, value = m.groups()
        value = value.strip()
        quoted = value[:1] in ("'", '"')
        if not quoted and (": " in value or " #" in value or (value and value[0] in "&*!|>%@`{[,")):
            raise ValueError("%s 값이 YAML에서 깨짐. ': ', ' #', 첫 글자 특수문자를 피하거나 따옴표로 감쌀 것" % key)
        value = value.strip("\"'")
        if indent and parent:
            data[parent][key] = value
        elif not indent:
            data[key] = value if value else {}
            parent = key if not value else None
        else:
            raise ValueError("들여쓴 줄의 부모가 없음: %s" % line)
    return data


def tracked_files():
    try:
        # -z: 한글 경로를 따옴표와 8진수로 바꾸지 않고 그대로 받는다.
        out = subprocess.run(["git", "ls-files", "-z", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True,
                             check=True).stdout.decode("utf-8")
        return [ROOT / p for p in out.split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]


def main():
    problems, versions = [], {}
    skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    if not skills:
        problems.append("skills/ 아래 스킬이 없음")
    for skill in skills:
        path = skill / "SKILL.md"
        rel = path.relative_to(ROOT)
        if not path.is_file():
            problems.append("%s가 없음" % rel)
            continue
        text = path.read_text(encoding="utf-8")
        try:
            fm = frontmatter(text)
        except ValueError as e:
            problems.append("%s: %s" % (rel, e))
            continue
        extra = set(fm) - ALLOWED_KEYS
        if extra:
            problems.append("%s: 허용하지 않는 키 %s" % (rel, ", ".join(sorted(extra))))
        name = fm.get("name", "")
        if not NAME.match(name) or len(name) > 64:
            problems.append("%s: name 형식이 틀림 %r" % (rel, name))
        if name != skill.name:
            problems.append("%s: name(%s)과 폴더 이름(%s)이 다름" % (rel, name, skill.name))
        desc = fm.get("description", "")
        if not desc or len(desc) > 1024 or "<" in desc or ">" in desc:
            problems.append("%s: description이 없거나 1024자를 넘거나 꺾쇠가 있음" % rel)
        meta = fm.get("metadata") if isinstance(fm.get("metadata"), dict) else {}
        if not meta.get("version"):
            problems.append("%s: metadata.version이 없음" % rel)
        versions[str(rel)] = meta.get("version")
        if len(text.encode("utf-8")) > MAX_SKILL_BYTES:
            problems.append("%s: %d바이트. %d 이하로" % (rel, len(text.encode("utf-8")), MAX_SKILL_BYTES))
        for ref in sorted(set(re.findall(r"(?<![\w./-])((?:scripts|references|assets)/[\w.-]+\.\w+)", text))):
            if not (skill / ref).is_file():
                problems.append("%s: %s가 이 스킬 안에 없음" % (rel, ref))

    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    versions["plugin.json"] = plugin.get("version")
    for p in market.get("plugins", []):
        versions["marketplace.json:%s" % p.get("name")] = p.get("version")
        if p.get("name") != plugin.get("name"):
            problems.append("marketplace.json 플러그인 이름(%s)이 plugin.json(%s)과 다름" % (p.get("name"), plugin.get("name")))
    m = re.search(r"^## \[?v?(\d+\.\d+\.\d+)", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    versions["CHANGELOG.md"] = m.group(1) if m else None
    if len(set(versions.values())) != 1:
        problems.append("버전이 다름: %s" % ", ".join("%s=%s" % kv for kv in sorted(versions.items())))

    sync = subprocess.run([sys.executable, str(ROOT / "tools" / "sync_shared.py"), "--check"],
                          capture_output=True, text=True)
    if sync.returncode:
        problems.append(sync.stdout.strip())

    terms = []
    if PRIVATE_LIST.is_file():
        terms = [t.strip() for t in PRIVATE_LIST.read_text(encoding="utf-8").splitlines()
                 if t.strip() and not t.startswith("#")]
    for path in tracked_files():
        if path.is_symlink() or path.suffix in (".png", ".jpg", ".gif", ".ico"):
            continue
        if not path.is_file():
            problems.append("%s: 목록에 있는데 파일이 아님" % path.relative_to(ROOT))
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        rel = path.relative_to(ROOT)
        if HOME_PATH.search(text):
            problems.append("%s: 홈 경로가 들어 있음 (%s)" % (rel, HOME_PATH.search(text).group(0)))
        for t in terms:
            if t in text:
                problems.append("%s: 비공개 목록의 말이 들어 있음" % rel)

    if problems:
        print("\n".join("- " + p for p in problems))
        return 1
    print("prosetwin %s: 스킬 %d개, 문제 없음%s" % (versions.get("plugin.json"), len(skills),
                                              "" if terms else " (비공개 말 목록 없음, 홈 경로만 봄)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
