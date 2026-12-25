"""Lightweight, parser-aware metadata prepass (REQ-011, REQ-012, RSK-08).

The hierarchy must be known before any document is read, so ``env.metadata``
comes too late. This module reads the document-level ``orphan`` and ``numbered``
fields directly from the head of a source file, without a second full parse.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Literal

Markup = Literal["restructuredtext", "markdown"]

ORPHAN = "orphan"
NUMBERED = "numbered"
FIELDS = (ORPHAN, NUMBERED)

#: The depth Sphinx uses for ``:numbered:`` without an argument.
UNLIMITED = 999

_TRUE = frozenset({"", "true", "yes", "on"})
_FALSE = frozenset({"false", "no", "off"})

_YAML_OPEN = re.compile(r"(-{3,})\s*$")
_RST_FIELD = re.compile(r":(?![: ])((?:\\.|[^\\:]|:(?!\s|$))+):(?:\s+(.*))?$")
_RST_EXPLICIT = re.compile(r"(?:\.\.|__)(?:\s+(.*))?$")
_RST_DIRECTIVE = re.compile(r"([\w.+:-]+?)\s?::(?:\s|$)")
#: Directives that may precede the docinfo because they add no body elements.
_RST_TRANSPARENT = frozenset({"meta", "role", "default-role", "title"})


class MetadataError(ValueError):
    """A structural metadata field has an invalid value."""


def read_fields(text: str, markup: Markup) -> dict[str, Any]:
    """Return the raw structural metadata fields of a source *text*."""
    if not any(name in text for name in FIELDS):
        return {}
    fields = _yaml_fields(text) if markup == "markdown" else _rst_fields(text)
    return {name: fields[name] for name in FIELDS if name in fields}


def parse_orphan(value: Any) -> bool:
    """Interpret native orphan metadata (REQ-012).

    ``orphan: true`` and an empty field opt out of navigation. An explicit
    ``false`` is normal membership.
    """
    flag = _parse_flag(value)
    if flag is None:
        raise MetadataError(f"invalid orphan metadata {value!r}; expected true or false")
    return flag


def parse_numbered(value: Any) -> int | None:
    """Return the declared numbering depth, or ``None`` for false (REQ-011)."""
    flag = _parse_flag(value)
    if flag is not None:
        return UNLIMITED if flag else None
    if isinstance(value, str) and re.fullmatch(r"\s*[0-9]{1,9}\s*", value, re.ASCII):
        value = int(value)
    if isinstance(value, int) and value > 0:
        return value
    raise MetadataError(
        f"invalid numbered metadata {value!r}; expected true, false or a positive integer"
    )


def _parse_flag(value: Any) -> bool | None:
    if value is None:  # a YAML key without a value equals an empty RST field
        return True
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        word = value.strip().lower()
        return True if word in _TRUE else False if word in _FALSE else None
    return None


def _yaml_fields(text: str) -> Mapping[str, Any]:
    """Read YAML frontmatter as MyST does; its parser reports malformed YAML."""
    lines = text.splitlines()
    opening = _YAML_OPEN.match(lines[0]) if lines else None
    if opening is None:
        return {}
    closing = re.compile(rf"-{{{len(opening[1])},}}\s*$|\.\.\.\s*$")
    for number, line in enumerate(lines[1:], start=1):
        if closing.match(line):
            break
    else:
        return {}
    try:
        import yaml  # a dependency of MyST-Parser, which RST projects do not need
    except ImportError:
        return {}
    try:
        data = yaml.safe_load("\n".join(lines[1:number]))
    except (yaml.YAMLError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _rst_fields(text: str) -> Mapping[str, str]:
    """Read the field list that docutils turns into the docinfo.

    It must be the first element of the document. Only comments, targets,
    substitution definitions and transparent directives may precede it.
    """
    lines = text.splitlines()
    number = 0
    while number < len(lines):
        line = lines[number]
        if not line.strip():
            number += 1
        elif _RST_FIELD.match(line):
            return _rst_field_list(lines[number:])
        elif (explicit := _RST_EXPLICIT.match(line)) and _is_transparent(explicit[1] or ""):
            number += 1
            while number < len(lines) and (not lines[number].strip() or lines[number][0].isspace()):
                number += 1
        else:
            break
    return {}


def _is_transparent(markup: str) -> bool:
    if markup.startswith("["):  # a footnote or citation
        return False
    directive = _RST_DIRECTIVE.match(markup)
    return directive is None or directive[1].lower() in _RST_TRANSPARENT


def _rst_field_list(lines: list[str]) -> dict[str, str]:
    fields: dict[str, str] = {}
    name = ""
    for line in lines:
        if match := _RST_FIELD.match(line):
            name = match[1]
            fields[name] = (match[2] or "").strip()
        elif not line.strip():
            continue
        elif line[0].isspace():
            fields[name] = f"{fields[name]} {line.strip()}".strip()
        else:
            break
    return fields
