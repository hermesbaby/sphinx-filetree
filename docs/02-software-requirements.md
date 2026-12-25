# Software requirements

**DR;TL:** A Sphinx project using sphinx-filetree shall publish a deterministic filesystem-derived hierarchy, while retaining native document processing, resource access and builder behavior.

Status: implemented, 2026-12-25; not yet released. Requirements are normative except where explicitly marked provisional. Design decisions (DD) are defined in the [software design](03-software-design.md). Verification scenarios and their traceability to requirements are defined in the [software test specification](04-software-test-specification.md). A leading `^` marks a requirement definition; references use the identifier without that prefix.

| ID | Requirement |
| --- | --- |
| ^REQ-001 | Derive the structural membership, single parent and sibling order solely from eligible source paths and documented metadata; authored toctrees shall not influence it. |
| ^REQ-002 | Reuse native source discovery, supported source suffixes, include/exclude settings and root_doc; support authored custom root filenames directly in the source directory, reject nested root docnames in v0.1, and require no extension-specific configuration. |
| ^REQ-003 | Every navigable document except the root shall have exactly one parent, be reachable from the root, and participate in an acyclic tree. |
| ^REQ-004 | Use the authored index as the directory's landing page. Generate a native virtual index when a populated directory has none; never write generated files into the authored source tree. No branch for an empty directory or directory with only auxiliary material. |
| ^REQ-005 | Use authored document titles unchanged. Derive virtual titles from directory names without leading ordering prefixes, humanize separators and capitalize words. |
| ^REQ-006 | Sort files and folders together naturally (numeric components as numbers), deterministically across platforms. |
| ^REQ-007 | Exclude any source with a leading underscore in any path component from independent source discovery without globally changing exclusion patterns or suppressing native explicit resource access and configured assets. |
| ^REQ-008 | Accept valid native toctree syntax in supported parsers, but disregard all content and options, including external entries and numbering. Invalid syntax may still be diagnosed natively. |
| ^REQ-009 | Generate native hidden TOC nodes for authored parents and visible child-title TOCs for virtual parents; preserve full global navigation and native theme control. Authored content precedes consolidated child documents. |
| ^REQ-010 | Preserve ordinary markup, in-file headings, links, cross-references, includes, figures, images, literalincludes and downloads. Support portable wrapper files for reused content, with native include dependency tracking. |
| ^REQ-011 | Provide numbering through YAML document frontmatter using native numbering, not numeric filename prefixes or authored TOC options. Allow any authored navigable parent to initiate numbering on its generated TOC when not under an already numbered ancestor; disjoint branches number independently. Warn and ignore overlapping declarations. Omitted or false metadata shall not cancel inherited numbering. Support Boolean or positive-integer depth values and equivalent RST document metadata; warn and ignore invalid numbering values. |
| ^REQ-012 | Recognize native orphan metadata, including MyST YAML frontmatter, as opt-out from navigation while retaining independent document processing. An orphaned directory index shall retain its independent docname; when navigable descendants remain, generate a virtual landing page with reserved logical docname directory/_filetree_index. If no navigable descendants remain, omit the branch. Reject orphaned root and reserved-identity collisions. Rebuild affected relationships when metadata changes. |
| ^REQ-013 | Raise clear diagnostics for missing configured root and conflicting index files; do not overwrite or resurrect an excluded index. |
| ^REQ-014 | Support mixed MyST Markdown and reStructuredText and native HTML, LaTeX/PDF and EPUB builders without separate structural renderer. |
| ^REQ-015 | Rebuild affected parents and dependents after additions, moves, renames, deletions, metadata edits, and authored/virtual identity transitions; no-op builds shall avoid needless rereads. Clean and incremental builds shall yield equivalent native relationships and navigation. |
| ^REQ-016 | Preserve authored files; require neither hard nor symbolic links; support portable trees on Linux and Windows. |
| ^REQ-017 | Support native parallel read and write operation from the first release, with serial/parallel semantic equivalence and no races in extension state or generated sources. |
| ^REQ-018 | Enforce authority over structural TOC nodes, or clearly diagnose incompatible extensions rather than silently produce an incorrect hierarchy. |

## Out of scope

A separately configurable publication hierarchy, independent navigation title aliases, multiple structural parents, hand-curated structural TOC subsets, external TOC entries, and arbitrary interleaving of separate child documents with in-file sections. The [user guide](01-user-guide.md) explains the alternatives. No custom renderer or separate persisted navigation database is intended.

## Acceptance

Production acceptance requires the full [software test specification](04-software-test-specification.md), not merely the successful spike executions. The automated tests pass on Linux, including parallel safety, version compatibility and metadata-driven incremental invalidation. Verification on Windows is set up in CI and remains open until its first successful run. Publish from a clean output directory, because output files of removed sources stay on disk.
