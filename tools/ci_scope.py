"""Select CI scopes from changed repository paths (DD-26)."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from collections.abc import Iterable

ALL = frozenset({"documentation", "implementation", "traceability"})


def classify(paths: Iterable[str]) -> frozenset[str]:
    """Take the union of affected scopes; new/unclassified paths run everything."""
    selected: set[str] = set()
    for path in paths:
        if path.startswith("docs/"):
            selected.update(("documentation", "traceability"))
        elif path.startswith("src/"):
            selected.update(ALL)
        elif path.startswith(("tests/", "tools/")):
            selected.update(("implementation", "traceability"))
        elif path in {"README.md", "LICENSE"}:
            selected.add("implementation")
        elif path == "CONTRIBUTING.md":
            continue
        else:
            # Includes pyproject.toml, uv.lock, workflows and unknown paths.
            selected.update(ALL)
    return frozenset(selected)


def detect(base: str) -> frozenset[str]:
    """Compare the event baseline against the checked-out commit, conservatively."""
    if not re.fullmatch(r"[0-9a-f]{40}", base) or base == "0" * 40:
        print("No usable baseline; running all scopes.", file=sys.stderr)
        return ALL
    try:
        # Force-pushes, unavailable history or a stale PR merge base must not
        # suppress validation. A normal PR checkout is the synthetic merge commit.
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", base, "HEAD"],
            check=True, capture_output=True,
        )
        changed = subprocess.check_output(
            ["git", "diff", "--name-only", "--no-renames", "-z", base, "HEAD", "--"],
            stderr=subprocess.PIPE,
        )
    except (OSError, subprocess.CalledProcessError):
        print("Cannot compare Git history; running all scopes.", file=sys.stderr)
        return ALL
    # NUL delimiters preserve unusual names; --no-renames checks both paths
    # when a file moves between categories and also covers deletions.
    return classify(os.fsdecode(path) for path in changed.split(b"\0") if path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    selected = ALL if args.full else detect(args.base)
    for name in sorted(ALL):
        print(f"{name}={str(name in selected).lower()}")


if __name__ == "__main__":
    main()
