# sphinx-filetree — Virtual index feasibility experiment

Date: 2026-12-25  
Status: Successful prototype, not production implementation

## Question

Can Sphinx build a native document for a directory that has no authored index file, without writing any files into the authored source tree?

## Result

Yes, for Sphinx 9.1.1 with MyST 5.2.1, Python 3.12 and Linux. A generated source file outside the source tree, paired with a custom Sphinx Project adapter, participates in the normal parsing, doctree storage, TOC collection, numbering, cross-reference resolution and builder lifecycle.

The prototype does not implement the complete extension. Its sole purpose is to validate the virtual-document mechanism. The generated index is virtual from the author's perspective, but has a real backing file in the build cache.

## Implementation mechanism

1. On builder-inited, replace the application's and environment's Project object with a subclass of the native Project.
2. Delegate discover() to Sphinx to discover ordinary source documents.
3. For each directory that lacks an index, provision a small Markdown or reStructuredText source file under the doctree cache (not under the authored directory), and add its logical docname to the project.
4. Implement doc2path() and path2doc() so the virtual document participates in normal source loading while retaining its logical document name.
5. On env-get-outdated, compare ordered child membership and whether a document is virtual or authored; invalidate modified parents and identity transitions.
6. On doctree-read with priority 400, insert native addnodes.toctree nodes before the normal TOC collector.
7. Let the native builders and collectors do the remaining work.

An authored index takes precedence over a previously generated one. The prototype does not modify native Sphinx code, but replacing app.project and env.project is an integration technique rather than an explicitly documented extension-registration API. This is the principal compatibility risk.

## Example

```text
source/
├── index.md
└── architecture/
    ├── context.md
    └── components/
        └── hardware.rst

build/html-cache/
└── filetree-virtual/
    └── architecture/
        ├── index.rst
        └── components/
            └── index.rst
```

The native Sphinx environment sees five docnames:

```text
index
architecture/index
architecture/context
architecture/components/index
architecture/components/hardware
```

It produces the following relationships (the spike uses lexical ordering, not the production natural-sort convention):

```text
index
└── architecture/index
    ├── architecture/components/index
    │   └── architecture/components/hardware
    └── architecture/context
```

The logical path and the physical generated-source path are different. The relative path reported for a virtual docname is its logical path, needed for HTML source-copy naming. The absolute path points to an existing generated source file. Consumers that assume all source paths must physically live beneath srcdir need compatibility testing.

## Test results

All Sphinx builder invocations used -W (warnings are errors). The test script checks actual environment relationships and output content, not just build return codes. A SHA-256 snapshot of the authored source files is compared before and after each build.

| Test | Result |
| --- | --- |
| Clean HTML build, mixed Markdown and reStructuredText | PASS |
| Nested virtual indexes | PASS |
| Native TOC graph and doc-role cross-reference | PASS |
| Native hierarchical numbering | PASS |
| Generated HTML source-copy link/file | PASS |
| Source content and path snapshot unchanged | PASS |
| No-op incremental build: 0 added, 0 changed, 0 removed | PASS |
| Add child to previously generated virtual parent | PASS |
| Replace virtual index with authored index | PASS |
| Delete authored index; restore virtual index | PASS |
| Remove nested branch: native graph and navigation updated | PASS; stale HTML output remains on disk |
| LaTeX output, consolidated content in expected order | PASS |
| EPUB output contains nested virtual documents | PASS |
| Markdown-only project; generated Markdown indexes | PASS |
| Actual PDF compilation using TinyTeX and content check | PASS |

## Limitations and recommendation

- Test on Linux and Sphinx 9.1.1 only; Windows and other Sphinx versions, parallel builds, custom root names, underscore exclusions, explicit index collisions, and generated-source interactions are not tested here.
- The prototype does not implement full natural filename sorting, orphan semantics, custom exclusion safety, or cleanup of obsolete cache backing files and previously emitted HTML pages.
- A virtual landing page is provided as a real source in the build directory, rather than a purely in-memory object. No generated sources are written into the authored source tree.
- The native project adapter technique avoids copying the entire source tree or using symbolic links, but is version-sensitive.
- A stale output page can remain in the output directory following a deletion, even though no native navigation relationship points to it. Decide on a cleanup policy for publication builds.
- The possible application-level replacement of Project should be isolated behind a small adapter. Test supported Sphinx versions and third-party extension interoperability before declaring compatibility.

## Reproduce


Place filetree_virtual_index_spike.py and test_filetree_virtual_index_spike.py in the same directory.

```sh
python -m pip install 'sphinx==9.1.1' 'myst-parser==5.2.1'
python test_filetree_virtual_index_spike.py
```

The runner creates a temporary fixture project and build directories. It does not write into an existing Sphinx project.

## PDF compilation

Initial system TeX Live failed because the pdflatex.fmt format file was absent. The Sphinx LaTeX builder itself succeeded.

Installed the official TinyTeX Linux x86_64 bundle v2026.12.04 (TeX Live 2026) in $HOME/.TinyTeX without replacing the system TeX Live installation. Updated tlmgr and installed the missing packages cmap, capt-of, fncychap, hypcap, tabulary and txfonts. Other requested dependencies were already present.

With TinyTeX on PATH, the retry succeeded:

```sh
export PATH="$HOME/.TinyTeX/bin/x86_64-linux:$PATH"
latexmk -g -pdf -interaction=nonstopmode -halt-on-error filetreespike.tex
```

The output was a valid seven-page PDF (92,685 bytes). PDF text extraction confirmed the generated Architecture chapter, the Components virtual subsection, nested Hardware content, Context, Deployment, native section numbering, and the root's reference to Architecture. The PDF's default table of contents depth does not list Hardware, although the numbered heading and its content are present.

Nonfatal TeX warnings remained for optional pict2e and ellipse packages (rounded/elliptical boxes) and a longtable/hyperref compatibility warning. They did not prevent successful compilation; the fixture does not use rounded boxes.

The installed environment is a temporary experiment environment, not a deployment to a user device. To reproduce elsewhere, TinyTeX's official installation procedure and the appropriate Sphinx package set are needed.

## Preserved artifacts

- [Exact experiment extension](_listings/filetree_virtual_index_spike.py)
- [Exact test runner](_listings/test_filetree_virtual_index_spike.py)
- [Actual generated PDF](_attachments/sphinx-filetree-virtual-index-spike.pdf)
