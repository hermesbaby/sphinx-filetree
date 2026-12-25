"""The combined Project adapter (DD-21, ADR-04).

This is the version-sensitive integration boundary for sources (RSK-01):
Sphinx has no registration API for project adapters.
"""

from __future__ import annotations

import os
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from sphinx.errors import SphinxError
from sphinx.project import Project

from .discovery import ScopedProject
from .hierarchy import HierarchyError, HierarchyPlan, plan_hierarchy
from .metadata import (
    NUMBERED,
    ORPHAN,
    Markup,
    MetadataError,
    parse_numbered,
    parse_orphan,
    read_fields,
)
from .virtual import CACHE_DIRECTORY, VirtualSources

if TYPE_CHECKING:
    from sphinx.application import Sphinx


class FiletreeError(SphinxError):
    """A diagnostic that stops the build (REQ-013, REQ-018)."""

    category = "sphinx-filetree error"


@dataclass(frozen=True)
class Problem:
    """A nonfatal finding about the metadata of one document."""

    docname: str
    message: str
    subtype: str


class FiletreeProject(ScopedProject):
    """Combine scoped discovery, planning and virtual sources.

    Every discovery yields a complete plan, computed in the main process before
    any read worker starts. Afterwards the plan is only read (REQ-017, ADR-05).
    """

    def __init__(self, app: Sphinx) -> None:
        super().__init__(app.project.srcdir, app.project.source_suffix)
        self.restore(app.project)
        self.root_doc: str = app.config.root_doc
        self.encoding: str = app.config.source_encoding
        self.markups = _markups(app)
        suffix, markup = _virtual_markup(self.markups)
        self.sources = VirtualSources(
            Path(app.doctreedir, CACHE_DIRECTORY), suffix, markup, self.encoding
        )
        self.plan: HierarchyPlan
        #: Raw structural metadata by docname, for the consistency check.
        self.fields: dict[str, dict[str, Any]] = {}
        self.problems: list[Problem] = []
        self._fields_cache: dict[Path, tuple[tuple[int, int], dict[str, Any]]] = {}

    def __reduce__(self) -> Any:
        """Persist as a native project, so that the environment stays loadable
        without this extension (REQ-015) and holds no second model (DD-03)."""
        native = Project(self.srcdir, self.source_suffix)
        native.restore(self)
        return Project, (self.srcdir, self.source_suffix), vars(native)

    def discover(
        self, exclude_paths: Iterable[str] = (), include_paths: Iterable[str] = ("**",)
    ) -> set[str]:
        """Discover the sources and derive the hierarchy (design section 5)."""
        try:
            super().discover(exclude_paths, include_paths)
            orphans, numbered = self._read_metadata()
            self._check_root()
            self.plan = plan_hierarchy(self.docnames, self.root_doc, orphans, numbered)
            self._check_virtual_identities()
        except HierarchyError as exc:
            raise FiletreeError(str(exc)) from exc
        self.sources.provision(self.plan.virtual)
        self.docnames.update(self.plan.virtual)
        self.problems.extend(
            Problem(
                docname,
                f"ignoring 'numbered' metadata: already numbered by {origin!r}",
                "numbering_overlap",
            )
            for docname, origin in self.plan.overlapping.items()
        )
        return self.docnames

    def doc2path(self, docname: str, absolute: bool) -> Any:
        """Map virtual documents to their logical or physical path."""
        if (path := self.sources.paths.get(docname)) is None:
            return super().doc2path(docname, absolute)
        # Sphinx expects its own path type.
        return type(self.srcdir)(path if absolute else self.sources.logical_path(docname))

    def path2doc(self, filename: str | os.PathLike[str]) -> str | None:
        path = Path(filename)
        if path.is_absolute() and path.is_relative_to(self.sources.cache):
            path = path.relative_to(self.sources.cache)
        return super().path2doc(path)

    def _read_metadata(self) -> tuple[set[str], dict[str, int]]:
        """Collect structural metadata of all authored sources (REQ-011, REQ-012)."""
        self.fields = {}
        self.problems = []
        orphans: set[str] = set()
        numbered: dict[str, int] = {}
        for docname in sorted(self.docnames):
            path = Path(self.doc2path(docname, absolute=True))
            if not (fields := self._source_fields(path)):
                continue
            self.fields[docname] = fields
            try:
                if ORPHAN in fields and parse_orphan(fields[ORPHAN]):
                    orphans.add(docname)
            except MetadataError as exc:
                self.problems.append(Problem(docname, f"ignoring {exc}", "metadata"))
            try:
                if NUMBERED in fields and (depth := parse_numbered(fields[NUMBERED])):
                    numbered[docname] = depth
            except MetadataError as exc:
                self.problems.append(Problem(docname, f"ignoring {exc}", "metadata"))
        return orphans, numbered

    def _source_fields(self, path: Path) -> dict[str, Any]:
        markup = next(
            (markup for suffix, markup in self.markups.items() if path.name.endswith(suffix)),
            None,
        )
        if markup is None:
            return {}
        stat = path.stat()
        stamp = (stat.st_mtime_ns, stat.st_size)
        # One build discovers repeatedly; read each unchanged file once.
        if (cached := self._fields_cache.get(path)) and cached[0] == stamp:
            return cached[1]
        text = path.read_text(encoding=self.encoding, errors="replace")
        fields = read_fields(text.removeprefix("\ufeff"), markup)
        self._fields_cache[path] = (stamp, fields)
        return fields

    def _check_root(self) -> None:
        """Say why an existing root file is not eligible (REQ-002, REQ-013)."""
        if self.root_doc not in self.docnames and (files := self.files_for(self.root_doc)):
            raise HierarchyError(
                f"the root document {self.root_doc!r} is not eligible: "
                f"{', '.join(files)} exists, but it is excluded, not included, "
                "unreadable, or its name differs in case."
            )

    def _check_virtual_identities(self) -> None:
        """Never shadow, overwrite or resurrect a file (REQ-012, REQ-013)."""
        for docname, index in self.plan.virtual.items():
            if files := self.files_for(docname):
                raise HierarchyError(
                    f"directory {index.directory!r} needs the generated landing page "
                    f"{docname!r}, but {', '.join(files)} exists and is not an eligible "
                    "source document. Include, rename or remove that file, or exclude "
                    "the whole directory."
                )


def _markups(app: Sphinx) -> dict[str, Markup]:
    """Classify the enabled suffixes by the markup of their parser (REQ-002)."""
    markups: dict[str, Markup] = {}
    parsers = app.registry.get_source_parsers()
    for suffix, filetype in app.config.source_suffix.items():
        filetype = filetype or "restructuredtext"
        supported = {filetype, *getattr(parsers.get(filetype), "supported", ())}
        if suffix.endswith(".ipynb"):  # a parser may map notebooks to Markdown
            continue
        if supported & {"restructuredtext", "rst", "rest"}:
            markups[suffix] = "restructuredtext"
        elif any("markdown" in name or "myst" in name for name in supported):
            markups[suffix] = "markdown"
    return markups


def _virtual_markup(markups: Mapping[str, Markup]) -> tuple[str, Markup]:
    """Choose an enabled parser suffix for the generated sources."""
    for wanted in ("restructuredtext", "markdown"):
        for suffix, markup in markups.items():
            if markup == wanted:
                return suffix, markup
    raise FiletreeError(
        "source_suffix enables neither reStructuredText nor Markdown; "
        "sphinx-filetree cannot generate landing pages."
    )
