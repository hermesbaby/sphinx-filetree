"""Backing files of generated landing pages (TST-03; REQ-004, REQ-015)."""

from __future__ import annotations

import docutils.core
import pytest
from docutils import nodes

from sphinx_filetree.hierarchy import VirtualIndex
from sphinx_filetree.virtual import VirtualSources, render


def index(docname, title):
    return {docname: VirtualIndex(docname, docname.rpartition("/")[0], title)}


def test_provision_keeps_unchanged_and_removes_obsolete_files(tmp_path):
    sources = VirtualSources(tmp_path, ".rst", "restructuredtext")
    sources.provision(index("a/index", "A") | index("b/c/index", "C"))
    path = sources.paths["a/index"]
    assert path == tmp_path / "a" / "index.rst"
    before = path.stat().st_mtime_ns

    sources.provision(index("a/index", "A"))
    assert path.stat().st_mtime_ns == before
    assert not (tmp_path / "b").exists()

    sources.provision(index("a/index", "Other"))
    assert path.read_text(encoding="utf-8").startswith("Other\n=")


@pytest.mark.parametrize("title", ["1. Intro", "C++ *x* `y` |z|", "- a", "01", "日本語", "A:: \\b"])
def test_titles_are_literal_in_both_markups(title):
    """REQ-005: directory names never act as markup."""
    tree = docutils.core.publish_doctree(
        render(title, "restructuredtext"), settings_overrides={"report_level": 5}
    )
    assert next(tree.findall(nodes.title)).astext() == title
    from markdown_it import MarkdownIt

    tokens = MarkdownIt().parse(render(title, "markdown"))
    assert tokens[0].type == "heading_open"
    assert "".join(token.content for token in tokens[1].children) == title
