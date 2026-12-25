# sphinx-filetree — Software Design

Version: 0.1 design baseline (pre-implementation)  
Audience: Extension developers and maintainers

## 1. Goal and scope

**DR;TL:** Use one discovery/virtual-source adapter, derive a deterministic filetree plan, and inject native TOC nodes before native collection. The feasibility experiments validate this mechanism on one Linux/Sphinx combination. Parallel-safe operation is mandatory from the first release.

Transform the physical source-file hierarchy into Sphinx's native TOC tree, independent of author-provided toctree directives. Keep ordinary parsing, cross-reference resolution, numbering, navigation, and output generation in Sphinx.

The extension is independently reusable and may later be integrated into Hermesbaby. Mandatory extension-specific configuration shall be absent. The design is intentionally builder- and markup-independent at the hierarchy-generation layer.

This is a design baseline, not an implementation or compatibility certification. The user guide describes the intended public behavior.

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
| DD-01 | Filesystem is the exclusive source of structural membership, parentage and sibling order. | Agreed |
| DD-02 | Disregard valid authored toctree directives, including options and entries. | Agreed |
| DD-03 | Use native TOC nodes and native collectors; do not implement a separate builder or renderer. | Agreed direction |
| DD-04 | Use Sphinx's source discovery, parser and include/exclude settings. | Agreed |
| DD-05 | Existing directory index is its landing document; synthesize a landing page when absent. | Agreed |
| DD-06 | Natural filename sorting, including optional numeric prefixes. | Agreed |
| DD-07 | Hidden TOC in authored parent documents; visible TOC in virtual indexes. | Agreed |
| DD-08 | Do not modify authored source files; no mandatory extension-specific configuration. | Agreed |
| DD-09 | Recursively exclude files and directories starting with underscore from standalone discovery; preserve explicit resource use. | Agreed |
| DD-10 | Reuse content through wrapper documents and native include; no hard/symbolic links required. | Agreed pattern |
| DD-11 | Control numbering through document metadata (YAML frontmatter for MyST); delegate to Sphinx. | Agreed direction; root-only refinement |
| DD-12 | Generated landing page lists immediate child document titles; delegate global navigation formatting to themes. | Proposed refinement of DD-07 |
| DD-13 | Apply a consistent sphinx-filetree CSS class to generated TOC wrappers. | Proposed |
| DD-14 | Interpret native orphan metadata as navigation opt-out; use YAML frontmatter for MyST. | Agreed direction; leaf-only refinement |
| DD-15 | Invalidate affected cached parent doctrees on filesystem changes. | Agreed |
| DD-16 | Support both MyST Markdown and reStructuredText, and target HTML, LaTeX/PDF and EPUB without markup-specific hierarchy logic. | Agreed |
| DD-17 | Capitalize generated index titles; strip ordering prefix and humanize separators. | Agreed direction |
| DD-18 | Missing configured root, conflicting directory indexes: fail clearly; empty branches: omit. | Agreed |
| DD-19 | Parallel reads and writes from the beginning. | Agreed |
| DD-20 | Use discovery-scoped underscore patterns; never append them to global config.exclude_patterns. | Validated recommendation |
| DD-21 | Cache-backed virtual sources with stable logical names; one combined Project adapter. | Validated direction |

## 4. Public interface

Planned package name: sphinx-filetree. Python import/extension name: sphinx_filetree. Availability of the distribution name has not been checked.

Reuse Sphinx's root_doc, source_suffix, include_patterns and exclude_patterns. No separate YAML, inventory, configuration file, custom authoring directive, or mandatory extension-specific setting.

Numbering is controlled by root document metadata: YAML `numbered: true`, `false` (default when absent), or a positive integer; proposed RST equivalent is a document field. Validate explicitly (bool is a subclass of int). Apply the value to the generated root TOC only. Confirm depth mapping and builder-specific behavior.

Native orphan metadata is used for navigation opt-out: MyST YAML `orphan: true` or RST `:orphan:`. The source remains in the native project. Proposed refinement: allow only orphaned leaf documents, diagnose orphan root or populated landing page, and document presence-based native behavior (omit for normal membership). Metadata must be available before planning the final hierarchy: use a lightweight parser-aware metadata prepass (investigate MyST topmatter and RST field handling), not read-order-dependent env.metadata. Avoid a second full parse unless required. Include metadata changes in invalidation.

Native directive-option treatment:

| Option | Treatment |
| --- | --- |
| glob, reversed | Discard; discovery and natural sorting replace them. |
| hidden, includehidden | Set internally as needed for authored and virtual landing pages and navigation. |
| maxdepth, titlesonly | Preserve full structural membership; local virtual-page presentation should show immediate titles. Theme-level presentation remains native. |
| numbered | Discard author directive option; root document metadata. |
| caption, class, name | Discard authored values; optionally set stable internal CSS class. |

Author-provided alternative titles, external URLs, self entries, duplicate parents and multiple structural TOC groups are ignored. Ordinary links and includes are unaffected.

## 5. Building the hierarchy

### 5.1 Discovery

Start with the effective set of Sphinx-discovered documents, not an independent unrestricted filesystem scan. Respect the configured source suffixes, include/exclude precedence and discovery conventions, including sources produced by compatible extensions.

Apply underscore exclusions during native Project.discover() only. The [underscore spike](04-feasibility/02-underscore-exclusions.md) disproved the original config-wide proposal: both strategies excluded the desired sources, but the global patterns silently dropped six configured static/extra assets even under -W. Do not mutate config.exclude_patterns.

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
- For each directory containing eligible documents recursively, use its existing index or plan a virtual index. The selected root document acts as the root, not as its own child; fail if it is missing, excluded or ambiguous. Reject conflicting index files before native discovery collapses duplicate logical names. A directory with only non-document assets or orphan leaves does not need a navigation branch.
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

Proposed sort tie-break: case-folded natural components, then original name (and normalized docname if needed). Separate numeric and text tokens with type tags to guarantee a total order. Case folding is not docname normalization. Detect incompatible case-only names if cross-platform portability is required; do not silently merge them.

### 5.3 Virtual indexes

A virtual index is a full native document, with a docname (normally directory/index), generated title, and native TOC node. It must support normal navigation, document references, section numbering and consolidated builders. It is not an HTML-only group.

Prefer generating the content outside the authored source tree using a supported Sphinx integration. Provision virtual docnames before the relevant discovery/read stages and make them accessible to the parser, source path handling, cache, builders, and dependency tracking.

The [virtual-index spike](04-feasibility/01-virtual-index.md) established a feasible cache-backed approach: generate a small source file under the doctree cache, register its logical docname, and adapt doc2path/path2doc. The logical relative path remains the directory/index source path; absolute path resolves to the real generated file. Choose an enabled parser suffix. Provision files before reads; keep authored sources untouched, preserve logical identity across virtual/authored transitions, and avoid touching unchanged cache files.

Use a single adapter assigned to app.project and app.env.project at builder-inited, then call env.find_files to refresh discovery. This replaces internal objects and is not a documented adapter registration API: isolate it and test each supported version. The clean combined HTML check validates composition, not the combined incremental or parallel matrix.

Generated titles: strip leading ordering prefix, replace separators with spaces and capitalize words; authored indexes always supply their own title. Never override an existing index or collide with an explicitly excluded path; report a collision instead. Missing root is an error, never a virtual root; ignore empty directories.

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
| config-inited | Preserve native exclusion configuration; validate applicable config. |
| builder-inited / discovery | Install combined Project adapter, refresh native discovery, collect metadata, derive plan and provision cache-backed virtual documents before reading. |
| env-get-outdated | Compare new hierarchy plan with prior ordered-child relationships; mark affected parents and changed virtual indexes for rereading. |
| env-before-read-docs | Finalize immutable per-build plan before workers start; only after virtual names are valid native documents. |
| doctree-read (early) | Remove/suppress conflicting TOC nodes, inject generated TOC. |
| Native collection and resolution | Build graph, resolve links, numbering and output using native mechanisms. |
| env-updated / consistency check | Validate resulting membership and relationships; persist only required invalidation state. |

Ensure newly added, moved, renamed, deleted and reclassified documents affect their previous and new parents, including virtual indexes that appear/disappear. Invalidate an existing parent even if its own source content did not change. Also account for changed numbering settings and modified include dependencies. Native Sphinx must rewrite dependent navigation pages; test clean versus incremental builds for semantic equivalence, including next/previous navigation and numbering.

Parallel reading and writing are mandatory for the first release (DD-19), not a postponed enhancement. Compute complete immutable ordered plans, metadata and virtual files in the main process before read workers start. Per-document injection reads this plan only; any worker-produced persistent state must use Sphinx env-merge-info and env-purge-doc callbacks. Avoid worker writes to shared virtual files or mutating global project maps. Use native collection/merge for native TOC state. Version extension environment state; declare parallel_read_safe and parallel_write_safe only after verifying behavior. Exercise -j 1, -j 4 and -j auto for clean and incremental builds, including structural edits; compare graph, numbering, links, source snapshots and output semantic equivalence. Native Sphinx parallel execution depends on platform capabilities; Windows must build correctly even when Sphinx runs serially. The existing spikes declared both safety flags false and do not establish parallel safety.

## 7. Internal organization (proposed)

```text
src/sphinx_filetree/
├── __init__.py       # setup, event wiring, metadata
├── discovery.py      # exclusions, eligible source identities
├── hierarchy.py      # pure deterministic hierarchy plan
├── virtual.py        # virtual index provisioning adapter
└── integration.py    # directive override, node injection, invalidation
tests/
├── unit/
└── integration/
```

Keep Sphinx-version-specific mechanisms at the integration boundary. The pure hierarchy transformation should be testable without importing Sphinx. No database or persistent inventory required; keep only minimum state needed to detect incremental structural changes.

## 8. Validation and acceptance criteria

| ID | Scenario | Expected result |
| --- | --- | --- |
| T-01 | Flat .md or .rst project with no TOCs | One root with naturally ordered direct children. |
| T-02 | Nested directories containing authored indexes | Indexes are parents, not duplicate children; nested hierarchy correct. |
| T-03 | One or multiple nested missing indexes | Virtual pages behave as native documents, including links, navigation and builders; no authored-source changes. |
| T-04 | Existing toctrees with options, nonexistent entries, URLs | Valid directives ignored; no structural effects or stale-entry warnings. |
| T-05 | Underscore files and directories at multiple depths | No independent pages, including descendants. |
| T-06 | Include, figure/image and literalinclude from auxiliary resources | Content renders; dependencies are tracked; no unintended standalone pages. |
| T-07 | Existing excludes/includes, custom source suffixes | Sphinx settings honored; excluded sources not reintroduced. |
| T-08 | Numeric sorting 1, 2, 10; mixed files/folders; tie cases | Deterministic total sibling order. |
| T-09 | Authored parent and virtual parent with nested children | Hidden authored TOC, visible immediate titles on virtual page, global navigation accessible. |
| T-10 | Wrapper documents including one shared fragment | Two structurally distinct documents; one maintained shared source; incremental shared edits update both. |
| T-11 | Add, move, rename, delete documents; add/remove index | Incremental output matches clean build; removed virtual/source pages no longer in nav. Check stale output-file behavior separately. |
| T-12 | Mixed Markdown/reStructuredText | Same hierarchy, cross-references and heading behavior. |
| T-13 | HTML, LaTeX/PDF, EPUB; numbering off/on/depth | Correct tree, order and native output semantics. Verify actual PDF compilation when toolchain available. |
| T-14 | Configured static, extra and template resources | Existing copying and explicit references still work after exclusion contribution. |
| T-15 | Linux and Windows, case and path separators | Same result for a portable tree; no OS links required. |
| T-16 | Other extension emits native TOC nodes | Authority enforced or explicit compatibility diagnostic. |
| T-17 | Fresh and cached build with extension enabled/disabled | No stale author or generated graph state survives configuration changes. |
| T-18 | Missing root, duplicate docnames, excluded index collisions | Clear deterministic diagnostics; no data loss or accidental source replacement. |
| T-19 | Root YAML/RST metadata numbering and orphan metadata; add/remove metadata incrementally | Correct native numbering, orphan leaf still independently published, root/branch diagnostic (proposed), output matches clean build. |
| T-20 | Parallel -j 4 and -j auto, clean/incremental with mixed sources and virtual identity transitions | Same graph, order, numbering and resolved output as serial; no races; native safety flags verified. |
| T-21 | Nested empty or auxiliary-only directories, title capitalization, mixed index suffix conflicts | No empty branches; expected titles; clear diagnostic for conflicts. |

Verify environment relationships directly as well as output navigation and resolved content. Use fixture projects and real Sphinx builds in integration tests. Choose a supported Sphinx/MyST version matrix after the virtual-source spike; no version range claimed yet.

## 9. Remaining implementation gates

The two principal feasibility experiments passed on Linux; see [evidence](04-feasibility/index.md). The latest user decisions are incorporated in DD-11, DD-14 and DD-17–19. The following are unresolved refinements or engineering validation, not a reopening of agreed scope.

| Item | Proposed resolution / gate |
| --- | --- |
| Root selection | Reuse root_doc; missing root error. Define semantics of a nested/custom root name before fixing test cases; reject unsupported ambiguous configurations rather than disconnect documents. |
| Excluded index / collision | Never resurrect or overwrite; report collision with a required virtual identity. |
| Sorting and generated titles | Define total tie-break, filename stem versus full name, prefix/separator handling, title capitalization and case-only collisions. |
| Orphans | Confirm leaf-only policy, metadata parsing (including false/invalid values), scope and incremental invalidation. |
| Numbering | Confirm root-only scope, RST field mapping, value validation and builder differences. |
| Adapter compatibility | Verify lifecycle and extension loading order, direct TOC injection, generated-source extensions, supported Sphinx/MyST versions and parallel builds. |
| Output cleanup | A removed page may remain as a stale HTML file even after native navigation is correct. Define publication cleanup; recommend a clean build for publication meanwhile. |
| Distribution name | Check package availability before publishing. |

Implementation order and the full readiness assessment are in [Continuation](05-continuation.md).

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
