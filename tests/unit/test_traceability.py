"""Item identifiers in code and tests refer to defined items (docs/index.md)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ITEM = r"(?:REQ|TST|DD|ADR|RSK)-\d+"

pytestmark = pytest.mark.skipif(not (ROOT / "docs").is_dir(), reason="no documentation")


def text(directory: str, pattern: str) -> str:
    files = sorted((ROOT / directory).rglob(pattern))
    return "\n".join(path.read_text(encoding="utf-8") for path in files)


def defined() -> set[str]:
    items = re.findall(rf"\^({ITEM})\b", text("docs", "0*.md"))
    assert len(items) == len(set(items)), "an item is defined more than once"
    return set(items)


def test_references_are_defined():
    source = "".join(text(d, "*.py") for d in ("src", "tests", "tools"))
    assert set(re.findall(rf"\b{ITEM}\b", source)) <= defined()


def test_every_test_case_is_automated():
    cases = {item for item in defined() if item.startswith("TST")}
    assert cases <= set(re.findall(rf"\b{ITEM}\b", text("tests", "test_*.py")))


def test_every_requirement_is_implemented_and_tested():
    requirements = {item for item in defined() if item.startswith("REQ")}
    for directory in ("src", "tests"):
        missing = requirements - set(re.findall(rf"\b{ITEM}\b", text(directory, "*.py")))
        assert not missing, directory
