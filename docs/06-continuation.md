# Continuation

**DR;TL:** Ready to start implementation. The central architecture is feasible, but the first release is not accepted until the requirements and full verification matrix pass, including parallel builds.

## Decision and evidence status

- Agreed filesystem authority, ignored toctrees, native Sphinx rendering, virtual indexes, natural order, wrappers instead of filesystem links, recursive underscore exclusion, and noninvasive authored source handling.
- Latest approvals: independent non-overlapping numbered subtrees using YAML/RST metadata, orphaned authored index replacement with directory/_filetree_index, and global tag-derived ChronVer counter with deterministic PEP 440 mapping. Previously approved capitalization, custom root scope, missing root error, empty directories, index conflicts and parallel reads/writes remain binding.
- Verified evidence: [virtual indexes](05-feasibility/01-virtual-index.md) and [underscore exclusions](05-feasibility/02-underscore-exclusions.md), including real PDF compilation and clean combined HTML check.
- Rejected: requiring authors to create every index, generating files in the authored source tree, hard/symbolic links for shared content, HTML-only navigation, a second persisted TOC infrastructure, and a global underscore exclude_patterns contribution. The latter was empirically rejected because it omitted configured static and extra assets silently.
- Superseded: the optional conf.py filetree_numbered setting; use document frontmatter. No serial-first release: parallel is a release requirement.

## Next implementation sequence

1. Set up uv project, packaging, lockfile, supported-version policy, CI, tag-derived ChronVer release workflow and fixtures in src/ and tests/ per [design infrastructure](03-software-design.md#71-project-infrastructure-and-technology). Preserve experimental scripts as evidence, not as production modules.
2. Implement the pure deterministic hierarchy planner, title and sort rules, collision/root diagnostics, and metadata interface; test invariants and edge cases before connecting to Sphinx.
3. Build the combined source-discovery / virtual-source integration adapter. Preserve native exclusions, sources and assets; validate parser selection and metadata prepass.
4. Implement ignored directives and native TOC injection, compatibility diagnostics, metadata-driven numbering and orphans.
5. Implement incremental invalidation, environment cache schema, main-process planning, and parallel lifecycle; design for parallel from step 1, not as a later retrofit.
6. Verify against the full [acceptance matrix](04-software-test-specification.md). Test Linux and Windows, supported versions, clean/incremental and serial/parallel, HTML/EPUB/actual PDF. Check source snapshots and native TOC relationships.
7. Document supported versions, native builder differences, interoperability and stale-output cleanup policy before release.

## Open refinements (not yet user-approved in detail)

The custom-root scope, natural ordering/title edge cases, independent non-overlapping numbered subtrees, orphaned index substitute with reserved identity, and tag-derived global ChronVer counter/PEP 440 mapping are agreed and specified. Implementation verification remains for parser validation (including invalid/false orphan values), native numbering depths, metadata invalidation, reserved-identity collisions, parallelism and package-version derivation. Use UTC as the release-tag calendar-date default. Establish supported versions, license, package-name availability and third-party compatibility policy. No claims of release compatibility or parallel safety are justified by existing spikes. The design contains five ADRs, explicit risk records, project infrastructure and release flow.

## Provenance and synchronization coverage

The source conversation and its original files were consolidated directly into docs/, adapting the notebook-sync skill from [basejumpa-notes](https://github.com/basejumpa/basejumpa-notes/tree/main/docs/engineering-notebook-sync/_attachments/skills/notebook-sync). The skill itself was not changed. The previous guide/design were updated rather than duplicated. Experimental reports, four original extension/runner files, two original PDFs, combined adapter, fixture and log are preserved. The [partial conversation archive](_ai_interactions/2026-12-25-sphinx-filetree-partial.md) preserves the available verbatim user turns; an exact full assistant transcript export was not available at synchronization time. No assistant messages or tool outputs were reconstructed as verbatim conversation.

| Source subject | Canonical destination |
| --- | --- |
| Initial motivation and author workflow; directive options, flexibility and migration | [User guide](01-user-guide.md), [design](03-software-design.md) |
| Filesystem-level wrapper reuse, cross-platform constraints | [User guide](01-user-guide.md#8-reuse-shared-content-via-wrapper-documents), REQ-010, REQ-016 |
| Native exclusion configuration, append/extend vs scoped discovery, explicit resource behavior | [Underscore experiment](05-feasibility/02-underscore-exclusions.md), REQ-007 |
| Doctree vs TOC tree, directive override, native derivation and hierarchy | [Design](03-software-design.md#2-terminology-and-conceptual-model), REQ-001, REQ-008, REQ-009 |
| Virtual indexes, code, tests, TinyTeX retry, actual PDF | [Virtual experiment](05-feasibility/01-virtual-index.md) |
| Scoped exclusion experiment, code, tests, actual PDF and adapter composition | [Underscore experiment](05-feasibility/02-underscore-exclusions.md) |
| Final user decisions, implementation readiness and remaining risks | Requirements, design DD-11, DD-14, DD-17, DD-18, DD-19, DD-20, DD-21 and this continuation |
| Verification scenarios and requirement traces | [Software test specification](04-software-test-specification.md) |
| ADR distinction, explicit risks, infrastructure, uv and ChronVer release policy | [Software design](03-software-design.md) |
| Repository adaptation | [Index](index.md), direct docs/ layout |

Exact prior assistant illustrations not separately available as editable source are represented by the consolidated examples, trade-off tables and a new architecture diagram. The preserved experiment results were obtained earlier in this chat; synchronization does not constitute a new execution of the spikes.
