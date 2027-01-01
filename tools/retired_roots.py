"""Retired book roots (design 016 D6; plan split-002).

A book that moved to its own repository leaves its root folder here, in `retired_roots.txt`. The
list may stand at the top of the repository or in `tools/`; what stands in both is united.
A path is under a retired root `R` exactly when it equals `R` or starts with `R/`: the whole
leading segment, anchored at the start, so `recsys-notes.md` and `docs/plans/recsys/MOVED.md`
are not matched. Capitals make no difference: some file systems do not tell them apart.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

# The merge guard looks for these strings in the merged copy of this file, without running it, to see
# where the next guard will look (tools/guard.py, `_places_read`). Keep them whole and plain.
LIST_PATHS = ("retired_roots.txt", "tools/retired_roots.txt")


def parse(text: str) -> list[str]:
    """Return the roots in a list file; refuse a malformed entry rather than guess."""
    roots: list[str] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        entry = raw.split("#", 1)[0].strip()
        if not entry:
            continue
        if "/" in entry or "\\" in entry or entry in (".", "..") or any(c.isspace() for c in entry):
            raise ValueError(f"line {number}: not a single root segment: {raw!r}")
        roots.append(entry)
    return roots


def load(root: Path) -> list[str]:
    """Read the lists in a checkout; a checkout without any has no retired roots."""
    paths = [root / name for name in LIST_PATHS]
    return [
        name
        for path in paths
        if path.is_file()
        for name in parse(path.read_text(encoding="utf-8"))
    ]


def is_retired(path: str, roots: Iterable[str]) -> bool:
    path = path.casefold()
    return any(path == root or path.startswith(root + "/") for root in map(str.casefold, roots))


def retired_paths(paths: Iterable[str], roots: Iterable[str]) -> list[str]:
    roots = list(roots)
    return sorted(path for path in paths if is_retired(path, roots))
