# Software test specification

**DR;TL:** Verify the software requirements using deterministic fixture projects and real Sphinx builds. Each test specifies its scenario, expected result and the requirements it verifies.

Status: planned verification scenarios, not implemented automated tests. The successful feasibility experiments do not establish production acceptance.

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
| ^TST-19 | Root YAML/RST metadata numbering and orphan metadata; add/remove metadata incrementally | Correct native numbering, orphan leaf independently published, root diagnostic and orphaned landing substitute with distinct reserved logical identity (proposed, scope pending), no disconnected children, output matches clean build. Also verify numbering scope, overlapping numbering and depth according to the final metadata policy. | REQ-011, REQ-012, REQ-015 |
| ^TST-20 | Parallel -j 4 and -j auto, clean/incremental with mixed sources and virtual identity transitions | Same graph, order, numbering and resolved output as serial; no races; native safety flags verified. | REQ-017 |
| ^TST-21 | Nested empty or auxiliary-only directories, title capitalization, mixed index suffix conflicts | No empty branches; titles match all design edge cases including digit-integral words, uppercase acronyms and repeated separators; authored titles unchanged; clear diagnostic for conflicts. | REQ-004, REQ-005, REQ-013 |

## Verification approach

Verify environment relationships directly as well as output navigation and resolved content. Use fixture projects and real Sphinx builds in integration tests. Choose a supported Sphinx/MyST version matrix after the virtual-source spike; no version range claimed yet.

See the [technical feasibility experiments](05-feasibility/index.md) for existing evidence and the [software design](03-software-design.md) for architectural context. Future automated test implementations belong under `tests/`.

All listed requirements need verification before production acceptance. The links describe intended verification coverage; they do not represent successful test execution.
