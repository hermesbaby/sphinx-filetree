# Continuation

**DR;TL:** The extension is implemented and all test cases are automated and pass on Linux and Windows. Only the PyPI and GitHub release setup remains before the first release.

## Decision and evidence status

- Agreed filesystem authority, ignored toctrees, native Sphinx rendering, virtual indexes, natural order, wrappers instead of filesystem links, recursive underscore exclusion, and noninvasive authored source handling.
- Latest approvals: independent non-overlapping numbered subtrees using YAML/RST metadata, orphaned authored index replacement with directory/_filetree_index, and release tags `vYYYY.MM.DD.i` with a global counter, from which setuptools-scm derives the version. Previously approved capitalization, custom root scope, missing root error, empty directories, index conflicts and parallel reads/writes remain binding.
- Verified evidence: [virtual indexes](05-feasibility/01-virtual-index.md) and [underscore exclusions](05-feasibility/02-underscore-exclusions.md), including real PDF compilation and clean combined HTML check.
- Rejected: requiring authors to create every index, generating files in the authored source tree, hard/symbolic links for shared content, HTML-only navigation, a second persisted TOC infrastructure, and a global underscore exclude_patterns contribution. The latter was empirically rejected because it omitted configured static and extra assets silently.
- Superseded: the optional conf.py filetree_numbered setting; use document frontmatter. No serial-first release: parallel is a release requirement.

## Implementation status

- The package in `src/sphinx_filetree/` realizes the requirements; code and tests refer to the item identifiers.
- The implementation refined the design in these points: semantics of false and invalid orphan values, the EPUB navigation scope, resetting cached section numbers, and rewriting all pages when the navigation changes. See the [design](03-software-design.md#63-lifecycle-and-invalidation).
- Two of them were defects that the feasibility experiments had not revealed: hidden TOCs were missing in the EPUB navigation, and disabled or limited numbering left old numbers in sidebars after incremental builds.
- Verified on Linux and Windows with the version matrix of the [test specification](04-software-test-specification.md), including PDF compilation and parallel builds.

## Remaining before the first release

- [ ] **PyPI:** Add a pending Trusted Publisher with these values:

  | Field | Value |
  | --- | --- |
  | PyPI project name | `sphinx-filetree` |
  | Owner | `basejumpa` |
  | Repository name | `sphinx-filetree` |
  | Workflow name | `release.yml` |
  | Environment name | `pypi` |

- [ ] **GitHub environment:** Create the environment `pypi`, preferably with a required reviewer. Its name must match the publisher on PyPI.
- [ ] **GitHub branch protection:** Add a branch ruleset for `main` that requires a pull request and the passing aggregate check `CI result` (not the individual conditional jobs), and blocks force pushes and deletion. Require no approvals while there is only one maintainer, because GitHub does not accept the approval of the author. Allow only merge commits as the merge method.
- [ ] **GitHub tag protection:** Add a tag ruleset for `v*` that prevents updates and deletions.
- [ ] **First release:** Create and push the first tag as described in the [contributor's guide](07-contributor-guide.md#7-release).
- [ ] **Check the result:** Install the package from PyPI in a new environment and build a small project. The upload is the only step of the release workflow that has not been rehearsed.

## After the first release

- [ ] Replace the statements "not yet released" in `README.md`, `docs/index.md`, the [user guide](01-user-guide.md) and the [requirements](02-software-requirements.md), and give `pip install sphinx-filetree` as the installation command.
- [ ] Delete the merged `feature/*` branches from the time before the pull-request workflow.
- [ ] Remove the completed items from this page.
- [ ] Decide on the integration into Hermesbaby.

## Provenance and synchronization coverage

The source conversation and its original files were consolidated directly into docs/, adapting the notebook-sync skill from [basejumpa-notes](https://github.com/basejumpa/basejumpa-notes/tree/main/docs/engineering-notebook-sync/_attachments/skills/notebook-sync). The skill itself was not changed. The previous guide/design were updated rather than duplicated. Experimental reports, four original extension/runner files, two original PDFs, combined adapter, fixture and log are preserved. The [partial conversation archive](https://github.com/basejumpa/sphinx-filetree/blob/main/docs/_ai_interactions/2026-12-25-sphinx-filetree-partial.md) preserves the available verbatim user turns; an exact full assistant transcript export was not available at synchronization time. No assistant messages or tool outputs were reconstructed as verbatim conversation.

| Source subject | Canonical destination |
| --- | --- |
| Initial motivation and author workflow; directive options, flexibility and migration | [User guide](01-user-guide.md), [design](03-software-design.md) |
| Filesystem-level wrapper reuse, cross-platform constraints | [User guide](01-user-guide.md#8-reuse-shared-content-via-wrapper-documents), REQ-010, REQ-016 |
| Native exclusion configuration, append/extend vs scoped discovery, explicit resource behavior | [Underscore experiment](05-feasibility/02-underscore-exclusions.md), REQ-007 |
| Doctree vs TOC tree, directive override, native derivation and hierarchy | [Design](03-software-design.md#2-terminology-and-conceptual-model), REQ-001, REQ-008, REQ-009 |
| Virtual indexes, code, tests, TinyTeX retry, actual PDF | [Virtual experiment](05-feasibility/01-virtual-index.md) |
| Scoped exclusion experiment, code, tests, actual PDF and adapter composition | [Underscore experiment](05-feasibility/02-underscore-exclusions.md) |
| Final user decisions and remaining risks | Requirements, design DD-11, DD-14, DD-17, DD-18, DD-19, DD-20, DD-21 and this continuation |
| Verification scenarios and requirement traces | [Software test specification](04-software-test-specification.md) |
| ADR distinction, explicit risks, infrastructure, uv and ChronVer release policy | [Software design](03-software-design.md) |
| Repository adaptation | [Index](index.md), direct docs/ layout |

Exact prior assistant illustrations not separately available as editable source are represented by the consolidated examples, trade-off tables and a new architecture diagram. The preserved experiment results were obtained earlier in this chat; synchronization does not constitute a new execution of the spikes.
