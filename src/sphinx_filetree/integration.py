"""Sphinx events: directive override, TOC injection and invalidation.

Native collectors, resolvers and builders remain responsible for everything
downstream of the injected nodes (DD-03, ADR-02). The hierarchy therefore needs
no knowledge of a specific builder or markup (REQ-014, DD-16).
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING, Any

from docutils import nodes
from sphinx import addnodes
from sphinx.directives.other import TocTree
from sphinx.util import logging

from .metadata import FIELDS
from .project import FiletreeError, FiletreeProject

if TYPE_CHECKING:
    from sphinx.application import Sphinx
    from sphinx.config import Config
    from sphinx.environment import BuildEnvironment

logger = logging.getLogger(__name__)

CSS_CLASS = "sphinx-filetree"
#: Run after extensions that generate sources, such as autosummary.
INSTALL_PRIORITY = 900
#: Run before the native TOC collector, which has the default priority 500.
INJECT_PRIORITY = 400
#: The minimal invalidation state, as plain data (design section 6.3).
STATE_ATTRIBUTE = "sphinx_filetree_state"


class IgnoredTocTree(TocTree):
    """Accept valid toctree syntax, but produce nothing (REQ-008, DD-02)."""

    def run(self) -> list[nodes.Node]:
        return []


def show_epub_navigation(app: Sphinx, config: Config) -> None:
    """Let the EPUB navigation contain the hidden TOCs by default (REQ-009).

    Sphinx would otherwise omit every authored parent's children from it. An
    explicit ``epub_tocscope`` in conf.py or on the command line takes precedence.
    """
    name = "epub_tocscope"
    if name in config and name not in config._raw_config and name not in config.overrides:
        config[name] = "includehidden"


def install_project(app: Sphinx) -> None:
    """Replace the native project and refresh discovery (REQ-002, DD-21)."""
    project = FiletreeProject(app)
    app.project = app.env.project = project
    app.env.find_files(app.config, app.builder)


def mark_outdated(
    app: Sphinx,
    env: BuildEnvironment,
    added: set[str],
    changed: set[str],
    removed: set[str],
) -> list[str]:
    """Reread documents whose generated TOC or identity changed (REQ-015, DD-15)."""
    project = _project(app)
    plan = project.plan
    signatures = {
        docname: (
            str(project.doc2path(docname, absolute=False)),
            docname in plan.virtual,
            plan.children.get(docname, ()),
            plan.numbering.get(docname, 0),
            docname in plan.navigable,
        )
        for docname in env.found_docs
    }
    state = _state(env)
    previous = state["signatures"]
    state["signatures"] = signatures
    state["restructured"] = signatures != previous
    return [
        name
        for name, value in signatures.items()
        if previous.get(name) != value and name not in added
    ]


def report_problems(app: Sphinx, env: BuildEnvironment, docnames: list[str]) -> None:
    """Warn once per build about ignored metadata (REQ-011, REQ-012)."""
    _state(env)["reread"] = list(docnames)
    for problem in _project(app).problems:
        logger.warning(
            problem.message, location=problem.docname, type="filetree", subtype=problem.subtype
        )


def inject_toctree(app: Sphinx, doctree: nodes.document) -> None:
    """Make the file tree the only origin of TOC nodes (REQ-009, REQ-018).

    Everything else in the document stays as parsed, including local contents,
    links, includes and their dependencies (REQ-010). This runs in read workers
    and only reads the immutable plan (REQ-017).
    """
    docname = app.env.docname
    plan = _project(app).plan
    _remove_foreign_toctrees(doctree, docname)
    if children := plan.children.get(docname):
        toctree = _toctree_node(
            docname,
            children,
            virtual=docname in plan.virtual,
            numbered=plan.numbering.get(docname, 0),
        )
        toctree.source = doctree.get("source")
        wrapper = nodes.compound(classes=["toctree-wrapper", CSS_CLASS])
        wrapper += toctree
        # The end of the only top-level section is after its subsections, so the
        # authored content precedes the children in every builder (REQ-009).
        sections = [node for node in doctree if isinstance(node, nodes.section)]
        target = sections[0] if len(sections) == 1 else doctree
        target += wrapper


def _toctree_node(
    docname: str, children: Sequence[str], *, virtual: bool, numbered: int
) -> addnodes.toctree:
    """Build the canonical native node, isolated for compatibility (RSK-07).

    Authored parents get a hidden TOC, virtual ones a list of the immediate
    child titles (DD-07, DD-12). There is no global depth limit.
    """
    toctree = addnodes.toctree(
        parent=docname,
        entries=[(None, child) for child in children],
        includefiles=list(children),
        maxdepth=1 if virtual else -1,
        caption=None,
        glob=False,
        hidden=not virtual,
        includehidden=True,
        numbered=numbered,
        titlesonly=virtual,
    )
    toctree.preserve_original_messages()
    return toctree


def _remove_foreign_toctrees(doctree: nodes.document, docname: str) -> None:
    """Remove structural nodes of other extensions, not local contents."""
    for toctree in list(doctree.findall(addnodes.toctree)):
        logger.verbose(
            "sphinx-filetree: ignoring a toctree node of another extension", location=docname
        )
        parent = toctree.parent
        parent.remove(toctree)
        if isinstance(parent, nodes.compound) and not parent.children and parent.parent:
            parent.parent.remove(parent)


def verify_hierarchy(app: Sphinx, env: BuildEnvironment) -> None:
    """Compare the collected native relations with the plan (REQ-003, REQ-018)."""
    project = _project(app)
    expected = {parent: list(children) for parent, children in project.plan.children.items()}
    collected = {parent: list(docs) for parent, docs in env.toctree_includes.items() if docs}
    if collected != expected:
        differing = sorted(
            name
            for name in expected.keys() | collected.keys()
            if expected.get(name) != collected.get(name)
        )
        raise FiletreeError(
            "another extension changed the document hierarchy; the toctree of "
            f"{', '.join(differing)} does not match the file tree. Disable the "
            "extension that generates or replaces toctree nodes."
        )
    for docname in sorted(env.found_docs - project.plan.virtual.keys()):
        native = env.metadata.get(docname, {})
        fields = project.fields.get(docname, {})
        if differing := [name for name in FIELDS if (name in native) != (name in fields)]:
            logger.warning(
                "the metadata field(s) %s are not declared at the beginning of the source "
                "file itself and do not affect the document hierarchy",
                ", ".join(differing),
                location=docname,
                type="filetree",
                subtype="metadata",
            )


def reset_section_numbers(app: Sphinx, env: BuildEnvironment) -> None:
    """Discard section numbers cached by earlier builds (REQ-011, REQ-015).

    Sphinx assigns all numbers anew in every build, but never removes them from
    TOC entries and titles that are no longer numbered. Navigation would then
    differ from a clean build after numbering was disabled, moved or limited.
    """
    if not _state(env).get("reread"):
        return
    for toc in env.tocs.values():
        for reference in toc.findall(nodes.reference):
            reference.attributes.pop("secnumber", None)
    for title in (*env.titles.values(), *env.longtitles.values()):
        title.attributes.pop("secnumber", None)


def rewrite_navigation(app: Sphinx, env: BuildEnvironment) -> Iterable[str]:
    """Rewrite all pages if the global navigation changed (REQ-015).

    Natively only parents of changed documents are rewritten. Sidebars and
    next/previous links of other pages would differ from a clean build.
    """
    state = _state(env)
    reread = state.pop("reread", [])
    changed = state.pop("restructured", False)
    navigable = _project(app).plan.navigable
    entries = {name: value for name, value in state["entries"].items() if name in navigable}
    for docname in navigable.intersection(reread):
        digest = _navigation_digest(env, docname)
        changed |= entries.get(docname) != digest
        entries[docname] = digest
    state["entries"] = entries
    return sorted(env.found_docs) if changed else []


def _navigation_digest(env: BuildEnvironment, docname: str) -> str:
    """Summarize what a document contributes to the navigation of others."""
    digest = hashlib.sha256()
    for title in (env.titles.get(docname), env.longtitles.get(docname)):
        digest.update(f"{title.astext() if title else None!r}\n".encode())
    for reference in env.tocs[docname].findall(nodes.reference):
        depth = 0
        node = reference.parent
        while node is not None:
            depth += 1
            node = node.parent
        # Not the whole node, because Sphinx stores section numbers in it.
        content = "".join(str(child) for child in reference.children)
        digest.update(f"{depth} {reference.get('anchorname')!r} {content!r}\n".encode())
    digest.update(repr(env.metadata.get(docname, {}).get("tocdepth")).encode())
    return digest.hexdigest()


def _project(app: Sphinx) -> FiletreeProject:
    project = app.project
    if not isinstance(project, FiletreeProject):
        raise FiletreeError(
            f"another extension replaced the project adapter by {type(project).__qualname__}"
        )
    return project


def _state(env: BuildEnvironment) -> dict[str, Any]:
    if not hasattr(env, STATE_ATTRIBUTE):
        setattr(env, STATE_ATTRIBUTE, {"signatures": {}, "entries": {}})
    return getattr(env, STATE_ATTRIBUTE)


def register(app: Sphinx) -> None:
    """Connect all callbacks (design section 6.3)."""
    app.add_directive("toctree", IgnoredTocTree, override=True)
    app.connect("config-inited", show_epub_navigation)
    app.connect("builder-inited", install_project, priority=INSTALL_PRIORITY)
    app.connect("env-get-outdated", mark_outdated)
    app.connect("env-before-read-docs", report_problems)
    app.connect("doctree-read", inject_toctree, priority=INJECT_PRIORITY)
    app.connect("env-updated", verify_hierarchy)
    app.connect("env-updated", reset_section_numbers)
    app.connect("env-get-updated", rewrite_navigation)
