"""Discovery, auxiliary resources, reuse and diagnostics."""

from __future__ import annotations

import struct
import subprocess
import sys
import zlib

import pytest


def png() -> bytes:
    def chunk(kind, data):
        crc = struct.pack(">I", zlib.crc32(kind + data))
        return struct.pack(">I", len(data)) + kind + data + crc

    rows = (b"\x00" + b"\x00\x80\xff" * 16) * 16
    return b"\x89PNG\r\n\x1a\n" + b"".join(
        (chunk(b"IHDR", struct.pack(">IIBBBBB", 16, 16, 8, 2, 0, 0, 0)),
         chunk(b"IDAT", zlib.compress(rows)), chunk(b"IEND", b""))
    )


def test_underscore_sources_are_auxiliary(site):
    """TST-05 (REQ-007): files and directories at any depth."""
    site.docs(
        "index.md", "a/x_y.md", "a_b/z.md", "_n.md", "a/_n.md",
        "_d/x.md", "_d/deep/x.md", "a/_d/deep/x.rst",
    )
    result = site.build()
    assert result.env.found_docs == {"index", "a/index", "a/x_y", "a_b/index", "a_b/z"}
    assert not any("_*" in pattern for pattern in result.env.config.exclude_patterns)


def test_explicit_resources(site):
    """TST-06 (REQ-007, REQ-010): content renders and is tracked."""
    site.put(
        "index.md",
        """# Root

```{include} _parts/shared.md
```

```{figure} _figures/pixel.png
FIGURE
```

```{image} a/_figures/_image.png
```

```{literalinclude} _code/_snippet.py
```

{download}`file <_downloads/_data.txt>`
""",
    )
    site.put("a/x.rst", "X\n=\n\n.. include:: _fragment.rst\n")
    site.put("_parts/shared.md", "SHARED-1\n")
    site.put("a/_fragment.rst", "FRAGMENT-1\n")
    site.put("_figures/pixel.png", png())
    site.put("a/_figures/_image.png", png())
    site.put("_code/_snippet.py", "LITERAL = 1\n")
    site.put("_downloads/_data.txt", "data")
    result = site.build()
    page = result.html("index")
    assert all(text in page for text in ("SHARED-1", "FIGURE", "LITERAL"))
    assert "FRAGMENT-1" in result.html("a/x")
    assert {path.name for path in (result.out / "_images").iterdir()} == {"pixel.png", "_image.png"}
    assert list((result.out / "_downloads").rglob("_data.txt"))
    assert result.env.found_docs == {"index", "a/index", "a/x"}

    site.put("_parts/shared.md", "SHARED-2\n")
    site.put("a/_fragment.rst", "FRAGMENT-2\n")
    result = site.build()
    assert result.reads == (0, 2, 0)
    assert "SHARED-2" in result.html("index")
    assert "FRAGMENT-2" in result.html("a/x")


def test_native_source_settings(site):
    """TST-07 (REQ-002, REQ-007)."""
    site.conf(
        """
        source_suffix = {".txt": "restructuredtext", ".markdown": "markdown"}
        exclude_patterns = ["drafts", "a/secret.*"]
        include_patterns = ["index.txt", "a/**", "drafts/**"]
        """
    )
    site.docs("a/one.markdown", "a/secret.markdown", "a/other.unknown", "drafts/x.markdown", "b/y.markdown")
    site.put("index.txt", "Root\n====\n")
    result = site.build()
    assert result.tree == {"index": ["a/index"], "a/index": ["a/one"]}


def test_wrapper_documents(site):
    """TST-10 (REQ-010, REQ-015)."""
    site.docs("index.md")
    for manual in ("service", "user"):
        site.put(f"{manual}/calibration.md", "```{include} ../_shared/calibration.md\n```\n")
    site.put("_shared/calibration.md", "# Calibration\n\nVERSION-1\n")
    result = site.build()
    assert result.tree["user/index"] == ["user/calibration"]
    assert result.tree["service/index"] == ["service/calibration"]
    assert result.env.titles["user/calibration"].astext() == "Calibration"

    site.put("_shared/calibration.md", "# Calibrating\n\nVERSION-2\n")
    result = site.build()
    for manual in ("service", "user"):
        assert "VERSION-2" in result.html(f"{manual}/calibration")
        assert "Calibrating" in result.html(f"{manual}/index")
    site.assert_equals_clean(result)


def test_configured_assets(site):
    """TST-14 (REQ-007): underscore assets are copied as without the extension."""
    site.conf(
        """
        html_static_path = ["_static"]
        html_extra_path = ["_extra"]
        templates_path = ["_templates"]
        html_css_files = ["_theme.css"]
        """
    )
    site.docs("index.md")
    static = ["_static/_theme.css", "_static/deep/_nested.css", "_static/_assets/a.js"]
    extra = ["_config.json", "deep/_config.json", "_assets/a.txt"]
    for name in (*static, *(f"_extra/{name}" for name in extra)):
        site.put(name, "x")
    site.put("_extra/readme.md", "# Not a page\n")
    site.put(
        "_templates/layout.html",
        '{% extends "!layout.html" %}{% block extrahead %}{% include "_m.html" %}{% endblock %}',
    )
    site.put("_templates/_m.html", "<!-- TEMPLATE -->")
    result = site.build()
    assert all((result.out / name).is_file() for name in (*static, *extra, "readme.md"))
    assert "TEMPLATE" in result.html("index")
    assert result.env.found_docs == {"index"}


def test_custom_root(site):
    """TST-18 (REQ-002, REQ-013): root-level index is an ordinary child."""
    site.conf('root_doc = "manual"')
    site.docs("manual.md", "index.md", "a/x.md")
    assert site.build().tree == {"manual": ["a/index", "index"], "a/index": ["a/x"]}


def test_missing_root(site):
    """TST-18 (REQ-013)."""
    site.docs("a/x.md")
    site.fails("the root document 'index' is missing")


def test_nested_root(site):
    """TST-18 (REQ-002)."""
    site.conf('root_doc = "a/start"')
    site.docs("a/start.md")
    site.fails("must be directly in the source directory")


@pytest.mark.parametrize("root", ["index", "_manual"])
def test_excluded_root(site, root):
    """TST-18 (REQ-002, REQ-013)."""
    site.conf(f'root_doc = "{root}"\nexclude_patterns = ["index.*"]')
    site.docs(f"{root}.md", "a.md")
    site.fails(f"{root}.md exists, but it is excluded")


@pytest.mark.parametrize("name", ["index", "a/index", "a/page"])
def test_conflicting_sources(site, name):
    """TST-18, TST-21 (REQ-013): also when the root is ambiguous."""
    site.docs("index.md", "a/x.md", f"{name}.md", f"{name}.rst")
    site.fails(f"{name}.md, {name}.rst")


@pytest.mark.parametrize("name", ["a/index.md", "a/INDEX.md", "a/index.rst"])
def test_excluded_index_is_not_resurrected(site, name):
    """TST-18 (REQ-013): also for names that some platforms treat as equal."""
    site.conf(f'exclude_patterns = ["{name}"]')
    site.docs("index.md", "a/x.md", name)
    site.fails(f"{name} exists and is not an eligible source document")
    # An excluded index is irrelevant when no landing page is needed.
    site.remove("a/x.md")
    assert site.build().env.found_docs == {"index"}


@pytest.mark.skipif(sys.platform in ("win32", "darwin"), reason="case-insensitive filesystem")
def test_case_only_collision(site):
    """TST-08, TST-15 (REQ-006, REQ-016)."""
    site.docs("index.md", "a.md", "A.md")
    site.fails("differ only in case")


def test_build_directory_inside_the_source_directory(site):
    """TST-03, TST-15 (REQ-004): cached virtual sources are never discovered."""
    site.docs("index.md", "a/x.md")
    for _ in range(2):
        result = site.build(args=("-d", str(site.base / "cache/html")))
        assert result.env.found_docs == {"index", "a/index", "a/x"}
    inside = site.src / "build" / "doctrees"
    for _ in range(2):
        process = subprocess.run(
            [sys.executable, "-m", "sphinx", "-W", "-d", str(inside), str(site.src),
             str(site.base / "elsewhere")], capture_output=True, text=True,
        )
        assert process.returncode == 0, process.stderr
    assert "0 added, 0 changed, 0 removed" in process.stdout


def test_source_encoding_applies_to_virtual_sources(site):
    """TST-07 (REQ-002, REQ-005)."""
    site.conf('source_encoding = "latin-1"')
    site.docs("index.md")
    site.put("Übersicht/x.rst", ":numbered:\n\nÄnderung\n========\n".encode("latin-1"))
    titles = {k: v.astext() for k, v in site.build(strict=False).env.titles.items()}
    assert titles["Übersicht/index"] == "Übersicht"
    assert titles["Übersicht/x"] == "Änderung"


@pytest.mark.parametrize("name", ["page.md", "page.rst"])
def test_metadata_with_bom_and_crlf(site, name):
    """TST-15, TST-19 (REQ-012, REQ-016): files as written on Windows."""
    text = "---\norphan: true\n---\n# P\n" if name.endswith("md") else ":orphan:\n\nP\n=\n"
    site.docs("index.md")
    site.put(name, ("\ufeff" + text).replace("\n", "\r\n").encode())
    result = site.build()
    assert result.env.found_docs == {"index", "page"}
    assert not result.tree
