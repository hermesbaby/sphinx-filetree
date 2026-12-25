"""Numbering and orphan metadata in real builds (TST-19)."""

from __future__ import annotations

import pytest

YAML = "---\n{}\n---\n# {}\n"


def numbers(result):
    return {
        name: sections[""]
        for name, sections in result.env.toc_secnumbers.items()
        if sections.get("")
    }


def test_root_numbering_and_overlap(site):
    """TST-19 (REQ-011): inherited numbering; false does not cancel it."""
    site.put("index.md", YAML.format("numbered: true", "Root"))
    site.put("a/index.rst", ":numbered: 2\n\nA\n=\n")
    site.put("b/index.md", YAML.format("numbered: false", "B"))
    site.docs("a/x.md", "b/x.md")
    result = site.build(strict=False)
    assert "ignoring 'numbered' metadata: already numbered by 'index'" in result.warnings
    assert result.warnings.count("WARNING") == 1
    assert numbers(result) == {
        "a/index": (1,), "a/x": (1, 1), "b/index": (2,), "b/x": (2, 1),
    }
    assert result.env.numbered_toctrees == {"index"}


def test_independent_subtrees(site):
    """TST-19 (REQ-011): each sequence starts at 1, for YAML and RST."""
    site.docs("index.md", "a/x.md", "a/y.md", "b/x.md", "c/x.md")
    site.put("a/index.md", YAML.format("numbered: true", "A"))
    site.put("b/index.rst", ":numbered:\n\nB\n=\n")
    assert numbers(site.build()) == {"a/x": (1,), "a/y": (2,), "b/x": (1,)}


def test_numbering_depth(site):
    """TST-13, TST-19 (REQ-011): native depth; overlap below an exhausted depth."""
    site.put("index.md", YAML.format("numbered: 2", "Root"))
    site.put("a/index.md", YAML.format("numbered: false", "A"))
    site.docs("a/b/x.md")
    assert numbers(site.build()) == {"a/index": (1,), "a/b/index": (1, 1)}

    site.put("a/b/index.md", YAML.format("numbered: true", "B"))
    result = site.build(strict=False)
    assert "already numbered by 'index'" in result.warnings
    assert numbers(result) == {"a/index": (1,), "a/b/index": (1, 1)}


@pytest.mark.parametrize("value", ["-1", "0", "deep", "1.5", "[1]"])
def test_invalid_numbering(site, value):
    """TST-19 (REQ-011)."""
    site.put("index.md", YAML.format(f"numbered: {value}", "Root"))
    site.docs("a.md")
    result = site.build(strict=False)
    assert "invalid numbered metadata" in result.warnings
    assert result.warnings.count("WARNING") == 1
    assert not numbers(result)


@pytest.mark.parametrize("name", ["leaf.md", "leaf.rst"])
def test_orphan_leaf(site, name):
    """TST-19 (REQ-012): independent page without a place in the navigation."""
    site.docs("index.md", "a.md")
    orphan = ":orphan:\n\nLeaf\n====\n" if name.endswith("rst") else YAML.format("orphan: true", "Leaf")
    site.put(name, orphan)
    result = site.build()
    assert result.tree == {"index": ["a"]}
    assert "Leaf" in result.html("leaf")
    assert "leaf.html" not in result.html("index")


def test_orphan_false_and_invalid(site):
    """TST-19 (REQ-012): both keep the page in the navigation."""
    site.docs("index.md")
    site.put("a.md", YAML.format("orphan: false", "A"))
    assert site.build().tree == {"index": ["a"]}
    site.put("a.md", YAML.format("orphan: perhaps", "A"))
    result = site.build(strict=False)
    assert "invalid orphan metadata" in result.warnings
    assert result.tree == {"index": ["a"]}


def test_orphan_index(site):
    """TST-19 (REQ-012): substitute page, independent original."""
    site.docs("index.md", "architecture/context.md")
    site.put("architecture/index.md", YAML.format("orphan: true", "Original"))
    result = site.build()
    assert result.tree == {
        "index": ["architecture/_filetree_index"],
        "architecture/_filetree_index": ["architecture/context"],
    }
    assert "Original" in result.body("architecture/index")
    assert "<h1>Architecture" in result.body("architecture/_filetree_index")

    site.remove("architecture/context.md")
    result = site.build()
    assert result.env.found_docs == {"index", "architecture/index"}
    assert not result.tree


def test_reserved_identity_collision(site):
    """TST-19 (REQ-012, REQ-013)."""
    site.docs("index.md", "a/x.md", "a/_filetree_index.md")
    site.build()  # an ordinary auxiliary file as long as nobody needs the name
    site.put("a/index.md", YAML.format("orphan: true", "A"))
    site.fails("a/_filetree_index.md exists")


def test_orphan_root(site):
    """TST-19 (REQ-012)."""
    site.put("index.md", YAML.format("orphan: true", "Root"))
    site.fails("the root document 'index' is marked as orphan")


def test_metadata_from_an_include_is_diagnosed(site):
    """TST-19 (REQ-012, RSK-08): the prepass never disagrees silently."""
    site.docs("index.md")
    site.put("a.rst", ".. include:: _head.txt\n\nA\n=\n")
    site.put("_head.txt", ":orphan:\n")
    result = site.build(strict=False)
    assert "orphan are not declared at the beginning" in result.warnings
