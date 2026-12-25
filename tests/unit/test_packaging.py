"""Distributions carry the Git-derived version (DD-24; design section 7.2)."""

from __future__ import annotations

import email
import re
import shutil
import subprocess
import tarfile
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.packaging
def test_wheel_and_sdist_metadata_agree(tmp_path):
    if not shutil.which("uv") or not (ROOT / ".git").exists():
        pytest.skip("needs uv and a Git checkout")
    clone = tmp_path / "clone"
    dist = tmp_path / "dist"

    def run(*command, cwd=clone):
        subprocess.run(command, cwd=cwd, check=True, capture_output=True)

    run("git", "clone", "--quiet", str(ROOT), str(clone), cwd=tmp_path)
    for tag in subprocess.run(["git", "tag"], cwd=clone, check=True, capture_output=True,
                              text=True).stdout.split():
        run("git", "tag", "--delete", tag)
    run("git", "tag", "v2026.12.05.1")
    run("git", "tag", "unrelated-9.9")
    # Builds the wheel from the unpacked sdist, which has no Git metadata.
    run("uv", "build", "--quiet", "--out-dir", str(dist))

    (wheel,) = dist.glob("*.whl")
    (sdist,) = dist.glob("*.tar.gz")
    with zipfile.ZipFile(wheel) as archive:
        (name,) = [n for n in archive.namelist() if n.endswith(".dist-info/METADATA")]
        wheel_metadata = email.message_from_bytes(archive.read(name))
        assert "sphinx_filetree/py.typed" in archive.namelist()
    with tarfile.open(sdist) as archive:
        (name,) = [n for n in archive.getnames() if re.fullmatch(r"[^/]+/PKG-INFO", n)]
        sdist_metadata = email.message_from_bytes(archive.extractfile(name).read())
    assert wheel_metadata["Version"] == sdist_metadata["Version"] == "2026.12.5.1"

    # A commit after the release has a development version.
    (clone / "README.md").write_text("changed", encoding="utf-8")
    identity = ("-c", "user.name=test", "-c", "user.email=test@example.org")
    run("git", *identity, "commit", "--quiet", "--all", "--message", "next")
    run("uv", "build", "--quiet", "--wheel", "--out-dir", str(tmp_path / "next"))
    (wheel,) = (tmp_path / "next").glob("*.whl")
    assert "-2026.12.5.2.dev1+g" in wheel.name
