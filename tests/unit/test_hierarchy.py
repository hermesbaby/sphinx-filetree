"""The pure hierarchy planner, without Sphinx."""

from __future__ import annotations

import random
import subprocess
import sys

import pytest

from sphinx_filetree.hierarchy import (
    HierarchyError,
    natural_key,
    plan_hierarchy,
    virtual_title,
)


def plan(*docnames, root="index", **kwargs):
    return plan_hierarchy({root, *docnames}, root, **kwargs)


def test_planner_does_not_import_sphinx():
    """Design section 7: testable without importing Sphinx."""
    code = "import sys, sphinx_filetree.hierarchy; sys.exit('sphinx' in sys.modules)"
    assert subprocess.run([sys.executable, "-c", code]).returncode == 0


def test_flat_project():
    """TST-01 (REQ-001, REQ-003)."""
    assert plan("b", "a", "10", "9").children == {"index": ("9", "10", "a", "b")}


def test_authored_indexes_are_parents_not_children():
    """TST-02 (REQ-001, REQ-003, REQ-004)."""
    result = plan("a/index", "a/x", "a/b/index", "a/b/y")
    assert result.children == {
        "index": ("a/index",),
        "a/index": ("a/b/index", "a/x"),
        "a/b/index": ("a/b/y",),
    }
    assert not result.virtual


def test_nested_missing_indexes():
    """TST-03 (REQ-004): intermediate directories without files get a page too."""
    result = plan("01-a/02-b/c")
    assert result.children == {
        "index": ("01-a/index",),
        "01-a/index": ("01-a/02-b/index",),
        "01-a/02-b/index": ("01-a/02-b/c",),
    }
    assert {name: v.title for name, v in result.virtual.items()} == {
        "01-a/index": "A",
        "01-a/02-b/index": "B",
    }


@pytest.mark.parametrize(
    ("docnames", "expected"),
    [
        (["1-intro", "10-appendix", "2-design/x"], ["1-intro", "2-design/index", "10-appendix"]),
        (["1-item", "01-item"], ["01-item", "1-item"]),
        (["Beta", "alpha/x"], ["alpha/index", "Beta"]),
        (["a", "a/x"], ["a", "a/index"]),
        (["x", "3", "x2", "x10", "x1y"], ["3", "x", "x1y", "x2", "x10"]),
        (["1.10", "1.9"], ["1.9", "1.10"]),
    ],
)
def test_natural_order(docnames, expected):
    """TST-08 (REQ-006): the examples of design section 5.2."""
    assert list(plan(*docnames).children["index"]) == expected


def test_only_ascii_digits_are_numbers():
    """TST-08 (REQ-006): other Unicode digits are text."""
    assert natural_key("²", "²")[0] == ((1, "²"),)
    assert natural_key("٣", "٣")[0] == ((1, "٣"),)


@pytest.mark.parametrize(
    "docnames", [("a", "A"), ("d/x", "D/y"), ("d/Index", "d/x"), ("a/b/x", "a/B/index")]
)
def test_case_only_collisions(docnames):
    """TST-08, TST-15 (REQ-006, REQ-016)."""
    with pytest.raises(HierarchyError, match="only in case"):
        plan(*docnames)


@pytest.mark.parametrize(
    ("directory", "title"),
    [
        ("01-system-architecture", "System Architecture"),
        ("02_building_blocks", "Building Blocks"),
        ("api-reference", "Api Reference"),
        ("3d-reconstruction", "3d Reconstruction"),
        ("requirements", "Requirements"),
        ("10-API-client", "API Client"),
        ("01", "01"),
        ("1--system__design", "System Design"),
        ("parent/02-child", "Child"),
        ("01-", "01"),
        ("--", "--"),
        ("01-02", "02"),
        ("a  b", "A B"),
        ("10-überblick", "Überblick"),
    ],
)
def test_virtual_titles(directory, title):
    """TST-21 (REQ-005): all design edge cases and the fallbacks."""
    assert virtual_title(directory) == title


def test_custom_root():
    """TST-18 (REQ-002): a root-level index is then an ordinary child."""
    result = plan("index", "a/x", root="manual")
    assert result.children["manual"] == ("a/index", "index")


@pytest.mark.parametrize(
    ("docnames", "root", "orphans", "message"),
    [
        ({"a"}, "index", (), "missing"),
        ({"a/start"}, "a/start", (), "subdirectory"),
        ({"index"}, "index", ("index",), "orphan"),
    ],
)
def test_invalid_roots(docnames, root, orphans, message):
    """TST-18, TST-19 (REQ-002, REQ-012, REQ-013)."""
    with pytest.raises(HierarchyError, match=message):
        plan_hierarchy(docnames, root, orphans)


def test_orphan_leaf_is_not_navigable():
    """TST-19 (REQ-012)."""
    result = plan("a", "b", orphans={"a"})
    assert result.children == {"index": ("b",)}
    assert result.navigable == {"index", "b"}


def test_orphan_index_is_replaced_by_reserved_identity():
    """TST-19 (REQ-012)."""
    result = plan("z", "arch/index", "arch/context", orphans={"arch/index"})
    # The replacement sorts by the directory name, not by its docname.
    assert result.children["index"] == ("arch/_filetree_index", "z")
    assert result.children["arch/_filetree_index"] == ("arch/context",)
    assert result.virtual["arch/_filetree_index"].title == "Arch"


def test_orphan_index_without_navigable_descendants():
    """TST-19, TST-21 (REQ-004, REQ-012)."""
    result = plan("arch/index", "arch/x", orphans={"arch/index", "arch/x"})
    assert not result.children
    assert not result.virtual


NUMBERED = ("a/index", "a/x", "b/index", "b/y/index", "b/y/z")


def test_independent_numbering_origins():
    """TST-19 (REQ-011)."""
    result = plan(*NUMBERED, numbered={"a/index": 999, "b/index": 2})
    assert result.numbering == {"a/index": 999, "b/index": 2}
    assert not result.overlapping


def test_overlapping_numbering_is_ignored():
    """TST-19 (REQ-011): also when the depth of the ancestor is exhausted."""
    result = plan(*NUMBERED, numbered={"index": 1, "b/y/index": 3, "a/x": 999})
    assert result.numbering == {"index": 1}
    assert result.overlapping == {"a/x": "index", "b/y/index": "index"}


def test_only_authored_parents_initiate_numbering():
    """TST-19 (REQ-011)."""
    numbered = {"d/index": 1, "leaf": 1}
    result = plan("d/index", "d/x", "leaf", orphans={"d/index"}, numbered=numbered)
    assert not result.numbering
    assert not result.overlapping


def test_invariants_hold_for_random_trees():
    """TST-01, TST-02, TST-03 (REQ-001, REQ-003, REQ-006): design invariants 1-6."""
    rng = random.Random(7)
    for _ in range(300):
        names = {
            "/".join(rng.choice(["a", "b2", "b10", "index", "c"]) for _ in range(rng.randint(1, 4)))
            for _ in range(rng.randint(0, 14))
        } | {"index"}
        orphans = {name for name in names - {"index"} if rng.random() < 0.2}
        result = plan_hierarchy(names, "index", orphans)
        listed = [child for group in result.children.values() for child in group]
        assert len(listed) == len(set(listed)), "more than one parent"
        assert "index" not in listed
        # Reachability of every member; together with single parents: acyclic.
        reached, pending = set(), ["index"]
        while pending:
            docname = pending.pop()
            reached.add(docname)
            pending.extend(result.children.get(docname, ()))
        assert reached == result.navigable == (names - orphans) | set(result.virtual)
        assert not set(result.virtual) & names
        shuffled = rng.sample(sorted(names), len(names))
        again = plan_hierarchy(dict.fromkeys(shuffled), "index", orphans)
        assert again == result
        assert list(again.children.items()) == list(result.children.items())
