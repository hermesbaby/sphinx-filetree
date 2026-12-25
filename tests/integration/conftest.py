"""Fixture projects built by the real sphinx-build in a separate process."""

from __future__ import annotations

import hashlib
import os
import pickle
import re
import shutil
import subprocess
import sys
import textwrap
from dataclasses import dataclass
from pathlib import Path

import pytest

CONF = """\
extensions = ["myst_parser", "sphinx_filetree"]
source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
project = "Fixture"
author = copyright = "Test"
version = release = "1"
html_theme = "alabaster"
html_theme_options = {"sidebar_includehidden": True, "globaltoc_maxdepth": 9}
html_last_updated_fmt = None
epub_identifier = "urn:fixture"
"""


@dataclass
class Result:
    """The outcome of one build."""

    returncode: int
    log: str
    warnings: str
    out: Path
    doctrees: Path

    @property
    def env(self):
        with (self.doctrees / "environment.pickle").open("rb") as file:
            return pickle.load(file)

    @property
    def tree(self) -> dict[str, list[str]]:
        """The native parent-to-children relation."""
        return {name: list(docs) for name, docs in self.env.toctree_includes.items() if docs}

    def html(self, docname: str) -> str:
        return (self.out / f"{docname}.html").read_text(encoding="utf-8")

    def body(self, docname: str) -> str:
        """The main content of a page, without sidebars."""
        html = self.html(docname)
        start = html.index('<div class="body"')
        return html[start : html.index('<div class="sphinxsidebar"', start)]

    @property
    def reads(self) -> tuple[int, int, int]:
        match = re.search(r"(\d+) added, (\d+) changed, (\d+) removed", self.log)
        return tuple(map(int, match.groups()))

    def semantics(self) -> dict[str, object]:
        """Everything that must not depend on how the build was run."""
        env = self.env
        return {
            "docs": sorted(env.found_docs),
            "tree": dict(sorted(self.tree.items())),
            "titles": {name: env.titles[name].astext() for name in sorted(env.titles)},
            "sections": {k: v for k, v in sorted(env.toc_secnumbers.items()) if v},
            "figures": {k: v for k, v in sorted(env.toc_fignumbers.items()) if v},
            "pages": {
                name: self.html(name)
                for name in (*sorted(env.found_docs), "genindex", "search")
                if (self.out / f"{name}.html").exists()
            },
            "inventory": (self.out / "objects.inv").read_bytes()
            if (self.out / "objects.inv").exists()
            else None,
        }


class Site:
    """A temporary source tree with helpers to edit and build it."""

    def __init__(self, base: Path) -> None:
        self.base = base
        self.src = base / "source"
        self.src.mkdir()
        self.conf()

    def conf(self, extra: str = "", *, base: str = CONF) -> None:
        self.put("conf.py", base + textwrap.dedent(extra))

    def put(self, name: str, text: str | bytes = "") -> Path:
        path = self.src / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text if isinstance(text, bytes) else text.encode())
        return path

    def docs(self, *names: str) -> None:
        """Create minimal documents that are titled by their path."""
        for name in names:
            title = f"Title {name.rpartition('.')[0]}"
            rst = name.endswith(".rst")
            self.put(name, f"{title}\n{'=' * len(title)}\n" if rst else f"# {title}\n")

    def remove(self, name: str) -> None:
        path = self.src / name
        shutil.rmtree(path) if path.is_dir() else path.unlink()

    def move(self, old: str, new: str) -> None:
        target = self.src / new
        target.parent.mkdir(parents=True, exist_ok=True)
        (self.src / old).rename(target)

    def snapshot(self) -> dict[str, tuple[str, int]]:
        return {
            path.relative_to(self.src).as_posix(): (
                hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "",
                path.stat().st_mtime_ns if path.is_file() else 0,
            )
            for path in self.src.rglob("*")
            if "__pycache__" not in path.parts
        }

    def build(
        self,
        builder: str = "html",
        *,
        name: str | None = None,
        jobs: str = "1",
        strict: bool = True,
        ok: bool = True,
        args: tuple[str, ...] = (),
    ) -> Result:
        """Run sphinx-build; *name* selects the output and cache directories.

        Every build also verifies REQ-016: authored files are never modified.
        """
        name = name or builder
        out, doctrees = self.base / "out" / name, self.base / "cache" / name
        command = [sys.executable, "-m", "sphinx", "-b", builder, "-j", jobs, "-d", str(doctrees)]
        command += ["-W", "--keep-going"] if strict else []
        before = self.snapshot()
        process = subprocess.run(
            [*command, *args, str(self.src), str(out)],
            capture_output=True, text=True, encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1", "NO_COLOR": "1",
                 "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(self.src)},
        )
        assert self.snapshot() == before, "authored sources were modified"
        result = Result(process.returncode, process.stdout, process.stderr, out, doctrees)
        if ok:
            assert process.returncode == 0, process.stdout + process.stderr
        return result

    def fails(self, message: str) -> Result:
        """Expect a sphinx-filetree error with this text.

        Sphinx 9 adds its own context, including a traceback, to every error.
        """
        result = self.build(ok=False, strict=False)
        text = " ".join(result.warnings.split())
        assert result.returncode != 0
        assert "sphinx-filetree error" in text.lower(), result.warnings
        assert message in text, result.warnings
        return result

    def assert_equals_clean(self, incremental: Result, **options) -> None:
        """REQ-015: compare an incremental build with a clean one."""
        for directory in ("out", "cache"):
            shutil.rmtree(self.base / directory / "clean", ignore_errors=True)
        clean = self.build(name="clean", **options).semantics()
        actual = incremental.semantics()
        for key, value in clean.items():
            assert actual[key] == value, key


@pytest.fixture
def site(tmp_path: Path) -> Site:
    return Site(tmp_path)
