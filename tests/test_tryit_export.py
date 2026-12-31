"""In-class Try-its, Phase B (design 015 D4, D6 step 3.0.0; plan tryit-001 B.1-B.7): the lesson
export, the bundle's Try-it items and panels, schema 3.0.0, the answer model and the id ledger.

The fixture is Phase A's book `tb` (`tests/test_tryits.py`: a `print` expected-output, a `comment`
self-check and an `input` stdin Try-it in unit 1; two given-values Try-its in unit 2; a turtle
Try-it in unit 3), made a site book, with one exercise in unit 2 so the item order shows.
"""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

import nbformat
import pytest
import yaml
from jsonschema import Draft202012Validator

from tools.export import SCHEMA_VERSION, answers
from tools.export import lesson as lesson_module
from tools.export.answer_model import AnswerModel, answer_model_findings
from tools.export.bundle import export_book, tryit_panel_findings
from tools.export.ids import (
    continuity_findings,
    duplicate_key_findings,
    panel_key,
    retired_path,
    write_ledger,
)
from tools.export.items import site_items, tryit_items
from tools.export.lesson import lesson_export

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "tools/export/schema/bundle.schema.json").read_text(encoding="utf-8"))
_spec = importlib.util.spec_from_file_location("tryit_phase_a", Path(__file__).parent / "test_tryits.py")
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)

BOOK, U1, U2, U3 = A.BOOK, A.U1, A.U2, A.U3


def build_site(root: Path) -> Path:
    A.build(root, flags=("test_cases", "teaching_markers", "site"))
    base = root / BOOK
    A.write(base / "site.yaml", "classification: proposed\nfixture_budget_kb: 130\n")
    A.write(base / "syllabus.md", "# Syllabus\n\n| # | Entry | Title |\n|---|---|---|\n" + "".join(
        f"| {n} | `{unit}` | {unit} |\n" for n, unit in enumerate(A.UNITS, start=1)))
    entry = A.unit_dir(root, U2)
    A.write_nb(entry / "exercises.ipynb", [
        A.md("02e0", "# Exercises"),
        A.md("02e1", "## Exercise 1\n\n### Say hi\n\nPrint `hi`."),
        A.code("02e2", "# Print hi.\n"),
    ])
    A.write_nb(entry / "solutions.ipynb", [
        A.md("02s0", "# Solutions"), A.md("02s1", "## Exercise 1"), A.code("02s2", "print('hi')\n"),
    ])
    A.git_add(root)
    answers.clear_caches()
    return root


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    root = build_site(tmp_path_factory.mktemp("tryit-export") / "root")
    out = root / "bundle"
    result = export_book(root, BOOK, out)
    return root, out, result


def entry_doc(out: Path, unit: str) -> dict:
    return json.loads((out / "entries" / f"{unit}.json").read_text(encoding="utf-8"))


def key(unit: str, cell_id: str) -> str:
    return f"{BOOK}/{unit}/lesson/{cell_id}"


def validate(data: dict, definition: str) -> list[str]:
    validator = Draft202012Validator(SCHEMA).evolve(schema=SCHEMA["$defs"][definition])
    return [error.message for error in validator.iter_errors(data)]


# --- B.1 the lesson export -----------------------------------------------------------------------


def test_a_tryit_cell_and_its_starter_become_one_panel(exported):
    _root, out, _result = exported
    blocks = entry_doc(out, U1)["lesson"]["blocks"]
    keys = [block["key"] for block in blocks]
    panel = next(block for block in blocks if block["key"] == key(U1, "u01t1#panel"))
    assert panel["type"] == "tryit-panel"
    assert panel["md"].startswith("#### Try it: Say hello\n")
    assert panel["code"] == "# Print the greeting.\n"
    assert panel["tags"] == ["try-it"] and panel["probe"] is None
    # The statement cell and the starter have no block of their own.
    for cell_id in ("u01t1", "u1l06", "u01t3", "u1l10", "u01t2", "u1l19"):
        assert key(U1, cell_id) not in keys
    # Panels sit where their Try-it sits in the lesson.
    assert keys.index(key(U1, "u01t1#panel")) == keys.index(key(U1, "u1l04")) + 1
    assert [b["type"] for b in blocks].count("tryit-panel") == 3


def test_tryit_consumption_comes_before_the_old_tryit_route(exported):
    """The `no-exec` stdin starter (`input()`) would route as `tryit-stdin`; it never does."""
    _root, out, _result = exported
    blocks = entry_doc(out, U1)["lesson"]["blocks"]
    assert [b["key"] for b in blocks if b["type"] == "tryit"] == [key(U1, "u1l17")]
    panel = next(b for b in blocks if b["key"] == key(U1, "u01t2#panel"))
    assert "input()" in panel["code"] and "stdin" not in panel and "route" not in panel


def test_probe_never_sees_a_starter(exported, monkeypatch):
    root, _out, _result = exported
    seen: list[list[str]] = []
    real = lesson_module.probe_cells

    def spy(entry_dir, cells, **options):
        seen.append([cell.id for cell in cells])
        return real(entry_dir, cells, **options)

    monkeypatch.setattr(lesson_module, "probe_cells", spy)
    lesson = lesson_export(root, BOOK, A.unit_dir(root, U2))
    assert seen and not {"u2l06", "u2l10"} & set(seen[0])
    assert key(U2, "u2l06") not in lesson.probes and key(U2, "u2l10") not in lesson.probes
    for block in lesson.blocks:
        assert not {key(U2, "u2l06"), key(U2, "u2l10")} & set(block["prelude"])
    assert [item.key for item in lesson.tryits] == [key(U2, "u02t1"), key(U2, "u02t2")]


# --- B.2 the bundle --------------------------------------------------------------------------------


def test_tryit_items_follow_the_exercises(exported):
    _root, out, _result = exported
    items = entry_doc(out, U2)["items"]
    assert [(i["kind"], i["label"], i["number"]) for i in items] == [
        ("unit", "Exercise 1", 1), ("try-it", "Try it: Hot day", 1),
        ("try-it", "Try it: Hot or mild", 2)]
    for item in items[1:]:
        assert item["block"] == panel_key(item["key"])
        assert item["before"] == [] and item["answer_visibility"] == "none"
        assert "answer_md" not in item
    assert "block" not in items[0]


def test_tryit_items_by_form(exported):
    _root, out, result = exported
    by_key = {item["key"]: item for unit in A.UNITS for item in entry_doc(out, unit)["items"]}
    hello, comment, echo = (by_key[key(U1, i)] for i in ("u01t1", "u01t3", "u01t2"))
    assert hello["check"]["kind"] == "expected-output" and "cases" not in hello
    assert comment["check"]["kind"] == "self-check" and "cases" not in comment
    # A stdin Try-it is checked only by its 10 stdin cases, never as expected-output.
    assert echo["check"]["kind"] == "self-check" and len(echo["cases"]) == 10
    assert echo["cases"][0]["stdin"] == ["Sam"] and "given" not in echo
    hot = by_key[key(U2, "u02t1")]
    assert hot["check"]["kind"] == "expected-output" and len(hot["cases"]) == 10
    assert hot["given"] == {"names": ["temp"], "block": "temp = 30\n",
                            "body": "# Print hot when temp is above 25.\n"}
    # A case-backed Try-it never ships its reference asserts.
    assert all(item["check"]["kind"] != "asserts" for item in by_key.values()
               if item["kind"] == "try-it")
    square = by_key[key(U3, "u03t1")]
    assert square["check"]["turtle"] is True and len(square["cases"]) == 10
    assert all(case["observe"] == "turtle_segments()" for case in square["cases"])
    assert result.report["tryits"][key(U3, "u03t1")] == "self-check"
    # Try-its stay out of the check-* classification counts.
    assert result.report["classification"]["total"] == 1


def test_tryit_concepts_are_declared_plus_detected(exported):
    _root, out, _result = exported
    by_key = {item["key"]: item for unit in A.UNITS for item in entry_doc(out, unit)["items"]}
    assert "comment" in by_key[key(U1, "u01t3")]["concepts"]
    assert "input" in by_key[key(U1, "u01t2")]["concepts"]
    assert {"if-statement", "comparison"} <= set(by_key[key(U2, "u02t1")]["concepts"])
    square = set(by_key[key(U3, "u03t1")]["concepts"])
    assert {"turtle-drawing", "for-loop"} <= square  # the asset's loop is detected


def test_tryits_never_enter_entry_content(exported):
    root, _out, _result = exported
    from tools.export.items import entry_content

    content = entry_content(root, BOOK, A.unit_dir(root, U2), "unit")
    assert [item.key for item in content.items] == [f"{BOOK}/{U2}/exercises/02e1"]
    assert [item.key for item in site_items(root, BOOK, A.unit_dir(root, U2), "unit")] == [
        f"{BOOK}/{U2}/exercises/02e1", key(U2, "u02t1"), key(U2, "u02t2")]


def test_keys_are_distinct_and_join_the_duplicate_check(exported):
    _root, _out, result = exported
    for cell_id in ("u01t1", "u01t2", "u01t3"):
        assert key(U1, cell_id) in result.keys and panel_key(key(U1, cell_id)) in result.keys
    assert duplicate_key_findings(result.keys) == []
    assert duplicate_key_findings([*result.keys, panel_key(key(U1, "u01t1"))]) != []


def test_the_item_panel_association_both_ways(exported):
    _root, out, _result = exported
    entry = entry_doc(out, U1)
    assert tryit_panel_findings(U1, entry) == []
    orphan_panel = copy.deepcopy(entry)
    orphan_panel["items"] = [i for i in orphan_panel["items"] if i["key"] != key(U1, "u01t1")]
    assert any("named by 0 Try-it items" in f for f in tryit_panel_findings(U1, orphan_panel))
    no_panel = copy.deepcopy(entry)
    no_panel["lesson"]["blocks"] = [b for b in no_panel["lesson"]["blocks"]
                                    if b["key"] != key(U1, "u01t2#panel")]
    assert any("names no tryit-panel block" in f for f in tryit_panel_findings(U1, no_panel))
    wrong = copy.deepcopy(entry)
    wrong["items"][0]["block"] = key(U1, "u01t3#panel")
    found = tryit_panel_findings(U1, wrong)
    assert any("its key plus #panel" in f for f in found)
    assert any("named by 2 Try-it items" in f for f in found)


def test_an_unmatched_tryit_fails_the_export(tmp_path):
    root = build_site(tmp_path / "root")
    A.edit_cases(root, U2, lambda data: data["try-its"].pop("u02t2"))
    A.git_add(root)
    with pytest.raises(ValueError, match="u02t2 has no `try-its:` entry"):
        export_book(root, BOOK, tmp_path / "bundle")


def test_an_orphan_cases_entry_fails_the_export(tmp_path):
    """A `cases.yaml` Try-it entry is Try-it material: with every other trace of the unit's Try-its
    gone (no `try-it` cells, no `lesson-solutions.ipynb`), the export still enumerates the unit
    and refuses its orphan entries (content review [codex] R2)."""
    root = build_site(tmp_path / "root")
    entry = A.unit_dir(root, U2)
    lesson = entry / "lesson.ipynb"
    nb = nbformat.read(lesson, as_version=4)
    from tools.tryits import tryit_cell_ids
    drop = tryit_cell_ids(nb)
    nb.cells = [c for c in nb.cells if c.get("id") not in drop]
    nbformat.write(nb, lesson)
    (entry / "lesson-solutions.ipynb").unlink()
    A.git_add(root)
    with pytest.raises(ValueError, match="u02t1"):
        export_book(root, BOOK, tmp_path / "bundle")


def test_tryits_need_the_test_cases_flag(tmp_path):
    root = build_site(tmp_path / "root")
    books = yaml.safe_load((root / "books.yaml").read_text(encoding="utf-8"))
    books["books"][0]["test_cases"] = False
    (root / "books.yaml").write_text(yaml.safe_dump(books), encoding="utf-8")
    with pytest.raises(ValueError, match="test_cases"):
        tryit_items(root, BOOK, A.unit_dir(root, U2))


# --- B.2 the ledger and retirement -------------------------------------------------------------------


def test_new_keys_join_the_ledger_and_a_starter_key_must_be_retired(exported, tmp_path):
    root, _out, result = exported
    # The ledger before the conversion: the starter cell had a block of its own, the Try-it's
    # statement cell a prose block, and neither the item nor the panel existed.
    starter = key(U1, "u1l06")
    before = [k for k in result.keys if k not in (key(U1, "u01t1"), panel_key(key(U1, "u01t1")))]
    before += [key(U1, "u01t1"), starter]
    write_ledger(root, BOOK, before)
    try:
        found = continuity_findings(root, BOOK, result.keys)
        assert len(found) == 1 and starter in found[0] and "retired" in found[0]
        retired_path(root, BOOK).write_text(f"{starter}: {key(U1, 'u01t1')}\n", encoding="utf-8")
        assert continuity_findings(root, BOOK, result.keys) == []
        # --update-ledger writes the new keys (the item and its panel).
        write_ledger(root, BOOK, result.keys)
        ledger = json.loads((root / "site" / "ids" / f"{BOOK}.json").read_text(encoding="utf-8"))
        assert panel_key(key(U1, "u01t1")) in ledger and key(U1, "u01t1") in ledger
    finally:
        for path in (root / "site" / "ids").glob(f"{BOOK}*"):
            path.unlink()


# --- B.4 the answer model ------------------------------------------------------------------------------


def test_the_answer_model_passes_over_tryits(exported):
    root, out, _result = exported
    assert answer_model_findings(root, BOOK, out) == []
    model = AnswerModel(root, BOOK)
    derived = model.case_exports
    for tryit_id, unit in (("u01t2", U1), ("u02t1", U2), ("u02t2", U2), ("u03t1", U3)):
        item, entry, export = derived[key(unit, tryit_id)]
        assert item.mode == "try-it" and entry is not None and not isinstance(export, Exception)
    assert key(U1, "u01t1") not in derived  # a single-check Try-it has no cases
    assert key(U1, "u01t1") in model.canonicals  # its expected-output hash is checked (check 4)
    assert model._valid_key(panel_key(key(U1, "u01t1")))
    assert not model._valid_key(panel_key(key(U1, "u1l04")))  # not a try-it cell
    assert not model._valid_key(f"{key(U1, 'u01t1')}#panel#2")


def _tampered(root: Path, out: Path, tmp_path: Path, unit: str, edit) -> list[str]:
    import shutil

    copy_dir = tmp_path / "tampered"
    shutil.rmtree(copy_dir, ignore_errors=True)
    shutil.copytree(out, copy_dir)
    path = copy_dir / "entries" / f"{unit}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    edit(data)
    path.write_text(json.dumps(data), encoding="utf-8")
    return answer_model_findings(root, BOOK, copy_dir)


def _item(data: dict, cell_id: str) -> dict:
    return next(i for i in data["items"] if i["key"].endswith(f"/{cell_id}"))


def test_the_answer_model_catches_a_tampered_tryit(exported, tmp_path):
    root, out, _result = exported

    def starter(data):
        _item(data, "u02t1")["starter"] = "temp = 30\nif temp > 25:\n    print('hot')\n"

    assert any("is not its panel's" in f for f in _tampered(root, out, tmp_path, U2, starter))

    def case_hash(data):
        cases = _item(data, "u02t1")["cases"]
        cases[3]["hash"] = cases[4]["hash"]

    assert any("case 4's hash" in f for f in _tampered(root, out, tmp_path, U2, case_hash))

    def dropped_cases(data):
        item = _item(data, "u01t2")
        del item["cases"]

    assert any("ships no cases" in f for f in _tampered(root, out, tmp_path, U1, dropped_cases))

    def label(data):
        _item(data, "u01t1")["label"] = "Exercise 9"

    assert any("is not `Try it: <title>`" in f for f in _tampered(root, out, tmp_path, U1, label))

    def panel_on_a_demo(data):
        _item(data, "u01t1")["block"] = panel_key(key(U1, "u1l04"))

    assert any("key names no cell" in f
               for f in _tampered(root, out, tmp_path, U1, panel_on_a_demo))

    def released(data):
        item = _item(data, "u01t1")
        item["answer_visibility"], item["answer_md"] = "after-attempt", "print('Hello, world!')"

    found = _tampered(root, out, tmp_path, U1, released)
    assert any("schema" in f for f in found)


def test_a_tryit_solution_leaking_into_the_bundle_fails(exported, tmp_path):
    root, out, _result = exported

    def leak(data):
        panel = next(b for b in data["lesson"]["blocks"] if b["key"] == key(U2, "u02t2#panel"))
        panel["code"] = A.HOT_OR_MILD
        _item(data, "u02t2")["starter"] = A.HOT_OR_MILD

    assert any("solution code leaked" in f for f in _tampered(root, out, tmp_path, U2, leak))


# --- B.5 schema 3.0.0 --------------------------------------------------------------------------------


def test_schema_version_is_3_1_0(exported):
    # 3.0.0 (this plan), then minor steps on top: 3.1.0 (acsl-cases-001's stdin-cases kind) and
    # 3.2.0 (acsl-cases-002's ten-case minimum) 3.3.0 (sav-001's variants)
    # 3.4.0 (aio-005's runnable aio code) 3.5.0 (aio-006's program cases) and 3.6.0 (aio-007's Try-its).
    _root, out, _result = exported
    assert SCHEMA_VERSION == "3.6.0" and SCHEMA["$id"] == "py4kids/bundle/3.6.0"
    assert entry_doc(out, U1)["schema_version"] == "3.6.0"
    assert validate(entry_doc(out, U1), "entry_file") == []


def test_schema_try_it_item_rules(exported):
    _root, out, _result = exported
    item = _item(entry_doc(out, U2), "u02t1")
    assert validate(item, "item") == []
    for broken in (
        {k: v for k, v in item.items() if k != "block"},  # a Try-it requires its block
        {**item, "answer_visibility": "after-attempt", "answer_md": "x"},
        {**item, "before": [{"key": key(U2, "u2l03"), "type": "prose", "md": "x",
                             "needs_prelude": False, "prelude": [], "files": [], "concepts": [],
                             "probe": None, "tags": []}]},
        {**item, "number": None},
        {**item, "block": key(U2, "u02t1")},  # not a #panel key
    ):
        assert validate(broken, "item") != [], broken
    exercise = _item(entry_doc(out, U2), "02e1")
    assert validate(exercise, "item") == []
    assert validate({**exercise, "block": panel_key(key(U2, "u02t1"))}, "item") != []


def test_schema_tryit_panel_block_rules(exported):
    _root, out, _result = exported
    panel = next(b for b in entry_doc(out, U2)["lesson"]["blocks"] if b["type"] == "tryit-panel")
    assert validate(panel, "block") == []
    assert validate({k: v for k, v in panel.items() if k != "code"}, "block") != []
    assert validate({k: v for k, v in panel.items() if k != "md"}, "block") != []
    old = {"schema_version": "2.2.0"}
    assert validate({**entry_doc(out, U2), **old}, "entry_file") != []


def test_the_lesson_solutions_never_ship(exported):
    _root, out, _result = exported
    text = "\n".join(path.read_text(encoding="utf-8") for path in out.rglob("*.json"))
    assert "solutions_tryit_" not in text and "lesson-solutions" not in text
    assert not list(out.rglob("solutions_tryit_*")) and not list(out.rglob("lesson-solutions*"))
    for unit in A.UNITS:
        notebook = nbformat.read(A.unit_dir(_root, unit) / "lesson-solutions.ipynb", as_version=4)
        for cell in notebook.cells:
            if cell.cell_type == "code" and "assert" in cell.source:
                assert cell.source not in text
