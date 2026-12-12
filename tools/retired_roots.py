"""Retired book roots (design 016 D6; plan split-002).

A book that moved to its own repository leaves its root folder here, in `retired_roots.txt`.
A path is under a retired root `R` exactly when it equals `R` or starts with `R/`: the whole
leading segment, anchored at the start, so `recsys-notes.md` and `docs/plans/recsys/MOVED.md`
are not matched.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

LIST_PATH = "tools/retired_roots.txt"


def parse(text: str) -> list[str]:
    """Return the roots in a list file; refuse a malformed entry rather than guess."""
    roots: list[str] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        entry = raw.split("#", 1)[0].strip()
        if not entry:
            continue
        if "/" in entry or "\\" in entry or entry in (".", "..") or any(c.isspace() for c in entry):
            raise ValueError(f"{LIST_PATH} line {number}: not a single root segment: {raw!r}")
        roots.append(entry)
    return roots


def load(root: Path) -> list[str]:
    """Read the list in a checkout; a checkout without the file has no retired roots."""
    path = root / LIST_PATH
    return parse(path.read_text(encoding="utf-8")) if path.is_file() else []


def is_retired(path: str, roots: Iterable[str]) -> bool:
    return any(path == root or path.startswith(root + "/") for root in roots)


def retired_paths(paths: Iterable[str], roots: Iterable[str]) -> list[str]:
    roots = list(roots)
    return sorted(path for path in paths if is_retired(path, roots))
