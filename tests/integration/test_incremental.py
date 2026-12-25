"""Incremental, parallel and cached builds."""

from __future__ import annotations

import os

import pytest


@pytest.fixture
def project(site):
    site.put("index.md", "---\nnumbered: true\n---\n# Root\n\n{doc}`a/index` {doc}`b/two`\n")
    site.put("a/one.md", "# One\n\n## Detail\n\n```{figure} ../_f.svg\n:name: fig\nCaption\n```\n")
    site.put("_f.svg", "<svg xmlns='http://www.w3.org/2000/svg' width='1' height='1'/>")
    site.docs("a/deep/x.rst", "a/deep/y.md", "c.md")
    site.put("b/index.rst", "B\n=\n\nText.\n")
    site.put("b/two.rst", "Two\n===\n\n.. toctree::\n\n   ../c\n")
    site.conf("numfig = True")
    return site


def add(site):
    site.docs("a/deep/w.md")


def add_branch(site):
    site.docs("a/new/deep/x.md")


def remove_leaf(site):
    site.remove("a/one.md")


def remove_branch(site):
    site.remove("a/deep")


def rename(site):
    site.move("a/one.md", "a/zzz.md")


def reorder_directories(site):
    site.move("a/deep", "a/z-deep")


def move(site):
    site.move("a/one.md", "b/one.md")


def virtual_to_authored(site):
    # An old modification time must not hide the new source.
    path = site.put("a/index.md", "# Authored\n\nAUTHORED\n")
    os.utime(path, (1, 1))


def authored_to_virtual(site):
    site.remove("b/index.rst")


def change_markup(site):
    site.remove("c.md")
    os.utime(site.put("c.rst", "C in reST\n=========\n"), (1, 1))


def retitle(site):
    site.put("a/deep/x.rst", "New title\n=========\n\nNew section\n-----------\n")


def numbering_off(site):
    site.put("index.md", "# Root\n\n{doc}`a/index` {doc}`b/two`\n")


def numbering_depth(site):
    site.put("index.md", "---\nnumbered: 1\n---\n# Root\n\n{doc}`a/index` {doc}`b/two`\n")


def numbering_moved(site):
    numbering_off(site)
    site.put("b/index.rst", ":numbered: 2\n\nB\n=\n\nText.\n")


def orphan_leaf(site):
    site.put("a/one.md", "---\norphan: true\n---\n# One\n")


def orphan_index(site):
    site.put("b/index.rst", ":orphan:\n\nB\n=\n\nText.\n")


def reshape_parent(site):
    # A second top-level section moves the children up by one numbering level.
    site.put("index.md", "---\nnumbered: 2\n---\n# Root\n\n{doc}`a/index` {doc}`b/two`\n")
    site.put("b/index.rst", "B\n=\n\nSub\n---\n\nSecond\n======\n\nText.\n")


EDITS = [
    add, add_branch, remove_leaf, remove_branch, rename, reorder_directories, move,
    virtual_to_authored, authored_to_virtual, change_markup, retitle, numbering_off,
    numbering_depth, numbering_moved, orphan_leaf, orphan_index, reshape_parent,
]


@pytest.mark.parametrize("edit", EDITS, ids=lambda edit: edit.__name__)
def test_incremental_equals_clean(project, edit):
    """TST-11, TST-19 (REQ-011, REQ-012, REQ-015): pages, order and numbers.

    Each edit is applied and then reverted, so both directions are covered.
    """
    original = {
        path.relative_to(project.src).as_posix(): path.read_bytes()
        for path in project.src.rglob("*") if path.is_file()
    }
    project.build()
    edit(project)
    project.assert_equals_clean(project.build())

    for path in [path for path in project.src.rglob("*") if path.is_file()]:
        if path.relative_to(project.src).as_posix() not in original:
            path.unlink()
    for name, content in original.items():
        path = project.src / name
        if not path.exists() or path.read_bytes() != content:
            project.put(name, content)
    project.assert_equals_clean(project.build())


def test_noop_build_reads_and_writes_nothing(project):
    """TST-11 (REQ-015)."""
    project.build()
    result = project.build()
    assert result.reads == (0, 0, 0)
    assert "no targets are out of date" in result.log


def test_text_edit_rewrites_only_that_page(project):
    """TST-11 (REQ-015): unchanged navigation causes no global rewrite."""
    project.build()
    project.put("b/index.rst", "B\n=\n\nOther text.\n")
    before = (project.base / "out/html/c.html").stat().st_mtime_ns
    result = project.build()
    assert result.reads == (0, 1, 0)
    assert (project.base / "out/html/c.html").stat().st_mtime_ns == before


def test_removed_pages_leave_stale_output(project):
    """TST-11 (RSK-09): documented policy; publish from a clean build."""
    project.build()
    remove_branch(project)
    result = project.build()
    assert (result.out / "a/deep/x.html").exists()
    assert not (result.doctrees / "_filetree_virtual/a/deep").exists()
    assert "deep" not in result.html("index")


def test_enabling_and_disabling_the_extension(site):
    """TST-17 (REQ-015, REQ-018): one cache, no surviving graph state."""
    disabled = 'extensions.remove("sphinx_filetree")'
    site.put("index.md", "# Root\n\n```{toctree}\nb\na/x\n```\n")
    site.docs("a/x.md", "b.md")
    site.conf(disabled)
    native = site.build().semantics()
    assert native["tree"] == {"index": ["b", "a/x"]}

    site.conf()
    result = site.build()
    assert result.tree == {"index": ["a/index", "b"], "a/index": ["a/x"]}
    site.assert_equals_clean(result)

    site.conf(disabled)
    assert site.build().semantics() == native


@pytest.mark.skipif(os.name != "posix", reason="Sphinx reads serially without fork")
@pytest.mark.parametrize("jobs", ["4", "auto"])
def test_parallel_builds(project, jobs):
    """TST-20 (REQ-017): clean and incremental, equal to a serial build."""
    project.docs(*(f"bulk/{group}/{number}.md" for group in "abc" for number in range(8)))
    project.docs(*(f"bulk/{group}/r{number}.rst" for group in "abc" for number in range(4)))
    serial = project.build(name="serial").semantics()
    result = project.build(name="parallel", jobs=jobs)
    assert result.semantics() == serial

    for edit in (add_branch, virtual_to_authored, authored_to_virtual, reorder_directories,
                 orphan_leaf, numbering_moved, remove_branch_c):
        edit(project)
        result = project.build(name="parallel", jobs=jobs)
        project.assert_equals_clean(result)
    assert project.build(name="parallel", jobs=jobs).reads == (0, 0, 0)


def remove_branch_c(site):
    site.remove("bulk/c")


@pytest.mark.skipif(os.name != "posix", reason="Sphinx reads serially without fork")
def test_parallel_flags_are_effective(project):
    """TST-20 (REQ-017): Sphinx really uses workers, without a safety warning."""
    project.docs(*(f"bulk/{number}.md" for number in range(12)))
    project.put(
        "workers.py",
        "import os\n"
        "MAIN = os.getpid()\n"
        "def read(app, doctree):\n"
        "    if os.getpid() != MAIN: print('WORKER-READ')\n"
        "def page(app, *args):\n"
        "    if os.getpid() != MAIN: print('WORKER-WRITE', flush=True)\n"
        "def setup(app):\n"
        "    app.connect('doctree-read', read)\n"
        "    app.connect('html-page-context', page)\n"
        "    return {'parallel_read_safe': True, 'parallel_write_safe': True}\n",
    )
    project.conf('numfig = True\nextensions.append("workers")')
    result = project.build(jobs="4")
    assert "WORKER-READ" in result.log
    assert "WORKER-WRITE" in result.log
