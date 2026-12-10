"""The Try-it leak guards (plan tryit-001 Phase A.6): every guard that knew only `solutions.ipynb`
or `solutions_ex*` now covers `lesson-solutions.ipynb` and `assets/solutions_tryit_*.py`.

Each guard has one test for notebook text (a `lesson-solutions.ipynb` cell) and one for asset text
(`assets/solutions_tryit_*.py`); each injects that text where the guard must catch it and expects
the guard to fail (a `FAIL:`, a raise or a refusal). The prose guard has no asset form (an asset
holds no Markdown).

The fixture is Phase B's site book `tb` (`tests/test_tryit_export.py`), whose Try-its match
one-to-one, so it exports clean and the injected leak is the only fault: unit 2's
`lesson-solutions.ipynb` gains a distinctive solution cell (`TRYIT_CODE`) and a prose paragraph
(`TRYIT_PROSE`) under its first Try-it, and unit 3's Try-it asset becomes `TRYIT_ASSET`. (An
orphan Try-it solution would refuse the export itself: `test_orphan_try_it_material_refuses_the_export`.)
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import nbformat
import pytest
import yaml

from tools import publish
from tools.concept_scan import entry_notebooks
from tools.export import answers, probe
from tools.export.answer_model import AnswerModel, released_item
from tools.export.bundle import _shippable_source, dumps, export_book
from tools.source_policy import source_policy_findings

_spec = importlib.util.spec_from_file_location(
    "site_demo_book_tryit_guards", Path(__file__).parent / "fixtures" / "site" / "demo_book.py")
demo_book = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo_book)
md, code, write, write_nb = demo_book.md, demo_book.code, demo_book.write, demo_book.write_nb

_bspec = importlib.util.spec_from_file_location(
    "tryit_phase_b_guards", Path(__file__).parent / "test_tryit_export.py")
B = importlib.util.module_from_spec(_bspec)
_bspec.loader.exec_module(B)

BOOK, CODE_UNIT, ASSET_UNIT = B.BOOK, B.U2, B.U3
# The solution of unit 2's Try-it u02t1 ("Hot day": print `hot` when `temp` is above 25).
TRYIT_CODE = ("temp = 30\nzebra_stripes = temp * 13 + 7\nif zebra_stripes > 25 * 13 + 7:\n"
              "    print('hot')\nassert temp == 30\n")
# Unit 3's Try-it asset (u03t1, "Gap then square"): five moves, as its stub cell asserts.
TRYIT_ASSET = ("side = 50\ngap = 20\n\nimport turtle\n\nturtle.penup()\nturtle.forward(gap)\n"
               "turtle.pendown()\nfor corner_of_the_square in range(4):\n"
               "    turtle.forward(side)\n    turtle.left(90)\nturtle.done()\n")
TRYIT_PROSE = ("Counting the zebra's stripes thirteen at a time keeps the total honest even "
               "when the herd is large.")
CODE_CELL, PROSE_CELL = "u2s02", "u2s0p"
ASSET = "solutions_tryit_u03t1.py"


def add_tryit_solutions(root: Path) -> None:
    def edit(cells):
        solution = next(c for c in cells if c.get("id") == CODE_CELL)
        solution.source = TRYIT_CODE
        cells.insert(cells.index(solution), nbformat.from_dict(md(PROSE_CELL, TRYIT_PROSE)))

    B.A.edit_nb(root, CODE_UNIT, "lesson-solutions.ipynb", edit)
    write(B.A.unit_dir(root, ASSET_UNIT) / "assets" / ASSET, TRYIT_ASSET)


class Demo:
    def __init__(self, root: Path, bundle: Path):
        self.root, self.bundle = root, bundle
        self.model = AnswerModel(root, BOOK)


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    answers.clear_caches()
    base = tmp_path_factory.mktemp("tryit-guards")
    root = B.build_site(base / "root")
    add_tryit_solutions(root)
    B.A.git_add(root)
    answers.clear_caches()
    export_book(root, BOOK, base / "bundle")
    return Demo(root, base / "bundle")


@pytest.fixture
def bundle(demo, tmp_path):
    copy = tmp_path / "bundle"
    shutil.copytree(demo.bundle, copy)
    return copy


def append_to_statement(bundle_dir: Path, text: str) -> None:
    path = bundle_dir / "entries" / f"{CODE_UNIT}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    item = next(item for item in data["items"] if item["label"] == "Exercise 1")
    item["statement_md"] += "\n" + text + "\n"
    path.write_text(dumps(data), encoding="utf-8")


def fails(model: AnswerModel, bundle_dir: Path) -> list[str]:
    return [f for f in model.findings(bundle_dir) if f.startswith("FAIL:")]


# --- the export refuses orphan Try-it material, in any book ------------------------------------


@pytest.mark.parametrize("flags", [("site",), ("test_cases", "site")])
def test_orphan_try_it_material_refuses_the_export(tmp_path, flags):
    """A `lesson-solutions.ipynb` Try-it and a Try-it asset with no lesson Try-it, in a unit with
    no `lesson.ipynb`, are enumerated (not skipped) and fail the one enumerator, with or without
    the `test_cases` flag."""
    from tools.export.items import tryit_items

    root = demo_book.build_answer_model_root(tmp_path / "root")
    entry = root / "demo" / "units" / "unit-03-leaks"
    assert not (entry / "lesson.ipynb").exists()
    write_nb(entry / "lesson-solutions.ipynb", [
        md("o0", "# Lesson solutions"), md("o1", "#### Try it: Stripes", tryit="tz01"),
        code("o2", "x = 1\n")])
    write(entry / "assets" / "solutions_tryit_tz02.py", "x = 2\n")
    if "test_cases" in flags:
        books = yaml.safe_load((root / "books.yaml").read_text(encoding="utf-8"))
        books["books"][0]["test_cases"] = True
        write(root / "books.yaml", yaml.safe_dump(books))
    with pytest.raises(ValueError) as raised:
        tryit_items(root, "demo", entry)
    message = str(raised.value)
    assert "lesson-solutions.ipynb Try-it tz01 has no `try-it` cell in the lesson" in message
    assert "assets/solutions_tryit_tz02.py is no Try-it's solution" in message
    assert ("Try-its need the book's `test_cases` flag" in message) == ("test_cases" not in flags)


# --- answers.solution_code_cells / solution_asset_files and the answer model ------------------------


def test_the_clean_bundle_passes_with_try_it_solutions(demo):
    assert fails(demo.model, demo.bundle) == []


def test_hidden_corpus_holds_lesson_solutions_cells(demo):
    cells = {c.origin: c for c in answers.solution_code_cells(demo.root, BOOK)}
    cell = cells[f"{BOOK}/units/{CODE_UNIT}/lesson-solutions.ipynb#{CODE_CELL}"]
    assert (cell.item, cell.released, cell.text) == ("Try it: u02t1", False, TRYIT_CODE)
    assert any(c.origin.endswith(f"#{CODE_CELL}") for c in demo.model.hidden_code)


def test_hidden_corpus_holds_try_it_assets(demo):
    files = {f.origin: f for f in answers.solution_asset_files(demo.root, BOOK)}
    asset = files[f"{BOOK}/units/{ASSET_UNIT}/assets/{ASSET}"]
    assert (asset.item, asset.released) == ("Try it: u03t1", False)
    assert any(c.origin.endswith(ASSET) for c in demo.model.hidden_code)


def test_lesson_solutions_code_in_the_bundle_fails(demo, bundle):
    append_to_statement(bundle, "```python\n" + TRYIT_CODE + "```")
    found = fails(demo.model, bundle)
    assert any("solution code leaked" in f and f"lesson-solutions.ipynb#{CODE_CELL}" in f
               for f in found), found


def test_try_it_asset_code_in_the_bundle_fails(demo, bundle):
    append_to_statement(bundle, "```python\n" + TRYIT_ASSET + "```")
    found = fails(demo.model, bundle)
    assert any("solution code leaked" in f and ASSET in f
               for f in found), found


# --- answers.solution_markdown_paragraphs ---------------------------------------------------------


def test_lesson_solutions_prose_in_the_bundle_fails(demo, bundle):
    paragraphs = answers.solution_markdown_paragraphs(demo.root, BOOK)
    assert any(p.text == TRYIT_PROSE and not p.released and p.item == "Try it: u02t1"
               for p in paragraphs)
    append_to_statement(bundle, TRYIT_PROSE)
    found = fails(demo.model, bundle)
    assert any(f"lesson-solutions.ipynb#{PROSE_CELL}: solution prose leaked" in f for f in found), found


# --- the answer model's released-answer filter ----------------------------------------------------


def test_released_filter_never_releases_a_try_it():
    unit = {"kind": "unit", "number": 1, "answer_visibility": "after-attempt"}
    assert released_item(unit)
    assert not released_item({**unit, "kind": "try-it"})


def test_released_filter_keeps_try_it_material_hidden(demo):
    """Neither a lesson-solutions cell nor a Try-it asset is ever marked released."""
    tryit_sources = [s for s in demo.model.hidden_code
                     if "lesson-solutions" in s.origin or "solutions_tryit_" in s.origin]
    origins = {s.origin for s in tryit_sources}
    assert any(o.endswith(f"#{CODE_CELL}") for o in origins), origins
    assert any(o.endswith(ASSET) for o in origins), origins
    assert not any(s.released for s in tryit_sources)


# --- answers.case_solution / _printed_in_answer -----------------------------------------------------


def test_printed_in_answer_never_prints_a_try_it_stub_cell():
    cell = nbformat.v4.new_code_cell(
        "from tools import fake_turtle\nrun_path(\"assets/solutions_tryit_u06t1.py\")\n")
    assert answers._printed_in_answer(cell) is False


def test_case_solution_reads_the_try_it_asset_and_refuses_another(tmp_path):
    from tools.export.items import Item

    entry = tmp_path / "unit-06-x"
    write(entry / "assets" / "solutions_tryit_u06t1.py", TRYIT_ASSET)

    def item(cell_source):
        return Item(key="b/unit-06-x/lesson/u06t1", kind="try-it", number=None, label="Try it: x",
                    title="x", division=[], stretch=False, concepts=[], statement_md="",
                    starter="", files=[], heading_cell=nbformat.v4.new_markdown_cell(""),
                    before=[], solution_group={"cells": [nbformat.v4.new_code_cell(cell_source)]},
                    entry_dir=entry, entry_kind="unit", mode="try-it", notebook="lesson")

    assert answers.case_solution(item('run_path("assets/solutions_tryit_u06t1.py")')) == TRYIT_ASSET
    with pytest.raises(ValueError, match="runs exactly its own assets/solutions_tryit_u06t1.py"):
        answers.case_solution(item('run_path("assets/solutions_tryit_other.py")'))


# --- bundle._shippable_source -----------------------------------------------------------------------


@pytest.mark.parametrize("name", ["lesson-solutions.ipynb", "assets/solutions_tryit_u06t1.py"])
def test_shippable_source_refuses_try_it_solutions(tmp_path, name):
    entry = tmp_path / "unit-06-x"
    write(entry / name, "x = 1\n")
    with pytest.raises(ValueError, match="a solution source never ships"):
        _shippable_source("files/x", entry / name, {name}, entry, fixture=True)


# --- the shared exclusion predicate: publish.allowed_source and probe.shippable -----------------


@pytest.mark.parametrize("relative", ["python-concepts/units/u/lesson-solutions.ipynb",
                                      "python-concepts/units/u/assets/solutions_tryit_u06t1.py"])
def test_the_shared_predicate_refuses_try_it_solutions(relative):
    path = Path(relative)
    assert publish.is_hidden_solution_file(path)
    for edition in ("student", "answer-key"):
        assert not publish.allowed_source(path, edition), edition
    assert publish.allowed_source(path, "teacher")
    assert not probe.shippable(relative.split("units/u/", 1)[1])


def test_the_shared_predicate_still_admits_student_files():
    assert not publish.is_hidden_solution_file(Path("units/u/lesson.ipynb"))
    assert not publish.is_hidden_solution_file(Path("units/u/assets/l1_square.py"))
    assert probe.shippable("assets/l1_square.py")


# --- source_policy.py (judge books) -------------------------------------------------------------


def _judge_root(tmp_path: Path) -> tuple[Path, Path]:
    write(tmp_path / "books.yaml", yaml.safe_dump({"books_version": 2, "books": [
        {"id": "jb", "number": 2, "root": "jb", "depends_on": [], "judge": True}]}))
    for sub in ("checkpoints", "projects"):
        (tmp_path / "jb" / sub).mkdir(parents=True, exist_ok=True)
    entry = tmp_path / "jb" / "units" / "unit-01-x"
    write_nb(entry / "lesson.ipynb", [md("l0", "# X")])
    write_nb(entry / "solutions.ipynb", [md("s0", "# X")])
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path, entry


def test_source_policy_scans_lesson_solutions_cells(tmp_path):
    root, entry = _judge_root(tmp_path)
    assert source_policy_findings(root, "jb") == []
    write_nb(entry / "lesson-solutions.ipynb", [
        md("t0", "#### Try it: Sum", tryit="t1"), code("t1c", "total = 0\ntotal += 3\n")])
    found = source_policy_findings(root, "jb")
    assert any("lesson-solutions.ipynb" in f for f in found), found


def test_source_policy_scans_try_it_assets(tmp_path):
    root, entry = _judge_root(tmp_path)
    write(entry / "assets" / "solutions_tryit_t1.py", "values = [v for v in range(3)]\n")
    found = source_policy_findings(root, "jb")
    assert any("assets/solutions_tryit_t1.py" in f for f in found), found


# --- concept_scan.entry_notebooks ---------------------------------------------------------------

_tspec = importlib.util.spec_from_file_location("tryit_fixture_book",
                                                Path(__file__).parent / "test_tryits.py")
tryit_book = importlib.util.module_from_spec(_tspec)
_tspec.loader.exec_module(tryit_book)


def _concept_scan_fails(root: Path) -> list[str]:
    from tools.concept_scan import concept_scan_findings

    return [f for f in concept_scan_findings(root, tryit_book.BOOK) if f.startswith("FAIL:")]


def test_concept_scan_flags_lesson_solutions_code(tmp_path):
    root = tryit_book.build(tmp_path / "root")
    before = set(_concept_scan_fails(root))
    tryit_book.edit_nb(root, tryit_book.U2, "lesson-solutions.ipynb",
                       lambda cells: tryit_book.cell(cells, "u2s02").update(
                           source="temp = 30\nprint(f'{temp}')\nassert temp\n"))
    assert set(_concept_scan_fails(root)) - before == {
        f"FAIL: {tryit_book.U2}: used-but-unlisted concept f-string"}


def test_concept_scan_flags_try_it_asset_code(tmp_path):
    root = tryit_book.build(tmp_path / "root")
    before = set(_concept_scan_fails(root))
    asset = tryit_book.unit_dir(root, tryit_book.U3) / "assets" / "solutions_tryit_u03t1.py"
    asset.write_text(tryit_book.SQUARE_ASSET + "print(f'{side}')\n", encoding="utf-8")
    assert set(_concept_scan_fails(root)) - before == {
        f"FAIL: {tryit_book.U3}: used-but-unlisted concept f-string"}



def test_concept_scan_reads_lesson_solutions_and_try_it_assets(tmp_path):
    entry = tmp_path / "unit-01-x"
    for name in ("lesson.ipynb", "exercises.ipynb", "solutions.ipynb", "lesson-solutions.ipynb"):
        write_nb(entry / name, [md(name[:4], "# X")])
    write(entry / "assets" / "solutions_tryit_t1.py", "x = 1\n")
    names = [path.name for path in entry_notebooks(entry, "unit")]
    assert "lesson-solutions.ipynb" in names
    assert "solutions_tryit_t1.py" in names
