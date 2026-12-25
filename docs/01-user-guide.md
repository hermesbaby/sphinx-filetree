# sphinx-filetree — User Guide

Version: 0.1  
Audience: Technical authors and documentation maintainers

> The extension is implemented but not yet released on PyPI. Install it from the repository: `pip install git+https://github.com/basejumpa/sphinx-filetree`.

## 1. Purpose

**DR;TL:** Organize sources as you want the published documentation to read. The extension generates the native Sphinx TOC, including missing directory landing pages, and ignores authored toctrees.

With native Sphinx, authors usually maintain both a filesystem hierarchy and explicit `toctree` directives. The latter determine the logical hierarchy of published documents.

With sphinx-filetree, the filesystem becomes the single source of truth for the document hierarchy and sibling order. Authors create, move, rename and delete files and directories rather than maintaining an additional structural description in their documents.

Ordinary Markdown (MyST) and reStructuredText content, headings, links, cross-references, figures and includes remain available.

## 2. Enable the extension

Add the extension to `conf.py`:

```python
extensions = [
    "myst_parser",
    "sphinx_filetree",
]
```

For a reStructuredText-only project, MyST is not required. Mixed-source projects use Sphinx's existing parser and source-suffix configuration.

The extension supports Sphinx 8.1 to 9.x on Python 3.11 or later.

No extension-specific configuration is required. Native settings such as `root_doc`, `source_suffix`, `include_patterns` and `exclude_patterns` continue to apply.

Control numbering using metadata in the root document or an independently numbered subtree's authored landing page (see section 7).

## 3. Organize a document

```text
docs/
├── conf.py
├── index.md
├── 01-introduction.md
├── 02-requirements/
│   ├── index.md
│   ├── 01-stakeholder.md
│   └── 02-system.md
├── 03-architecture/
│   ├── 01-context.md
│   └── 02-building-blocks.md
└── 04-glossary.md
```

The generated document hierarchy is:

```text
System Documentation
├── Introduction
├── Requirements
│   ├── Stakeholder Requirements
│   └── System Requirements
├── Architecture
│   ├── Context
│   └── Building Blocks
└── Glossary
```

The example assumes that the existing documents have the corresponding top-level headings. The Architecture landing page is automatically generated.

### 3.1 Documents and directories

- Each discovered, non-excluded source document belongs to the hierarchy unless opted out using orphan metadata.
- A directory containing published documents represents a branch.
- An existing eligible `index` document is the landing page for its directory (except the source root, where the configured root document takes precedence). It is not a second, separate child of that directory.
- If a nonempty document branch has no index document, the extension creates a virtual landing page during the build. No source file needs to be written by the author.
- Directories with no published documents, including their descendants, do not create empty branches.
- The configured root document is the entry point. It must exist as an eligible authored source; a missing root is an error. Custom root filenames directly in the source directory (e.g. `root_doc = 'manual'`) are supported; nested root docnames (e.g. `introduction/start`) are not supported in v0.1. An existing root-level index is a normal child when a different root filename is selected.
- Conflicting index files (such as index.md and index.rst in the same directory) are an error, not a choice made by the extension.

Authors retain control over the hierarchy through filesystem operations.

### 3.2 Titles

The title of an authored document comes from its contents, not its filename.

```markdown
# System Architecture
```

A virtual landing page uses a title derived from its directory name. For example, the naming convention turns `03-system-architecture/` into “System Architecture”.

If a generated title is unsuitable, create an ordinary index document and give it the intended title. Remove the leading numeric ordering prefix, replace hyphens and underscores with spaces, and capitalize words. Digits integral to a word remain: `3d-reconstruction/` becomes “3d Reconstruction”; `02_building_blocks/` becomes “Building Blocks”; `api-reference/` becomes “Api Reference”. Existing capitalization is preserved (e.g. `10-API-client/` becomes “API Client”). Authored titles are never changed. See the [design edge cases](03-software-design.md#natural-ordering-and-title-edge-cases).

### 3.3 Order

Sibling files and directories participate in the same natural filename ordering. Numerical prefixes are optional and provide explicit control:

```text
1-introduction.md
2-requirements/
10-appendix.md
```

The order is 1, 2, 10, not 1, 10, 2. The index document is the parent, not a sortable sibling entry. Prefixes affect ordering; they do not change authored headings. Ordering is case-insensitive, with a deterministic original-name/docname tie-break, so `01-item.md` precedes `1-item.md` when their natural tokens tie. Nonportable case-only docname collisions are errors.

Renaming a file to change its position can change its Sphinx document name and published URL. Relative links may need updating. Prefer stable cross-reference labels where appropriate; labels do not preserve old URLs.

## 4. Auxiliary resources and exclusions

A file or directory whose name begins with an underscore is excluded from automatic discovery as an independent document, at any directory level. All descendants of an underscore-prefixed directory are excluded as standalone documents.

```text
docs/
├── index.md
├── chapter.md
├── _fragment.md
├── _figures/
│   └── scanner.svg
├── _shared/
│   └── calibration.md
└── architecture/
    ├── index.md
    └── _notes.md
```

An underscore expresses auxiliary status, not a prohibition on using the content. Explicit references, such as MyST/Sphinx include, figure, image and literalinclude directives, remain available subject to their native behavior.

For example, in chapter.md:

````markdown
```{figure} _figures/scanner.svg
A scanner.
```

```{include} _fragment.md
```
````

The extension preserves existing Sphinx exclusion rules. An explicitly excluded source file does not become an independently published document. Exclusions are not a security or confidentiality mechanism: included content and explicitly referenced assets can still enter the output.

## 5. Existing toctree directives

Author-provided toctree directives are accepted but ignored, including their entries and options. They neither establish structural relationships nor generate inline navigation.

For example, this existing MyST content has no effect on the generated tree:

````markdown
```{toctree}
:maxdepth: 2
:numbered:

old-chapter
another-chapter
```
````

The same rule applies to valid reStructuredText directives, including directives in included content. Invalid directive syntax may still produce parser diagnostics.

Removing these obsolete directives is recommended when migrating a project, but is not necessary for valid directives. Do not rely on names, captions, CSS classes or navigation-title overrides attached to them.

## 6. Navigation and presentation

Existing authored index pages receive a hidden, generated native TOC. Their contents remain under the author's control. A virtual landing page shows a list of immediate child document titles.

The full document hierarchy remains available to Sphinx. Themes may choose to display different navigation depths and to include or omit section headings inside pages. The extension does not impose a global navigation depth limit.

For manually curated inline navigation, use ordinary links or lists. A local table of contents for the headings inside a document remains available through the usual markup mechanisms.

HTML, EPUB and LaTeX/PDF are supported targets. Actual presentation and numbering depend on the builder and theme:

- **HTML:** Themes decide whether hidden TOCs appear in the sidebar. Alabaster and Furo show them by default. In themes derived from `basic` or `classic`, a template that calls `toctree()` needs `includehidden=True`.
- **EPUB:** Sphinx omits hidden TOCs from the EPUB navigation by default. The extension therefore changes the default of `epub_tocscope` to `'includehidden'`. A value in `conf.py` or on the command line takes precedence. On Windows, Sphinx 8.2 and later write backslashes into the links of the EPUB navigation, with or without this extension. Build EPUB files for publication on Linux.
- **Directory HTML (`dirhtml`):** This builder writes both `a.md` and the landing page of `a/` to `a/index.html`. Avoid a file and a directory with the same name when using it.

### 6.1 Incremental builds and publication

Incremental builds update the hierarchy, numbering and navigation of all affected pages. When the navigation changes, all pages are written again, because each of them may show it. As with Sphinx in general, the output files of removed or renamed sources stay on disk, although nothing links to them. Publish from a clean output directory.

## 7. Numbering

Hierarchical numbering is particularly useful in engineering specifications. Put the setting in the YAML frontmatter of the root Markdown document or the authored landing page of an independently numbered subtree, not in conf.py or a toctree directive:

```markdown
---
numbered: true
---
# System Documentation
```

| Value | Intended meaning |
| --- | --- |
| Omitted or `false` | Do not initiate section numbering through the generated TOC. |
| `true` | Initiate numbering without a practical depth limit. |
| Positive integer (e.g. `2`) | Number up to that depth according to Sphinx's native TOC semantics. |

For reStructuredText, use the equivalent document-level field `:numbered: true` before the title. Native numbering starts at the headings of children of the numbered TOC, not at the title of the page on which it is initiated. Nested TOCs inherit numbering automatically. Disjoint subtrees may initiate independent sequences starting at 1. Do not declare numbering again underneath an already numbered ancestor: the extension warns and ignores the overlapping declaration. Omitted or false metadata never cancels inherited native numbering. Invalid numbering values produce a warning and do not initiate numbering. A field without a value (`:numbered:` or `numbered:`) means `true`. On a page without child documents the field has no effect.

Numbering is delegated to Sphinx, not inferred from numerical filename prefixes. LaTeX/PDF may independently number sections using its own builder configuration. All authored toctree numbering options remain ignored.

## 8. Reuse shared content via wrapper documents

A document has one structural parent. If the same content needs to appear in two branches, create two ordinary wrapper documents and share the source text.

```text
docs/
├── index.md
├── user-manual/
│   └── calibration.md
├── service-manual/
│   └── calibration.md
└── _shared/
    └── calibration.md
```

In both wrapper files:

````markdown
```{include} ../_shared/calibration.md
```
````

In the shared file:

```markdown
# Calibration

Follow the calibration procedure.
```

The shared file is automatically excluded from independent publication by the underscore convention. The two wrappers appear in their respective branches with their own document names. No symbolic or hard links are necessary; the pattern uses ordinary files and is suitable for Git on Linux and Windows.

Alternatively, let wrappers own their titles and introductory text, and include a shared body without a competing document title.

Important limitations:

- Included content appears once per wrapper in the publication. It is not one published page with two parents.
- Relative images and document links in included content may require MyST's `:relative-images:` and `:relative-docs:` options.
- Globally unique labels, domain declarations and traceability identifiers can be duplicated if declared inside reusable content. Keep canonical definitions in one place or give occurrences distinct identifiers where appropriate.
- Changes to a shared fragment rebuild all dependent wrappers through native dependency tracking.

## 9. Authoring trade-offs and migration

| Native flexibility | How to work with sphinx-filetree |
| --- | --- |
| Physical and publication hierarchies independent | Align the filesystem with the desired publication. |
| Free sibling order without renaming | Use natural filenames or numerical prefixes. |
| Same content under multiple parents | Use wrapper documents with includes. |
| Different navigation title | Use a concise document title; an independent alias is not supported. |
| Several TOCs grouping subsets on one page | Model structural groups as directories; use ordinary links for curated views. |
| External links in structural TOC | Use hyperlinks outside the structural TOC. |
| Place child documents between arbitrary in-file sections | Split those sections into ordered files or use content includes; the generated TOC is appended to the parent content. |
| Custom named TOC target | Reference an explicit document or section label instead. |

A document can still contain arbitrarily many ordinary headings and sections. The restriction concerns where separately stored child documents join the publication.

For existing projects, preview the new navigation and consolidated output before switching. Check former TOC entry aliases, external links, named TOC references, shared chapters, and files formerly omitted from the TOC.

## 10. Standalone pages outside navigation

Use Sphinx's native orphan metadata in the YAML frontmatter of an otherwise eligible Markdown source:

```markdown
---
orphan: true
---
# Standalone reference
```

For reStructuredText use the native document-level field `:orphan:`. The extension interprets this metadata as an opt-out from automatic navigation while keeping the page independently buildable and linkable. This differs from underscores, which prevent independent document discovery. A native consolidated output normally does not include that page in its document tree.

Omit the field for normal membership. An explicit `orphan: false` also means normal membership, and an invalid value is ignored with a warning; native Sphinx's orphan warning behavior is presence-based. Declare `orphan` and `numbered` at the beginning of the source file itself: the hierarchy is planned before documents are parsed, so fields that come from an included file produce a warning and have no structural effect. An orphaned directory index remains independently accessible; treat it as absent for tree planning and create a virtual landing page when navigable descendants exist. Because the authored orphan occupies the ordinary directory/index identity, the replacement uses the reserved logical docname directory/_filetree_index. For example, architecture/index is still an independently accessible orphan while architecture/_filetree_index is the navigable Architecture landing page. If there are no navigable descendants, create no replacement. A collision with an authored source at the reserved path is an error. The root must remain an eligible authored entry point; it cannot be orphaned. Changing orphan status may change the directory landing page's navigation URL; incremental builds must update all affected relationships.

## 11. Diagnostics

These conditions stop the build with a `sphinx-filetree error`:

| Condition | Remedy |
| --- | --- |
| The root document is missing, excluded, in a subdirectory, or an orphan | Provide an eligible root document directly in the source directory. |
| Several files claim the same document, e.g. `index.md` and `index.rst` | Keep one of them. |
| Names differ only in case, e.g. `a.md` and `A.md` | Rename one of them; the tree is not portable to Windows. |
| A directory needs a landing page, but an excluded `index` file exists | Include, rename or remove the file, or exclude the whole directory. |
| A file occupies the reserved name `_filetree_index` that is needed | Rename the file. |
| Another extension changes the hierarchy after this one | Disable that extension. |

Ignored metadata produces warnings of type `filetree`, with the subtypes `metadata` and `numbering_overlap`. They can be silenced with Sphinx's `suppress_warnings`.

## 12. Further reading

- [Sphinx directives](https://www.sphinx-doc.org/en/master/usage/restructuredtext/directives.html)
- [Sphinx configuration](https://www.sphinx-doc.org/en/master/usage/configuration.html)
- [MyST: organizing content](https://myst-parser.readthedocs.io/en/stable/syntax/organising_content.html)
- [Sphinx cross-references](https://www.sphinx-doc.org/en/master/usage/referencing.html)
