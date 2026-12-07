#!/usr/bin/env python3
"""src/textkit.py를 그 코드를 쓰는 스킬의 scripts/로 복사한다. --check면 복사본이 원본과 같은지만 본다.

스킬은 하나씩 따로 설치될 수 있어서 스킬 밖 파일을 상대 경로로 부르지 않는다.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "src" / "textkit.py"
TARGETS = ["prosetwin-build", "prosetwin-check", "prosetwin-learn", "prosetwin-blind"]
HEADER = "# 이 파일은 src/textkit.py의 복사본이다. 고칠 때는 원본을 고치고 tools/sync_shared.py를 돌린다.\n"


def expected():
    return HEADER + SOURCE.read_text(encoding="utf-8")


def main(argv):
    check = "--check" in argv
    want, stale = expected(), []
    for name in TARGETS:
        dest = ROOT / "skills" / name / "scripts" / "textkit.py"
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
