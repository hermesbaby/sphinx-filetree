"""Consolidated builders with virtual pages and numbering (TST-13)."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import zipfile

import pytest


@pytest.fixture
def book(site):
    site.put("index.md", "---\nnumbered: true\n---\n# Book\n\nROOTTEXT\n\n## Local\n\nLOCALTEXT\n")
    site.put("2-arch/1-context.md", "# Context\n\nCONTEXTTEXT\n\n## Detail\n\nDETAILTEXT\n")
    site.put("2-arch/2-parts/hardware.rst", "Hardware\n========\n\nHARDWARETEXT\n")
    site.put("1-intro.md", "# Intro\n\nINTROTEXT\n")
    site.put("10-end/index.md", "# End\n\nENDTEXT\n")
    site.put("10-end/x.md", "# Last\n\nLASTTEXT\n")
    return site


ORDER = ["ROOTTEXT", "LOCALTEXT", "INTROTEXT", "CONTEXTTEXT", "DETAILTEXT", "HARDWARETEXT",
         "ENDTEXT", "LASTTEXT"]


def assert_order(text: str) -> None:
    positions = [text.index(marker) for marker in ORDER]
    assert positions == sorted(positions)


def test_single_html(book):
    """TST-13 (REQ-009, REQ-014): authored content precedes the children."""
    html = book.build("singlehtml").body("index")
    assert_order(html)
    for heading in ("2. </span>Arch", "2.1. </span>Context", "2.2.1. </span>Hardware"):
        assert heading in html


def test_latex(book):
    """TST-13 (REQ-009, REQ-014): order and nesting."""
    result = book.build("latex")
    (path,) = result.out.glob("fixture.tex")
    tex = path.read_text(encoding="utf-8")
    assert_order(tex)
    for heading in (r"\chapter{Arch}", r"\section{Context}", r"\section{Parts}",
                    r"\subsection{Hardware}", r"\chapter{End}", r"\section{Last}"):
        assert heading in tex


@pytest.mark.parametrize(
    ("declaration", "numbers"),
    [
        ("numbered: true", ("1. ", "2. ", "2.1. ", "2.2.1. ")),
        ("numbered: 1", ("1. ", "2. ", "", "")),
        ("numbered: false", ("", "", "", "")),
    ],
)
def test_epub(book, declaration, numbers):
    """TST-13 (REQ-009, REQ-011, REQ-014): full navigation, order and numbering."""
    source = (book.src / "index.md").read_text()
    book.put("index.md", source.replace("numbered: true", declaration))
    (path,) = book.build("epub").out.glob("*.epub")
    with zipfile.ZipFile(path) as archive:
        content = {
            name.partition("/")[2] or name: archive.read(name).decode(errors="replace")
            for name in archive.namelist()
        }
        content |= {name: archive.read(name).decode(errors="replace") for name in archive.namelist()}
    # The navigation lists the complete tree in order, below hidden TOCs too.
    navigation = content["nav.xhtml"]
    if os.name == "nt":
        # Sphinx 8.2 and later join these links with the native path separator.
        navigation = navigation.replace("\\", "/")
    entries = re.findall(r'<a href="([^"#]+)">([^<]+)</a>', navigation)
    assert entries == [
        ("index.xhtml", "Book"),
        ("1-intro.xhtml", "Intro"),
        ("2-arch/index.xhtml", "Arch"),
        ("2-arch/1-context.xhtml", "Context"),
        ("2-arch/2-parts/index.xhtml", "Parts"),
        ("2-arch/2-parts/hardware.xhtml", "Hardware"),
        ("10-end/index.xhtml", "End"),
        ("10-end/x.xhtml", "Last"),
    ]
    pages = ("1-intro", "2-arch/index", "2-arch/1-context", "2-arch/2-parts/hardware")
    headings = [
        re.sub(r"<[^>]+>", "", re.search(r"<h1>(.*?)</h1>", content[f"{page}.xhtml"], re.S)[1])
        for page in pages
    ]
    titles = ("Intro", "Arch", "Context", "Hardware")
    assert headings == [number + title for number, title in zip(numbers, titles, strict=True)]


def test_explicit_epub_scope_is_respected(book):
    """TST-13 (REQ-009): native control over the EPUB navigation remains."""
    book.conf('epub_tocscope = "default"')
    assert book.build("epub").env.config.epub_tocscope == "default"
    book.conf()
    options = ("-D", "epub_tocscope=default")
    assert book.build("epub", args=options).env.config.epub_tocscope == "default"


@pytest.mark.pdf
def test_pdf(book):
    """TST-13 (REQ-009, REQ-011, REQ-014, RSK-04): an actual PDF."""
    missing = [tool for tool in ("latexmk", "pdflatex", "pdftotext") if not shutil.which(tool)]
    if missing:
        if os.environ.get("FILETREE_REQUIRE_PDF"):
            pytest.fail(f"missing tools: {missing}")
        pytest.skip(f"missing tools: {missing}")
    result = book.build("latex")
    process = subprocess.run(
        ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "fixture.tex"],
        cwd=result.out, capture_output=True, text=True, errors="replace",
    )
    assert process.returncode == 0, process.stdout[-3000:]
    pdf = result.out / "fixture.pdf"
    text = subprocess.run(
        ["pdftotext", "-layout", str(pdf), "-"], check=True, capture_output=True, text=True
    ).stdout
    assert_order(text)
    normalized = " ".join(text.split())
    # LaTeX numbers on its own and counts the section of the root as chapter 1.
    for heading in ("3.1 Context", "3.2 Parts", "3.2.1 Hardware", "4.1 Last"):
        assert heading in normalized
