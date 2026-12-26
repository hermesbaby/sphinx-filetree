# sphinx-filetree

A Sphinx extension that derives the document hierarchy from the source file tree instead of authored `toctree` directives.

Create, move and rename files and directories; the native Sphinx navigation follows. Existing `toctree` directives are ignored.

```python
# conf.py
extensions = [
    "myst_parser",  # only for Markdown sources
    "sphinx_filetree",
]
```

- Files and directories sort naturally: `1-intro.md`, `2-design/`, `10-appendix.md`.
- `index` is the landing page of its directory. A missing one is generated during the build, never in your sources.
- Names with a leading underscore are auxiliary: not pages, but available for includes, figures and downloads.
- `numbered: true` in the frontmatter of a landing page numbers its subtree; `orphan: true` keeps a page out of the navigation.

It supports Sphinx 8.1 to 9.x and Python 3.11 or later, HTML, EPUB and LaTeX/PDF, incremental and parallel builds.

- [User guide](docs/01-user-guide.md)
- [Project documentation](docs/index.md)

## Development

```sh
uv sync
uv run pytest
uv run sphinx-build -W docs docs/_build/html
```

See the [contributor's guide](docs/07-contributor-guide.md).

Status: implemented, not yet released.

## License

The software and documentation are licensed under [MIT](LICENSE). The project visual identity assets in [`docs/_static/`](docs/_static/brand-assets.md) are excluded from the MIT grant and governed separately by the [HermesBaby Brand Asset License](docs/_static/brand-license.md), version `2026-12-26-1`.
