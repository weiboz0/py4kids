"""Collision and public-repository safety checks for the pre-merge guard."""

from __future__ import annotations

import re
import subprocess
import sys
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

import yaml

from tools import retired_roots

# One-release transition map (plan 091, design 008): branches cut before the book rename still
# carry the old root folders; normalise them so their unit/project/checkpoint ids collide-check
# against the new roots. Remove after one release.
TRANSITION = {"book1b": "python-concepts", "book1": "python-projects", "book2": "usaco-bronze"}  # plan-091-transition


def normalise(path: str) -> str:
    for old, new in TRANSITION.items():
        if path.startswith(old + "/"):
            return new + path[len(old) :]
    return path


def _merged_paths(path_sets: Mapping[str, Iterable[str]]) -> set[str]:
    """Return the pathname-deduplicated union of all injected refs."""
    return {normalise(path) for paths in path_sets.values() for path in paths}


def _duplicate_failure(label: str, names: Iterable[str], pattern: str) -> list[str]:
    numbers = [match.group(0) for name in names if (match := re.match(pattern, name))]
    duplicates = sorted(value for value, count in Counter(numbers).items() if count > 1)
    if not duplicates:
        return []
    return [f"duplicate {label} number(s): {' '.join(duplicates)}"]


def plan_collision_failures(path_sets: Mapping[str, Iterable[str]]) -> list[str]:
    """Find top-level and immediate namespaced plan-number collisions."""
    paths = _merged_paths(path_sets)
    failures = _duplicate_failure(
        "docs/plans",
        {
            path.rsplit("/", 1)[-1]
            for path in paths
            if path.startswith("docs/plans/") and path.count("/") == 2 and path.endswith(".md")
        },
        r"^[0-9]{3}(?=-)",
    )

    namespaces = sorted(
        parts[2]
        for path in paths
        if path.startswith("docs/plans/") and len(parts := path.split("/")) >= 4
    )
    for namespace in dict.fromkeys(namespaces):
        prefix = f"docs/plans/{namespace}/"
        names = {
            path[len(prefix) :]
            for path in paths
            if path.startswith(prefix)
            and path.count("/") == 3
            and path.endswith(".md")
        }
        failures.extend(
            _duplicate_failure(
                f"docs/plans/{namespace}",
                names,
                rf"^{re.escape(namespace)}-[0-9]{{3}}(?=-)",
            )
        )
    return failures


def collision_failures(
    path_sets: Mapping[str, Iterable[str]], book_roots: Iterable[str]
) -> list[str]:
    """Find all document and course-entry number collisions."""
    paths = _merged_paths(path_sets)
    failures: list[str] = []

    for directory in ("docs/proposals", "docs/designs", "docs/reviews"):
        names = {
            path.rsplit("/", 1)[-1]
            for path in paths
            if path.startswith(directory + "/")
            and path.count("/") == directory.count("/") + 1
            and path.endswith(".md")
        }
        failures.extend(_duplicate_failure(directory, names, r"^[0-9]{3}(?=-)"))

    failures.extend(plan_collision_failures({"union": paths}))

    for book_id in book_roots:
        for kind, pattern in (
            ("units", r"^unit-[0-9]{2}(?=-)"),
            ("projects", r"^project-[0-9]{2}(?=-)"),
            ("checkpoints", r"^checkpoint-[0-9]{2}(?=-)"),
        ):
            prefix = f"{book_id}/{kind}/"
            names = {
                path[len(prefix) :].split("/", 1)[0]
                for path in paths
                if path.startswith(prefix) and "/" in path[len(prefix) :]
            }
            failures.extend(_duplicate_failure(f"{book_id}/{kind}", names, pattern))
    return failures


# aio-model books (design 014; plan aio-001 Phase D). Their ids follow usaaio's layout, keyed on
# `content_model: aio`, never on a book id: `units/NN-<code>-<slug>` (teaching-order prefix NN and
# unit code such as `C5`), `units/B2-0NN-<slug>`, and `mocktests/rN-NNN`.
_AIO_UNIT_ORDER = r"^[0-9]{2}(?=-)"
_AIO_UNIT_CODE = re.compile(r"^[0-9]{2}-(?P<code>[A-Z]+[0-9]+)(?=-)")
_AIO_ROUND2_UNIT = r"^B2-[0-9]{3}(?=-)"
_AIO_MOCKTEST = r"^r[0-9]+-[0-9]{3}(?![0-9])"
# The D3 ignore rules as tracked-path refusals (design 014 D3; the repo is PUBLIC): under an aio
# root, `reference/*` other than `.gitkeep`/`analysis.md` (raw past papers, the download cache),
# the two hidden sets and the five C11 grading artifacts, all book-root-relative.
_AIO_REFERENCE_KEEP = frozenset({"reference/.gitkeep", "reference/analysis.md"})
_AIO_IGNORED_FILES = frozenset({
    "units/18-C11-competition-craft/data/heldout.csv",
    "mocktests/r1-001/data/p09_heldout.csv",
    "units/18-C11-competition-craft/practice/p15_contract.csv",
    "units/18-C11-competition-craft/practice/p17_log.csv",
    "units/18-C11-competition-craft/practice/p17_predictions.csv",
    "units/18-C11-competition-craft/practice/p18_audit.csv",
    "units/18-C11-competition-craft/practice/p18_predictions.csv",
})


def _child_names(paths: Iterable[str], prefix: str) -> set[str]:
    return {
        path[len(prefix) :].split("/", 1)[0]
        for path in paths
        if path.startswith(prefix) and "/" in path[len(prefix) :]
    }


def aio_collision_failures(
    path_sets: Mapping[str, Iterable[str]], aio_roots: Iterable[str]
) -> list[str]:
    """Find aio unit-id and mock-test-id collisions under each `content_model: aio` root."""
    paths = _merged_paths(path_sets)
    failures: list[str] = []
    for root in aio_roots:
        units = _child_names(paths, f"{root}/units/")
        failures.extend(_duplicate_failure(f"{root}/units order", units, _AIO_UNIT_ORDER))
        codes = [match["code"] for name in units if (match := _AIO_UNIT_CODE.match(name))]
        duplicates = sorted(code for code, count in Counter(codes).items() if count > 1)
        if duplicates:
            failures.append(f"duplicate {root}/units code(s): {' '.join(duplicates)}")
        failures.extend(_duplicate_failure(f"{root}/units", units, _AIO_ROUND2_UNIT))
        mocktests = _child_names(paths, f"{root}/mocktests/")
        failures.extend(_duplicate_failure(f"{root}/mocktests", mocktests, _AIO_MOCKTEST))
    return failures


def aio_tracked_path_failures(tracked: Iterable[str], aio_roots: Iterable[str]) -> list[str]:
    """Refuse tracked files the D3 ignore rules keep local-only under an aio root."""
    failures: list[str] = []
    roots = list(aio_roots)
    for path in sorted(tracked):
        for root in roots:
            if not path.startswith(root + "/"):
                continue
            relative = path[len(root) + 1 :]
            if relative.startswith("reference/") and relative not in _AIO_REFERENCE_KEEP:
                failures.append(f"tracked local-only aio reference file: {path}")
            elif relative in _AIO_IGNORED_FILES:
                failures.append(f"tracked local-only aio grading file: {path}")
    return failures


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, check=False
    )


def _git_lines(root: Path, *args: str) -> list[str]:
    proc = _git(root, *args)
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout.splitlines()


def _paths(root: Path, ref: str) -> set[str]:
    if ref == "WORKTREE":
        return {
            path.relative_to(root).as_posix()
            for path in root.rglob("*")
            if path.is_file()
            and ".git" not in path.relative_to(root).parts
            and ".venv" not in path.relative_to(root).parts
        }
    return set(_git_lines(root, "ls-tree", "-r", "--name-only", ref))


def _show(root: Path, ref: str, path: str) -> str:
    shown = _git(root, "show", f"{ref}:{path}")
    if shown.returncode != 0:
        raise RuntimeError(f"git show {ref}:{path} failed: {shown.stderr.strip()}")
    return shown.stdout


def guard_failures(root: Path, refs: Sequence[str], head: str | None = None) -> list[str]:
    """All checks except the merge tree. With `head` (the trusted run), every input is read from
    that pinned commit, never from the checkout, which may change while the guard runs."""
    path_sets = {ref: _paths(root, ref) for ref in refs}
    if head is None:
        registry = yaml.safe_load((root / "books.yaml").read_text(encoding="utf-8"))
    else:
        registry = yaml.safe_load(_show(root, head, "books.yaml"))
    # The unit-/project-/checkpoint-NN rules are py4kids layout (design 014 D1); aio roots get
    # their own id rules (aio_collision_failures, keyed on content_model: aio).
    book_roots = [
        book.get("root", book["id"])
        for book in registry["books"]
        if book.get("content_model", "py4kids") == "py4kids"
    ]
    failures = collision_failures(path_sets, book_roots)
    aio_roots = [
        book.get("root", book["id"])
        for book in registry["books"]
        if book.get("content_model", "py4kids") == "aio"
    ]
    failures.extend(aio_collision_failures(path_sets, aio_roots))

    if head is None:
        tracked = _git_lines(root, "ls-files")
    else:
        listing = _git(root, "ls-tree", "-r", "-z", "--name-only", head)
        if listing.returncode != 0:
            raise RuntimeError(f"git ls-tree {head} failed: {listing.stderr.strip()}")
        tracked = [path for path in listing.stdout.split("\0") if path]
    failures.extend(aio_tracked_path_failures(tracked, aio_roots))
    for path in sorted(tracked):
        name = path.rsplit("/", 1)[-1].lower()
        if name == ".gh-token" or name.startswith(".env") or name.endswith((".pem", ".key")):
            failures.append(f"tracked secret-like file: {path}")
        if any(segment in ("student-data", "rosters", "grades") for segment in path.split("/")):
            failures.append(f"tracked student-data path: {path}")

    conflicts = _git(
        root,
        "grep",
        "-nE",
        r"^(<{7}|={7}|>{7})( |$)",
        *([] if head is None else [head]),
        "--",
        ":!scripts/pre-merge-guard.sh",
    )
    if conflicts.returncode == 0:
        failures.append("conflict markers found")
    elif conflicts.returncode != 1:
        raise RuntimeError(f"git grep failed: {conflicts.stderr.strip()}")
    return failures


def _retired_roots_at(root: Path, ref: str, *, required: bool = False) -> list[str]:
    """The retired-root list as commit `ref` has it.

    Main without the file has none: that is only the bootstrap state before split-002 merged, so the
    trusted-base run (`required`, for main) refuses it.
    """
    listed = _git_lines(root, "ls-tree", "--name-only", ref, "--", retired_roots.LIST_PATH)
    if not listed:
        if required:
            raise ValueError(f"origin/main has no {retired_roots.LIST_PATH}")
        return []
    return retired_roots.parse(_show(root, ref, retired_roots.LIST_PATH))


def merge_tree_failures(
    root: Path, base: str = "origin/main", head: str = "HEAD", *, trusted: bool = False
) -> list[str]:
    """Refuse a proposed merge of `head` into `base` that puts any path under a retired root.

    Design 016 D6: the list is read from main (`base`), so a branch cannot shrink it; the branch's
    own list is united with it, which can only make the check stricter. The tree checked is the one
    `git merge-tree --write-tree <base> <head>` writes, i.e. what the merge would land.
    """
    failures: list[str] = []
    try:
        base_roots = _retired_roots_at(root, base, required=trusted)
        roots = sorted(set(base_roots) | set(_retired_roots_at(root, head)))
    except ValueError as error:
        return [f"retired-root list unreadable: {error}"]

    merge = _git(root, "merge-tree", "--write-tree", base, head)
    tree = merge.stdout.split("\n", 1)[0].strip()
    if merge.returncode not in (0, 1) or not _OID.fullmatch(tree):
        raise RuntimeError(f"git merge-tree --write-tree {base} {head} failed: {merge.stderr.strip()}")
    if merge.returncode == 1:
        failures.append("proposed merge with origin/main has conflicts")

    listing = _git(root, "ls-tree", "-r", "-z", "--name-only", tree)
    if listing.returncode != 0:
        raise RuntimeError(f"git ls-tree {tree} failed: {listing.stderr.strip()}")
    paths = [path for path in listing.stdout.split("\0") if path]
    failures.extend(
        f"path under retired root: {path}" for path in retired_roots.retired_paths(paths, roots)
    )

    # A retirement is permanent: the merged list must keep every root main's list has.
    try:
        merged_roots = _retired_roots_at(root, tree)
    except ValueError as error:
        failures.append(f"merged retired-root list unreadable: {error}")
    else:
        failures.extend(
            f"retired root dropped from {retired_roots.LIST_PATH}: {name}"
            for name in base_roots
            if name not in merged_roots
        )
    return failures


_OID = re.compile(r"[0-9a-f]{40}([0-9a-f]{24})?")
USAGE = "usage: pre-merge-guard.sh [--pr]   (trusted run: --pr --repo PATH --base SHA --head SHA)"


def _trusted_args(args: list[str]) -> dict[str, str] | None:
    """Parse `--pr --repo PATH --base SHA --head SHA` (any order after --pr), or None."""
    if args[:1] != ["--pr"] or len(args) != 7:
        return None
    pairs = dict(zip(args[1::2], args[2::2], strict=True))
    if set(pairs) != {"--repo", "--base", "--head"}:
        return None
    return {key[2:]: value for key, value in pairs.items()}


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    trusted = _trusted_args(args)
    if trusted is None and (len(args) > 1 or (args and args[0] != "--pr")):
        unknown = next((arg for arg in args if arg != "--pr"), args[-1])
        print(f"{USAGE}   (unknown argument: {unknown})", file=sys.stderr)
        return 2

    if trusted is not None:
        # Main's guard, run from a temporary checkout of the pinned main commit, gating a branch's
        # checkout at its pinned pushed head (scripts/pre-merge-guard-from-main.sh; design 016 D6
        # point 4). Both commits are pinned, so nothing is re-resolved or re-fetched here.
        root = Path(trusted["repo"])
        if not root.is_dir():
            print(f"{USAGE}   (no such directory: {trusted['repo']})", file=sys.stderr)
            return 2
        root = root.resolve()
        base, head = trusted["base"], trusted["head"]
        for sha in (base, head):
            if not _OID.fullmatch(sha) or _git(root, "cat-file", "-e", f"{sha}^{{commit}}").returncode:
                print(f"{USAGE}   (not a commit id: {sha})", file=sys.stderr)
                return 2
        refs = [head, base]
    else:
        root = Path(__file__).resolve().parents[1]
        base, head = "origin/main", "HEAD"
        refs = ["WORKTREE"]
        if args == ["--pr"]:
            fetch = _git(
                root,
                "fetch",
                "-q",
                "origin",
                "+refs/heads/main:refs/remotes/origin/main",
            )
            if fetch.returncode != 0:
                print("FAIL: origin/main fetch unavailable; --pr union is unverified", file=sys.stderr)
                return 1
            refs.append("origin/main")

    try:
        failures = guard_failures(root, refs, head if trusted is not None else None)
        if args[:1] == ["--pr"]:
            failures.extend(merge_tree_failures(root, base, head, trusted=trusted is not None))
    except RuntimeError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1

    for failure in failures:
        print(f"FAIL: {failure}")
    if not failures:
        print("pre-merge-guard: OK")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
