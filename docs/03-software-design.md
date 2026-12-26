# sphinx-filetree — Software Design

Version: 0.1  
Audience: Extension developers and maintainers

## 1. Goal and scope

**DR;TL:** Use one discovery/virtual-source adapter, derive a deterministic filetree plan, and inject native TOC nodes before native collection. The feasibility experiments validated this mechanism, and the implementation follows it. Parallel-safe operation is mandatory from the first release.

Transform the physical source-file hierarchy into Sphinx's native TOC tree, independent of author-provided toctree directives. Keep ordinary parsing, cross-reference resolution, numbering, navigation, and output generation in Sphinx.

The extension is independently reusable and may later be integrated into Hermesbaby. Mandatory extension-specific configuration shall be absent. The design is intentionally builder- and markup-independent at the hierarchy-generation layer.

The user guide describes the public behavior.

## 2. Terminology and conceptual model

| Term | Definition |
| --- | --- |
| File tree | Physical filesystem hierarchy under the source directory. |
| Source document | File recognized by Sphinx as a document after native discovery and exclusions. |
| Docname | Sphinx's source-relative, suffix-free name using forward slashes. |
| Doctree | Docutils node tree rooted at nodes.document, representing an individual parsed document. |
| TOC node | Native sphinx.addnodes.toctree node inside a doctree. |
| TOC tree | Logical document hierarchy derived by Sphinx from TOC nodes. |
| Virtual index | Generated landing document for a directory lacking an authored index. |
| Auxiliary resource | File or subtree excluded from standalone discovery but available for explicit use. |

Native Sphinx derives the TOC tree from the set of doctrees containing TOC nodes. The extension changes the origin of those nodes, not the downstream interpretation of them.

```mermaid
flowchart TD
    F[File tree] --> D[Native source discovery]
    C[Source contents] --> P[Native parsing]
    D --> H[Derive hierarchy]
    H --> V[Provision virtual indexes]
    V --> I[Inject generated native TOC nodes]
    P --> I
    P -.-> N[Author toctree override: no nodes]
    I --> E[Native TOC collection]
    E --> B[Native builders and themes]
```

Conceptually, the resulting document hierarchy is equivalent to the file tree after filtering resources and mapping folders to index documents. A doctree contains more than TOC information; it cannot be reconstructed from the file tree or TOC tree alone.

## 3. Consolidated decisions

| ID | Decision | Status |
| --- | --- | --- |
| ^DD-01 | Filesystem is the exclusive source of structural membership, parentage and sibling order. | Agreed |
| ^DD-02 | Disregard valid authored toctree directives, including options and entries. | Agreed |
| ^DD-03 | Use native TOC nodes and native collectors; do not implement a separate builder or renderer. | Agreed direction |
| ^DD-04 | Use Sphinx's source discovery, parser and include/exclude settings. | Agreed |
| ^DD-05 | Existing directory index is its landing document; synthesize a landing page when absent. | Agreed |
| ^DD-06 | Natural filename sorting, including optional numeric prefixes and deterministic tie-breaks. | Agreed |
| ^DD-07 | Hidden TOC in authored parent documents; visible TOC in virtual indexes. | Agreed |
| ^DD-08 | Do not modify authored source files; no mandatory extension-specific configuration. | Agreed |
| ^DD-09 | Recursively exclude files and directories starting with underscore from standalone discovery; preserve explicit resource use. | Agreed |
| ^DD-10 | Reuse content through wrapper documents and native include; no hard/symbolic links required. | Agreed pattern |
| ^DD-11 | Control numbering through document metadata (YAML frontmatter for MyST); allow independently numbered subtrees, warn and ignore overlapping declarations, and delegate to Sphinx. | Agreed |
| ^DD-12 | Generated landing page lists immediate child document titles; delegate global navigation formatting to themes. | Implemented refinement of DD-07 |
| ^DD-13 | Apply a consistent sphinx-filetree CSS class to generated TOC wrappers. | Implemented |
| ^DD-14 | Interpret native orphan metadata as navigation opt-out; replace an orphaned authored directory index with a reserved virtual identity when navigable descendants remain. | Agreed |
| ^DD-15 | Invalidate affected cached parent doctrees on filesystem changes. | Agreed |
| ^DD-16 | Support both MyST Markdown and reStructuredText, and target HTML, LaTeX/PDF and EPUB without markup-specific hierarchy logic. | Agreed |
| ^DD-17 | Capitalize generated index titles; strip ordering prefix and humanize separators. | Agreed |
| ^DD-18 | Missing configured root, conflicting directory indexes: fail clearly; empty branches: omit. | Agreed |
| ^DD-19 | Parallel reads and writes from the beginning. | Agreed |
| ^DD-20 | Use discovery-scoped underscore patterns; never append them to global config.exclude_patterns. | Validated recommendation |
| ^DD-21 | Cache-backed virtual sources with stable logical names; one combined Project adapter. | Validated direction |
| ^DD-22 | Support a custom authored root filename directly in the source directory; reject nested roots in v0.1. | Agreed |
| ^DD-23 | Use uv for environment, dependencies, locking, running tests, building and publishing. | Agreed |
| ^DD-24 | Use project-specific ChronVer release tags as the version authority, with a global tag-derived counter in the format vYYYY.MM.DD.i, and derive the package version from them with setuptools-scm; no manually maintained code version or CI-derived version authority. | Agreed |
| ^DD-25 | Publish to PyPI only from a valid release tag on main after all build and test gates succeed. | Agreed |
| ^DD-26 | Select CI scopes by changed paths and their dependencies; retain one always-reported CI result and full release verification. | Agreed |

### 3.1 Architectural decision records

The design decisions above record what was decided. An ADR records the context, alternatives, rationale and consequences of an architecturally significant decision. These records elaborate existing decisions without duplicating their definitions.

#### ^ADR-01 — Filesystem as the structural authority

- **Context:** Technical authors currently maintain both a filesystem hierarchy and structural toctree directives.
- **Decision:** Realize DD-01 and DD-02. Derive a single rooted, ordered tree from eligible paths and metadata.
- **Alternatives:** Explicit authored TOCs, a second manifest, or multiple independent publication trees.
- **Rationale:** Remove redundant structure and enable portable ordinary Git/file operations.
- **Consequences:** No arbitrary multi-parent structural membership, independent aliases, or arbitrary child placement inside a page. Use wrappers, ordinary links and local contents for alternative views. See [user guide](01-user-guide.md).

#### ^ADR-02 — Native Sphinx processing

- **Context:** The filesystem hierarchy must work with normal Sphinx parsing, cross-references, numbering, navigation and consolidated builders.
- **Decision:** Realize DD-03 and DD-16. Override authored directives; inject native TOC nodes before native collection.
- **Alternatives:** Custom renderer or sidebar, manual modification of derived TOC graph, source-file rewriting.
- **Rationale:** Native collectors and builders remain authoritative; preserve output semantics and avoid maintaining a parallel persisted model.
- **Consequences:** Integration ordering and node-schema compatibility require tests. Some extensions emitting their own TOC nodes may be incompatible.

#### ^ADR-03 — Scope underscore filtering to discovery

- **Context:** Auxiliary sources must not become standalone pages, but assets and includes must remain usable.
- **Decision:** Realize DD-09 and DD-20. Apply underscore patterns only at native source discovery.
- **Alternatives:** Global exclude_patterns mutation or independent filesystem scan.
- **Rationale:** The global approach silently omitted all six affected HTML assets in the [underscore spike](05-feasibility/02-underscore-exclusions.md); scoped discovery preserved all six.
- **Consequences:** Preserve existing configuration and asset-copy semantics; earlier discovery can see unfiltered documents, so adapter ordering matters.

#### ^ADR-04 — Cache-backed virtual documents

- **Context:** Missing directory indexes must act as complete native documents without editing authored sources.
- **Decision:** Realize DD-05 and DD-21. Create real backing files in an isolated cache with logical docnames and one combined Project adapter.
- **Alternatives:** Require authored indexes, write generated source files into the worktree, use HTML-only groups, copy the entire source tree, or use filesystem links.
- **Rationale:** The [virtual-index spike](05-feasibility/01-virtual-index.md) demonstrated native parsing, references, numbering, HTML, PDF, EPUB and incremental transitions. Combined clean HTML also passed.
- **Consequences:** Project replacement is a version-sensitive integration boundary; handle physical/logical path mappings, collisions, cleanup and invalidation. An orphaned authored index colliding with the ordinary virtual identity is handled by the reserved replacement identity in section 4.

#### ^ADR-05 — Parallelism from the first release

- **Context:** Parallel reads/writes are an initial user requirement, not an optimization to retrofit.
- **Decision:** Realize DD-19. Build the immutable hierarchy plan and provision all backing sources before workers; use native Sphinx collection/merge plus explicit purge/merge for extension state as needed.
- **Alternatives:** Serial-first release or mutable shared worker-generated plans.
- **Rationale:** Avoid later redesign of state ownership and prevent races in shared sources.
- **Consequences:** Parallel verification is a release gate. Spike flags are false; the architecture does not itself prove parallel safety.

## 4. Public interface

Planned package name: sphinx-filetree. Python import/extension name: sphinx_filetree. No distribution with this name existed on PyPI on 2026-12-25.

Reuse Sphinx's root_doc, source_suffix, include_patterns and exclude_patterns. No separate YAML, inventory, configuration file, custom authoring directive, or mandatory extension-specific setting.

**Numbering (agreed):** Native Sphinx's numbered option starts numbering the documents/headings below that TOC, not the containing document title. Nested TOCs inherit the numbering; marking them numbered again can produce duplicate-section-number warnings. An integer limits numbering depth. See [native toctree documentation](https://www.sphinx-doc.org/en/master/usage/restructuredtext/directives.html#directive-toctree) and [collector implementation](https://sources.debian.org/src/sphinx/8.2.3-11/sphinx/environment/collectors/toctree.py/).

Use YAML metadata `numbered: true`, `false` (when absent no numbering is initiated), or a positive integer; the RST equivalent is a document-level field. Validate explicitly (bool is a subclass of int). Any authored navigable parent may initiate numbering on its generated TOC when not under an already numbered ancestor. Disjoint branches may initiate independent numbering sequences. A true or positive-depth declaration in a descendant of a numbering origin is overlapping even when the ancestor's depth limit is exhausted; warn and ignore that declaration. Do not assume false on a descendant cancels inherited native numbering. Compute accepted numbering origins in the main-process plan, ancestor before descendant, to avoid read-order dependence. Invalid numbering metadata produces a warning and does not initiate numbering; builders map the depth natively. LaTeX numbers independently and ignores it.

Native orphan metadata is used for navigation opt-out: MyST YAML `orphan: true` or RST `:orphan:`. Native Sphinx uses orphan only to suppress warnings about missing TOC membership ([metadata reference](https://www.sphinx-doc.org/en/master/usage/restructuredtext/field-lists.html)); our extension chooses membership. The authored source remains in the native project (omit the field for normal membership). An orphaned leaf is independently built but omitted from navigation. The root must remain an eligible authored entry point.

**Orphaned landing page (agreed):** Treat the orphaned authored index as absent for hierarchy planning, while maintaining its independently accessible native document. If eligible non-orphan descendants remain, generate a virtual landing page for the directory. Ordinarily both pages would claim directory/index, so use the deterministic reserved virtual identity directory/_filetree_index, when an orphan authored index occupies directory/index. For example, architecture/index remains an orphan; architecture/_filetree_index provides the Architecture branch and parents architecture/context. If there are no navigable descendants, create no virtual page. Reject collisions with a real source at the reserved path; do not overwrite or alias the authored orphan. On metadata changes invalidate both the old and new parent/landing relations, numbering and navigation. The alternative identity changes the navigation URL when orphan status changes; document and verify this. This decision supersedes the earlier recommendation to reject all orphaned populated landing pages. An empty field means true. An explicit false is normal membership. Any other value is invalid: warn and treat the document as a normal member, so that it does not vanish from the navigation.

Metadata must be available before planning the final hierarchy: use a lightweight parser-aware metadata prepass over the MyST topmatter or the leading RST field list, not read-order-dependent env.metadata. After reading, compare the declared fields with env.metadata and warn about differences, e.g. a field that comes from an include. Metadata changes take part in invalidation.

Native directive-option treatment:

| Option | Treatment |
| --- | --- |
| glob, reversed | Discard; discovery and natural sorting replace them. |
| hidden, includehidden | Set internally as needed for authored and virtual landing pages and navigation. |
| maxdepth, titlesonly | Preserve full structural membership; local virtual-page presentation should show immediate titles. Theme-level presentation remains native. |
| numbered | Discard author directive option; use document metadata to initiate independent non-overlapping numbered subtrees. |
| caption, class, name | Discard authored values; optionally set stable internal CSS class. |

Author-provided alternative titles, external URLs, self entries, duplicate parents and multiple structural TOC groups are ignored. Ordinary links and includes are unaffected.

## 5. Building the hierarchy

### 5.1 Discovery

Start with the effective set of Sphinx-discovered documents, not an independent unrestricted filesystem scan. Respect the configured source suffixes, include/exclude precedence and discovery conventions, including sources produced by compatible extensions.

Apply underscore exclusions during native Project.discover() only. The [underscore spike](05-feasibility/02-underscore-exclusions.md) disproved the original config-wide proposal: both strategies excluded the desired sources, but the global patterns silently dropped six configured static/extra assets even under -W. Do not mutate config.exclude_patterns.

```python
class ScopedProject(Project):
    def discover(self, exclude_paths=(), include_paths=("**",)):
        return super().discover((*exclude_paths, "_*", "**/_*"), include_paths)
```

Combine this with the virtual-source discovery adapter; determine generated indexes only after filtering. Preserve existing native include/exclude settings. Earlier initial discovery can occur before builder-inited; document and test event ordering with other extensions.

All descendants under an underscore-prefixed path component are auxiliary. An included source fragment remains usable even if excluded as a standalone document. Do not parse every auxiliary Markdown file just to determine its content.

### 5.2 Hierarchy transformation

Construct a small, pure, deterministic planning function independent of Sphinx internals:

- Inputs: eligible docnames, metadata, configured root docname, and the directory-index convention. Preserve orphaned sources in native discovery, but omit from the navigable subset.
- Outputs: ordered children by parent docname and virtual-index specifications.
- Build a trie of source-relative directory components.
- For each directory containing navigable documents recursively, use its existing eligible non-orphan index or plan a virtual index. If an orphaned authored index occupies directory/index, use directory/_filetree_index as the virtual landing identity; retain the orphan in native discovery. The selected root document acts as the root, not as its own child; fail if it is missing, excluded, orphaned or ambiguous. Support a root docname with no directory components, e.g. index or manual. Reject a nested root such as introduction/start with a clear diagnostic in v0.1. When manual is the root, the root-level index (if eligible and unambiguous) is an ordinary child, not a second landing page. Reject conflicting index files before native discovery collapses duplicate logical names. A directory with only non-document assets or orphan leaves does not need a navigation branch.
- Associate other documents with their enclosing directory landing page. Associate each non-root directory landing page with its enclosing directory's landing page.
- Sort direct children together by their filename stem or directory component, excluding the landing-page identity itself. Numerical components sort by integer value.
- Use Sphinx docnames as identifiers; do not rewrite paths or authored titles.

The output is a transient hierarchy plan, not a second persisted documentation model. Use native Sphinx TOC data for downstream relationships.

Invariants for the navigable subset:

1. Exactly one root and exactly one structural parent per other document.
2. All navigable documents reachable from the root, without cycles.
3. No auxiliary or native-excluded source is reintroduced as an authored document.
4. One directory landing page per populated directory.
5. Equal inputs yield equal ordered output across operating systems.
6. No explicit directive entries influence the plan.

#### Natural ordering and title edge cases

Compare a document's suffix-free filename stem or a directory's component name in a shared sibling list. Tokenize runs of ASCII digits as integer tokens and other runs as case-folded text tokens, with type tags (numbers sort before text if token types differ). Compare token sequences lexicographically, then the original component name case-sensitively, then the complete normalized logical docname. This produces a total, platform-independent order without modifying identities. Reject duplicate docnames or case-only collisions that make the tree nonportable instead of silently merging them.

| Input siblings | Expected order / treatment |
| --- | --- |
| 1-intro.md, 10-appendix.md, 2-design/ | 1-intro.md, 2-design/, 10-appendix.md |
| 1-item.md, 01-item.md | 01-item.md, 1-item.md (equal numeric tokens; original name breaks tie) |
| Beta.md, alpha/ | alpha/, Beta.md |
| a.md, a/ containing an eligible document | a.md, a/ (equal component; logical docname a precedes a/index) |
| a.md, A.md | Diagnostic: nonportable case-only docname collision |
| index.md in a directory with other sources | Landing page, never a sibling in its own child list |

Generate virtual titles only: remove a leading ASCII numeric run followed by one or more hyphens/underscores when meaningful content remains; replace remaining hyphens/underscores with spaces, collapse whitespace and capitalize the first character of each word without lowercasing the remainder. Do not strip digits integral to words. For an empty humanized title, fall back to the original component. These exact token rules are implementation defaults reflecting the agreed simple approach; no acronym dictionary or linguistic inference.

| Directory | Virtual title |
| --- | --- |
| 01-system-architecture/ | System Architecture |
| 02_building_blocks/ | Building Blocks |
| api-reference/ | Api Reference |
| 3d-reconstruction/ | 3d Reconstruction |
| requirements/ | Requirements |
| 10-API-client/ | API Client |
| 01/ | 01 |
| 1--system__design/ | System Design |

An authored title always takes precedence.

### 5.3 Virtual indexes

A virtual index is a full native document, with a docname (normally directory/index), generated title, and native TOC node. It must support normal navigation, document references, section numbering and consolidated builders. It is not an HTML-only group.

Prefer generating the content outside the authored source tree using a supported Sphinx integration. Provision virtual docnames before the relevant discovery/read stages and make them accessible to the parser, source path handling, cache, builders, and dependency tracking.

The [virtual-index spike](05-feasibility/01-virtual-index.md) established a feasible cache-backed approach: generate a small source file under the doctree cache, register its logical docname, and adapt doc2path/path2doc. The logical relative path remains the directory/index source path; absolute path resolves to the real generated file. Choose an enabled parser suffix. Provision files before reads; keep authored sources untouched, preserve logical identity across virtual/authored transitions, and avoid touching unchanged cache files.

Use a single adapter assigned to app.project and app.env.project at builder-inited, then call env.find_files to refresh discovery. This replaces internal objects and is not a documented adapter registration API: isolate it and test each supported version. The clean combined HTML check validates composition, not the combined incremental or parallel matrix.

Generated titles: strip leading ordering prefix, replace separators with spaces and capitalize words; authored indexes always supply their own title. Never override an existing authored index or collide with an explicitly excluded path; report a collision instead. Under the agreed orphaned-index policy, the distinct reserved virtual identity directory/_filetree_index coexists with an independently published orphan; see section 4. Missing root is an error, never a virtual root; ignore empty directories.

## 6. Sphinx integration

### 6.1 Disable author-provided toctree directives

Use the Sphinx override API rather than editing Sphinx or pre-processing markup:

```python
from sphinx.directives.other import TocTree

class IgnoredTocTree(TocTree):
    def run(self):
        return []

def setup(app):
    app.add_directive("toctree", IgnoredTocTree, override=True)
```

Inheriting from the original class preserves its parser-facing syntax and option definitions; replacing run() avoids executing its normal processing. This avoids warnings about stale entries in otherwise valid ignored directives. Malformed syntax or unknown options can still be diagnosed by the parser.

This does not prevent other extensions from injecting native TOC nodes directly or replacing the directive later. Verify initialization order; establish a policy for conflicting extensions. The extension is authoritative for structural TOC nodes; remove foreign structural TOC nodes before native collection where feasible, or issue a clear incompatibility diagnostic if authority cannot be ensured. Do not remove ordinary local contents nodes.

### 6.2 Inject native TOC nodes

Inject at document-model level, after ordinary parsing and before Sphinx's TOC collector persists relations. The spike demonstrated doctree-read priority 400, earlier than the native collector in Sphinx 9.1.1. Verify order for all supported versions.

Use Sphinx's canonical addnodes.toctree node representation, with entries, includefiles, parent docname and the native options/attributes required by the supported version. Prefer a standard native wrapper node so themes recognize the TOC; proposed extra CSS class: sphinx-filetree. Determine required fields from the actual Sphinx implementation and isolate version-sensitive construction behind an adapter.

Append one generated TOC to the parent document's top-level content, with placement chosen consistently so it does not accidentally become a child of the last in-file subsection. Authored parents receive hidden nodes; virtual parents receive visible child-title lists. Leaf documents need no TOC. Ensure the entire global hierarchy is navigable, including hidden descendants; test theme behavior rather than assuming it.

For LaTeX and other consolidated outputs, the insertion location affects child content order. The intended policy is authored parent content first, then its child documents.

Use native Sphinx collectors, resolvers and numbering. Do not manually maintain env.toctree_includes, env.tocs or comparable derived state as a parallel alternative.

### 6.3 Lifecycle and invalidation

| Phase / candidate hook | Responsibility |
| --- | --- |
| setup | Register override and event callbacks. |
| config-inited | Preserve native exclusion configuration; include hidden TOCs in the EPUB navigation unless epub_tocscope is set explicitly. |
| builder-inited (after other extensions) / discovery | Install combined Project adapter, refresh native discovery, collect metadata, derive plan and provision cache-backed virtual documents before reading. |
| env-get-outdated | Compare new hierarchy plan with prior ordered-child relationships; mark affected parents and changed virtual indexes for rereading. |
| env-before-read-docs | Finalize immutable per-build plan before workers start; only after virtual names are valid native documents. |
| doctree-read (early) | Remove/suppress conflicting TOC nodes, inject generated TOC. |
| Native collection and resolution | Build graph, resolve links, numbering and output using native mechanisms. |
| env-updated | Validate resulting membership and relationships; reset section numbers cached by Sphinx, which it never removes from entries that are no longer numbered. |
| env-get-updated | Rewrite all pages if the structure, titles or headings of the navigation changed; natively only parents are rewritten. Persist only required invalidation state. |

Ensure newly added, moved, renamed, deleted and reclassified documents affect their previous and new parents, including virtual indexes that appear/disappear. Invalidate an existing parent even if its own source content did not change. Also account for changed numbering settings and modified include dependencies. Native Sphinx must rewrite dependent navigation pages; test clean versus incremental builds for semantic equivalence, including next/previous navigation and numbering.

Parallel reading and writing are mandatory for the first release (DD-19), not a postponed enhancement. Compute complete immutable ordered plans, metadata and virtual files in the main process before read workers start. Per-document injection reads this plan only; any worker-produced persistent state must use Sphinx env-merge-info and env-purge-doc callbacks. Avoid worker writes to shared virtual files or mutating global project maps. Use native collection/merge for native TOC state. Version extension environment state; declare parallel_read_safe and parallel_write_safe only after verifying behavior. Exercise -j 1, -j 4 and -j auto for clean and incremental builds, including structural edits; compare graph, numbering, links, source snapshots and output semantic equivalence. Native Sphinx parallel execution depends on platform capabilities; Windows must build correctly even when Sphinx runs serially. The spikes declared both safety flags false; TST-20 establishes parallel safety of the implementation.

## 7. Internal organization

```text
src/sphinx_filetree/
├── __init__.py       # setup, event wiring, metadata
├── hierarchy.py      # pure deterministic hierarchy plan
├── metadata.py       # orphan and numbering prepass
├── discovery.py      # scoped exclusions, conflicting sources
├── virtual.py        # backing files of virtual indexes
├── project.py        # combined Project adapter
└── integration.py    # directive override, node injection, invalidation
tests/
├── unit/
└── integration/
```

Keep Sphinx-version-specific mechanisms at the integration boundary. The pure hierarchy transformation should be testable without importing Sphinx. No database or persistent inventory required; keep only minimum state needed to detect incremental structural changes.

### 7.1 Project infrastructure and technology

Use uv (DD-23) as the single development/package workflow. Python is the extension language; Sphinx is the runtime interface; MyST-Parser is a supported optional parser. Initial acceptance targets Linux and Windows; CI covers the supported Python/Sphinx/MyST version matrix of the [test specification](04-software-test-specification.md). Use pytest for unit/integration tests. The license is MIT.

```text
sphinx-filetree/
├── README.md
├── CONTRIBUTING.md           # refers to docs/07-contributor-guide.md
├── LICENSE                  # MIT
├── pyproject.toml            # PEP 621 metadata, dynamic version, build backend
├── uv.lock                   # committed dependency resolution
├── src/sphinx_filetree/       # production package
├── tests/
│   ├── unit/
│   └── integration/
├── tools/
│   ├── chronver.py            # next release tag and release validation
│   └── ci_scope.py            # changed-path CI scope selection
├── docs/
│   ├── conf.py               # build project docs with the extension itself
│   └── ...                   # existing specifications and feasibility evidence
└── .github/workflows/
    ├── ci.yml                # selective validation on PRs/main, full on release
    └── release.yml           # release-tag-only package publication
```

Use `uv sync --locked` in CI, `uv run pytest` for tests, `uv run sphinx-build` for project documentation, `uv build` for wheel/sdist and `uv publish` for release artifacts. Keep the extension independent of the development tool at runtime; installed users need not use uv. Dogfood the extension with this repository's docs/, including underscore exclusion of evidence, figures, archive and listing directories. Build actual PDF in at least one CI verification environment with TinyTeX or equivalent; no PDF build toolchain needed for an ordinary Python package installation. See [uv package guide](https://docs.astral.sh/uv/guides/package/).

### 7.2 Versioning and publication

DD-24 selects a project-specific ChronVer profile, with GitHub release tags authoritative. Tag format: `vYYYY.MM.DD.i`, as in Hermesbaby; a real calendar date and a positive global release counter i that increases across dates, not a daily-reset counter. Assign the next counter from the preceding release tag (first tag 1), keep dates nondecreasing, and consume the number when tagging even if publication fails. The accepted version counter is independent of CI. Use the UTC calendar date when creating the release tag as the operational default. Do not use the GitHub workflow run number as version authority: it is workflow-scoped and increments for nonrelease runs if they share that workflow; the number is not known at the time the triggering tag is created. Keep GitHub run ID/number/attempt as build provenance only. See [ChronVer](https://chronver.org/) and [GitHub variables](https://docs.github.com/en/actions/reference/workflows-and-actions/variables).

Python package metadata requires a PEP 440-compatible public version. The tag without its `v` is one, and setuptools-scm normalizes it: tag `v2026.12.25.1` publishes package version `2026.12.25.1`; tag `v2027.01.05.2` publishes `2027.1.5.2`. No custom mapping is needed. The tag pattern is strict and unrelated tags are ignored. Untagged commits get a development version, never publish those. Wheel and sdist metadata must agree, including sdist rebuild without .git. Do not store a manually incremented version in Python code or pyproject.toml; installed runtime version comes from distribution metadata. Git tags are immutable release identities. `tools/chronver.py` checks only what setuptools-scm does not know: calendar date, counter sequence and reachability from main. An earlier baseline used the tag format `YYYY-MM-DD-i`; setuptools-scm cannot parse it without custom code, so it was replaced on 2026-12-25, before the first release. See [PEP 440](https://peps.python.org/pep-0440/) and [setuptools-scm configuration](https://setuptools-scm.readthedocs.io/latest/config/).

Release flow (DD-25):

1. Push a release tag matching the strict ChronVer pattern. CI validates the calendar date, counter rule, uniqueness/monotonic sequence and that the tagged commit is reachable from origin/main (tags themselves have no branch membership). Fetch complete required Git history/tags; fail closed if verification is unavailable.
2. Run the required test matrix on the exact tagged commit, including parallel and incremental tests, Linux/Windows, and actual PDF verification in a configured environment. Build docs with the extension itself.
3. Build wheel and sdist once using uv; verify metadata exactly matches the normalized tag version; install and smoke-test both distribution types. Store the tested artifacts. Stop on any failure.
4. Only after successful build and tests, a separate publishing job downloads those same artifacts and runs `uv publish` to PyPI. Use GitHub Actions / PyPI Trusted Publishing (OIDC), with publishing permission only in the publishing job and a protected publishing environment; configure the PyPI publisher and GitHub release rules first. Do not publish from ordinary branch/PR builds.
5. Protect release tags against rewriting. Retry a failed release for the same tag with the exact same version/artifacts when possible; never replace a published version with different content. Corrections require a new tag and counter. Record tag, commit and workflow run in release provenance.

The global tag-derived counter and the tag format are approved. GitHub run number remains provenance, never a separate version authority. See [uv GitHub Actions release guide](https://docs.astral.sh/uv/guides/integration/github/#publishing-to-pypi).

### 7.3 Selective continuous integration

DD-26 separates three verification scopes to avoid unnecessary CI work without losing coverage:

- **Documentation / specification:** Build the project documentation with the checked-out extension (dogfooding), treating warnings as errors, and upload the HTML artifact. A single locked Linux environment suffices.
- **Implementation:** Run the existing ten-job Linux/Windows Python/Sphinx/MyST compatibility matrix and the locked Linux test job with mandatory actual PDF compilation. Retain the package metadata tests. Exclude only the dedicated traceability test from these repeated pytest runs.
- **Traceability:** Run `tests/unit/test_traceability.py` once in the locked Linux environment. It checks item definitions and references in documentation, production code, tests and tools. Changes in any of these areas can break traceability even without changes to the other areas.

The scopes overlap because the documentation is built with the implementation, the README is part of package metadata, and the traceability test consumes both specifications and implementation. The following path classification is evaluated against every changed path (union of selected scopes):

| Changed path | Documentation | Implementation | Traceability |
| --- | --- | --- | --- |
| `docs/**` | Yes | No | Yes |
| `src/**` | Yes | Yes | Yes |
| `tests/**` | No | Yes | Yes |
| `tools/**` | No | Yes | Yes |
| `pyproject.toml`, `uv.lock` | Yes | Yes | Yes |
| `README.md`, `LICENSE` | No | Yes | No |
| `CONTRIBUTING.md` | No | No | No |
| `.github/workflows/**` | Yes | Yes | Yes |
| Other or unclassified paths | Yes | Yes | Yes |

For example, a specification edit or a favicon update selects documentation and traceability but skips the eleven implementation jobs. A source change selects all three; a test-only change selects implementation and traceability. If both documentation and implementation change, all three scopes run. An empty diff or a change only to CONTRIBUTING.md selects none of the expensive jobs.

```mermaid
flowchart TD
    E[Pull request / push to main] --> C[Detect changed paths]
    F[Release call / manual full run] --> C
    C --> D[Documentation build]
    C --> I[Implementation matrix and locked PDF]
    C --> T[Traceability checks]
    C --> R[CI result]
    D --> R
    I --> R
    T --> R
```

The `ci.yml` workflow is always triggered for pull requests and pushes to main; feature branch pushes themselves do not trigger duplicate runs. Do not use workflow-level `paths` or `paths-ignore` filters for this required workflow because skipped workflows can leave required checks pending. Instead:

1. Check out the exact CI commit with full Git history. For a pull request compare the event's base SHA to the checked-out synthetic merge commit, and for a push compare the event's previous SHA to the checked-out commit. Evaluate the union of affected scopes, including both paths of a rename and deleted paths. Use `tools/ci_scope.py` as the executable classification policy. If the baseline is absent, invalid, not an ancestor, or cannot be compared, run all scopes. Unknown paths also select all scopes.
2. Run the jobs for the selected scopes only. In particular, do not install the LaTeX toolchain for a documentation-only change.
3. Always evaluate the final `CI result` job. It succeeds only when change detection succeeds and every selected job succeeds; every unselected job must be skipped. Failed, cancelled, unexpectedly skipped, or otherwise invalid results must not pass. Require this single named check in the main branch ruleset, rather than individual conditional jobs.
4. A release must never rely on changed-path selection. `release.yml` calls `ci.yml` with `full_validation: true`, so the full test matrix, locked PDF test, documentation build and traceability checks run on the exact tagged commit before packaging/publishing. The manual `workflow_dispatch` event likewise runs all scopes for diagnostic or baseline validation.

The classification must be updated together with any new dependencies between the scopes. Prefer conservative over-selection to missing checks; the complete release gate remains mandatory. See [GitHub Actions workflow triggers and path filters](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow).

## 8. Verification strategy

The verification scenarios and their requirement traces are maintained in the dedicated [software test specification](04-software-test-specification.md). The design does not duplicate those test definitions or trace links.

## 9. Remaining implementation gates

The implementation incorporates all decisions of section 3. The following table states how each gate was resolved and what remains.

| Item | Resolution / remaining gate |
| --- | --- |
| Root selection | DD-22 resolves the scope: authored root filenames at source root, missing/excluded/ambiguous/nested root diagnostic. Verified by TST-18. |
| Excluded index / collision | Never resurrect or overwrite; report collision with a required virtual identity. Verified by TST-18. |
| Sorting and generated titles | Edge cases of section 5.2 are implemented. Verified by TST-08 and TST-21. |
| Orphans | Implemented, including false and invalid values as defined in section 4. Verified by TST-19. |
| Numbering | Implemented for YAML and RST. Verified by TST-13 and TST-19. |
| Adapter compatibility | Verified by TST-16, TST-17 and TST-20 with Sphinx 8.1 to 9.2 on Linux and Windows. |
| Output cleanup | A removed page may remain as a stale HTML file even after native navigation is correct. Policy: never delete output files, as Sphinx does; publish from a clean output directory. |
| Distribution name | The name was available on 2026-12-25. The license is MIT. Remaining: configure the Trusted Publisher. |
| Release numbering | Implemented with setuptools-scm and `tools/chronver.py`; `python tools/chronver.py next` prints the next tag with the UTC date. Remaining: the first real release run. |

### 9.1 Explicit technical risks

| ID | Risk and evidence | Mitigation / release gate |
| --- | --- | --- |
| ^RSK-01 | Virtual indexes: cache-backed native identity was demonstrated on one Sphinx version; Project replacement is not a documented adapter registration API. | Isolate adapter and source-path mapping; verify references, native navigation, generated source copies, authored/virtual transitions and collisions (TST-03, TST-11, TST-18). |
| ^RSK-02 | Underscore discovery: global patterns silently dropped configured assets (0/6 versus 6/6 scoped). Early callbacks may see unfiltered docs. | Filter only during native discovery; keep global config intact; test explicit resources, asset copying and extension event order (TST-05, TST-06, TST-07, TST-14). |
| ^RSK-03 | Combined adapter: only clean HTML composition was proven, not combined structural/metadata incremental operation. | Test clean/incremental semantic equivalence, source snapshots, parent invalidation and identity changes with both mechanisms active (TST-11, TST-17, TST-19). |
| ^RSK-04 | PDF: both actual spike PDFs succeeded with TinyTeX after toolchain fixes; production consolidated output and optional styling/package warnings remain to be tested. | Actual PDF compilation and content/order/numbering check in CI, not just LaTeX emission (TST-13). |
| ^RSK-05 | Parallel builds: spikes explicitly declare parallel_read_safe and parallel_write_safe false. Shared mutable state could cause races. | Main-process plan and backing files, proper environment lifecycle, verify -j 1, -j 4 and -j auto; both safety flags only after evidence (TST-20). |
| ^RSK-06 | Portability: only Linux tested; Windows path separators, case, reserved filenames and native parallel capabilities differ. | Run Windows and Linux integration fixtures; portable names, collision diagnostics, no OS-level links; distinguish native serial fallback from parallel success (TST-08, TST-15, TST-20). |
| ^RSK-07 | Version interoperability: only Sphinx 9.1.1/MyST 5.2.1 demonstrated, lifecycle and node schema can differ. Other extensions may override directives or emit TOC nodes. | Establish supported version matrix and test authority, parser and lifecycle behavior; explicit incompatible-extension diagnostics (TST-12, TST-16, TST-17). |
| ^RSK-08 | Metadata: numbering in spike was hard-coded; orphan/frontmatter semantics and incremental changes have not been implemented. | Parser-aware metadata prepass, validate scope and values, verify absent/changed metadata and virtual/orphan transitions against clean builds (TST-19). |
| ^RSK-09 | Stale output: removed documents can leave previously generated HTML on disk although navigation is correct. | Document clean publication build policy; determine if safe cleanup is needed without removing unrelated files (TST-11). |
| ^RSK-10 | Selective CI may omit a needed check when a new dependency or path is not accounted for. | Unknown paths and unavailable/non-ancestor baselines select all scopes, the path policy has regression tests, the result gate fails closed, and release validation always executes every scope (DD-26). |

Implementation order and the full readiness assessment are in [Continuation](06-continuation.md).

## 10. References

- [Software requirements](02-software-requirements.md)
- [User guide](01-user-guide.md)

- [Sphinx Application API: add_directive](https://www.sphinx-doc.org/en/master/extdev/appapi.html)
- [Sphinx event callbacks](https://www.sphinx-doc.org/en/master/extdev/event_callbacks.html)
- [Sphinx Project API](https://www.sphinx-doc.org/en/master/extdev/projectapi.html)
- [Sphinx Environment Collector API](https://www.sphinx-doc.org/en/master/extdev/collectorapi.html)
- [Sphinx configuration](https://www.sphinx-doc.org/en/master/usage/configuration.html)
- [Sphinx directives](https://www.sphinx-doc.org/en/master/usage/restructuredtext/directives.html)
- [MyST organizing content](https://myst-parser.readthedocs.io/en/stable/syntax/organising_content.html)
