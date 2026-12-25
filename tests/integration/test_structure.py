"""Hierarchy, virtual pages, ignored directives and presentation."""

from __future__ import annotations

import os
import pickle
import re

import pytest
from sphinx import addnodes


@pytest.mark.parametrize("suffix", [".md", ".rst"])
def test_flat_project(site, suffix):
    """TST-01 (REQ-001, REQ-003)."""
    site.docs(*(name + suffix for name in ("index", "10-c", "2-b", "1-a")))
    assert site.build().tree == {"index": ["1-a", "2-b", "10-c"]}


def test_authored_indexes(site):
    """TST-02 (REQ-001, REQ-003, REQ-004)."""
    site.docs("index.md", "a/index.md", "a/x.md", "a/b/index.rst", "a/b/y.rst")
    result = site.build()
    assert result.tree == {
        "index": ["a/index"],
        "a/index": ["a/b/index", "a/x"],
        "a/b/index": ["a/b/y"],
    }
    assert not list(site.base.glob("cache/html/_filetree_virtual/**/index.*"))


def test_virtual_indexes_are_native_documents(site):
    """TST-03 (REQ-003, REQ-004, REQ-005, REQ-014, REQ-016)."""
    site.docs("index.md", "02-system-design/x.md", "02-system-design/01-api/y.rst")
    site.put("index.md", "# Root\n\nSee {doc}`02-system-design/index`.\n")
    result = site.build(args=("-n",))
    assert result.tree["02-system-design/index"] == [
        "02-system-design/01-api/index",
        "02-system-design/x",
    ]
    page = result.body("02-system-design/index")
    assert "<h1>System Design" in page
    assert 'href="02-system-design/index.html"><span class="doc">System Design' in result.html("index")
    assert 'title="previous chapter">System Design' in result.html("02-system-design/01-api/index")
    # The source link of the page works like that of an authored document.
    assert (result.out / "_sources/02-system-design/index.rst.txt").is_file()
    assert not (site.src / "02-system-design/index.rst").exists()


@pytest.mark.parametrize("builder", ["singlehtml", "dirhtml", "text", "xml", "man", "gettext"])
def test_virtual_indexes_in_other_builders(site, builder):
    """TST-03 (REQ-014)."""
    site.docs("index.md", "a/x.md", "a/b/y.rst")
    site.build(builder)


def test_markdown_only_project(site):
    """TST-03 (REQ-002): virtual sources use an enabled parser."""
    site.conf('source_suffix = {".md": "markdown"}')
    site.docs("index.md", "a/x.md", "ignored.rst")
    result = site.build()
    assert result.env.found_docs == {"index", "a/index", "a/x"}
    assert (result.out / "_sources/a/index.md.txt").is_file()


def test_rst_only_project_does_not_need_myst(site):
    """TST-03 (REQ-002); user guide section 2."""
    site.conf('extensions = ["sphinx_filetree"]\nsource_suffix = ".rst"')
    site.docs("index.rst", "a/x.rst")
    assert site.build().tree == {"index": ["a/index"], "a/index": ["a/x"]}


def test_authored_toctrees_are_ignored(site):
    """TST-04 (REQ-001, REQ-008): options, stale entries, URLs, duplicates."""
    site.docs("a.md", "b.rst", "c/x.rst")
    site.put(
        "index.md",
        """# Root

```{toctree}
:maxdepth: 1
:numbered:
:caption: A caption
:name: named
:reversed:
:titlesonly:
:hidden:
:includehidden:
:class: special

missing
Alias <b>
b
b
self
Site <https://example.org>
```

```{toctree}
:glob:
*
```

```{include} _shared.md
```
""",
    )
    site.put("_shared.md", "```{toctree}\nalso-missing\n```\n")
    site.put("c/index.rst", "C\n=\n\n.. toctree::\n   :numbered: 3\n\n   nowhere\n   ../a\n")
    result = site.build()
    assert result.tree == {"index": ["a", "b", "c/index"], "c/index": ["c/x"]}
    assert not any(result.env.toc_secnumbers.values())
    html = result.html("index")
    for text in ("A caption", "Alias", "example.org", "special"):
        assert text not in html


def test_invalid_toctree_option_is_still_diagnosed(site):
    """TST-04 (REQ-008)."""
    site.put("index.rst", "R\n=\n\n.. toctree::\n   :nonsense: 1\n\n   a\n")
    assert "nonsense" in site.build(strict=False).warnings


def links(html: str) -> list[str]:
    return re.findall(r'<a class="[^"]*reference internal" href="([^"]+)"', html)


@pytest.mark.parametrize("theme", ["alabaster", "furo"])
def test_presentation(site, theme):
    """TST-09 (REQ-009): hidden authored TOC, visible child titles, global navigation."""
    site.conf(f'html_theme = "{theme}"\n' + ("html_theme_options = {}\n" if theme == "furo" else ""))
    site.put("index.md", "# Root\n\nIntro.\n\n## Local\n\nText.\n")
    site.put("v/a.md", "# A\n\n## A detail\n")
    site.docs("v/w/deep.md")
    result = site.build()
    assert result.env.toctree_includes["v/index"] == ["v/a", "v/w/index"]

    def toctree(docname):
        with (result.doctrees / f"{docname}.doctree").open("rb") as file:
            (node,) = pickle.load(file).findall(addnodes.toctree)
        assert "sphinx-filetree" in node.parent["classes"]
        return node

    assert toctree("index")["hidden"] is True
    assert toctree("v/index")["hidden"] is False
    # Not a child of the last in-file subsection.
    assert toctree("index").parent.parent["names"] == ["root"]

    html = result.html("v/index")
    start = html.index('<div class="toctree-wrapper sphinx-filetree')
    wrapper = html[start : html.index("</div>", start)]
    # Immediate child titles only: neither sections nor grandchildren.
    assert links(wrapper) == ["a.html", "w/index.html"]
    html = result.html("index")
    start = html.index('<div class="toctree-wrapper')
    assert not links(html[start : html.index("</div>", start)])
    # The deep page is reachable from the global navigation of its ancestor.
    assert "deep.html" in links(result.html("v/w/index"))
    if theme == "furo":  # an expanded global tree
        assert "v/w/deep.html" in result.html("index")


def test_parent_with_several_or_no_top_level_sections(site):
    """TST-09 (REQ-009): unusual parents still get the complete tree."""
    site.put("index.md", "# One\n\n## Sub\n\n# Two\n")
    site.put("a/index.md", "Only text.\n")
    site.docs("a/x.md", "b.md")
    result = site.build(strict=False)
    assert result.tree == {"index": ["a/index", "b"], "a/index": ["a/x"]}


def test_mixed_markup_is_equivalent(site):
    """TST-12 (REQ-002, REQ-008, REQ-010, REQ-014)."""
    site.put("index.md", "# Root\n\n{ref}`target` {doc}`b/two`\n")
    site.put("a/one.md", "(from-md)=\n# One\n\n## Detail\n\n{ref}`target`\n")
    site.put(
        "b/two.rst", ".. _target:\n\nTwo\n===\n\nDetail\n------\n\n:ref:`from-md` :doc:`/a/one`\n"
    )
    result = site.build(args=("-n",))
    assert result.tree == {"index": ["a/index", "b/index"], "a/index": ["a/one"], "b/index": ["b/two"]}
    for docname in ("a/one", "b/two"):
        assert [ref.astext() for ref in result.env.tocs[docname].findall() if ref.tagname == "reference"][1] == "Detail"
    assert "../a/one.html#from-md" in result.html("b/two")
    assert "b/two.html#target" in result.html("index")


def test_empty_and_auxiliary_directories(site):
    """TST-21 (REQ-004): no branches without published documents."""
    site.docs("index.md", "aux/_notes.md", "aux/_deep/page.md", "real/x.md")
    site.put("images/pixel.svg", "<svg xmlns='http://www.w3.org/2000/svg'/>")
    (site.src / "empty/nested").mkdir(parents=True)
    result = site.build()
    assert result.env.found_docs == {"index", "real/index", "real/x"}


def test_titles(site):
    """TST-21 (REQ-005): generated titles; authored titles stay unchanged."""
    site.docs("index.md", "10-API-client/x.md", "3d-reconstruction/x.md", "c++_*notes*/x.md"
              if os.name != "nt" else "c++_notes/x.md")
    site.put("01-lower/index.md", "# lower case title\n")
    titles = {name: node.astext() for name, node in site.build().env.titles.items()}
    assert titles["10-API-client/index"] == "API Client"
    assert titles["3d-reconstruction/index"] == "3d Reconstruction"
    assert titles["01-lower/index"] == "lower case title"
    if os.name != "nt":
        assert titles["c++_*notes*/index"] == "C++ *notes*"


def test_generated_titles_are_translatable(site):
    """TST-03 (REQ-004, REQ-014): message catalogs work as for authored pages."""
    site.conf('language = "de"\nlocale_dirs = ["_locales"]\ngettext_compact = False')
    site.docs("index.md", "api-notes/x.md")
    assert (site.build("gettext").out / "api-notes/index.pot").is_file()
    # Otherwise Sphinx itself would write the .mo file into the source tree.
    from babel.messages.catalog import Catalog
    from babel.messages.mofile import write_mo
    from babel.messages.pofile import write_po

    catalog = Catalog(locale="de")
    catalog.add("Api Notes", "Hinweise")
    folder = site.src / "_locales/de/LC_MESSAGES/api-notes"
    folder.mkdir(parents=True)
    for name, write in (("index.po", write_po), ("index.mo", write_mo)):
        with (folder / name).open("wb") as file:
            write(file, catalog)
    assert "<h1>Hinweise" in site.build().body("api-notes/index")
