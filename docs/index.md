# sphinx-filetree

**DR;TL:** The file tree is the source of truth for the published Sphinx document hierarchy. Native builders consume generated native TOC nodes; authors need not maintain toctree directives.

## Motivation and scope

Technical authors should organize documentation once, through ordinary files and directories, rather than maintaining redundant publication trees. This is especially valuable for docs-as-code projects (including potential integration into Hermesbaby) and portable Git worktrees on Linux and Windows.

The extension is implemented in `src/` and verified by the automated tests in `tests/`; it has not been released yet. Two targeted experiments proved the central technical mechanisms beforehand. This documentation is built with the extension itself.

## Documentation

- [User guide](01-user-guide.md) — authoring workflow, configuration, migration, and trade-offs.
- [Software requirements](02-software-requirements.md) — normative, testable behavior.
- [Software design](03-software-design.md) — architecture, decisions, ADRs, Sphinx integration, risks, project infrastructure and release flow.
- [Software test specification](04-software-test-specification.md) — verification scenarios and traces to requirements.
- [Technical feasibility](05-feasibility/index.md) — experiment reports, code, test runners, and actual PDFs.
- [Continuation](06-continuation.md) — status and remaining gates before the first release.
- [Contributor's guide](07-contributor-guide.md) — development setup, tests, conventions and release procedure.

![Native Sphinx versus sphinx-filetree](_figures/tree-derivation.svg)

The two paths converge at Sphinx's native TOC nodes and collectors; ordinary content parsing is unchanged.

## Item identifiers

All item definitions use a leading `^` immediately before the identifier. A reference uses the same identifier without the prefix. This applies to every item family, including requirements (REQ), design decisions (DD), architectural decision records (ADR), risks (RSK), and test specifications (TST). Define each item exactly once; write each referenced identifier in full, rather than abbreviating families or ranges.

## Repository organization

All project documentation lives directly in `docs/`. Experiment code is evidence under `docs/05-feasibility/_listings/`; it is not production code. The implementation is in `src/`, the automated tests are in `tests/`, and the version and release tool is in `tools/`. Code and tests refer to the item identifiers of this documentation. No separate notebook directory is needed.

This baseline was consolidated on 2026-12-25 from the design conversation and its original artifact files; see the [continuation and provenance notes](06-continuation.md).
