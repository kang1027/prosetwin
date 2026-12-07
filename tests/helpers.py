"""테스트 공용: 스킬 스크립트를 모듈로 불러오고 예시 팩 경로를 준다."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "examples" / "persona-pack"


def load(skill, name):
    """skills/<skill>/scripts/<name>.py를 불러온다. 같은 폴더의 textkit.py를 먼저 찾게 한다."""
    folder = ROOT / "skills" / skill / "scripts"
    sys.path.insert(0, str(folder))
    try:
        spec = importlib.util.spec_from_file_location("%s_%s" % (skill.replace("-", "_"), name), folder / (name + ".py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.path.remove(str(folder))
