# Software test specification

**DR;TL:** Verify the software requirements using deterministic fixture projects and real Sphinx builds. Each test specifies its scenario, expected result and the requirements it verifies.

Status: all test cases are automated in `tests/`. Each test function names the test cases and requirements it covers in its docstring. They pass on Linux and Windows in CI. The feasibility experiments do not establish production acceptance.

## Test cases

A leading `^` marks a test definition. The **Verifies** column references requirement identifiers defined in the [software requirements](02-software-requirements.md), without their definition prefix `^`. Traceability is maintained only here, from tests to requirements.

| ID | Scenario | Expected result | Verifies |
| --- | --- | --- | --- |
| ^TST-01 | Flat .md or .rst project with no TOCs | One root with naturally ordered direct children. | REQ-001, REQ-003 |
| ^TST-02 | Nested directories containing authored indexes | Indexes are parents, not duplicate children; nested hierarchy correct. | REQ-001, REQ-003, REQ-004 |
| ^TST-03 | One or multiple nested missing indexes | Virtual pages behave as native documents, including links, navigation and builders; no authored-source changes. | REQ-003, REQ-004, REQ-005, REQ-014, REQ-016 |
| ^TST-04 | Existing toctrees with options, nonexistent entries, URLs | Valid directives ignored; no structural effects or stale-entry warnings. | REQ-001, REQ-008 |
| ^TST-05 | Underscore files and directories at multiple depths | No independent pages, including descendants. | REQ-007 |
| ^TST-06 | Include, figure/image and literalinclude from auxiliary resources | Content renders; dependencies are tracked; no unintended standalone pages. | REQ-007, REQ-010 |
| ^TST-07 | Existing excludes/includes, custom source suffixes | Sphinx settings honored; excluded sources not reintroduced. | REQ-002, REQ-007 |
| ^TST-08 | Natural sorting 1, 2, 10; mixed files/folders; numeric ties 01/1; case-folded ordering; equal file/directory stems | Deterministic total sibling order per design examples; portable collision diagnostic. | REQ-001, REQ-006 |
| ^TST-09 | Authored parent and virtual parent with nested children | Hidden authored TOC, visible immediate titles on virtual page, global navigation accessible. | REQ-009 |
| ^TST-10 | Wrapper documents including one shared fragment | Two structurally distinct documents; one maintained shared source; incremental shared edits update both. | REQ-010, REQ-015 |
| ^TST-11 | Add, move, rename, delete documents; add/remove index | Incremental output matches clean build; removed virtual/source pages no longer in nav. Check stale output-file behavior separately. | REQ-015 |
| ^TST-12 | Mixed Markdown/reStructuredText | Same hierarchy, cross-references and heading behavior. | REQ-002, REQ-008, REQ-010, REQ-014 |
| ^TST-13 | HTML, LaTeX/PDF, EPUB; numbering off/on/depth | Correct tree, order and native output semantics. Verify actual PDF compilation when toolchain available. | REQ-009, REQ-011, REQ-014 |
| ^TST-14 | Configured static, extra and template resources | Existing copying and explicit references still work after exclusion contribution. | REQ-007 |
| ^TST-15 | Linux and Windows, case and path separators | Same result for a portable tree; no OS links required. | REQ-006, REQ-016 |
| ^TST-16 | Other extension emits native TOC nodes | Authority enforced or explicit compatibility diagnostic. | REQ-018 |
| ^TST-17 | Fresh and cached build with extension enabled/disabled | No stale author or generated graph state survives configuration changes. | REQ-015, REQ-018 |
| ^TST-18 | Missing root, custom root filename manual, nested root, duplicate docnames, excluded index collisions | Custom root at source root works; ordinary root-level index child; missing/nested/ambiguous/excluded or conflicting root diagnosed; no data loss or accidental replacement. | REQ-002, REQ-013 |
| ^TST-19 | Root and subtree YAML/RST numbering, independent branches, overlap, false and depth; orphan metadata with leaf/index/root, reserved identity collisions and incremental metadata changes | Independent numbering starts at 1 below each origin; inherited numbering retained, overlap warned and ignored, native depth honored. Orphan leaf and authored orphan index remain independently built, substitute directory/_filetree_index serves navigable descendants, no replacement without descendants, root/reserved collision diagnostic, metadata toggles match clean build. | REQ-011, REQ-012, REQ-015 |
| ^TST-20 | Parallel -j 4 and -j auto, clean/incremental with mixed sources and virtual identity transitions | Same graph, order, numbering and resolved output as serial; no races; native safety flags verified. | REQ-017 |
| ^TST-21 | Nested empty or auxiliary-only directories, title capitalization, mixed index suffix conflicts | No empty branches; titles match all design edge cases including digit-integral words, uppercase acronyms and repeated separators; authored titles unchanged; clear diagnostic for conflicts. | REQ-004, REQ-005, REQ-013 |

### Metadata edge cases (TST-19)

| Scenario | Expected result |
| --- | --- |
| Root initiates numbering; child also declares true or depth | Inherit root numbering; warn and ignore child declaration. |
| Two sibling authored landing pages independently initiate numbering | Each sequence starts at 1 beneath its own landing page. |
| Root initiates depth 2, descendant below depth limit declares new numbering | Overlap warning; no new sequence. |
| Descendant declares false beneath numbering origin | Inherited native numbering is unchanged. |
| Invalid numbering metadata (e.g. negative integer or nonnumeric string) | Warning; no new numbering origin. |
| architecture/index is orphaned; architecture/context remains | The authored index remains independently built; architecture/_filetree_index is the navigable parent of architecture/context. |
| Orphaned index with no navigable descendants | No virtual substitute and no empty branch. |
| Authored source occupies reserved replacement identity | Clear collision diagnostic; no overwrite. |
| Configured root marked orphan | Clear error; no virtual root. |
| Toggle numbering/orphan metadata in a cached build | Correct numbering and old/new parent relations; semantic equivalence with clean build. |

## Verification approach

Verify environment relationships directly as well as output navigation and resolved content. Use fixture projects and real Sphinx builds in integration tests. When the implementation scope is selected, CI runs the unit/integration and packaging tests on Linux and Windows with this version matrix (traceability is checked once in a separate locked Linux job):

| Python | Sphinx | MyST-Parser |
| --- | --- | --- |
| 3.11 | 8.1 | 4 |
| 3.12 | 8.2 | 5.0 |
| 3.12 | 9.0 | 5.2 |
| 3.12 | 9.1 | 5.2 |
| 3.13 | 9.2 | 5.2 |

Run all tests locally with `uv run pytest`. CI runs the traceability test in its own job and excludes it from repeated implementation jobs. The actual PDF check remains mandatory in the locked implementation job. Documentation is built independently with warnings treated as errors.

The [selective CI policy](03-software-design.md#73-selective-continuous-integration) determines which scopes must run on a pull request or push to main. `tests/unit/test_ci_scope.py` verifies path classification, mixed changes, renames, deletions, empty diffs and conservative fallback for unavailable or non-ancestor baselines. Every release and manual full run must execute every scope. The required `CI result` check must fail on failed detection, a failed/cancelled selected job or an unexpected skip.

The PDF test needs `latexmk`, `pdflatex` and `pdftotext`; without them it is skipped, unless `FILETREE_REQUIRE_PDF` is set as in CI. Sphinx reads serially on Windows, so the parallel tests run on Linux only.

See the [technical feasibility experiments](05-feasibility/index.md) for existing evidence and the [software design](03-software-design.md) for architectural context. The automated tests are under `tests/unit/` and `tests/integration/`.

All listed requirements need verification before production acceptance. The links describe verification coverage; the CI runs document successful test execution.
