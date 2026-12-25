"""Derive the Sphinx document hierarchy from the source file tree.

Enable it with ``extensions = ["sphinx_filetree"]``. There are no settings of
its own (REQ-002). See ``docs/`` for the requirements (REQ-...), the design
(DD-..., ADR-..., RSK-...) and the test specification (TST-...).
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from sphinx.application import Sphinx

try:
    # DD-24: the runtime version comes from the distribution metadata only.
    __version__ = version("sphinx-filetree")
except PackageNotFoundError:  # running from a source tree that is not installed
    __version__ = "0.0.0"

#: Increment when the state stored in the environment changes (REQ-015).
ENV_VERSION = 1


def setup(app: Sphinx) -> dict[str, Any]:
    """Register the extension."""
    # Imported here to keep the hierarchy module usable without Sphinx.
    from .integration import register

    register(app)
    return {
        "version": __version__,
        "env_version": ENV_VERSION,
        # REQ-017, DD-19: verified by TST-20.
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
