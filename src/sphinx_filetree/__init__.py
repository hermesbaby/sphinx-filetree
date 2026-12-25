"""Derive the Sphinx document hierarchy from the source file tree."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

try:
    # DD-24: the runtime version comes from the distribution metadata only.
    __version__ = version("sphinx-filetree")
except PackageNotFoundError:  # running from a source tree that is not installed
    __version__ = "0.0.0"
