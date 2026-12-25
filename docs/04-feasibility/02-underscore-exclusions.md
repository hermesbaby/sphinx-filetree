# sphinx-filetree — Underscore exclusions feasibility experiment

Date: 2026-12-25  
Status: Successful feasibility experiment; recommended integration change

## 1. Question

Can we recursively exclude files and directories beginning with an underscore from independent source document discovery while retaining normal Sphinx access to auxiliary resources, including included Markdown and reStructuredText content, figures, images, downloads, snippets, static assets, extra files and templates?

The user-facing convention is already agreed. This spike examines the implementation strategy, not the convention itself.

## 2. Result

Yes. However, the proposed global modification of Sphinx's exclude_patterns is too broad. It silently excludes underscore-prefixed files and directories inside configured HTML static and extra asset directories. A source-discovery-scoped implementation preserves the intended behavior without this side effect.

**Recommendation:** Apply the wildcard patterns exclusively when invoking the native Project.discover() mechanism. Leave config.exclude_patterns unchanged. Combine this with the Project adapter already demonstrated by the virtual-index spike.

## 3. Experiment environment

- Linux x86_64
- Python 3.12.16
- Sphinx 9.1.1
- MyST-Parser 5.2.1
- Docutils 0.22.4
- HTML theme: Alabaster
- TinyTeX / TeX Live 2026 for actual PDF compilation

All Sphinx builder invocations used -W, treating warnings as errors. Each build compared a SHA-256 snapshot of the authored source files before and after the operation. Neither approach modified the authored sources.

## 4. Candidate implementations

### A — Global configuration contribution

```python
def configure_exclusions(app, config):
    config.exclude_patterns = list(config.exclude_patterns)
    config.exclude_patterns.extend(["_*", "**/_*"])

def setup(app):
    app.connect("config-inited", configure_exclusions)
```

This appends patterns rather than replacing those provided by the author. However, Sphinx's HTML asset copying also consults this configuration value.

### B — Scope the contribution to source discovery

```python
from sphinx.project import Project

class ScopedProject(Project):
    def discover(self, exclude_paths=(), include_paths=("**",)):
        return super().discover(
            (*exclude_paths, "_*", "**/_*"),
            include_paths,
        )
```

The prototype installs the Project adapter at builder-inited, assigns it to app.project and app.env.project, and refreshes discovery. Native Sphinx discovery applies the patterns along with all pre-existing native exclusions and inclusions.

Unlike candidate A, this does not change the global config.exclude_patterns value.

The Project replacement relies on a version-sensitive integration boundary, not a documented project-adapter registration facility. This is the same integration boundary already required by the virtual-index prototype. A fresh Sphinx instance performs an initial discovery before builder-inited; callbacks running earlier can therefore see unfiltered documents. The normal read pipeline discovers again using the adapter. Verify event ordering with supported versions and extensions before release.

## 5. Fixture

The experiment used a mixed Markdown/reStructuredText project. Representative paths:

```text
source/
├── index.md
├── public_name.md
├── a_b/
│   └── normal.md
├── nested/
│   ├── index.rst
│   ├── ordinary.md
│   ├── _notes.md
│   ├── _fragment.rst
│   └── _parts/public.md
├── _notes.md
├── _parts/
│   ├── shared.md
│   └── deeper/ordinary.md
├── _figures/
│   ├── pixel.png
│   └── _image.png
├── _code/_snippet.py
├── _downloads/_resource.txt
├── _static/
│   ├── normal.css
│   ├── _theme.css
│   ├── deep/_nested.css
│   └── _assets/normal.js
├── _extra/
│   ├── robots.txt
│   ├── _config.json
│   ├── deep/_config.json
│   └── _assets/normal.txt
├── _templates/
│   ├── layout.html
│   └── _marker.html
└── manual-exclusion.md
```

The configuration defines its own exclude_patterns, non-default include_patterns and explicit static, extra and template paths. The index document explicitly uses the native include, figure, image, literalinclude and download mechanisms. A nested reStructuredText document includes an underscore-prefixed fragment. The template includes an underscore-prefixed partial.

The fixture uses native authored toctrees to isolate the exclusion behavior. A separate integration check combines the previous virtual-index spike with the scoped exclusion adapter.

## 6. Verified outcomes

### Document discovery and explicit resource access

| Scenario | A: global patterns | B: discovery-only patterns |
| --- | --- | --- |
| Root underscore-prefixed document omitted | PASS | PASS |
| Nested underscore-prefixed document omitted | PASS | PASS |
| All descendants of underscore-prefixed directories omitted | PASS | PASS |
| Nonleading underscores in file and folder names retained | PASS | PASS |
| Native user-specified exclusion preserved | PASS | PASS |
| Native include_patterns respected | PASS | PASS |
| MyST include of excluded Markdown source | PASS | PASS |
| reStructuredText include of excluded fragment | PASS | PASS |
| Figure from excluded directory | PASS | PASS |
| Image with underscore-prefixed basename copied and referenced | PASS | PASS |
| literalinclude of excluded code | PASS | PASS |
| Explicit download from excluded directory | PASS | PASS |
| Underscore-prefixed Jinja template partial rendered | PASS | PASS |
| Unprefixed custom static CSS and extra file copied | PASS | PASS |
| No-op incremental build: 0 added, 0 changed, 0 removed | PASS | PASS |
| Editing included excluded files rebuilds dependent pages | PASS | PASS |
| Adding new auxiliary files and directories: no independent document | PASS | PASS |
| Authored source snapshots unchanged | PASS | PASS |

Both approaches produced exactly the following eligible source docnames:

```text
index
public_name
nested/index
nested/ordinary
a_b/normal
```

### Discriminating result: HTML asset copying

| Configured asset (source path) | A: global | B: discovery-only |
| --- | --- | --- |
| _static/_theme.css | Missing | Copied |
| _static/deep/_nested.css | Missing | Copied |
| _static/_assets/normal.js | Missing | Copied |
| _extra/_config.json | Missing | Copied |
| _extra/deep/_config.json | Missing | Copied |
| _extra/_assets/normal.txt | Missing | Copied |
| Total of six affected assets copied | 0/6 | 6/6 |

With candidate A the HTML still contains a link to the configured _theme.css but the file is absent. Sphinx returns success even with warnings treated as errors. This is a silent regression, not merely a cosmetic warning.

The root directories _static and _extra themselves do not cause all assets to disappear: their ordinary unprefixed contents are still copied. The problem is specifically underscore-prefixed entries within these configured asset trees.

Candidate B leaves the user-supplied exclusion configuration intact. If a user explicitly configures exclusions affecting assets, the native behavior remains under their control.

### Consolidated output

Candidate B generated LaTeX successfully, including both excluded source fragments and the referenced figure/image rather than publishing auxiliary documents independently. TinyTeX compiled the result into an actual PDF, and text extraction verified the included content and figure caption.

The first PDF attempt revealed an invalid hardcoded PNG test fixture; it was replaced with a valid RGB PNG generated with Python's standard library. The final reproducible test run, including PDF compilation, succeeded. The existing TinyTeX styling/package warnings are unrelated to the exclusion mechanism.

### Combined virtual-index integration

The two mechanisms were integrated using a single adapter:

```python
from filetree_virtual_index_spike import VirtualProject
from filetree_underscore_exclusions_spike import ScopedProject

class CombinedProject(VirtualProject, ScopedProject):
    pass
```

In this proof of composition, VirtualProject.discover() first calls the next discover() in the method-resolution order, ScopedProject.discover(), which applies the patterns and invokes native Project.discover(). Virtual index generation then operates only on the filtered result.

A clean HTML build with a missing architecture/index, an excluded _shared/body.md include, an excluded nested _aux directory and a configured _static/_theme.css passed with -W. The native TOC contained only index, architecture/index and architecture/context. The virtual index existed only in the cache, included content appeared in context.html, and the underscore-prefixed CSS was present.

This multiple-inheritance arrangement is an experiment, not a proposed production class layout. Production should use one Project adapter with both responsibilities.

## 7. Recommended design amendment

- Retain the agreed authoring rule: a source file or directory component beginning with underscore is excluded from independent source discovery at every depth.
- The extension shall apply the rule during source discovery only.
- It shall not contribute broad underscore patterns to config.exclude_patterns.
- Preserve native explicit resource resolution and native user-provided include/exclude configuration.
- Derive virtual indexes only after the effective source discovery filter is applied.
- Reuse the same Project adapter for discovery filtering and virtual index provisioning.
- Treat missing assets, including silently missing configured CSS, as integration-test failures.

## 8. Reproduce

Place filetree_underscore_exclusions_spike.py and test_filetree_underscore_exclusions_spike.py in the same directory.

```sh
python -m pip install 'sphinx==9.1.1' 'myst-parser==5.2.1'
python test_filetree_underscore_exclusions_spike.py
```

For PDF reproduction with a working TinyTeX installation:

```sh
export PATH="$HOME/.TinyTeX/bin/x86_64-linux:$PATH"
python test_filetree_underscore_exclusions_spike.py --pdf
```

The runner creates isolated temporary fixture and output directories. It does not write into an existing Sphinx project.

## 9. Scope and remaining work

Only Linux, Sphinx 9.1.1, MyST 5.2.1 and Alabaster were tested. Other versions, Windows (especially path casing and separator behavior), EPUB, parallel builds, and extension interoperability remain to be tested. The combined check is a clean build, not a full combined incremental test matrix. The actual choice of a production adapter and its ordering must be verified before supporting multiple Sphinx versions.

The results validate the underscore rule and reject a specific implementation of it. They do not imply that excluded material is confidential or safe from publication: explicit references and copy mechanisms can publish resources intentionally.

## Preserved artifacts

- [Exact experiment extension](_listings/filetree_underscore_exclusions_spike.py)
- [Exact test runner](_listings/test_filetree_underscore_exclusions_spike.py)
- [Actual generated PDF](_attachments/sphinx-filetree-underscore-exclusions-spike.pdf)
- [Combined adapter and original fixture](_listings/combined.py) (fixture files and clean build log are under _listings/combined-original/; original conf.py used absolute local paths).
