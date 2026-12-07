#!/usr/bin/env python3
"""공용 원본을 그걸 쓰는 스킬 안으로 복사한다. --check면 복사본이 원본과 같은지만 본다.

스킬은 하나씩 따로 설치될 수 있어서 스킬 밖 파일을 상대 경로로 부르지 않는다.
- src/textkit.py → 스크립트가 있는 스킬의 scripts/textkit.py
- docs/rules-format.md, docs/pack-format.md → 그 형식을 읽는 스킬의 references/
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COPIES = [
    ("src/textkit.py", "scripts/textkit.py",
     ["prosetwin-build", "prosetwin-check", "prosetwin-learn", "prosetwin-blind"]),
    ("docs/rules-format.md", "references/rules-format.md", ["prosetwin-build", "prosetwin-check"]),
    ("docs/pack-format.md", "references/pack-format.md", ["prosetwin-build"]),
]
HEADER = {".py": "# 이 파일은 {src}의 복사본이다. 고칠 때는 원본을 고치고 tools/sync_shared.py를 돌린다.\n",
          ".md": "<!-- 이 파일은 {src}의 복사본이다. 고칠 때는 원본을 고치고 tools/sync_shared.py를 돌린다. -->\n"}


def expected(src):
    path = ROOT / src
    return HEADER[path.suffix].format(src=src) + path.read_text(encoding="utf-8")


def main(argv):
    check = "--check" in argv
    stale = []
    for src, rel, skills in COPIES:
        want = expected(src)
        for name in skills:
            dest = ROOT / "skills" / name / rel
            if check:
                if not dest.is_file() or dest.read_text(encoding="utf-8") != want:
                    stale.append(str(dest.relative_to(ROOT)))
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(want, encoding="utf-8")
    if stale:
        print("원본과 다른 복사본: %s. python3 tools/sync_shared.py를 돌릴 것" % ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
