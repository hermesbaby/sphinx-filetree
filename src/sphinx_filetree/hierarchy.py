"""Pure, deterministic derivation of the document hierarchy (DD-01, ADR-01).

This module knows docnames and metadata only. It neither imports Sphinx nor
touches the filesystem, so its result cannot depend on the platform, on the read
order or on authored toctree directives (REQ-001, design section 5.2).
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

INDEX = "index"
#: Landing page identity for a directory whose own index is an orphan
#: (REQ-012, DD-14).
RESERVED_INDEX = "_filetree_index"

_NUMBER = re.compile(r"([0-9]+)")
_ORDERING_PREFIX = re.compile(r"[0-9]+[-_]+")
_SEPARATORS = re.compile(r"[-_\s]+")


class HierarchyError(ValueError):
    """The sources do not define a valid document hierarchy (REQ-013)."""


@dataclass(frozen=True)
class VirtualIndex:
    """A landing page to generate for a directory without one (REQ-004)."""

    docname: str
    directory: str
    title: str


@dataclass(frozen=True)
class HierarchyPlan:
    """The immutable result shared by all read processes (REQ-017, ADR-05)."""

    root: str
    #: Ordered children of every document that has any (REQ-001, REQ-006).
    children: Mapping[str, tuple[str, ...]]
    #: Landing pages to generate, by docname (REQ-004, REQ-012).
    virtual: Mapping[str, VirtualIndex]
    #: Accepted numbering origins and their depths (REQ-011).
    numbering: Mapping[str, int]
    #: Ignored numbering declarations: docname -> numbered ancestor (REQ-011).
    overlapping: Mapping[str, str] = field(default_factory=dict)

    @property
    def navigable(self) -> frozenset[str]:
        """All documents that belong to the tree, including the root."""
        return frozenset({self.root}.union(*self.children.values()))


def natural_key(name: str, docname: str) -> tuple[object, ...]:
    """Return the total sort key of a sibling (REQ-006, DD-06).

    *name* is the filename stem or the directory name. Digit runs compare as
    numbers and sort before text; text compares case-insensitively. The original
    name and then the docname break ties.
    """
    tokens = tuple(
        (0, int(token)) if token[0] in "0123456789" else (1, token.casefold())
        for token in _NUMBER.split(name)
        if token
    )
    return tokens, name, docname


def virtual_title(directory: str) -> str:
    """Derive the title of a generated landing page (REQ-005, DD-17)."""
    name = directory.rpartition("/")[2]
    stripped = _ORDERING_PREFIX.sub("", name, count=1) if _ORDERING_PREFIX.match(name) else name
    for candidate in (stripped, name):
        words = _SEPARATORS.sub(" ", candidate).split()
        if words:
            return " ".join(word[0].upper() + word[1:] for word in words)
    return name


def check_portable(docnames: Iterable[str]) -> None:
    """Reject names that differ only in case (REQ-006, REQ-016).

    A case-insensitive filesystem would merge such files or directories.
    """
    for kind, names in _files_and_directories(docnames):
        seen: dict[str, str] = {}
        for name in sorted(names):
            other = seen.setdefault(name.lower(), name)
            if other != name:
                raise HierarchyError(
                    f"{kind} {other!r} and {name!r} differ only in case; "
                    "the source tree is not portable. Rename one of them."
                )


def plan_hierarchy(
    docnames: Collection[str],
    root: str,
    orphans: Collection[str] = frozenset(),
    numbered: Mapping[str, int] = MappingProxyType({}),
) -> HierarchyPlan:
    """Derive the hierarchy from the eligible *docnames* (REQ-001, REQ-003).

    *orphans* are the documents that opt out of navigation (REQ-012) and
    *numbered* maps documents to their declared numbering depth (REQ-011).
    """
    _check_root(docnames, root, orphans)
    check_portable(docnames)

    members = frozenset(docnames).difference(orphans)
    # Only directories with navigable descendants are branches, so empty,
    # auxiliary-only and orphan-only directories vanish (REQ-004, REQ-012).
    directories = {ancestor for name in members for ancestor in _ancestors(name)}

    landing = {"": root}
    virtual: dict[str, VirtualIndex] = {}
    for directory in directories:
        index = f"{directory}/{INDEX}"
        if index not in members:
            if index in orphans:
                index = f"{directory}/{RESERVED_INDEX}"
            virtual[index] = VirtualIndex(index, directory, virtual_title(directory))
        landing[directory] = index
    check_portable({*docnames, *virtual})

    siblings: dict[str, list[tuple[str, str]]] = {}
    for directory in directories:
        parent, _, name = directory.rpartition("/")
        siblings.setdefault(landing[parent], []).append((name, landing[directory]))
    for docname in members.difference(landing.values()):
        parent, _, name = docname.rpartition("/")
        siblings.setdefault(landing[parent], []).append((name, docname))

    children = {
        parent: tuple(doc for _, doc in sorted(entries, key=lambda entry: natural_key(*entry)))
        for parent, entries in sorted(siblings.items())
    }
    numbering, overlapping = _plan_numbering(root, children, virtual, numbered)
    return HierarchyPlan(
        root=root,
        children=MappingProxyType(children),
        virtual=MappingProxyType(dict(sorted(virtual.items()))),
        numbering=MappingProxyType(numbering),
        overlapping=MappingProxyType(overlapping),
    )


def _check_root(docnames: Collection[str], root: str, orphans: Collection[str]) -> None:
    """Require an authored entry point at the source root (REQ-002, DD-22)."""
    if "/" in root:
        raise HierarchyError(
            f"root_doc {root!r} is in a subdirectory; the root document must be "
            "directly in the source directory."
        )
    if root not in docnames:
        raise HierarchyError(f"the root document {root!r} is missing.")
    if root in orphans:
        raise HierarchyError(
            f"the root document {root!r} is marked as orphan; it is the entry "
            "point of the hierarchy. Remove the orphan metadata."
        )


def _plan_numbering(
    root: str,
    children: Mapping[str, tuple[str, ...]],
    virtual: Mapping[str, VirtualIndex],
    numbered: Mapping[str, int],
) -> tuple[dict[str, int], dict[str, str]]:
    """Accept numbering origins top-down, independent of read order (DD-11)."""
    origins: dict[str, int] = {}
    overlapping: dict[str, str] = {}
    pending: list[tuple[str, str | None]] = [(root, None)]
    while pending:
        docname, origin = pending.pop()
        depth = numbered.get(docname) if docname not in virtual else None
        if depth is not None:
            if origin is not None:
                overlapping[docname] = origin
            elif docname in children:
                origins[docname] = depth
                origin = docname
        pending.extend((child, origin) for child in children.get(docname, ()))
    return dict(sorted(origins.items())), dict(sorted(overlapping.items()))


def _ancestors(docname: str) -> Iterable[str]:
    """Yield all directories above *docname*, except the source root."""
    directory = docname.rpartition("/")[0]
    while directory:
        yield directory
        directory = directory.rpartition("/")[0]


def _files_and_directories(docnames: Iterable[str]) -> tuple[tuple[str, set[str]], ...]:
    documents = set(docnames)
    directories = {ancestor for name in documents for ancestor in _ancestors(name)}
    return ("documents", documents), ("directories", directories)
