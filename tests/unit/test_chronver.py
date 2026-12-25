"""Versioning and release gates (DD-24, DD-25; design section 7.2)."""

from __future__ import annotations

import datetime as dt
import importlib.util
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("chronver", ROOT / "tools" / "chronver.py")
chronver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(chronver)
ChronVerError = chronver.ChronVerError


@pytest.mark.parametrize(
    ("tag", "version"),
    [
        ("2026-12-25-1", "2026.12.25.1"),
        ("2026-12-26-2", "2026.12.26.2"),
        ("2027-01-05-13", "2027.1.5.13"),
    ],
)
def test_tag_maps_to_pep440_version(tag, version):
    assert chronver.Release.parse(tag).version == version


@pytest.mark.parametrize(
    "tag",
    ["2026-02-30-1", "2026-12-25-0", "2026-12-25-01", "2026-12-25", "v2026-12-25-1",
     "2026-1-5-1", "2026-12-25-1\n", "2026-12-25-1-rc"],
)
def test_malformed_tags_are_rejected(tag):
    with pytest.raises(ChronVerError):
        chronver.Release.parse(tag)


def test_counter_is_global_and_dates_never_decrease():
    tags = ["2026-12-25-1", "2026-12-26-2", "unrelated", "2026-12-26-3"]
    chronver.check_sequence("2026-12-26-3", tags)
    chronver.check_sequence("2026-12-26-2", tags)  # a retry of an earlier release
    for tag in ("2026-12-27-1", "2026-12-27-3", "2026-12-27-5", "2026-12-24-4"):
        with pytest.raises(ChronVerError):
            chronver.check_sequence(tag, [*tags, tag])
    with pytest.raises(ChronVerError):
        chronver.check_sequence("2026-12-25-2", ["2026-12-25-2"])  # first counter is 1


def test_next_release():
    today = dt.date(2026, 12, 27)
    assert chronver.next_release([], today).tag == "2026-12-27-1"
    assert chronver.next_release(["2026-12-25-1"], today).tag == "2026-12-27-2"
    with pytest.raises(ChronVerError):
        chronver.next_release(["2026-12-28-1"], today)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    path = tmp_path / "repo"
    path.mkdir()
    for key in [key for key in os.environ if key.startswith("GIT_")]:
        monkeypatch.delenv(key)
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "test")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "test@example.org")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)

    def git(*args):
        subprocess.run(["git", *args], cwd=path, check=True, capture_output=True)

    def commit(name):
        (path / "file").write_text(name, encoding="utf-8")
        git("add", ".")
        git("commit", "-m", name)

    git("init", "-b", "main")
    commit("one")
    return path, git, commit


def test_release_must_be_on_main(repo):
    path, git, commit = repo
    git("tag", "2026-12-25-1")
    assert chronver.validate_release("2026-12-25-1", "main", path).version == "2026.12.25.1"
    git("checkout", "-b", "side")
    commit("two")
    git("tag", "2026-12-26-2")
    with pytest.raises(ChronVerError, match="not reachable"):
        chronver.validate_release("2026-12-26-2", "main", path)
    with pytest.raises(ChronVerError, match="checked-out"):
        chronver.validate_release("2026-12-25-1", "main", path)
    with pytest.raises(ChronVerError, match="cannot verify"):
        chronver.validate_release("2026-12-26-2", "origin/main", path)


def test_shallow_history_fails_closed(repo, tmp_path):
    path, git, commit = repo
    commit("two")
    git("tag", "2026-12-25-1")
    clone = tmp_path / "clone"
    subprocess.run(
        ["git", "clone", "--depth", "1", path.as_uri(), str(clone)],
        check=True, capture_output=True,
    )
    with pytest.raises(ChronVerError, match="shallow"):
        chronver.validate_release("2026-12-25-1", "origin/main", clone)


def test_project_version_of_a_checkout(repo):
    path, git, commit = repo
    assert chronver.project_version(path).startswith("0.0.0.dev1+g")
    git("tag", "2026-12-25-1")
    assert chronver.project_version(path) == "2026.12.25.1"
    (path / "file").write_text("dirty", encoding="utf-8")
    assert chronver.project_version(path).endswith(".dirty")
    commit("two")
    assert chronver.project_version(path).startswith("2026.12.25.2.dev1+g")


def test_source_distribution_keeps_its_version(tmp_path):
    (tmp_path / "PKG-INFO").write_text(
        "Metadata-Version: 2.4\nName: x\nVersion: 2026.12.25.1\n", encoding="utf-8"
    )
    assert chronver.project_version(tmp_path) == "2026.12.25.1"
