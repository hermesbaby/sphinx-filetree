"""Build this documentation with the extension itself (design section 7.1)."""

from importlib.metadata import version as distribution_version

project = "sphinx-filetree"
author = "Alexander Mann-Wahrenberg"
copyright = f"2026, {author}"
release = version = distribution_version("sphinx-filetree")

extensions = ["myst_parser", "sphinx_filetree", "sphinxcontrib.mermaid"]
exclude_patterns = ["_build"]

myst_enable_extensions = ["tasklist"]
myst_heading_anchors = 4
myst_fence_as_directive = ["mermaid"]

html_theme = "furo"

html_static_path = ["_static"]
html_logo = "_static/logo.svg"
html_favicon = "_static/favicon.ico"
