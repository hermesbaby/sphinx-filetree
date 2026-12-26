"""Regression tests for selective CI path classification and Git comparison (DD-26)."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "ci_scope.py"
SPEC = importlib.util.spec_from_file_location("ci_scope", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
scope = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scope)


class TestClassification(unittest.TestCase):
    def test_scopes(self):
        cases = [
            ([], set()),
            (["CONTRIBUTING.md"], set()),
            (["docs/02-software-requirements.md"], {"documentation", "traceability"}),
            (["docs/_static/favicon.ico"], {"documentation", "traceability"}),
            (["docs/conf.py"], {"documentation", "traceability"}),
            (["src/sphinx_filetree/virtual.py"], scope.ALL),
            (["tests/unit/test_virtual.py"], {"implementation", "traceability"}),
            (["tools/chronver.py"], {"implementation", "traceability"}),
            (["README.md"], {"implementation"}),
            (["LICENSE"], {"implementation"}),
            (["pyproject.toml"], scope.ALL),
            (["uv.lock"], scope.ALL),
            ([".github/workflows/release.yml"], scope.ALL),
            (["unknown.txt"], scope.ALL),
            (["docs/01-user-guide.md", "tests/unit/test_virtual.py"], scope.ALL),
            (["docs/01-user-guide.md", "src/sphinx_filetree/virtual.py"], scope.ALL),
        ]
        for paths, expected in cases:
            with self.subTest(paths=paths):
                self.assertEqual(scope.classify(paths), expected)


class TestGitComparison(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git("init", "--quiet")
        self.git("config", "user.name", "CI Test")
        self.git("config", "user.email", "ci@example.invalid")
        self.write("docs/example.md", "example")
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "baseline")
        self.base = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", "change")

    def selected(self, *args):
        result = subprocess.check_output(
            [sys.executable, str(SCRIPT), *args],
            cwd=self.root, text=True,
        )
        outputs = dict(line.split("=") for line in result.splitlines())
        self.assertEqual(set(outputs), scope.ALL)
        return {key for key, value in outputs.items() if value == "true"}

    def test_documentation_change(self):
        self.write("docs/example.md", "new")
        self.commit()
        self.assertEqual(self.selected("--base", self.base), {"documentation", "traceability"})

    def test_rename_between_scopes(self):
        (self.root / "tests").mkdir()
        self.git("mv", "docs/example.md", "tests/example.md")
        self.commit()
        self.assertEqual(self.selected("--base", self.base), scope.ALL)

    def test_deletion(self):
        self.git("rm", "docs/example.md")
        self.commit()
        self.assertEqual(self.selected("--base", self.base), {"documentation", "traceability"})

    def test_empty_diff(self):
        self.assertEqual(self.selected("--base", self.base), set())

    def test_full_and_unavailable_baseline(self):
        for args in [("--full",), ("--base", ""), ("--base", "0" * 40), ("--base", "f" * 40)]:
            with self.subTest(args=args):
                self.assertEqual(self.selected(*args), scope.ALL)

    def test_nonancestor_baseline(self):
        self.write("docs/example.md", "side branch")
        self.commit()
        other = self.git("rev-parse", "HEAD").strip()
        self.git("reset", "--hard", self.base)
        self.write("CONTRIBUTING.md", "guide")
        self.commit()
        self.assertEqual(self.selected("--base", other), scope.ALL)


if __name__ == "__main__":
    unittest.main()
