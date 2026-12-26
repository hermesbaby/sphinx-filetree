# Contributor's guide

**DR;TL:** Install uv, run `uv sync` and `uv run pytest`, work on a feature branch, open a pull request, and keep code, tests and specification consistent.

Audience: Developers and maintainers of the extension. For the use of the extension see the [user guide](01-user-guide.md).

## 1. Set up the development environment

You need Git and [uv](https://docs.astral.sh/uv/). uv installs Python, if necessary, and all dependencies.

```sh
git clone https://github.com/basejumpa/sphinx-filetree
cd sphinx-filetree
uv sync
```

Clone the complete history, because the package version is derived from Git tags.

## 2. Find your way around

| Path | Contents |
| --- | --- |
| `src/sphinx_filetree/hierarchy.py` | Pure planner: membership, order, titles, numbering origins. It must not import Sphinx. |
| `src/sphinx_filetree/metadata.py` | Reads `orphan` and `numbered` before documents are parsed. |
| `src/sphinx_filetree/discovery.py` | Underscore exclusions and conflicting source files. |
| `src/sphinx_filetree/virtual.py` | Backing files of generated landing pages. |
| `src/sphinx_filetree/project.py` | Combines these parts into the Project adapter. |
| `src/sphinx_filetree/integration.py` | Sphinx events, TOC injection and invalidation. |
| `tests/unit/` | Fast tests of single modules, versioning, packaging and traceability. |
| `tests/integration/` | Real Sphinx builds of small generated projects. |
| `tools/chronver.py` | Next release tag and release validation. |
| `tools/ci_scope.py` | CI scope classification and Git change detection. |
| `docs/` | Specification and guides, built with the extension itself. |

The [software design](03-software-design.md) explains the reasons behind this structure.

## 3. Run the tests

```sh
uv run pytest               # everything, a few minutes
uv run pytest tests/unit    # a few seconds
uv run pytest -k orphan     # selected by name
```

The PDF test needs `latexmk`, `pdflatex` and `pdftotext`, and is skipped without them. On Debian and Ubuntu:

```sh
sudo apt-get install latexmk texlive-latex-recommended texlive-latex-extra \
  texlive-fonts-recommended tex-gyre poppler-utils
```

To test another supported version, replace it in the environment and restore the locked one afterwards:

```sh
uv sync --python 3.11
uv pip install "sphinx==8.1.*" "myst-parser==4.*"
uv run --no-sync pytest
uv sync
```

The supported combinations are listed in the [test specification](04-software-test-specification.md#verification-approach).

## 4. Build this documentation

```sh
uv run sphinx-build -W --keep-going docs docs/_build/html
```

CI treats warnings as errors. The rules of the [user guide](01-user-guide.md) apply here too: a new file in `docs/` appears in the navigation automatically, and its name determines its position.

## 5. Make a change

Every change reaches `main` through a pull request, including changes by maintainers. Nobody pushes to `main` directly.

1. Create a branch `feature/<topic>` from the current `main`. Without write access, create it in a fork.
2. If the behavior changes, update the specification first: [requirements](02-software-requirements.md), [design](03-software-design.md) and [test specification](04-software-test-specification.md). Update the user guide if authors notice the change.
3. Write a test that fails without the change.
4. Implement the change.
5. Run the affected checks locally: build documentation for specification changes, run the tests for implementation changes, and run traceability checks for either. Run all checks if unsure.
6. Commit in small, self-contained steps and push the branch.
7. Open a pull request against `main`. Describe what changes and why, and name the affected items. Use a draft for work in progress.
8. CI evaluates every pull request and runs the affected scopes. Correct failures and review comments with further commits on the same branch. The overall `CI result` must pass.
9. A maintainer merges the pull request when CI has passed and all comments are resolved. Use "Create a merge commit", so that the steps of the branch stay recognizable, and delete the branch afterwards.

With the GitHub CLI, the steps on GitHub are:

```sh
git push -u origin feature/<topic>
gh pr create --base main
gh pr checks --watch
gh pr merge --merge --delete-branch
```

### 5.1 Item identifiers

Requirements, design decisions, ADRs, risks and test cases have identifiers; see the [definition and reference rules](index.md#item-identifiers). Refer to them in code and tests where they explain why something exists:

- A docstring or comment in `src/` names the requirement or decision that it realizes.
- The docstring of a test names its test case and the verified requirements, e.g. `"""TST-11 (REQ-015): ..."""`.

`tests/unit/test_traceability.py` fails if a reference has no definition, if an item is defined twice, if a test case has no test, or if a requirement is not referred to in both `src/` and `tests/`.

### 5.2 Commit messages

Use the form `<type>: <summary in the imperative>`, with the types `feat`, `fix`, `test`, `docs`, `build` and `ci`. Explain the reason in the body and name the affected items.

### 5.3 Rules that protect the design

- Never write into the authored source tree (REQ-016). The integration tests check this in every build.
- Leave rendering, numbering and cross-references to Sphinx (ADR-02).
- Compute shared state in the main process before reading starts. Callbacks in read workers only read it (ADR-05).
- An incremental build must produce the same pages as a clean one (REQ-015). For a new kind of change, add an edit to `EDITS` in `tests/integration/test_incremental.py`.
- Increment `ENV_VERSION` in `src/sphinx_filetree/__init__.py` when the state stored in the Sphinx environment changes.
- Keep code that depends on Sphinx internals in `discovery.py`, `project.py` and `integration.py`.

### 5.4 Selective CI

The [software design](03-software-design.md#73-selective-continuous-integration) defines the path-to-scope mapping and its dependencies. The practical rules are:

- Specification, guide or documentation asset changes build the docs and check traceability without running the implementation matrix.
- Source changes also build the documentation because it exercises the extension itself.
- Changes confined to tests or tools run implementation and traceability checks. Shared dependencies and CI workflow changes run all scopes.
- A docs and implementation change in one PR selects the union of affected scopes. Unknown paths are treated conservatively.
- The change-detection and `CI result` jobs always run. A skipped conditional job is expected only if its scope was not selected.

To run the checks locally:

```sh
uv run sphinx-build -W --keep-going docs docs/_build/html
uv run pytest --ignore=tests/unit/test_traceability.py
uv run pytest tests/unit/test_traceability.py
```

A maintainer can run full CI manually from the Actions tab (CI → Run workflow). Release tags always run full CI. When changing the path policy, update the design table and regression tests in `tests/unit/test_ci_scope.py`; keep the single required `CI result` check in the main branch ruleset.

## 6. Update dependencies

`uv lock --upgrade` updates `uv.lock`; commit the file. To support a new Sphinx version, add it to the matrix in `.github/workflows/ci.yml` and in the [test specification](04-software-test-specification.md#verification-approach). A new major version also needs a higher upper bound in `pyproject.toml`.

## 7. Release

Only maintainers release. The one-time setup in the [continuation](06-continuation.md#remaining-before-the-first-release) must be complete, and CI must have passed on `main`.

```sh
git checkout main
git pull --ff-only --tags
TAG=$(python tools/chronver.py next)
git tag "$TAG"
git push origin "$TAG"
```

The tag has the format `vYYYY.MM.DD.i`, with the UTC date and a counter that never restarts. The release workflow validates the tag, runs all three CI scopes irrespective of the changed paths, builds and test-installs the distributions, and publishes them to PyPI.

- Never move, delete or reuse a release tag. A correction needs a new tag.
- If publishing fails for a temporary reason, rerun only the failed jobs. They use the same tested artifacts.

The [design](03-software-design.md#72-versioning-and-publication) specifies the details.
