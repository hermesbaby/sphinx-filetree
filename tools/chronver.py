"""Project-specific ChronVer profile (DD-24, DD-25; design section 7.2).

Git release tags ``YYYY-MM-DD-i`` are the only version authority. ``i`` is a
global counter, starting at 1, that never resets. The exact tag maps to the
PEP 440 version ``YYYY.M.D.i``.

The module is used by the build backend (``project_version``) and as a command
line tool by the release workflow::

    python tools/chronver.py next                  # tag to create next
    python tools/chronver.py version TAG           # mapped package version
    python tools/chronver.py validate TAG --main origin/main
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

TAG_PATTERN = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})-([1-9][0-9]*)")
ROOT = Path(__file__).resolve().parent.parent


class ChronVerError(ValueError):
    """A tag or the release sequence violates the ChronVer profile."""


class Release(NamedTuple):
    """A parsed release tag."""

    date: dt.date
    counter: int

    @classmethod
    def parse(cls, tag: str) -> Release:
        match = TAG_PATTERN.fullmatch(tag)
        if match is None:
            raise ChronVerError(f"{tag!r} does not match YYYY-MM-DD-i")
        year, month, day, counter = map(int, match.groups())
        try:
            return cls(dt.date(year, month, day), counter)
        except ValueError as exc:
            raise ChronVerError(f"{tag!r} has no real calendar date: {exc}") from exc

    @property
    def tag(self) -> str:
        return f"{self.date.isoformat()}-{self.counter}"

    @property
    def version(self) -> str:
        """The deterministic PEP 440 representation of the same release."""
        date = self.date
        return f"{date.year}.{date.month}.{date.day}.{self.counter}"


def releases(tags: list[str]) -> list[Release]:
    """Return the releases among *tags* by counter; ignore unrelated tags."""
    return sorted(
        (Release.parse(tag) for tag in tags if TAG_PATTERN.fullmatch(tag)),
        key=lambda release: (release.counter, release.date),
    )


def check_sequence(tag: str, tags: list[str]) -> Release:
    """Validate *tag* within the global, monotonic release sequence."""
    release = Release.parse(tag)
    others = [other for other in releases(tags) if other != release]
    for other in others:
        if other.counter == release.counter:
            raise ChronVerError(f"counter {release.counter} is already used by {other.tag}")
        ordered = (other.counter < release.counter) == (other.date < release.date)
        if other.date != release.date and not ordered:
            raise ChronVerError(f"date of {tag} contradicts the order of {other.tag}")
    if release.counter > 1 and release.counter - 1 not in {o.counter for o in others}:
        raise ChronVerError(f"{tag} does not follow a release with counter {release.counter - 1}")
    return release


def next_release(tags: list[str], today: dt.date) -> Release:
    """Return the release to tag next, using the UTC calendar date *today*."""
    previous = releases(tags)
    if not previous:
        return Release(today, 1)
    return check_sequence(Release(today, previous[-1].counter + 1).tag, tags)


def git(*args: str, cwd: Path = ROOT) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_release(tag: str, main: str, cwd: Path = ROOT) -> Release:
    """Fail closed unless *tag* is a valid release tag on *main* (DD-25)."""
    try:
        if git("rev-parse", "--is-shallow-repository", cwd=cwd) != "false":
            raise ChronVerError("history is incomplete (shallow clone)")
        release = check_sequence(tag, git("tag", "--list", cwd=cwd).splitlines())
        commit = git("rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}", cwd=cwd)
        head = git("rev-parse", "--verify", "HEAD", cwd=cwd)
        git("rev-parse", "--verify", f"{main}^{{commit}}", cwd=cwd)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ChronVerError(f"cannot verify {tag}: {exc}") from exc
    if commit != head:
        raise ChronVerError(f"{tag} is not the checked-out commit")
    try:
        git("merge-base", "--is-ancestor", commit, main, cwd=cwd)
    except subprocess.CalledProcessError as exc:
        raise ChronVerError(f"{tag} is not reachable from {main}") from exc
    return release


def project_version(root: Path = ROOT) -> str:
    """Return the version of the source tree at *root*.

    An unmodified checkout of a release tag has the mapped release version. Any
    other checkout has a development version, which must never be published. A
    source distribution has no Git metadata and keeps its recorded version.
    """
    pkg_info = root / "PKG-INFO"
    if pkg_info.is_file():
        for line in pkg_info.read_text(encoding="utf-8").splitlines():
            if line.startswith("Version: "):
                return line.removeprefix("Version: ").strip()
    try:
        # A copy inside some other repository must not take over its version.
        if Path(git("rev-parse", "--show-toplevel", cwd=root)).resolve() != root.resolve():
            return "0.0.0.dev0"
        commit = git("rev-parse", "--short=10", "HEAD", cwd=root)
        dirty = bool(git("status", "--porcelain", "--untracked-files=no", cwd=root))
        exact = releases(git("tag", "--points-at", "HEAD", cwd=root).splitlines())
        merged = releases(git("tag", "--merged", "HEAD", cwd=root).splitlines())
        if exact and not dirty:
            return exact[-1].version
        local = f"g{commit}" + (".dirty" if dirty else "")
        if merged:
            last = merged[-1]
            distance = git("rev-list", "--count", f"refs/tags/{last.tag}..HEAD", cwd=root)
            following = Release(last.date, last.counter + 1)
            return f"{following.version}.dev{distance}+{local}"
        distance = git("rev-list", "--count", "HEAD", cwd=root)
        return f"0.0.0.dev{distance}+{local}"
    except (OSError, subprocess.CalledProcessError):
        return "0.0.0.dev0"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.partition("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("next", help="print the next release tag")
    version = commands.add_parser("version", help="print the version of a tag")
    version.add_argument("tag")
    validate = commands.add_parser("validate", help="validate a release tag")
    validate.add_argument("tag")
    validate.add_argument("--main", default="origin/main")
    args = parser.parse_args(argv)
    try:
        if args.command == "next":
            today = dt.datetime.now(dt.timezone.utc).date()
            print(next_release(git("tag", "--list").splitlines(), today).tag)
        elif args.command == "version":
            print(Release.parse(args.tag).version)
        else:
            print(validate_release(args.tag, args.main).version)
    except ChronVerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
