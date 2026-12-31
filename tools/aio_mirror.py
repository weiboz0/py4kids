"""The AI Olympiad books here must equal the ones that weiboz0/py4aio verified (plan ci-003).

This repository keeps a copy of those books and of their tools, because the website is built from
it. Their content is checked in py4aio alone, so a branch that changes the copy must name a commit
of py4aio, and its whole copy must equal that commit's.

    uv run python -m tools.aio_mirror [--all]

`--all` compares also when the branch changes nothing. The comparison needs AIO_VERIFIED_IN (the
full SHA of a py4aio commit, one that passed `ci-local.sh --all-books` there) and a local checkout
that holds it: AIO_CHECKOUT, by default the folder `py4aio` beside this repository's main checkout.
No network is used. Any question that git cannot answer fails.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

BASE = "origin/main"
TOOL_ROOTS = ("scripts/aio", "tools/aio")
# This repository's own files in those folders: the website's side of the books with its tests, and
# the tests that read each repository's own gate. py4aio's copies may differ. Some exist only here,
# where the site and the Python runner are: which code runs in it, and the results (plan aio-005), and
# the items' test cases in the bundle and in both runtimes (plan aio-006).
OWN = (
    "tools/aio/browser_runs.json",
    "tools/aio/case_runs.py",
    "tools/aio/site_cases.py",
    "tools/aio/site_export.py",
    "tools/aio/site_outputs.py",
    "tools/aio/site_runnable.py",
    "tools/aio/tests/test_case_runs.py",
    "tools/aio/tests/test_site_cases.py",
    "tools/aio/tests/test_site_export.py",
    "tools/aio/tests/test_site_outputs.py",
    "tools/aio/tests/test_site_runnable.py",
    "tools/aio/tests/ci_local_text.py",
    "tools/aio/tests/test_integration.py",
    "tools/aio/tests/test_r2_001_checks.py",
)
SHA = re.compile(r"[0-9a-f]{40}")
SHOWN = 10


class MirrorError(RuntimeError):
    """Why the copy may not go on, as one text."""


def git(repo: Path, *args: str, accept: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess:
    """A git command; any exit code outside `accept` is an error. The caller's GIT_ variables are
    dropped: GIT_DIR would answer for another repository, and others change what a path means."""
    clean = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    try:
        done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=False,
                              env=clean)
    except OSError as error:
        raise MirrorError(f"git is not available: {error}") from error
    if done.returncode not in accept:
        said = done.stderr.decode(errors="replace").strip()
        raise MirrorError(f"git {' '.join(args[:2])} failed: {said}")
    return done


def line(repo: Path, *args: str) -> str:
    return git(repo, *args).stdout.decode().strip()


def common_folder(repo: Path) -> Path:
    """The .git folder that a repository shares with its worktrees."""
    return Path(line(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()


def mirrored_roots(repo: Path) -> list[str]:
    """The folders of the registered aio books, and their tools."""
    books = yaml.safe_load((repo / "books.yaml").read_text(encoding="utf-8"))["books"]
    roots = [book["root"] for book in books if book.get("content_model") == "aio"]
    if not roots:
        raise MirrorError("books.yaml registers no book with content_model: aio")
    return [*roots, *TOOL_ROOTS]


def mirrored(roots: list[str]) -> list[str]:
    """git's path arguments for the mirrored tree: the folders without this repository's own files."""
    return ["--", *(f":(top,literal){root}" for root in roots),
            *(f":(top,exclude,literal){path}" for path in OWN)]


def differs(repo: Path, *args: str) -> bool:
    return git(repo, "diff", "--no-ext-diff", "--quiet", *args, accept=(0, 1)).returncode == 1


def pending(repo: Path, paths: list[str]) -> list[str]:
    """What is not committed in the mirrored tree. Each question is asked by itself."""
    found = []
    if differs(repo, "--cached", "HEAD", *paths):
        found.append("staged changes")
    if differs(repo, *paths):
        found.append("changes that are not staged")
    if git(repo, "ls-files", "--others", "--exclude-standard", "-z", *paths).stdout:
        found.append("untracked files")
    return found


def touched(repo: Path, base: str, paths: list[str]) -> bool:
    """Whether anything there changed since `base`, committed or not."""
    return bool(pending(repo, paths)) or differs(repo, base, "HEAD", *paths)


def entries(repo: Path, commit: str, roots: list[str]) -> dict[bytes, bytes]:
    """Path -> mode, kind and blob of every mirrored file of a commit."""
    listed = git(repo, "ls-tree", "-r", "-z", "--full-tree", commit, "--", *roots).stdout
    found = dict(reversed(row.split(b"\t", 1)) for row in listed.split(b"\0") if row)
    return {path: entry for path, entry in found.items() if path.decode(errors="replace") not in OWN}


def verified_commit(repo: Path) -> tuple[Path, str]:
    """The py4aio checkout and the commit that AIO_VERIFIED_IN names."""
    commit = os.environ.get("AIO_VERIFIED_IN", "")
    if not SHA.fullmatch(commit):
        raise MirrorError("AIO_VERIFIED_IN must be the full 40-digit SHA of the py4aio commit that "
                          f"passed `ci-local.sh --all-books` there, not {commit!r}")
    common = common_folder(repo)
    checkout = Path(os.environ.get("AIO_CHECKOUT") or common.parent.parent / "py4aio")
    if not checkout.is_dir():
        raise MirrorError(f"no py4aio checkout at {checkout} (set AIO_CHECKOUT)")
    if common_folder(checkout) == common:
        raise MirrorError(f"{checkout} is this repository, not py4aio")
    if git(checkout, "cat-file", "-e", f"{commit}^{{commit}}", accept=(0, 1, 128)).returncode:
        raise MirrorError(f"{checkout} holds no commit {commit}")
    return checkout, commit


def compare(repo: Path, roots: list[str]) -> str:
    """HEAD's whole mirrored tree against the verified commit's."""
    checkout, commit = verified_commit(repo)
    ours, theirs = entries(repo, "HEAD", roots), entries(checkout, commit, roots)
    if not theirs:
        raise MirrorError(f"{commit} holds none of {', '.join(roots)}")
    wrong = sorted(path for path in ours.keys() | theirs.keys() if ours.get(path) != theirs.get(path))
    if wrong:
        shown = "".join(f"\n  {path.decode(errors='replace')}" for path in wrong[:SHOWN])
        more = f"\n  and {len(wrong) - SHOWN} more" if len(wrong) > SHOWN else ""
        raise MirrorError(f"{len(wrong)} file(s) differ from py4aio {commit}:{shown}{more}")
    return f"{len(ours)} files equal py4aio {commit}"


def check(repo: Path, everything: bool = False) -> str:
    """What to print when the copy may go on; MirrorError when it may not."""
    roots = mirrored_roots(repo)
    paths = mirrored(roots)
    main = line(repo, "rev-parse", "--verify", f"{BASE}^{{commit}}")
    base = line(repo, "merge-base", BASE, "HEAD")
    left = pending(repo, paths)
    changed = touched(repo, base, paths)
    if not changed and not everything:
        own = [path for path in OWN if touched(repo, base, ["--", f":(top,literal){path}"])]
        note = f"; changed here, and py4aio holds a copy: {', '.join(own)}" if own else ""
        return f"no mirrored file changed since {BASE} {main}{note}"
    if left:
        raise MirrorError(f"the mirrored files have {', '.join(left)}; commit them first, because "
                          "HEAD is what is compared and pushed")
    if base != main:
        raise MirrorError(f"the branch does not contain {BASE} {main}; merge it first, so that "
                          "what lands is what was compared")
    return f"{compare(repo, roots)}; {BASE} is {main}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.aio_mirror")
    parser.add_argument("--all", action="store_true", dest="everything")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    try:
        print(f"aio-mirror: {check(args.root.resolve(), args.everything)}")
    except (MirrorError, OSError, yaml.YAMLError) as error:
        print(f"FAIL: aio-mirror: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
