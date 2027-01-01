"""What `site-check` stores and when it believes it (plan sep-004, phase C): no failure, and no pass whose
key lacks a committed file that the findings depend on."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from test_site_bundle import demo_book, git

from tools.export import answers, check
from tools.export.bundle import export_book
from tools.export.check import site_check_findings

ROW = {"aio": {"exporter": "ai_code.site:export", "cli": "ai_code.site:main"}}
BOOKS = [
    {"id": "first"},
    {"id": "second", "depends_on": ["first"], "peers": ["peer"]},
    {"id": "third", "depends_on": ["second"]},
    {"id": "peer", "peers": ["second"]},
    {"id": "variant", "variant_of": "first"},
    {"id": "ai-one", "content_model": "aio", "aio_round": 1},
    {"id": "ai-two", "content_model": "aio", "aio_round": 2},  # the round 1 book without a `depends_on`
]
# The key's inputs for every book, and for an AI book too: a folder by one file in it.
SHARED = ["tools/x.py", "runner/py/case_norm.py", "books.yaml", "uv.lock", "pyproject.toml", ".python-version"]
OF_AI = ["ai_code/site.py", "runner/packages.json", "runner/package.json"]
MAP, ARTIFACTS = "curriculum/coverage-map.yaml", "curriculum/artifacts.yaml"
INPUTS = {
    "first": ["first/syllabus.md", *SHARED, "site/ids/first.json"],
    "third": ["third/syllabus.md", f"second/{MAP}", f"first/{MAP}", f"peer/{MAP}", *SHARED, "site/ids/third.json"],
    "variant": ["variant/syllabus.md", f"first/{MAP}"],
    "ai-one": ["ai-one/syllabus.md", *SHARED, *OF_AI, "site/ids/ai-one.json"],
    "ai-two": ["ai-two/syllabus.md", f"ai-one/{ARTIFACTS}", *SHARED, *OF_AI, "site/ids/ai-two.json"],
}
CASES = [(book, name) for book, names in INPUTS.items() for name in names]
FOLDERS = [(book, name) for book, name in CASES if "/" in name and not name.startswith(("site/ids", "runner/pack"))]


def put(root: Path, name: str, text: str = "1\n") -> None:
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text(text, encoding="utf-8")


def commit(root: Path) -> None:
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "change")


@pytest.fixture(scope="module")
def made(tmp_path_factory) -> Path:
    root = tmp_path_factory.mktemp("memory") / "repo"
    books = [{"root": book["id"], "site": True, **book} for book in BOOKS]
    put(root, "books.yaml", yaml.safe_dump({"books_version": 2, "content_models": ROW, "books": books}))
    put(root, ".gitignore", "build/\nlocal/\n")
    for name in {name for _book, name in CASES} - {"books.yaml"}:
        put(root, name)
    for book in BOOKS:
        put(root, f"{book['id']}/site.yaml", "classification: proposed\nfixture_budget_kb: 130\n")
    git(root, "init", "-q")
    commit(root)
    return root


class Memory:
    def __init__(self, root: Path, monkeypatch) -> None:
        self.root, self.runs, self.found = root, 0, []
        monkeypatch.setattr(check, "_compute", self.compute)

    def compute(self, *_args) -> list[str]:
        self.runs += 1
        return list(self.found)

    def computes(self, book: str) -> bool:
        """Does `site-check` compute now, or give the stored list?"""
        before = self.runs
        assert site_check_findings(self.root, book) == self.found
        return self.runs > before

    def warm(self, book: str) -> None:
        assert self.computes(book)
        assert not self.computes(book), "the pass was not read again"


@pytest.fixture
def memory(made, tmp_path, monkeypatch) -> Memory:
    root = tmp_path / "repo"
    shutil.copytree(made, root, symlinks=True)
    return Memory(root, monkeypatch)


# --- what is stored ----------------------------------------------------------------------------------


def test_a_failure_is_never_stored_and_ends_with_its_cause(memory):
    """Its cause can be a folder that git ignores, and that was not copied yet (sep-002 A)."""
    def compute(*_args):
        memory.runs += 1
        memory.found = [] if (memory.root / "local/vectors.txt").is_file() else ["FAIL: third: no local/vectors.txt"]
        return memory.found

    check._compute = compute  # the fixture puts the real one back
    for _ in range(2):
        assert site_check_findings(memory.root, "third") == ["FAIL: third: no local/vectors.txt"]
    assert memory.runs == 2 and not (memory.root / "build/site-check/third/findings.json").exists()
    put(memory.root, "local/vectors.txt")
    assert site_check_findings(memory.root, "third") == [] and memory.runs == 3
    assert site_check_findings(memory.root, "third") == [] and memory.runs == 3


def test_a_failure_takes_an_older_pass_away_and_a_warning_is_stored(memory):
    memory.warm("first")
    memory.found = ["FAIL: one"]
    put(memory.root, "first/syllabus.md", "2\n")
    assert memory.computes("first")
    assert not (memory.root / "build/site-check/first/findings.json").exists()
    memory.found = ["INFO: first", "WARN: one"]
    commit(memory.root)
    memory.warm("first")


def test_a_real_export_does_not_read_what_is_stored(tmp_path, monkeypatch):
    answers.clear_caches()
    root = demo_book.build_site_root(tmp_path / "root")
    opened = []
    real = Path.open
    put(root, "build/site-check/demo/findings.json", "no list")

    def spy(self, *args, **kwargs):
        opened.append(Path(self).name)
        return real(self, *args, **kwargs)

    for name in ("read_text", "read_bytes"):
        whole = getattr(Path, name)
        monkeypatch.setattr(Path, name, lambda self, *args, whole=whole, **kwargs: (
            opened.append(Path(self).name), whole(self, *args, **kwargs))[1])
    monkeypatch.setattr(Path, "open", spy)
    export_book(root, "demo", root / "build/site-check/demo")
    assert "books.yaml" in opened and "findings.json" not in opened


# --- what the key covers -----------------------------------------------------------------------------


@pytest.mark.parametrize("how", ["committed", "uncommitted"])
@pytest.mark.parametrize(("book", "name"), CASES)
def test_a_change_of_one_input_refuses_the_stored_pass(memory, book, name, how):
    memory.warm(book)
    with (memory.root / name).open("a", encoding="utf-8") as file:
        file.write("# changed\n")
    if how == "committed":
        commit(memory.root)
    assert memory.computes(book)
    assert memory.computes(book) is (how == "uncommitted")  # a change that is not committed has no key


@pytest.mark.parametrize(("book", "name"), FOLDERS)
def test_a_new_file_beside_an_input_refuses_the_stored_pass(memory, book, name):
    memory.warm(book)
    put(memory.root, str(Path(name).with_name("new.txt")))
    assert memory.computes(book)


@pytest.mark.parametrize(("book", "name"), [
    *((book, name) for book in ("first", "ai-one") for name in ("pyproject.toml", ".python-version")),
    *(("ai-two", name) for name in OF_AI[1:])])
def test_a_file_that_may_be_absent_is_in_the_key_as_absent(memory, book, name):
    """`runner/packages.json` for a book without `runs_code`: that it is there makes findings."""
    (memory.root / name).unlink()
    commit(memory.root)
    memory.warm(book)
    put(memory.root, name)
    assert memory.computes(book)
    commit(memory.root)
    assert memory.computes(book)
    memory.root.joinpath(name).unlink()
    commit(memory.root)
    assert memory.computes(book)
    put(memory.root, ".gitignore", f"build/\n{name}\n")
    commit(memory.root)
    assert not memory.computes(book)
    put(memory.root, name)  # git ignores it, and no status shows it
    assert memory.computes(book) and memory.computes(book)


def test_another_books_folder_and_the_build_are_not_in_the_key(memory):
    for book in ("first", "third", "ai-one"):
        memory.warm(book)
    for name in ("variant/syllabus.md", "ai-two/syllabus.md", "site/ids/variant.json", "site/src/page.ts",
                 "build/new/x.txt", "local/x.txt"):
        put(memory.root, name, "2\n")
    assert not any(memory.computes(book) for book in ("first", "third", "ai-one"))


@pytest.mark.parametrize("change", ["a folder", "a file", "a file that becomes a folder", "a link", "one is gone"])
@pytest.mark.parametrize("committed", [False, True])
def test_the_top_folders_names_are_in_an_ai_books_key(memory, change, committed):
    """The catalog refuses a folder `aio-extra/` that is not registered. An empty one git does not show."""
    extra = memory.root / "aio-extra"
    if change in ("a file that becomes a folder", "one is gone"):
        put(memory.root, "aio-extra")
        if committed:
            commit(memory.root)
    for book in ("ai-one", "ai-two", "first"):
        memory.warm(book)
    if extra.exists():
        extra.unlink()
    if change == "a link":
        os.symlink("ai-one", extra)
    elif change == "a file":
        put(memory.root, "aio-extra")
    elif change != "one is gone":
        put(memory.root, "aio-extra/notes.txt")
    if committed:
        commit(memory.root)
    assert memory.computes("ai-one") and memory.computes("ai-two")
    assert not memory.computes("first")  # a Python book's export does not look there


@pytest.mark.parametrize("book", ["first", "variant"])
def test_a_book_is_looked_for_in_its_registered_folder(memory, book):
    """For the book itself and for one that it is a variant of."""
    data = yaml.safe_load((memory.root / "books.yaml").read_text(encoding="utf-8"))
    data["books"][0]["root"] = "moved"
    put(memory.root, "books.yaml", yaml.safe_dump(data))
    git(memory.root, "mv", "first", "moved")
    commit(memory.root)
    memory.warm(book)
    put(memory.root, f"moved/{MAP}", "2\n")
    assert memory.computes(book)


@pytest.mark.parametrize("committed", [False, True])
@pytest.mark.parametrize("book", ["first", "ai-one"])
def test_a_ledger_renamed_away_refuses_the_stored_pass(memory, book, committed):
    """Git's state has one entry for a rename, with both paths; the key once read only the new one."""
    memory.warm(book)
    git(memory.root, "config", "status.renames", "true")
    git(memory.root, "mv", f"site/ids/{book}.json", "site/ids/old.json")
    shown = subprocess.run(["git", "-C", str(memory.root), "status", "--porcelain"], capture_output=True, text=True,
                           check=True).stdout
    assert shown == f"R  site/ids/{book}.json -> site/ids/old.json\n"
    if committed:
        commit(memory.root)
    assert memory.computes(book)
