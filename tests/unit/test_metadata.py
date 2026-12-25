"""The metadata prepass (TST-19; REQ-011, REQ-012)."""

from __future__ import annotations

import pytest

from sphinx_filetree.metadata import (
    UNLIMITED,
    MetadataError,
    parse_numbered,
    parse_orphan,
    read_fields,
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("---\norphan: true\nnumbered: 2\nother: x\n---\n# T\n", {"orphan": True, "numbered": 2}),
        ("---\nnumbered: false\n...\n# T\n", {"numbered": False}),
        ("---\r\norphan:\r\n---\r\n# T\r\n", {"orphan": None}),
        ("----\norphan: true\n---\nx: 1\n----\n", {}),  # malformed YAML
        ("# T\n\n---\norphan: true\n---\n", {}),
        ("---\norphan: true\n", {}),  # never closed
        ("---\n- orphan\n---\n", {}),
        ("---\norphan: [\n---\n", {}),
        ("orphan numbered", {}),
        ("", {}),
    ],
)
def test_yaml_frontmatter(text, expected):
    assert read_fields(text, "markdown") == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (":orphan:\n\nT\n=\n", {"orphan": ""}),
        (":author: x\n:numbered: 2\n\nT\n=\n", {"numbered": "2"}),
        (":orphan:\n:numbered:\n   true\n\nT\n=\n", {"orphan": "", "numbered": "true"}),
        ("\n.. comment\n   more\n\n.. _label:\n\n:orphan:\n\nT\n=\n", {"orphan": ""}),
        (".. |x| replace:: y\n.. meta::\n   :k: v\n\n:numbered: true\n", {"numbered": "true"}),
        (".. include:: x.txt\n\n:orphan:\n", {}),
        (".. [1] note\n\n:orphan:\n", {}),
        ("T\n=\n\n:orphan:\n", {}),
        ("Text about orphan\n\n:orphan:\n", {}),
        (":ref:`orphan`\n", {}),
    ],
)
def test_rst_fields(text, expected):
    assert read_fields(text, "restructuredtext") == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [(True, True), (None, True), ("", True), ("True", True), (False, False), ("no", False)],
)
def test_orphan_values(value, expected):
    assert parse_orphan(value) is expected


@pytest.mark.parametrize("value", ["maybe", 1, 0, [], "0"])
def test_invalid_orphan_values(value):
    with pytest.raises(MetadataError):
        parse_orphan(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [(True, UNLIMITED), ("true", UNLIMITED), ("", UNLIMITED), (None, UNLIMITED),
     (1, 1), (3, 3), ("2", 2), (False, None), ("false", None)],
)
def test_numbered_values(value, expected):
    assert parse_numbered(value) == expected


@pytest.mark.parametrize("value", [0, -1, "-1", "0", "two", 1.5, "1.5", [1], {"a": 1}])
def test_invalid_numbered_values(value):
    with pytest.raises(MetadataError):
        parse_numbered(value)
