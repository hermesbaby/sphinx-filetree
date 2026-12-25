"""Backing files for generated landing pages (REQ-004, DD-21, ADR-04).

A virtual index is a complete native document. Its source file lives in the
doctree cache, never in the authored source tree (REQ-016).
"""

from __future__ import annotations

import codecs
import os
import re
from collections.abc import Iterable, Mapping
from pathlib import Path

from .hierarchy import VirtualIndex
from .metadata import Markup

#: The leading underscore keeps the cache out of discovery if the build
#: directory is inside the source directory, and apart from cached doctrees.
CACHE_DIRECTORY = "_filetree_virtual"

_PUNCTUATION = re.compile(r"([!-/:-@\[-`{-~])")


def render(title: str, markup: Markup) -> str:
    """Return the source of a landing page; its TOC is injected later."""
    escaped = _PUNCTUATION.sub(r"\\\1", title)
    if markup == "markdown":
        return f"# {escaped}\n"
    # Twice the length also covers wide characters, and four is the minimum.
    return f"{escaped}\n{'=' * max(4, 2 * len(escaped))}\n"


class VirtualSources:
    """Provision the backing files from the main process only (REQ-017)."""

    def __init__(
        self, cache: Path, suffix: str, markup: Markup, encoding: str = "utf-8"
    ) -> None:
        self.cache = cache
        self.suffix = suffix
        self.markup = markup
        # Sphinx decodes virtual sources like authored ones (REQ-002). Plain
        # UTF-8 also satisfies its default "utf-8-sig", without adding a BOM.
        utf8 = codecs.lookup(encoding).name.startswith("utf-8")
        self.encoding = "utf-8" if utf8 else encoding
        self.paths: dict[str, Path] = {}

    def logical_path(self, docname: str) -> str:
        """The source path as if the author had written the index."""
        return docname + self.suffix

    def provision(self, indexes: Mapping[str, VirtualIndex]) -> None:
        """Write changed files, keep unchanged ones and remove obsolete ones.

        Untouched modification times avoid needless rereads (REQ-015).
        """
        self.paths = {name: self.cache / self.logical_path(name) for name in indexes}
        for docname, path in self.paths.items():
            content = render(indexes[docname].title, self.markup).encode(
                self.encoding, errors="replace"
            )
            if not path.is_file() or path.read_bytes() != content:
                path.parent.mkdir(parents=True, exist_ok=True)
                # Atomic: builds sharing this cache never see a partial file.
                temporary = path.with_name(f"{path.name}.{os.getpid()}.tmp")
                temporary.write_bytes(content)
                temporary.replace(path)
        self._remove_obsolete(self.paths.values())

    def _remove_obsolete(self, current: Iterable[Path]) -> None:
        keep = set(current)
        for directory, _, names in os.walk(self.cache, topdown=False):
            for name in names:
                path = Path(directory, name)
                if path not in keep and not name.endswith(".tmp"):
                    path.unlink(missing_ok=True)
            if Path(directory) != self.cache and not os.listdir(directory):
                Path(directory).rmdir()
