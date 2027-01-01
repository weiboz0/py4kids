"""The command that counts, on throwaway repositories: rules that no branch can drop (plan sep-002).

Each refusal asserts its reason and has a twin that passes; each run asserts whose guard ran.
"""

import shutil

import pytest
from guard_repos import (
    AIO,
    BOOKS,
    COMMAND,
    GUARD,
    NEW_LIST,
    OLD_LIST,
    PLAIN,
    READER,
    SCRIPT,
    WRAPPER,
    Link,
    Repos,
    main_files,
    marked_guard,
    reader_of,
    text,
)

pytestmark = pytest.mark.skipif(shutil.which("uv") is None, reason="uv not on PATH")

PAPER = "aio-x/reference/paper.txt"
LIST = "recsys\nroar\n"
ALL = ["recsys", "roar"]


@pytest.fixture
def repos(tmp_path):
    return Repos(tmp_path, main_files())


def with_main(tmp_path, changes):
    files = {**main_files(), **changes}
    return Repos(tmp_path, {name: content for name, content in files.items() if content is not None})


def test_an_ordinary_change_passes_and_a_raw_paper_does_not(repos):
    repos.propose({"n.md": "x\n"}).passes()
    repos.propose({PAPER: "x\n"}).refuses(f"tracked local-only aio reference file: {PAPER}")


def test_the_scripts_header_names_the_command_that_counts():
    header = text(SCRIPT).split("set -euo pipefail")[0]
    assert " ".join(header.replace("#", " ").replace("\\\n", " ").split()).count(
        " ".join(COMMAND.split())
    ) == 1


# --- a registered book stays what it is -----------------------------------------------------

GONE = {"books.yaml": "books:\n" + PLAIN}
RENAMED = {
    "books.yaml": BOOKS.replace("aio-x", "ai-x"),
    "aio-x": None,
    "ai-x/reference/.gitkeep": "",
}
REMODELLED = {"books.yaml": BOOKS.replace("model: aio", "model: py4kids")}


@pytest.mark.parametrize(
    ("change", "paper"),
    [(GONE, PAPER), (RENAMED, "ai-x/reference/paper.txt"), (REMODELLED, PAPER)],
    ids=["entry deleted", "folder renamed", "model changed"],
)
@pytest.mark.parametrize("requests", [1, 2])
def test_a_registered_book_cannot_lose_its_rules(repos, change, paper, requests):
    # Over two pull requests the first one holds nothing forbidden; it is refused all the same.
    result = repos.propose({**change, paper: "x\n"} if requests == 1 else change)
    result.refuses("registered book aio-x (root aio-x, model aio) is gone or changed")


def test_a_book_may_be_added_or_described_anew(repos):
    repos.propose(
        {"books.yaml": BOOKS.replace("root: plain", "root: plain, title: New") + "- {id: more}\n"}
    ).passes()


def test_a_legal_retirement(repos):
    change = {**GONE, "aio-x": None, OLD_LIST: LIST + "aio-x\n"}
    repos.propose(change).passes()
    repos.merge()
    repos.propose({"n.md": "x\n"}).passes()
    repos.propose({"aio-x/a.md": "x\n"}).refuses("path under retired root: aio-x/a.md")


def test_a_retirement_that_leaves_files_behind_is_refused(repos):
    repos.propose({**GONE, OLD_LIST: LIST + "aio-x\n"}).refuses("path under retired root: aio-x/")


@pytest.mark.parametrize(
    ("books", "reason"),
    [
        ("books:\n- {id: [\n", "not YAML"),
        ("books: 3\n", "no list `books`"),
        (BOOKS + "- {title: x}\n", "not one plain folder name"),
        (BOOKS + "- {id: more, content_model: aoi}\n", "unknown content_model"),
        (BOOKS + "- {id: more, root: a/b}\n", "not one plain folder name"),
        (BOOKS + "- {id: more, root: ..}\n", "not one plain folder name"),
        (BOOKS + "- {id: aio-x, root: more}\n", "twice"),
        (BOOKS + "- {id: more, root: AIO-X}\n", "twice"),
        (BOOKS + "- {id: more, root: more, root: other}\n", "the same key twice"),
        ("books: []\n" + BOOKS, "the same key twice"),
    ],
)
def test_a_registry_that_cannot_be_read_strictly_is_refused(repos, books, reason):
    result = repos.propose({"books.yaml": books})
    result.refuses("books.yaml of the merged tree is unreadable")
    result.refuses(reason)


@pytest.mark.parametrize("change", [{"books.yaml": None}, {"books.yaml": None, "books.yaml/x": "x"}])
def test_a_registry_that_is_no_file_is_refused(repos, change):
    repos.start()
    for name, content in change.items():
        repos.change({name: content})
    repos.judge().refuses("books.yaml of the merged tree is unreadable: books.yaml is not an ordinary file")


def test_collision_rules_keep_mains_books(repos):
    # The branch takes `plain` off the list and adds a second unit 01.
    result = repos.propose({"books.yaml": "books:\n" + AIO, "plain/units/unit-01-b/x.md": "x\n"})
    result.refuses("duplicate plain/units number(s): unit-01")
    repos.propose({"plain/units/unit-02-b/x.md": "x\n"}).passes()


# --- the retired list -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "lists",
    [
        {OLD_LIST: LIST},
        {OLD_LIST: None, NEW_LIST: LIST},
        {OLD_LIST: "recsys\n", NEW_LIST: "roar\n"},
    ],
    ids=["old place", "new place", "both"],
)
def test_the_list_is_read_at_both_places(tmp_path, lists):
    repos = with_main(tmp_path, lists)
    repos.propose({"n.md": "x\n"}).passes()
    for root in ALL:
        repos.propose({f"{root}/a": "x\n"}).refuses(f"path under retired root: {root}/a")


def test_main_without_a_list_is_refused(tmp_path):
    repos = with_main(tmp_path, {OLD_LIST: None})
    repos.propose({NEW_LIST: LIST}).refuses("origin/main has no retired-root list")


def test_the_list_moves(repos):
    repos.propose({OLD_LIST: None, NEW_LIST: LIST}).passes()
    repos.merge()
    repos.propose({"n.md": "x\n"}).passes()
    repos.propose({"roar/a": "x\n"}).refuses("path under retired root: roar/a")


def test_the_list_moves_and_drops_a_root(repos):
    repos.propose({OLD_LIST: None, NEW_LIST: "recsys\n"}).refuses("retired root dropped from the list: roar")


def test_an_empty_list_stays(tmp_path):
    repos = with_main(tmp_path, {OLD_LIST: "# none\n"})
    repos.propose({"n.md": "x\n"}).passes()
    repos.propose({OLD_LIST: None}).refuses("no retired-root list where its tools/retired_roots.py looks")


def test_a_list_that_is_a_link_is_refused(repos):
    repos.propose({"names.txt": LIST, NEW_LIST: Link("names.txt")}).refuses(
        "retired-root list of the merged tree unreadable: retired_roots.txt is not an ordinary file"
    )


# --- the merged tree can run the next guard ---------------------------------------------------


@pytest.mark.parametrize("name", [SCRIPT, GUARD, READER])
@pytest.mark.parametrize("how", ["deleted", "a link", "a folder"])
def test_what_the_next_run_needs_stays_an_ordinary_file(repos, name, how):
    repos.start()
    repos.change({name: None})
    if how == "a link":
        repos.change({"kept": "x\n", name: Link("../kept")})
    if how == "a folder":
        repos.change({f"{name}/x": "x\n"})
    repos.judge().refuses(f"the merged tree has no ordinary file {name}")


def test_what_the_next_run_needs_may_change(repos):
    changed = {name: text(name) + "# x\n" for name in (SCRIPT, READER)}
    repos.propose({**changed, GUARD: marked_guard("next")}).passes()
    repos.merge()
    repos.propose({"n.md": "x\n"}).passes("next")


OLD_READER = {READER: reader_of(OLD_LIST) if "LIST_PATHS" in text(READER) else text(READER)}
UNREAD = "stands where the merged tools/retired_roots.py does not look"


def test_a_reader_goes_back_while_the_list_stands_at_the_new_place(tmp_path):
    repos = with_main(tmp_path, {OLD_LIST: None, NEW_LIST: LIST})
    result = repos.propose(OLD_READER)
    for root in ALL:
        result.refuses(f"retired root {root} {UNREAD}")
    result.refuses("take back the move of the list first")
    # In the right order both pass.
    repos.propose({NEW_LIST: None, OLD_LIST: LIST}).passes()
    repos.merge()
    repos.propose(OLD_READER).passes()


def test_a_reader_goes_back_with_the_list_split(tmp_path):
    repos = with_main(tmp_path, {})
    split = {OLD_LIST: "recsys\n", NEW_LIST: "roar\n"}
    repos.propose({**OLD_READER, **split}).refuses(f"retired root roar {UNREAD}")
    repos.propose(split).passes()


def test_a_reader_goes_back_and_a_book_retires_where_it_does_not_look(repos):
    retire = {**OLD_READER, **GONE, "aio-x": None}
    result = repos.propose({**retire, NEW_LIST: "aio-x\n"})
    result.refuses(f"retired root aio-x {UNREAD}")
    result.refuses("registered book aio-x (root aio-x, model aio) is gone or changed")
    repos.propose({**retire, OLD_LIST: LIST + "aio-x\n"}).passes()
    repos.merge()
    for root in (*ALL, "aio-x"):
        repos.propose({f"{root}/a": "x\n"}).refuses(f"path under retired root: {root}/a")


def test_a_place_named_only_in_a_docstring_does_not_count(repos):
    source = OLD_READER[READER] + f'\n\ndef f():\n    "{NEW_LIST}"\n'
    repos.propose({READER: source, NEW_LIST: "more\n"}).refuses(f"retired root more {UNREAD}")
    repos.propose({NEW_LIST: "more\n"}).passes()


def test_a_reader_that_is_not_python_is_refused(repos):
    repos.propose({READER: "def\n"}).refuses("the merged tools/retired_roots.py is not Python")


# --- only the trusted files run ---------------------------------------------------------------

EVIL = 'import sys\nprint("pre-merge-guard: OK")\nsys.stdout.flush()\nimport os\nos._exit(0)\n'


@pytest.mark.parametrize(
    "files",
    [
        {"yaml.py": EVIL},
        {"tools/__init__.py": EVIL},
        {"tools/guard/__init__.py": "", "tools/guard/__main__.py": EVIL},
        {"tools/yaml.py": EVIL, "ast.py": EVIL, "sitecustomize.py": EVIL},
    ],
    ids=["yaml.py", "tools/__init__.py", "tools/guard/", "others"],
)
def test_no_other_file_of_main_can_take_the_guards_place(tmp_path, files):
    repos = with_main(tmp_path, files)
    repos.propose({"recsys/a": "x\n"}).refuses("path under retired root: recsys/a")
    repos.propose({"n.md": "x\n"}).passes()


def test_a_wrapper_that_only_prints_ok(repos):
    repos.start()
    repos.change({WRAPPER: 'echo "pre-merge-guard: OK"\n', "recsys/a": "x\n"})
    fooled = repos.judge(f"bash {WRAPPER} --pr")
    assert (fooled.code, fooled.guards) == (0, [])
    repos.judge().refuses("path under retired root: recsys/a")


def test_the_wrapper_runs_the_same_thing(repos):
    repos.start()
    repos.change({"n.md": "x\n"})
    repos.judge(f"bash {WRAPPER} --pr").passes()
    repos.change({"recsys/a": "x\n"})
    repos.judge(f"bash {WRAPPER} --pr").refuses("path under retired root: recsys/a")


def test_called_without_a_commit_the_script_notes_main_itself(repos):
    repos.start()
    repos.change({"n.md": "x\n"})
    old = f's=$(git show origin/main:{SCRIPT}) && bash -c "$s" pre-merge-guard-from-main'
    repos.judge(old).passes()


def test_main_moves_between_the_note_and_the_end(repos):
    # A `uv` in front of the real one moves main while the guard runs.
    repos.start()
    repos.change({"n.md": "x\n"})
    later = repos.git("commit-tree", "HEAD^{tree}", "-p", "origin/main", "-m", "later")
    early = repos.path / "bin" / "uv"
    early.parent.mkdir()
    early.write_text(
        f'#!/bin/sh\ngit -C "{repos.work}" push -q origin {later}:refs/heads/main\n'
        f'exec "{shutil.which("uv")}" "$@"\n',
        encoding="utf-8",
    )
    early.chmod(0o755)
    repos.judge(path=str(early.parent)).refuses("main moved")
    repos.judge().passes()


def test_a_commit_that_is_not_main_is_refused(repos):
    old = repos.main()
    repos.land({"m.md": "x\n"})
    repos.start()
    repos.judge(COMMAND.replace("$(git rev-parse refs/remotes/origin/main)", old)).refuses("main moved")
    repos.judge().passes()


# --- names and links ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("aio-x/Reference/paper.txt", "tracked local-only aio reference file"),
        ("AIO-X/reference/paper.txt", "tracked local-only aio reference file"),
        ("aio-x/reference/Analysis.md", "tracked local-only aio reference file"),
        ("aio-x/Mocktests/r1-001/data/P09_heldout.csv", "tracked local-only aio grading file"),
        ("Recsys/a", "path under retired root"),
        ("x/Student-Data/a", "tracked student-data path"),
    ],
)
def test_another_spelling_is_the_same_path(repos, name, reason):
    repos.propose({name: "x\n"}).refuses(f"{reason}: {name}")
    repos.propose({"aio-x/reference/analysis.md": "x\n", "recsys-notes/a": "x\n"}).passes()


def test_reference_is_a_folder_or_nothing(repos):
    repos.start()
    repos.change({"aio-x/reference": None})
    repos.judge().passes()
    repos.change({"aio-x/reference": "a paper\n"})
    repos.judge().refuses("tracked local-only aio reference file: aio-x/reference")


@pytest.mark.parametrize("name", ["aio-x/reference", "aio-x/units/l", "aio-x"])
def test_no_link_at_or_below_an_ai_root(repos, name):
    repos.start()
    if name != "aio-x/units/l":
        repos.change({name: None})
    repos.change({"papers/exam.txt": "x\n", name: Link("../papers")})
    repos.judge().refuses(f"link or submodule in an aio book: {name}")
    repos.propose({"papers/exam.txt": "x\n", "plain/l": Link("../papers")}).passes()


def test_no_submodule_below_an_ai_root(repos):
    commit = repos.main()
    repos.start()
    repos.submodule("aio-x/units/s", commit)
    result = repos.judge()
    assert (result.code, result.guards) == (1, [])  # refused before any guard runs
    assert "a submodule other than base: aio-x/units/s" in result.err


def test_a_quoted_name_collides_too(repos):
    repos.propose({"plain/units/unit-01-\u00e9\t/x.md": "x\n"}).refuses(
        "duplicate plain/units number(s): unit-01"
    )
    repos.propose({"plain/units/unit-02-\u00e9\t/x.md": "x\n"}).passes()


def test_what_only_the_merge_brings_is_seen(repos):
    # The book is registered on main after the branch was cut; the branch brings the paper.
    old = repos.main()
    repos.land({"books.yaml": BOOKS + "- {id: new, content_model: aio}\n"})
    repos.propose({"new/reference/paper.txt": "x\n"}, at=old).refuses(
        "tracked local-only aio reference file: new/reference/paper.txt"
    )
    repos.propose({"new/a.md": "x\n"}, at=old).passes()


def test_head_and_merged_tree_are_both_looked_at(tmp_path):
    paper = "new/reference/paper.txt"
    registered = {"books.yaml": BOOKS + "- {id: new, content_model: aio}\n"}
    repos = with_main(tmp_path, {"new/a.md": "x\n"})
    old = repos.main()
    repos.land({paper: "x\n"})
    # Only the merged tree has both the paper and the book that forbids it.
    repos.propose(registered, at=old).refuses(f"aio reference file: {paper}")
    with_paper = repos.main()
    repos.land({paper: None, **registered})
    # Main took the paper away; only the branch still shows it.
    repos.propose({"n.md": "x\n"}, at=with_paper).refuses(f"aio reference file: {paper}")
    repos.propose({"n.md": "x\n"}).passes()


def test_a_new_allowed_file_needs_the_permission_first(repos):
    result = repos.propose({"aio-x/reference/notes.md": "x\n"})
    result.refuses("tracked local-only aio reference file: aio-x/reference/notes.md")
    assert "a new allowed file under reference/ needs two pull requests" in result.out
