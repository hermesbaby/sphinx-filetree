# Software requirements

**DR;TL:** A Sphinx project using sphinx-filetree shall publish a deterministic filesystem-derived hierarchy, while retaining native document processing, resource access and builder behavior.

Status: pre-implementation baseline, 2026-12-25. Requirements are normative except where explicitly marked provisional. Design decisions (DD) and acceptance tests (T) are defined in the [software design](03-software-design.md).

| ID | Requirement | Verification |
| --- | --- | --- |
| REQ-001 | Derive the structural membership, single parent and sibling order solely from eligible source paths and documented metadata; authored toctrees shall not influence it. | T-01, T-02, T-04, T-08 |
| REQ-002 | Reuse native source discovery, supported source suffixes, include/exclude settings and root_doc; require no extension-specific configuration. | T-07, T-12, T-18 |
| REQ-003 | Every navigable document except the root shall have exactly one parent, be reachable from the root, and participate in an acyclic tree. | T-01–03 |
| REQ-004 | Use the authored index as the directory's landing page. Generate a native virtual index when a populated directory has none; never write generated files into the authored source tree. No branch for an empty directory or directory with only auxiliary material. | T-02, T-03, T-21 |
| REQ-005 | Use authored document titles unchanged. Derive virtual titles from directory names without leading ordering prefixes, humanize separators and capitalize words. | T-03, T-21 |
| REQ-006 | Sort files and folders together naturally (numeric components as numbers), deterministically across platforms. | T-08, T-15 |
| REQ-007 | Exclude any source with a leading underscore in any path component from independent source discovery without globally changing exclusion patterns or suppressing native explicit resource access and configured assets. | T-05–07, T-14 |
| REQ-008 | Accept valid native toctree syntax in supported parsers, but disregard all content and options, including external entries and numbering. Invalid syntax may still be diagnosed natively. | T-04, T-12 |
| REQ-009 | Generate native hidden TOC nodes for authored parents and visible child-title TOCs for virtual parents; preserve full global navigation and native theme control. Authored content precedes consolidated child documents. | T-09, T-13 |
| REQ-010 | Preserve ordinary markup, in-file headings, links, cross-references, includes, figures, images, literalincludes and downloads. Support portable wrapper files for reused content, with native include dependency tracking. | T-06, T-10, T-12 |
| REQ-011 | Provide numbering through YAML document frontmatter using native numbering, not numeric filename prefixes or authored TOC options. Root-only scope, equivalent RST field, and Boolean/positive-depth validation are proposed refinements. | T-13, T-19 |
| REQ-012 | Recognize native orphan metadata, including MyST YAML frontmatter, as opt-out from navigation while retaining independent document processing. Leaf-only scope and root/branch diagnostic are proposed refinements. | T-19 |
| REQ-013 | Raise clear diagnostics for missing configured root and conflicting index files; do not overwrite or resurrect an excluded index. | T-18, T-21 |
| REQ-014 | Support mixed MyST Markdown and reStructuredText and native HTML, LaTeX/PDF and EPUB builders without separate structural renderer. | T-03, T-12, T-13 |
| REQ-015 | Rebuild affected parents and dependents after additions, moves, renames, deletions, metadata edits, and authored/virtual identity transitions; no-op builds shall avoid needless rereads. Clean and incremental builds shall yield equivalent native relationships and navigation. | T-10, T-11, T-17, T-19 |
| REQ-016 | Preserve authored files; require neither hard nor symbolic links; support portable trees on Linux and Windows. | T-03, T-15 |
| REQ-017 | Support native parallel read and write operation from the first release, with serial/parallel semantic equivalence and no races in extension state or generated sources. | T-20 |
| REQ-018 | Enforce authority over structural TOC nodes, or clearly diagnose incompatible extensions rather than silently produce an incorrect hierarchy. | T-16, T-17 |

## Out of scope

A separately configurable publication hierarchy, independent navigation title aliases, multiple structural parents, hand-curated structural TOC subsets, external TOC entries, and arbitrary interleaving of separate child documents with in-file sections. The [user guide](01-user-guide.md) explains the alternatives. No custom renderer or separate persisted navigation database is intended.

## Acceptance

Production acceptance requires the full design test matrix, not merely the successful spike executions. Parallel safety, operating-system portability, version compatibility and metadata-driven incremental invalidation remain unverified. A clean deployment build is recommended until the stale-output cleanup policy is resolved.
