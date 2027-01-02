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
import site_consumer
import yaml
from test_books import FLAGS, _step1_registry_script
from test_site_answer_model import (
    _first_where,
    append_to_file,
    append_to_statement,
    edit_block,
    edit_item,
    entry_path,
    fails,
    set_pointer,
)

from tools.acsl import load_season
from tools.books import (
    book_path,
    model_code,
    model_package,
    publication_config_errors,
    qualified_concept_id_pattern,
)
from tools.cases import fixture_entry, load_case_norm
from tools.export import answers
from tools.export.answer_model import (
    LONG_STREAM,
    AnswerModel,
    _StreamIndex,
    _tokens,
    load_bundle,
    tied,
)
from tools.export.bundle import dumps, export_book
from tools.export.cards import predict_cards
from tools.export.classify import PREDICT, propose_kind
from tools.export.concepts import book_registry, cell_concepts
from tools.export.ids import item_key
from tools.export.items import entry_content, entry_items
from tools.export.lesson import lesson_export
from tools.publish import markdown_blocks

REPO = Path(__file__).resolve().parents[1]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"site_{name}", REPO / "tests/fixtures/site" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


demo_book, lesson_root = _load("demo_book"), _load("lesson_root")
demo_registry, demo_items = _load("demo_registry"), _load("demo_items")
demo_lessons, demo_turtle, demo_leaks = _load("demo_lessons"), _load("demo_turtle"), _load("demo_leaks")


# --- the export roots ------------------------------------------------------------------------------

SITE_ITEMS = {
    "unit-01-demo": ["exercises/u1e01", "exercises/u1e03", "exercises/u1e05", "exercises/u1e07", "exercises/u1e09",
                     "exercises/u1e11", "exercises/u1e14"],
    "unit-02-more": ["exercises/u2e01", "exercises/u2e03", "exercises/u2e05", "exercises/u2e07", "exercises/u2e09",
                     "exercises/u2e11"],
    "checkpoint-01-demo": ["checkpoint/c1c01", "checkpoint/c1c02"],
    "project-01-demo": ["brief/p1b02", "brief/p1b05"],
    "project-02-demo": ["brief/p2b01", "brief/p2b03"],
}
MODEL_ITEMS = SITE_ITEMS | {
    "unit-03-leaks": ["exercises/u3e01", "exercises/u3e02", "exercises/u3e03", "exercises/u3e04", "exercises/u3e05",
                      "exercises/u3e06", "exercises/u3e08", "exercises/u3e09", "exercises/u3e10", "exercises/u3e11",
                      "exercises/u3e13"],
}
# adder -> (what it does to a root, the items of its entries)
ADDERS = {
    "items": (lambda root: demo_items.add_items(root / "demo"), {
        "unit-08-items": ["exercises/u8e01", "exercises/u8e02", "exercises/u8e03", "exercises/u8e04",
                          "exercises/u8e05", "exercises/u8e06", "exercises/u8e07", "exercises/u8e08",
                          "exercises/u8e09", "exercises/u8e10", "exercises/u8e11", "exercises/u8e12",
                          "exercises/u8e13"],
        "checkpoint-08-items": ["checkpoint/c8c01", "checkpoint/c8c02"]}),
    "lessons": (lambda root: demo_lessons.add_lessons(root / "demo"), {
        "unit-09-heading-hook": ["exercises/u9e01"], "unit-10-plain-hook": ["exercises/u10e01"]}),
    "turtle": (lambda root: demo_turtle.add_turtle(root / "demo"), {
        "unit-11-turtle": ["exercises/u11e01", "exercises/u11e02"],
        "unit-12-plans": ["exercises/u12e01", "exercises/u12e02", "exercises/u12e03"]}),
    "contest": (demo_leaks.add_contest, {
        "unit-13-contest": ["exercises/u13e01", "exercises/u13e02", "exercises/u13e03", "exercises/u13e04"]}),
    "hidden code": (demo_leaks.add_hidden_code, {
        "unit-14-steps": ["exercises/u14e01"], "checkpoint-14-steps": ["checkpoint/c14c01", "checkpoint/c14c03"]}),
}
SITE, MODEL = (demo_book.build_site_root, SITE_ITEMS), (demo_book.build_answer_model_root, MODEL_ITEMS)
# root -> (the builder it starts from with its items, the adders in their order)
ROOTS = {"items": (SITE, ["items"]), "lessons": (SITE, ["lessons"]), "turtle": (SITE, ["turtle"]),
         "contest": (MODEL, ["contest"]), "hidden code": (MODEL, ["hidden code"]),
         "all": (MODEL, list(ADDERS)), "all, in reverse": (MODEL, list(reversed(ADDERS)))}


def build(name: str, folder: Path) -> Path:
    (builder, _items), adders = ROOTS[name]
    root = builder(folder / "root")
    for adder in adders:
        ADDERS[adder][0](root)
    answers.clear_caches()
    return root


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """`built(name)`: that root, built once. No test changes it."""
    made = {}

    def get(name: str) -> Path:
        if name not in made:
            made[name] = build(name, tmp_path_factory.mktemp("built"))
        return made[name]
    return get


CHECK = ("import json, sys\nfrom pathlib import Path\nfrom tools.export.check import site_check_findings\n"
         "print(json.dumps(site_check_findings(Path(sys.argv[1]), 'demo')))\n")
EXPORT = ("import sys\nfrom pathlib import Path\nfrom tools.export.bundle import export_book\n"
          "export_book(Path(sys.argv[1]), 'demo', Path(sys.argv[2]))\n")


def python(program: str, seed: str, *args, cwd: Path = REPO) -> str:
    return subprocess.run([sys.executable, "-c", program, *map(str, args)], cwd=cwd, check=True, text=True,
                          env={**os.environ, "PYTHONHASHSEED": seed}, capture_output=True).stdout


@pytest.fixture(scope="module")
def checked(built):
    """`checked(name)`: what `site-check` says of that root, and the bundle that it wrote."""
    made = {}

    def get(name: str) -> tuple[list[str], Path]:
        if name not in made:
            root = built(name)
            made[name] = json.loads(python(CHECK, "1", root)), root / "build/site-check/demo"
        return made[name]
    return get


def tree(folder: Path) -> dict[str, bytes]:
    return {path.relative_to(folder).as_posix(): path.read_bytes()
            for path in sorted(folder.rglob("*")) if path.is_file()}


def item_keys(bundle: Path) -> dict[str, list[str]]:
    """Each entry of a written bundle, in order, with the keys of its items."""
    book = json.loads((bundle / "book.json").read_text(encoding="utf-8"))
    return {entry["id"]: [item["key"].removeprefix(f"demo/{entry['id']}/") for item in
                          json.loads((bundle / entry["file"]).read_text(encoding="utf-8"))["items"]]
            for entry in book["entries"]}


@pytest.mark.parametrize("name", ROOTS)
def test_the_root_exports_cleanly_with_every_entry_and_item(checked, name):
    findings, bundle = checked(name)
    assert [line for line in findings if not line.startswith("INFO:")] == []
    (_builder, expected), adders = ROOTS[name]
    for adder in adders:
        expected = expected | ADDERS[adder][1]
    keys = item_keys(bundle)
    assert keys == expected and list(keys) == list(expected)


@pytest.mark.parametrize("name", ROOTS)
def test_two_exports_under_two_hash_seeds_are_equal(built, checked, tmp_path, name):
    python(EXPORT, "2", built(name), tmp_path / "second")
    first = tree(checked(name)[1])
    assert len(first) > 7 and first == tree(tmp_path / "second")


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
def items_root(built):
    return built("items")


@pytest.fixture(scope="module")
def items(items_root):
    return items_of(items_root)


@pytest.fixture
def without(tmp_path):
    """`without(notebook, cell id, old, new)`: the items of a new root in which one cell is changed."""
    def make(notebook: str, cell_id: str, old: str, new: str):
        root = build("items", tmp_path)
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


def test_a_title_may_not_be_the_hidden_18_of_its_statement(items_root, checked, tmp_path):
    copy = tmp_path / "bundle"
    shutil.copytree(checked("items")[1], copy)
    path = copy / "entries" / f"{demo_items.UNIT}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    [item] = [item for item in data["items"] if item["key"].endswith(f"/{demo_items.PRINTS_18}")]
    item["title"] = "18"
    path.write_text(dumps(data), encoding="utf-8")
    assert [line for line in AnswerModel(items_root, "demo").findings(copy) if line.startswith("FAIL:")] == [
        f"FAIL: {item['key']}: title is not the item's heading text"]


# --- B1: lessons -----------------------------------------------------------------------------------


@pytest.mark.parametrize("entry", [demo_lessons.HEADING_HOOK, demo_lessons.PLAIN_HOOK])
def test_how_the_lessons_open(built, entry):
    root = built("lessons")
    entry_dir = book_path(root, "demo") / "units" / entry
    cell0 = nbformat.read(entry_dir / "lesson.ipynb", as_version=4).cells[0]
    lesson = lesson_export(root, "demo", entry_dir, probe=False)
    title, _, hook = cell0.source.partition("\n\n")
    assert lesson.title == title.removeprefix("# ")
    assert not any(title in block.get("md", "") for block in lesson.blocks)
    assert [block["md"] for block in lesson.blocks if block["type"] == "opener"] == [hook]
    assert lesson.blocks[0]["key"] == item_key("demo", entry, "lesson", cell0.id) and lesson.blocks[0]["md"] == hook
    if entry == demo_lessons.HEADING_HOOK:
        assert re.match(r"#{2,6} ", hook)
    else:
        assert re.search(r"(?m)^#{2,6} ", hook) is None
        panel = re.search(r"::: \{\.opener\}\n(.*?)\n:::\n", markdown_blocks(cell0.source, first=True), re.DOTALL)
        assert panel[1] == hook


LESSON = ("import json, sys\nfrom pathlib import Path\nfrom tools.export.lesson import lesson_export\n"
          "lesson = lesson_export(Path('.'), sys.argv[1], Path(sys.argv[2]))\n"
          "print(json.dumps([lesson.title, lesson.blocks], sort_keys=True))\n")


def test_the_lesson_that_reads_its_file_needs_a_prelude(built):
    runs = [python(LESSON, seed, "demo", f"demo/units/{demo_lessons.PLAIN_HOOK}", cwd=built("lessons"))
            for seed in ("1", "2")]
    assert runs[0] == runs[1]
    key = f"demo/{demo_lessons.PLAIN_HOOK}/lesson"
    blocks = {block["key"]: block for block in json.loads(runs[0])[1]}
    assert (blocks[f"{key}/l10c2"]["probe"], blocks[f"{key}/l10c2"]["prelude"]) == ("prelude", [f"{key}/l10c1"])


# --- B2: turtle code in files ------------------------------------------------------------------------


def turtle_flags(root: Path, entry: str) -> dict[int, bool]:
    answers.clear_caches()
    items = entry_items(root, "demo", root / "demo" / "units" / entry, "unit")
    return {item.number: answers.item_uses_turtle(item) for item in items}


def test_the_turtle_is_found_in_files_only(built):
    root = built("turtle")
    assert turtle_flags(root, demo_turtle.TURTLE) == {1: True, 2: True}
    assert turtle_flags(root, demo_turtle.PLANS) == {1: True, 2: False, 3: False}
    for entry in (demo_turtle.TURTLE, demo_turtle.PLANS):
        for path in (root / "demo" / "units" / entry).glob("*.ipynb"):
            assert "import turtle" not in path.read_text(encoding="utf-8")


@pytest.mark.parametrize(("name", "flags"), [
    ("solutions_ex1.py", {1: False, 2: True}), (demo_turtle.SPIRAL_START, {1: True, 2: False})])
def test_without_its_one_import_the_exercise_has_no_turtle(tmp_path, name, flags):
    root = build("turtle", tmp_path)
    path = root / "demo" / "units" / demo_turtle.TURTLE / "assets" / name
    text = path.read_text(encoding="utf-8")
    assert text.count("import turtle\n") == 1
    path.write_text(text.replace("import turtle\n", ""), encoding="utf-8")
    assert turtle_flags(root, demo_turtle.TURTLE) == flags


def test_the_released_turtle_answer_has_its_drawing(checked):
    entry = json.loads((checked("turtle")[1] / f"entries/{demo_turtle.TURTLE}.json").read_text(encoding="utf-8"))
    [item] = [item for item in entry["items"] if item["answer_visibility"] == "after-attempt"]
    assert item["number"] == 1
    for part in ("{=latex}", "tikzpicture", "::: {.program}", "import turtle"):
        assert part in item["answer_md"], part
    rendered = site_consumer.markdown(item["answer_md"])
    assert not any(part in rendered for part in ("{=latex}", "tikzpicture", ":::"))
    assert all(part in rendered for part in ('<div class="program">', '<pre class="python answer-code">', "import turtle"))


# --- C: leaks --------------------------------------------------------------------------------------


@pytest.fixture
def leak(built, checked, tmp_path):
    """`leak(name, edit)`: the failures of a copy of that root's bundle after `edit(copy)`, by a new model."""
    def find(name: str, edit) -> list[str]:
        copy = tmp_path / "bundle"
        shutil.copytree(checked(name)[1], copy)
        edit(copy)
        answers.clear_caches()
        return fails(AnswerModel(built(name), "demo"), copy)
    return find


def test_the_season_and_its_divisions_are_exported(built, checked):
    season, findings = load_season(built("contest"), "demo")
    assert findings == [] and [contest["contest"] for contest in season["contests"]] == [0, 1, 2, 3, 4]
    bundle = checked("contest")[1]
    assert json.loads((bundle / "book.json").read_text())["settings"]["acsl_divisions"] == ["junior", "senior"]
    assert [item["division"] for item in json.loads(entry_path(bundle, demo_leaks.CONTEST).read_text())["items"]] == [
        ["junior"], ["junior"], ["senior"], ["senior"]]


def test_with_numbers_for_its_ladder_the_export_loses_the_divisions_in_silence(tmp_path):
    root = build("contest", tmp_path)
    path = root / "demo" / "curriculum" / "season.yaml"
    text = path.read_text(encoding="utf-8")
    assert text.count(demo_leaks.LADDER_LINE) == 1
    path.write_text(text.replace(demo_leaks.LADDER_LINE, "ladder: [3, 5]\n"), encoding="utf-8")
    export_book(root, "demo", tmp_path / "bundle")  # no error
    assert json.loads((tmp_path / "bundle" / "book.json").read_text())["settings"] == {"lesson_heading": ""}
    assert load_season(root, "demo") == (
        None, ["FAIL: demo/season.yaml: divisions and ladder must be lists of names"])


@pytest.mark.parametrize(("pattern", "message"), [
    (r"entries/.*:lesson/blocks/#/figure/#/color", "turtle figure differs"),
    (r"entries/.*:lesson/blocks/#/tags/#", "tag"),
    (r"entries/.*:items/#/division/#", "division"),
    (r"book\.json:settings/acsl_divisions/#", "settings"),
])
def test_a_canonical_in_a_field_that_is_not_counted(built, leak, pattern, message):
    model = AnswerModel(built("contest"), "demo")
    canonical = next(text for _kind, text, _case in model.canonicals.values() if text.strip())
    found = leak("contest", lambda copy: set_pointer(copy, _first_where(copy, pattern), canonical.strip()))
    assert any(message in line for line in found), found


def test_the_hidden_answers_of_the_contest_unit(built, checked):
    canonicals = AnswerModel(built("contest"), "demo").canonicals
    key = f"demo/{demo_leaks.CONTEST}/exercises"
    assert canonicals[f"{key}/{demo_leaks.BASE_16}"][1] == "5E"
    assert canonicals[f"{key}/{demo_leaks.LAST_DIGIT}"][1] == demo_leaks.REFERENCE_ANSWER
    items = json.loads(entry_path(checked("contest")[1], demo_leaks.CONTEST).read_text())["items"]
    assert {item["key"] for item in items if item["answer_visibility"] == "none"} == {
        f"{key}/{demo_leaks.BASE_16}", f"{key}/{demo_leaks.LAST_DIGIT}"}
    assert demo_leaks.REFERENCE_ANSWER in json.loads((checked("contest")[1] / "book.json").read_text())["reference_md"]


@pytest.mark.parametrize(("text", "cell", "prose"), [
    (demo_leaks.BASE_16_PROSE, demo_leaks.BASE_16, True), ("5E", demo_leaks.BASE_16, False),
    (f"Try `{demo_leaks.REFERENCE_ANSWER}`.", demo_leaks.LAST_DIGIT, False)])
def test_a_hidden_answer_in_a_statement(leak, text, cell, prose):
    unit = demo_leaks.CONTEST
    found = leak("contest", lambda copy: append_to_statement(copy, unit, "Exercise 2", text))
    answer = [line for line in found if line.startswith(f"FAIL: demo: demo/{unit}/exercises/{cell}: hidden answer text leaked")]
    paragraph = [line for line in found if f"{unit}/solutions.ipynb#" in line and "solution prose leaked" in line]
    assert (len(answer), len(paragraph), len(found)) == (1, int(prose), 1 + prose), found


def hidden_function(model: AnswerModel):
    """The hidden solution, and what of it the model looks for."""
    [hidden] = [source for source in model.hidden_code if source.origin.endswith(f"#{demo_leaks.HIDDEN_CELL}")]
    return hidden, model._strip_shipped(hidden.text)


def test_the_hidden_function_stands_three_times_in_the_exported_sources(built, checked):
    model = AnswerModel(built("hidden code"), "demo")
    hidden, body = hidden_function(model)
    assert hidden.entry == demo_leaks.CODE_CHECKPOINT and hidden.item == "Question 2"
    stream = _tokens(body)
    assert body.strip() == demo_leaks.FUNCTION and len(stream) >= LONG_STREAM == 30
    bundle = load_bundle(checked("hidden code")[1])
    index, unit = _StreamIndex([stream]), f"demo/units/{demo_leaks.CODE_UNIT}"
    counts = {source.origin: index.text_occurrences(source.text)[0] for source in model.baseline(bundle)}
    assert {origin: n for origin, n in counts.items() if n} == {
        f"{unit}/lesson.ipynb#{demo_leaks.CODE_BLOCK}": 1,
        f"{unit}/solutions.ipynb#answer:demo/{demo_leaks.CODE_UNIT}/exercises/u14e01": 2}
    shipped = {string.where: index.text_occurrences(string.value)[0] for string in bundle.strings if not tied(string)}
    assert sorted(n for n in shipped.values() if n) == [1, 2]
    assert [path for path in bundle.files if path.endswith(".py")] == [SHIPPED_FILE]


SHIPPED_FILE = "files/unit-01-demo/assets/count_helper.py"
BLOCK = f"entries/{demo_leaks.CODE_UNIT}.json:lesson/blocks/1/code"
ANSWER = f"entries/{demo_leaks.CODE_UNIT}.json:items/0/answer_md"
STARTER = f"entries/{demo_leaks.CODE_CHECKPOINT}.json:items/0/starter"


def add_to_block(copy: Path, body: str) -> None:
    edit_block(copy, demo_leaks.CODE_UNIT, f"demo/{demo_leaks.CODE_UNIT}/lesson/{demo_leaks.CODE_BLOCK}",
               lambda block: block.update(code=block["code"] + "\n\n" + body))


def empty_block(copy: Path) -> None:
    edit_block(copy, demo_leaks.CODE_UNIT, f"demo/{demo_leaks.CODE_UNIT}/lesson/{demo_leaks.CODE_BLOCK}",
               lambda block: block.update(code="print('moved')\n"))


def add_to_starter(copy: Path, body: str) -> None:
    edit_item(copy, demo_leaks.CODE_CHECKPOINT, "Question 1",
              lambda item: item.update(starter=item["starter"] + "\n\n" + body))


@pytest.mark.parametrize(("moved", "add", "times", "places"), [
    (False, add_to_block, 1, {BLOCK, ANSWER}),
    (False, add_to_starter, 1, {BLOCK, STARTER, ANSWER}),
    (True, add_to_starter, 2, {STARTER, ANSWER}),
    (True, lambda copy, body: append_to_file(copy, SHIPPED_FILE, body), 2, {SHIPPED_FILE, ANSWER}),
], ids=["a second copy in the block", "one in a starter", "the block's and one more in a starter",
        "the block's and one more in a file"])
def test_a_fourth_copy_of_the_hidden_function_is_found(built, leak, moved, add, times, places):
    hidden, body = hidden_function(AnswerModel(built("hidden code"), "demo"))

    def edit(copy: Path) -> None:
        if moved:
            empty_block(copy)
        add(copy, "\n\n".join([body] * times))

    found = leak("hidden code", edit)
    end = f" (4 occurrence(s), 3 in exported sources) (from {hidden.origin})"
    leaks = [line for line in found if "solution code leaked into " in line]
    assert leaks and all(line.endswith(end) for line in leaks), found
    assert {line.removesuffix(end).split("leaked into ")[1] for line in leaks} == places


def test_a_shorter_function_is_not_looked_for_inside_other_text(tmp_path, monkeypatch):
    monkeypatch.setattr(demo_leaks, "FUNCTION", "def longest_word(words):\n    return max(words, key=len)")
    root, bundle = build("hidden code", tmp_path), tmp_path / "bundle"
    export_book(root, "demo", bundle)
    model = AnswerModel(root, "demo")
    _hidden, body = hidden_function(model)
    assert len(_tokens(body)) < LONG_STREAM
    add_to_block(bundle, body)
    assert fails(model, bundle) == []
