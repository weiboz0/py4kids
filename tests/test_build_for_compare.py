"""What scripts/build-for-compare.sh refuses before it builds anything (plan sep-001)."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
TAG = "pdfs-2026-12-10"
BUNDLES = ("--stage", "bundles", "--tag", TAG)


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """A git worktree with one commit; no build could run in it."""
    path = tmp_path / "tree"
    path.mkdir()
    (path / "books.yaml").write_text("books: []\n", encoding="utf-8")
    for command in (["init", "-q"], ["add", "."],
                    ["-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-qm", "t"]):
        subprocess.run(["git", "-C", str(path), *command], check=True)
    return path


def build(*arguments, **settings: str) -> tuple[int, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("PY4KIDS_")} | settings
    done = subprocess.run(["bash", str(SCRIPTS / "build-for-compare.sh"), *map(str, arguments)],
                          capture_output=True, text=True, env=env, check=False)
    return done.returncode, done.stderr


def helper(*arguments, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPTS / "build_for_compare.py"),
                           *map(str, arguments)], capture_output=True, text=True, cwd=cwd,
                          check=False)


@pytest.mark.parametrize("options", [
    (),
    ("--stage", "pages"),
    ("--stage", "sites"),
    ("--stage", "sites", "--tag", TAG),
    ("--stage", "sites", "--content", ".", "--books-commit", "0" * 40),
    (*BUNDLES, "--content", "."),
    (*BUNDLES, "--target", "staging"),
    (*BUNDLES, "--jobs", "0"),
    (*BUNDLES, "--deploy", "yes"),
])
def test_wrong_options_are_refused(tree, tmp_path, options):
    code, message = build(*options, tree, tmp_path / "out")
    assert code == 2 and "--stage bundles" in message
    assert not (tmp_path / "out").exists()


def test_a_bundles_build_needs_a_release_tag(tree, tmp_path):
    for options in (("--stage", "bundles"), ("--stage", "bundles", "--tag", "a b")):
        code, message = build(*options, tree, tmp_path / "out")
        assert code == 2 and "needs a release tag" in message


def test_the_books_commit_is_a_full_sha(tree, tmp_path):
    code, message = build(*BUNDLES, "--books-commit", "main", tree, tmp_path / "out")
    assert code == 2 and "needs a full SHA" in message


@pytest.mark.parametrize("name", [
    "PY4KIDS_TEST_HOOKS", "PY4KIDS_SITE_ORIGIN", "PY4KIDS_RUNNER_ORIGIN", "PY4KIDS_SITE_CONTENT",
    "PY4KIDS_RUNNER_OUT", "PY4KIDS_TEST_PYODIDE_DIR", "PY4KIDS_TEST_PACKAGES_DIR",
])
def test_settings_that_change_a_build_are_refused(tree, tmp_path, name):
    code, message = build(*BUNDLES, tree, tmp_path / "out", **{name: "1"})
    assert code == 2 and f"{name} is set" in message


def test_an_existing_out_is_refused_and_kept(tree, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "mine").write_text("x", encoding="utf-8")
    code, message = build(*BUNDLES, tree, out)
    assert code == 2 and "exists" in message
    assert (out / "mine").read_text(encoding="utf-8") == "x"


def test_the_rest_of_a_failed_build_is_refused(tree, tmp_path):
    (tmp_path / "out.part").mkdir()
    code, message = build(*BUNDLES, tree, tmp_path / "out")
    assert code == 2 and "out.part exists" in message


def test_an_out_inside_the_tree_is_refused(tree):
    code, message = build(*BUNDLES, tree, tree / "out")
    assert code == 2 and "inside the tree" in message


def test_only_the_top_of_a_worktree_is_taken(tree, tmp_path):
    (tree / "sub").mkdir()
    for path, reason in ((tree / "sub", "not the top of a git worktree"),
                         (tmp_path / "nowhere", "no tree")):
        code, message = build(*BUNDLES, path, tmp_path / "out")
        assert code == 2 and reason in message


def test_a_changed_or_untracked_file_stops_the_build(tree, tmp_path):
    (tree / "new.txt").write_text("x", encoding="utf-8")
    code, message = build(*BUNDLES, tree, tmp_path / "out")
    assert code == 1 and "uncommitted changes before the build" in message and "new.txt" in message
    (tree / "new.txt").unlink()
    (tree / "books.yaml").write_text("books: [1]\n", encoding="utf-8")
    code, message = build(*BUNDLES, tree, tmp_path / "out")
    assert code == 1 and "books.yaml" in message
    assert not (tree / "build").exists() and not (tmp_path / "out").exists()


def test_a_missing_or_linked_content_folder_is_refused(tree, tmp_path):
    (tmp_path / "link").symlink_to(tree)
    for content in ("nowhere", "link"):
        code, message = build("--stage", "sites", "--content", tmp_path / content, tree,
                              tmp_path / "out")
        assert code == 2 and "no content folder" in message


def test_the_digest_is_the_one_of_the_build_record(tmp_path):
    (tmp_path / "content/b").mkdir(parents=True)
    (tmp_path / "content/b/x.json").write_bytes(b"1")
    (tmp_path / "content/a.json").write_bytes(b"2")
    rows = "".join(f"{p}\0{hashlib.sha256(d).hexdigest()}\n"
                   for p, d in (("a.json", b"2"), ("b/x.json", b"1")))
    done = helper("digest", "content", cwd=tmp_path)
    assert done.stdout.strip() == hashlib.sha256(rows.encode()).hexdigest()
    (tmp_path / "content/link").symlink_to("a.json")
    done = helper("digest", "content", cwd=tmp_path)
    assert done.returncode == 1 and "not a regular file" in done.stderr


def test_an_export_without_the_runs_list_fails(tmp_path):
    for module, reason in (("no_such_module", "no module no_such_module"),
                           ("json", "json has no list RUNS")):
        done = helper("export", "acsl", TAG, module, "runs.json", cwd=tmp_path)
        assert done.returncode == 1 and reason in done.stderr
    assert not (tmp_path / "runs.json").exists()


def test_only_a_build_record_is_read(tmp_path):
    record = tmp_path / "build-record.json"
    record.write_text(json.dumps({"format": 1, "books": ["a", "b"]}), encoding="utf-8")
    assert helper("get", record, "books", cwd=tmp_path).stdout == "a b\n"
    assert helper("get", record, "release_tag", cwd=tmp_path).returncode == 1
    record.write_text(json.dumps({"format": 2, "books": []}), encoding="utf-8")
    assert helper("get", record, "books", cwd=tmp_path).returncode == 1
