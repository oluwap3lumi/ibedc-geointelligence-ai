"""Reject private source data, secrets, and generated exports from Git."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import PurePosixPath

_WORKBOOK_SUFFIXES = frozenset({".xls", ".xlsm", ".xlsx"})
_ALLOWED_ENV_FILES = frozenset({".env.example"})


def is_forbidden(path_text: str) -> bool:
    """Return whether a repository-relative path must never be committed."""

    normalized = path_text.replace("\\", "/")
    if normalized.startswith("./"):
        normalized = normalized[2:]
    path = PurePosixPath(normalized)
    lowered_parts = tuple(part.casefold() for part in path.parts)
    lowered_name = path.name.casefold()

    if path.suffix.casefold() in _WORKBOOK_SUFFIXES:
        return True
    if lowered_parts[:2] == ("data", "private"):
        return True
    if lowered_parts and lowered_parts[0] == "exports":
        return True
    return lowered_name.startswith(".env") and lowered_name not in _ALLOWED_ENV_FILES


def _git_paths(mode: str) -> list[str]:
    command = (
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"]
        if mode == "staged"
        else ["git", "ls-files", "-z"]
    )
    result = subprocess.run(command, check=True, capture_output=True)
    return [
        value.decode("utf-8", errors="surrogateescape")
        for value in result.stdout.split(b"\0")
        if value
    ]


def main() -> int:
    """Check staged or tracked paths and report filenames without reading contents."""

    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--staged", action="store_true", help="check the Git index")
    mode.add_argument("--tracked", action="store_true", help="check all tracked paths")
    args = parser.parse_args()

    paths = _git_paths("staged" if args.staged else "tracked")
    forbidden = sorted(path for path in paths if is_forbidden(path))
    if not forbidden:
        return 0

    print("ERROR: private, secret, or generated files cannot be committed:", file=sys.stderr)
    for path in forbidden:
        print(f"  - {path}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
