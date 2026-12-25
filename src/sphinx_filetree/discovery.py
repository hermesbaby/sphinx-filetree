"""Native source discovery with scoped underscore exclusions (ADR-03).

The patterns apply to the discovery of independent documents only. They are
never added to ``config.exclude_patterns``, because that would silently drop
configured static and extra assets (REQ-007, DD-20, RSK-02).
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from sphinx.project import EXCLUDE_PATHS, Project
from sphinx.util.matching import get_matching_files

from .hierarchy import HierarchyError

UNDERSCORE_PATTERNS = ("_*", "**/_*")


class ScopedProject(Project):
    """A native project that ignores auxiliary sources (REQ-002, REQ-007)."""

    def discover(
        self, exclude_paths: Iterable[str] = (), include_paths: Iterable[str] = ("**",)
    ) -> set[str]:
        exclude_paths = (*exclude_paths, *UNDERSCORE_PATTERNS)
        include_paths = tuple(include_paths)
        self.docnames.clear()
        self._reject_duplicates(
            get_matching_files(self.srcdir, include_paths, (*exclude_paths, *EXCLUDE_PATHS))
        )
        return super().discover(exclude_paths, include_paths)

    def _reject_duplicates(self, filenames: Iterable[str]) -> None:
        """Diagnose what native discovery would silently merge (REQ-013, DD-18)."""
        files: dict[str, list[str]] = {}
        for filename in filenames:
            if docname := self.source_docname(filename):
                files.setdefault(docname, []).append(filename)
        conflicts = [sorted(names) for names in files.values() if len(names) > 1]
        if conflicts:
            listing = "; ".join(", ".join(names) for names in sorted(conflicts))
            raise HierarchyError(
                f"conflicting source files for the same document: {listing}. "
                "Keep one file of each group."
            )

    def source_docname(self, filename: str) -> str | None:
        """Return the docname for a relative path, by suffix only."""
        for suffix in self.source_suffix:
            if filename.endswith(suffix):
                return filename.removesuffix(suffix)
        return None

    def files_for(self, docname: str) -> list[str]:
        """Return all files on disk that would claim *docname*.

        Names are compared case-insensitively on every platform (REQ-016) and
        regardless of exclusions, so that an excluded or auxiliary file is
        never shadowed by a generated document (REQ-013).
        """
        parent, _, name = docname.rpartition("/")
        candidates = {(name + suffix).lower() for suffix in self.source_suffix}
        directory = Path(self.srcdir, parent)
        if not directory.is_dir():
            return []
        return sorted(
            path.relative_to(self.srcdir).as_posix()
            for path in directory.iterdir()
            if path.name.lower() in candidates
        )
