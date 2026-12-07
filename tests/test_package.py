import io
import unittest
from contextlib import redirect_stdout

from tests.helpers import ROOT, load  # noqa: F401
import importlib.util

_spec = importlib.util.spec_from_file_location("validate_package", ROOT / "tools" / "validate_package.py")
vp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vp)


class PackageTest(unittest.TestCase):
    def test_package_is_valid(self):
        with redirect_stdout(io.StringIO()) as out:
            code = vp.main()
        self.assertEqual(code, 0, out.getvalue())

    def test_tracked_files_include_korean_paths(self):
        files = vp.tracked_files()
        self.assertTrue(all(f.is_file() or f.is_symlink() for f in files))
        self.assertTrue(any(f.name == "경력.md" for f in files))

    def test_frontmatter_rejects_yaml_breaking_values(self):
        with self.assertRaises(ValueError):
            vp.frontmatter("---\nname: x\ndescription: 입력: JSON\n---\n")
        fm = vp.frontmatter("---\nname: x\ndescription: \"입력: JSON\"\nmetadata:\n  version: \"0.1.0\"\n---\n")
        self.assertEqual(fm["metadata"]["version"], "0.1.0")


if __name__ == "__main__":
    unittest.main()
