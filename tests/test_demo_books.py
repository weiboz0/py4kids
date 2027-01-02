"""The demo books have the properties for which they were made (plan sep-005).

Each property is asserted with the call that its consumer makes, so an edit that loses it fails here, with
its name. A property that can be lost in silence has a twin: the test takes just that property away, and
expects the exact other result.
"""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import nbformat
import pytest
import yaml
from test_books import FLAGS, _step1_registry_script

from tools.books import (
    model_code,
    model_package,
    publication_config_errors,
    qualified_concept_id_pattern,
)
from tools.cases import fixture_entry, load_case_norm
from tools.export import answers
from tools.export.answer_model import AnswerModel
from tools.export.bundle import dumps
from tools.export.cards import predict_cards
from tools.export.check import site_check_findings
from tools.export.classify import PREDICT, propose_kind
from tools.export.concepts import book_registry, cell_concepts
from tools.export.items import entry_content
from tools.export.lesson import lesson_export

REPO = Path(__file__).resolve().parents[1]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"site_{name}", REPO / "tests/fixtures/site" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


demo_book, lesson_root = _load("demo_book"), _load("lesson_root")
demo_registry, demo_items = _load("demo_registry"), _load("demo_items")


# --- A1: the lesson root -------------------------------------------------------------------------


@pytest.fixture(scope="module")
def unit(tmp_path_factory):
    return lesson_root.build_lesson_root(tmp_path_factory.mktemp("lesson") / "root")


def test_the_lesson_roots_concepts_are_found(unit):
    registry = book_registry(unit.parents[2], "demo")
    found = cell_concepts(registry.profile, registry.ids, "for i in range(3):\n    print(i)\n")
    assert {"for-loop", "range-function", "print"} <= set(found) <= registry.ids
    names = [concept["name"].lower() for concept in registry.concepts]
    assert all(any(part in name for name in names) for part in ("for loops", "range", "printing"))


def test_the_lesson_has_each_kind_of_block(unit):
    lesson = lesson_export(unit.parents[2], "demo", unit, timeout_s=2)
    key = "demo/unit-01-demo/lesson"
    types = {block["key"].removeprefix(f"{key}/"): block["type"] for block in lesson.blocks}
    assert types == {
        "m0": "opener", "m1": "goals", "c1": "code", "c2": "code", "c3": "code", "m2": "prose", "m2#2": "prose",
        "c4": "code", "m3": "notice", "c5": "code", "c6": "code", "c7": "error-demo", "c8": "turtle-figure",
        "c9": "code", "m4": "prose", "m4#asset:demo.py": "program"}
    # Two cells fail on purpose, so this root is never exported.
    assert {cell: lesson.probes[f"{key}/{cell}"].status for cell in ("c5", "c6")} == {"c5": "timeout", "c6": "error"}
    cards = {card["block"].removeprefix(f"{key}/"): card["mode"] for card in predict_cards(lesson.blocks)}
    assert (cards["c3"], cards["c9"]) == ("typed", "flip")


# --- A2: the registry root -----------------------------------------------------------------------


@pytest.fixture
def registry_root(tmp_path):
    yield demo_registry.build_registry_root(tmp_path / "root")
    demo_registry.forget_package()


def group_check(root: Path) -> subprocess.CompletedProcess:
    """The part of step 1 of `ci-local.sh` that reads the groups and models and asks an AI book for its
    group, with this Python in place of `uv run python`."""
    text = (REPO / "scripts/ci-local.sh").read_text(encoding="utf-8")
    start, last = text.index('groups="$(uv run python'), 'done <<< "$models"\n'
    part = text[start:text.index(last, text.index("requires dependency_group: aio", start)) + len(last)]
    script = f'set -euo pipefail\nuv() {{ shift 2; "$PYTHON" "$@"; }}\n{part}'
    return subprocess.run(["bash", "-c", script], cwd=root, env={**os.environ, "PYTHON": sys.executable},
                          capture_output=True, text=True, check=False, timeout=60)


def test_step_1_accepts_the_registry(registry_root, tmp_path):
    script = tmp_path / "step1.py"
    script.write_text(_step1_registry_script(), encoding="utf-8")
    result = subprocess.run([sys.executable, str(script)], cwd=registry_root, capture_output=True, text=True,
                            check=False, timeout=60)
    assert (result.returncode, result.stderr) == (0, "")
    assert result.stdout.splitlines() == [
        "demo-first publication patterns site", "demo-contest judge acsl site test_cases",
        "demo-aio-one publication site runs_code test_cases", "demo-aio-two publication site runs_code test_cases"]


def test_step_1_asks_an_ai_book_for_its_group(registry_root):
    result = group_check(registry_root)
    assert (result.returncode, result.stderr) == (0, "")
    assert [line.split(":")[1].strip() for line in result.stdout.splitlines()] == ["demo-aio-one", "demo-aio-two"]
    # The twin: without the group the same check refuses the book.
    path = registry_root / "books.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    del data["books"][2]["dependency_group"]
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    result = group_check(registry_root)
    assert (result.returncode, result.stderr) == (
        1, "FAIL: book 'demo-aio-one': a content_model: aio book requires dependency_group: aio\n")


def test_ai_books_own_no_qualified_ids_and_no_python_publication(registry_root):
    pattern = qualified_concept_id_pattern(registry_root)
    assert pattern.fullmatch("demo-first:list-literal")
    assert not pattern.fullmatch("demo-aio-one:linear-regression")
    for book in ("demo-aio-one", "demo-aio-two"):
        assert publication_config_errors(registry_root, book) == [
            f"{book}/publication.yaml: a content_model aio book is not py4kids-published (design 014)"]


def test_the_rows_names_load(registry_root, monkeypatch):
    monkeypatch.syspath_prepend(registry_root)
    assert model_package(registry_root, "aio") == demo_registry.PACKAGE
    for use in ("exporter", "cli"):
        found = model_code(registry_root, "aio", use)
        assert callable(found) and found.__module__ == f"{demo_registry.PACKAGE}.site"
        assert Path(found.__code__.co_filename).is_relative_to(registry_root)


def test_build_book_refuses_an_ai_book(registry_root):
    demo_registry.copy_build_script(registry_root)
    demo_registry.link_venv(registry_root)
    result = subprocess.run(["bash", "scripts/build-book.sh", "--book", "demo-aio-one"], cwd=registry_root,
                            capture_output=True, text=True, check=False, timeout=60)
    assert result.returncode == 2
    assert result.stderr == ("FAIL: demo-aio-one/publication.yaml: a content_model aio book is not "
                             "py4kids-published (design 014)\n")
    assert "render" not in result.stdout


def test_the_registry_explains_every_key(registry_root):
    text = (registry_root / "books.yaml").read_text(encoding="utf-8")
    assert demo_registry.header_of(text) == demo_registry.HEADER
    for flag in FLAGS:
        assert f"#   {flag}:" in text
    assert all(words in text for words in ("coverage-map v2", "`peers`", "`dependency_group`"))


# --- A3: single items ------------------------------------------------------------------------------


FOLDERS = {demo_items.UNIT: ("units", "unit"), demo_items.CHECKPOINT: ("checkpoints", "checkpoint")}
SAME = "the solution prints the same output on two runs"
UNFIXED = "output not fixed by the statement"
ASKS = "the statement asks what the program prints"
INPUT = "the solution or starter calls input()"
NO_LIST = ["self-check: no list in the statement"]


def items_of(root: Path) -> dict:
    """The items of both new entries by the last part of their key, read anew."""
    answers.clear_caches()
    return {item.key.rsplit("/", 1)[1]: item for entry, (folder, kind) in FOLDERS.items()
            for item in entry_content(root, "demo", root / "demo" / folder / entry, kind).items}


@pytest.fixture(scope="module")
def items_root(tmp_path_factory):
    root = demo_book.build_site_root(tmp_path_factory.mktemp("items") / "root")
    demo_items.add_items(root / "demo")
    return root


@pytest.fixture(scope="module")
def items(items_root):
    return items_of(items_root)


@pytest.fixture
def without(tmp_path):
    """`without(notebook, cell id, old, new)`: the items of a new root in which one cell is changed."""
    def make(notebook: str, cell_id: str, old: str, new: str):
        root = demo_book.build_site_root(tmp_path / "root")
        demo_items.add_items(root / "demo")
        path = root / "demo" / "units" / demo_items.UNIT / f"{notebook}.ipynb"
        data = nbformat.read(path, as_version=4)
        [cell] = [cell for cell in data.cells if cell.id == cell_id]
        assert cell.source.count(old) == 1
        cell.source = cell.source.replace(old, new)
        nbformat.write(data, path)
        return root, items_of(root)
    return make


def test_each_items_kind_and_reason(items_root, items):
    assert {name: propose_kind(items_root, "demo", item) for name, item in items.items()} == {
        demo_items.FREE_DESIGN: ("self-check", UNFIXED),
        demo_items.PRINTS_18: ("expected-output", SAME),
        demo_items.DICE: ("self-check", UNFIXED),
        demo_items.FIX_THE_BUG: ("expected-output", SAME),
        demo_items.WORKED_SAMPLE: ("expected-output", SAME),
        demo_items.PREDICT_COMMENTS: ("predict", ASKS),
        demo_items.SAMPLE_AFTER_PROSE: ("fixtures", "solver assets/ex7.py with 11 fixture pair(s)"),
        demo_items.BARE_VALUES: ("expected-output", SAME),
        demo_items.BROKEN_CODE: ("self-check", INPUT),
        demo_items.SPECIFICATION: ("self-check", INPUT),
        demo_items.CODE_SPAN: ("self-check", UNFIXED),
        demo_items.FULL_STOP_ONE: ("self-check", UNFIXED),
        demo_items.FULL_STOP_TWO: ("self-check", UNFIXED),
        demo_items.MESSAGE_QUESTION: ("predict", ASKS),
        demo_items.QUESTION_MARK: ("self-check", INPUT),
    }


def test_free_design_and_dice_print_the_same_twice(items):
    for name in (demo_items.FREE_DESIGN, demo_items.DICE):
        assert answers.expected_output_runs(items[name]) == (True, SAME)
        assert not answers.output_fixed_by_statement(items[name])
        assert answers.asserts_portability(items[name]) == (False, "no top-level assert in the solution")


def test_without_its_seed_the_dice_program_has_another_reason(without):
    root, items = without("solutions", "u8d03", demo_items.SEED_LINE, "")
    assert propose_kind(root, "demo", items[demo_items.DICE]) == (
        "self-check", "the solution uses random without seed()")


def test_what_fixes_the_output_of_the_expected_output_items(items):
    bug = items[demo_items.FIX_THE_BUG]
    assert demo_items.BUG_TEXT in bug.starter and demo_items.BUG_TEXT not in bug.statement_source
    assert "**Expected output:**" in items[demo_items.WORKED_SAMPLE].statement_source
    bare = items[demo_items.BARE_VALUES]
    assert PREDICT.search(bare.statement_source)
    run = answers.predict_run(bare)
    assert (run.status, run.stdout) == ("ok", "")


def test_all_snippets_are_predicted(items_root, items):
    item = items[demo_items.PREDICT_COMMENTS]
    assert item.starter.lstrip().startswith("#")
    assert answers.canonical_text(item, "predict") == demo_items.PREDICTED == "red blue\n1/2/3\nstop; go\n"


def test_with_a_fence_for_each_snippet_only_the_first_is_predicted(without):
    root, items = without("exercises", demo_items.PREDICT_COMMENTS, "\n".join(demo_items.SNIPPETS),
                          "\n```\n\n```python\n".join(demo_items.SNIPPETS))
    item = items[demo_items.PREDICT_COMMENTS]
    assert propose_kind(root, "demo", item) == ("predict", ASKS)
    assert answers.canonical_text(item, "predict") == "red blue\n"


def test_a_hidden_18_that_the_statement_shows(items_root, items):
    item = items[demo_items.PRINTS_18]
    assert item.number % 2 == 0 and item.title == "Chairs in the Hall"
    assert answers.answer_fields(items_root, "demo", item) == {"answer_visibility": "none"}
    assert AnswerModel(items_root, "demo").canonicals[item.key] == ("expected-output", "18\n", "sensitive")
    assert "18" in re.findall(r"\w+", item.statement_source)
    notes = answers.check_notes(items_root, "demo", item, "expected-output")
    assert f"{answers.SINGLE_TOKEN_NOTE} (18)" in notes


def test_the_message_question_has_no_note_on_a_single_token(items_root, items):
    item = items[demo_items.MESSAGE_QUESTION]
    assert item.label == "Question 1" and "Which one message prints?" in item.statement_source
    assert answers.check_notes(items_root, "demo", item, "expected-output") == ["answer_format: derived (letters)"]


def test_the_sample_after_prose_is_the_first_of_eleven_pairs(items_root, items):
    item = items[demo_items.SAMPLE_AFTER_PROSE]
    section = item.statement_source.split("### Sample Input\n\n")[1]
    assert section.startswith("The first line says")
    sample = answers.sample_input(item.statement_source)
    cases, shape = fixture_entry(item)
    assert shape == [] and len(cases.cases) == 11 and len(set(map(tuple, cases.cases))) == 11
    assert cases.cases[0] == load_case_norm().stdin_lines(sample)
    check = answers.check_data(items_root, "demo", item, "fixtures")
    assert [case["n"] for case in check["cases"] if case["sample"]] == [1]
    assert check["over_budget"] == [] and answers.check_notes(items_root, "demo", item, "fixtures") == []
    # The solver gives each of the eleven outputs; a wrong one raises.
    pairs = answers.fixture_pairs(items_root, "demo", item)
    assert answers.measure_solver(item.entry_dir / "assets/ex7.py", pairs, True, item.key, repeats=1)[1] == 11


def test_requirements_from_sentences(items):
    requirements, notes = answers.self_check_requirements(items[demo_items.BROKEN_CODE])
    assert requirements == ["There is a mistake in this program.", "Start it and type 130.",
                            "Look at the answer that it gives you.",
                            "Now mend the program so that it lets tall people in."]
    assert 2 <= len(requirements) <= answers.MAX_REQUIREMENTS and notes == NO_LIST
    requirements, _ = answers.self_check_requirements(items[demo_items.SPECIFICATION])
    assert requirements == ["Ask for a name and a town.",
                            "Print the name in capitals, then the town on the next line."]


@pytest.mark.parametrize(("name", "sentence"), [
    ("FULL_STOP_ONE", "Print Lift off. Hold on. when the count is over."),
    ("FULL_STOP_TWO", "Print We close soon. Please pay. before you print the hour."),
    ("QUESTION_MARK", "Write a line that asks Which seat?  and keeps the reply in seat."),
])
def test_no_sentence_ends_inside_a_code_span(items, name, sentence):
    assert sentence in answers.self_check_requirements(items[getattr(demo_items, name)])[0]


def test_a_code_span_keeps_its_quoted_spaces(items):
    requirements, _ = answers.self_check_requirements(items[demo_items.CODE_SPAN])
    assert requirements[0] == 'Store "  blue kite  " in a variable.'


def test_without_its_quotes_the_code_span_loses_a_space_at_each_end(without):
    _root, items = without("exercises", demo_items.CODE_SPAN, demo_items.QUOTED_SPAN,
                           demo_items.QUOTED_SPAN.replace('"', ""))
    requirements, _ = answers.self_check_requirements(items[demo_items.CODE_SPAN])
    assert requirements[0] == "Store  blue kite  in a variable."


# --- the exports -----------------------------------------------------------------------------------

SITE_ITEMS = {
    "unit-01-demo": ["exercises/u1e01", "exercises/u1e03", "exercises/u1e05", "exercises/u1e07", "exercises/u1e09",
                     "exercises/u1e11", "exercises/u1e14"],
    "unit-02-more": ["exercises/u2e01", "exercises/u2e03", "exercises/u2e05", "exercises/u2e07", "exercises/u2e09",
                     "exercises/u2e11"],
    "checkpoint-01-demo": ["checkpoint/c1c01", "checkpoint/c1c02"],
    "project-01-demo": ["brief/p1b02", "brief/p1b05"],
    "project-02-demo": ["brief/p2b01", "brief/p2b03"],
}
ADDED_ITEMS = {
    "unit-08-items": ["exercises/u8e01", "exercises/u8e02", "exercises/u8e03", "exercises/u8e04", "exercises/u8e05",
                      "exercises/u8e06", "exercises/u8e07", "exercises/u8e08", "exercises/u8e09", "exercises/u8e10",
                      "exercises/u8e11", "exercises/u8e12", "exercises/u8e13"],
    "checkpoint-08-items": ["checkpoint/c8c01", "checkpoint/c8c02"],
}


def item_keys(bundle: Path) -> dict[str, list[str]]:
    """Each entry of a written bundle, in order, with the keys of its items."""
    book = json.loads((bundle / "book.json").read_text(encoding="utf-8"))
    return {entry["id"]: [item["key"].removeprefix(f"demo/{entry['id']}/") for item in
                          json.loads((bundle / entry["file"]).read_text(encoding="utf-8"))["items"]]
            for entry in book["entries"]}


@pytest.fixture(scope="module")
def checked(items_root):
    """What `site-check` says of the items root, and the bundle that it wrote."""
    answers.clear_caches()
    return site_check_findings(items_root, "demo"), items_root / "build/site-check/demo"


def test_the_items_root_exports_without_fail_or_warn(checked):
    findings, bundle = checked
    assert [line for line in findings if not line.startswith("INFO:")] == []
    keys = item_keys(bundle)
    assert keys == SITE_ITEMS | ADDED_ITEMS and list(keys) == [*SITE_ITEMS, *ADDED_ITEMS]


def test_a_title_may_not_be_the_hidden_18_of_its_statement(items_root, checked, tmp_path):
    copy = tmp_path / "bundle"
    shutil.copytree(checked[1], copy)
    path = copy / "entries" / f"{demo_items.UNIT}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    [item] = [item for item in data["items"] if item["key"].endswith(f"/{demo_items.PRINTS_18}")]
    item["title"] = "18"
    path.write_text(dumps(data), encoding="utf-8")
    assert [line for line in AnswerModel(items_root, "demo").findings(copy) if line.startswith("FAIL:")] == [
        f"FAIL: {item['key']}: title is not the item's heading text"]


EXPORT = ("import sys\nfrom pathlib import Path\nfrom tools.export.bundle import export_book\n"
          "export_book(Path(sys.argv[1]), 'demo', Path(sys.argv[2]))\n")


def test_two_exports_under_two_hash_seeds_are_equal(items_root, tmp_path):
    trees = []
    for seed in ("1", "2"):
        out = tmp_path / seed
        subprocess.run([sys.executable, "-c", EXPORT, str(items_root), str(out)], cwd=REPO,
                       env={**os.environ, "PYTHONHASHSEED": seed}, capture_output=True, text=True, check=True)
        trees.append({path.relative_to(out).as_posix(): path.read_bytes()
                      for path in sorted(out.rglob("*")) if path.is_file()})
    assert trees[0] == trees[1] and "files/unit-08-items/fixtures/ex7/11.out" in trees[0]
