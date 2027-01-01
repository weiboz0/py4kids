"""The copy of the AI Olympiad books must equal a commit that py4aio verified (tools/aio_mirror.py,
plan ci-003), on small git repositories."""

import os
import subprocess
from pathlib import Path

import pytest

from tools import aio_mirror

REGISTRY = """books:
  - {id: kids, root: kids}
  - {id: olympiad, root: olympiad, content_model: aio, aio_round: 1}
"""
FILES = {
    "olympiad/lesson.md": "lesson one\n",
    "olympiad/helper.py": "x = 1\n",
    "scripts/aio/build.sh": "echo build\n",
    "aio_tools/model.py": "MODEL = 1\n",
}


def git(repo: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          capture_output=True, text=True, check=True)
    return done.stdout.strip()


def write(repo: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def commit(repo: Path, files: dict[str, str] | None = None) -> str:
    write(repo, files or {})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "change", "--allow-empty")
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repos(tmp_path, monkeypatch):
    """(this repository on a branch, py4aio beside it), with equal books."""
    for name in ("AIO_VERIFIED_IN", "AIO_CHECKOUT"):
        monkeypatch.delenv(name, raising=False)
    for name in list(os.environ):
        if name.startswith("GIT_"):
            monkeypatch.delenv(name)
    kids, aio = tmp_path / "py4kids", tmp_path / "py4aio"
    for repo, files in ((kids, FILES | {"books.yaml": REGISTRY, "kids/a.md": "a\n",
                                        ".gitignore": "*.cache\n"}),
                        (aio, FILES | {"README.md": "aio\n", ".gitignore": "*.cache\n"})):
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        commit(repo, files)
    git(kids, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(kids, "checkout", "-qb", "feature")
    return kids, aio


def refused(repo: Path, *words: str, everything: bool = False) -> None:
    with pytest.raises(aio_mirror.MirrorError) as error:
        aio_mirror.check(repo, everything)
    for word in words:
        assert word in str(error.value)


def test_an_ordinary_branch_needs_nothing(repos):
    kids, _aio = repos
    commit(kids, {"kids/a.md": "b\n"})
    said = aio_mirror.check(kids)
    assert said == f"no mirrored file changed since origin/main {git(kids, 'rev-parse', 'origin/main')}"


NEEDS = "AIO_VERIFIED_IN must be the full 40-digit SHA"


@pytest.mark.parametrize("change", [
    {"olympiad/lesson.md": "other\n"}, {"olympiad/new.md": "new\n"},
    {"olympiad/r\u00e9sum\u00e9 \"1\".md": "quoted\n"},
], ids=["changed", "added", "quoted name"])
def test_a_committed_change_needs_a_verified_commit(repos, change):
    commit(repos[0], change)
    refused(repos[0], NEEDS)


@pytest.mark.parametrize("to", [None, "olympiad/moved.md", "kids/moved.md"])
def test_a_deleted_or_moved_file_counts(repos, to):
    kids, _aio = repos
    git(kids, *(["mv", "olympiad/lesson.md", to] if to else ["rm", "-q", "olympiad/lesson.md"]))
    commit(kids)
    refused(kids, NEEDS)


def test_what_is_not_committed_is_refused_by_kind(repos):
    kids, _aio = repos
    write(kids, {"olympiad/\u00e9.md": "new\n"})
    refused(kids, "untracked files", "commit them first")
    git(kids, "add", "-A")
    refused(kids, "staged changes")
    git(kids, "rm", "-q", "--cached", "olympiad/\u00e9.md")
    (kids / "olympiad/\u00e9.md").unlink()
    write(kids, {"olympiad/lesson.md": "other\n"})
    refused(kids, "changes that are not staged")


def test_a_staged_change_undone_only_in_the_working_tree_is_seen(repos):
    kids, _aio = repos
    write(kids, {"olympiad/lesson.md": "other\n"})
    git(kids, "add", "-A")
    write(kids, {"olympiad/lesson.md": FILES["olympiad/lesson.md"]})
    refused(kids, "staged changes, changes that are not staged")


def test_a_committed_change_whose_reversal_is_only_staged_is_seen(repos):
    kids, _aio = repos
    commit(kids, {"olympiad/lesson.md": "other\n"})
    write(kids, {"olympiad/lesson.md": FILES["olympiad/lesson.md"]})
    git(kids, "add", "-A")
    refused(kids, "staged changes")


def test_an_ignored_file_does_not_count_on_either_side(repos, monkeypatch):
    kids, aio = repos
    write(kids, {"olympiad/a.cache": "1"})
    write(aio, {"olympiad/b.cache": "2"})
    assert aio_mirror.check(kids).startswith("no mirrored file changed")
    monkeypatch.setenv("AIO_VERIFIED_IN", git(aio, "rev-parse", "HEAD"))
    assert "2 files equal py4aio" in aio_mirror.check(kids, everything=True)


def test_the_tools_are_not_compared(repos, monkeypatch):
    """Each repository has its own (plan sep-003), also beside a changed book."""
    kids, aio = repos
    tools = {"aio_tools/model.py": "MODEL = 2\n", "aio_tools/new.py": "NEW = 1\n", "scripts/aio/build.sh": "x\n"}
    commit(kids, tools)
    write(kids, {"aio_tools/model.py": "MODEL = 3\n"})
    assert aio_mirror.check(kids).startswith("no mirrored file changed")
    change = {"olympiad/lesson.md": "lesson two\n"}
    monkeypatch.setenv("AIO_VERIFIED_IN", commit(aio, change))
    commit(kids, change)
    assert "2 files equal py4aio" in aio_mirror.check(kids)


def test_each_registered_aio_book_is_compared(repos, monkeypatch):
    kids, aio = repos
    books = f"{REGISTRY}  - {{id: second, root: second, content_model: aio, aio_round: 2}}\n"
    commit(kids, {"books.yaml": books, "second/lesson.md": "one\n"})
    monkeypatch.setenv("AIO_VERIFIED_IN", commit(aio, {"second/lesson.md": "one\n"}))
    assert "3 files equal py4aio" in aio_mirror.check(kids)
    commit(kids, {"second/lesson.md": "two\n"})
    refused(kids, "1 file(s) differ", "second/lesson.md")


def test_gits_own_variables_cannot_hide_a_change(repos, monkeypatch):
    kids, _aio = repos
    commit(kids, {"olympiad/lesson.md": "other\n"})
    monkeypatch.setenv("GIT_LITERAL_PATHSPECS", "1")
    refused(kids, NEEDS)


def test_gits_own_variables_cannot_swap_the_repository(repos, monkeypatch):
    """With GIT_DIR, `git -C <py4aio>` would answer for this repository."""
    kids, aio = repos
    monkeypatch.setenv("AIO_VERIFIED_IN", commit(kids, {"olympiad/lesson.md": "other\n"}))
    monkeypatch.setenv("GIT_DIR", str(kids / ".git"))
    refused(kids, f"{aio} holds no commit")


def test_this_repository_cannot_vouch_for_itself(repos, monkeypatch, tmp_path):
    kids, _aio = repos
    monkeypatch.setenv("AIO_VERIFIED_IN", commit(kids, {"olympiad/lesson.md": "other\n"}))
    tree = tmp_path / "tree"
    git(kids, "worktree", "add", "-q", str(tree), "-b", "other")
    for folder in (kids, kids / "olympiad", tree):
        monkeypatch.setenv("AIO_CHECKOUT", str(folder))
        refused(kids, "is this repository, not py4aio")


def test_a_whole_verified_change_passes(repos, monkeypatch):
    kids, aio = repos
    change = {"olympiad/lesson.md": "lesson two\n", "olympiad/helper.py": "x = 2\n"}
    monkeypatch.setenv("AIO_VERIFIED_IN", commit(aio, change))
    commit(kids, change)
    assert "2 files equal py4aio" in aio_mirror.check(kids)


def test_a_part_of_a_verified_change_is_refused(repos, monkeypatch):
    kids, aio = repos
    change = {"olympiad/lesson.md": "lesson two\n", "olympiad/helper.py": "x = 2\n"}
    monkeypatch.setenv("AIO_VERIFIED_IN", commit(aio, change))
    commit(kids, {"olympiad/lesson.md": "lesson two\n"})
    refused(kids, "1 file(s) differ", "olympiad/helper.py")


def test_a_file_that_only_py4aio_has_is_refused(repos, monkeypatch):
    kids, aio = repos
    monkeypatch.setenv("AIO_VERIFIED_IN", commit(aio, {"olympiad/extra.md": "extra\n"}))
    refused(kids, "olympiad/extra.md", everything=True)


def test_a_changed_mode_is_refused(repos, monkeypatch):
    kids, aio = repos
    monkeypatch.setenv("AIO_VERIFIED_IN", git(aio, "rev-parse", "HEAD"))
    git(kids, "update-index", "--chmod=+x", "olympiad/helper.py")
    git(kids, "commit", "-qm", "mode")
    git(kids, "checkout", "-q", "--", ".")
    refused(kids, "olympiad/helper.py")


def test_a_branch_behind_main_is_refused(repos, monkeypatch):
    """Another mirror has landed: what would be merged is neither of the two verified trees."""
    kids, aio = repos
    git(kids, "checkout", "-q", "main")
    commit(kids, {"olympiad/helper.py": "x = 3\n"})
    git(kids, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(kids, "checkout", "-q", "feature")
    change = {"olympiad/lesson.md": "lesson two\n"}
    monkeypatch.setenv("AIO_VERIFIED_IN", commit(aio, change))
    commit(kids, change)
    refused(kids, "does not contain origin/main")
    git(kids, "reset", "-q", "--hard", "HEAD~1")
    assert aio_mirror.check(kids).startswith("no mirrored file changed")
    refused(kids, "does not contain origin/main", everything=True)


@pytest.mark.parametrize("value", ["", "x", "abc1234", "A" * 40, "g" * 40])
def test_a_malformed_commit_is_refused(repos, monkeypatch, value):
    monkeypatch.setenv("AIO_VERIFIED_IN", value)
    refused(repos[0], NEEDS, everything=True)


def test_an_unknown_commit_and_a_missing_checkout_are_refused(repos, monkeypatch, tmp_path):
    monkeypatch.setenv("AIO_VERIFIED_IN", "0" * 40)
    refused(repos[0], "holds no commit", everything=True)
    monkeypatch.setenv("AIO_CHECKOUT", str(tmp_path / "nowhere"))
    refused(repos[0], "no py4aio checkout", everything=True)


def test_no_merge_base_fails(repos):
    kids, _aio = repos
    git(kids, "update-ref", "-d", "refs/remotes/origin/main")
    refused(kids, "git rev-parse")
    git(kids, "checkout", "-q", "--orphan", "alone")
    commit(kids, {"kids/a.md": "another history\n"})
    git(kids, "update-ref", "refs/remotes/origin/main", "main")
    refused(kids, "git merge-base")


def test_a_worktree_finds_the_checkout_beside_the_main_one(repos, monkeypatch, tmp_path):
    kids, aio = repos
    tree = tmp_path / "elsewhere/tree"
    git(kids, "worktree", "add", "-q", str(tree), "-b", "other")
    monkeypatch.setenv("AIO_VERIFIED_IN", git(aio, "rev-parse", "HEAD"))
    assert "2 files equal py4aio" in aio_mirror.check(tree, everything=True)


def test_the_command_says_why_and_fails(repos, capsys):
    kids, _aio = repos
    assert aio_mirror.main(["--root", str(kids)]) == 0
    assert capsys.readouterr().out.startswith("aio-mirror: no mirrored file changed")
    assert aio_mirror.main(["--root", str(kids), "--all"]) == 1
    assert capsys.readouterr().err.startswith("FAIL: aio-mirror: AIO_VERIFIED_IN")
