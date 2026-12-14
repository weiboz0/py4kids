"""In-class Try-its in a judge book (plan acsl-tryit-001 Part 1, Phase A).

The fixture book (`tests/fixtures/site/stdin_cases_book.py`) is the demo judge book with the
`test_cases` and `teaching_markers` flags and a `fixture-cases.yaml` opt-in list. Its listed unit
`unit-05-stdin` holds two converted program exercises and a short answer, and its lesson two
Try-its, its `cases.yaml` holding only `try-its:`: `u6t2`, an `answer` Try-it of `print`, and
`u6t1`, a stdin program Try-it of `variable`. Every rule test breaks the clean fixture in one place
and expects that rule's `FAIL:`; every test keys on the flags, never on a book id.
"""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
from pathlib import Path
from types import SimpleNamespace

import nbformat
import pytest
import yaml

from tools.cases import cases_findings, parse_cases, unit_cases
from tools.concept_scan import _is_verify_cell
from tools.export import answers
from tools.export.answer_model import answer_model_findings
from tools.export.bundle import ExportError, export_book
from tools.export.items import entry_items, export_item, tryit_items
from tools.export.normalise import case_hash
from tools.export.timing import cache_path
from tools.notebooks import lesson_solutions_policy_findings
from tools.teaching import teaching_findings
from tools.tryits import unit_tryits

FIXTURES = Path(__file__).parent / "fixtures" / "site"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"site_{name}_for_judge_tryits",
                                                  FIXTURES / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stdin_book = _load("stdin_cases_book")
BOOK = "demo"
UNIT = "unit-05-stdin"
ECHO_ID, ANSWER_ID = stdin_book.ECHO_TRYIT, stdin_book.ANSWER_TRYIT
ECHO = f"{BOOK}/{UNIT}/lesson/{ECHO_ID}"
ANSWER = f"{BOOK}/{UNIT}/lesson/{ANSWER_ID}"
SUM = f"{BOOK}/{UNIT}/exercises/u6e01"
SHORT = f"{BOOK}/{UNIT}/exercises/u6e05"


@pytest.fixture(scope="module")
def book(tmp_path_factory):
    answers.clear_caches()
    base = tmp_path_factory.mktemp("judge-tryits")
    root = stdin_book.build_stdin_cases_root(base / "root")
    export_book(root, BOOK, base / "bundle")
    return SimpleNamespace(root=root, bundle=base / "bundle")


def _copy(book, tmp_path: Path) -> Path:
    root = tmp_path / "root"
    shutil.copytree(book.root, root)
    answers.clear_caches()
    return root


def _unit(root: Path, unit: str = UNIT) -> Path:
    return root / BOOK / "units" / unit


def _document(bundle: Path, entry: str = UNIT) -> dict:
    return json.loads((bundle / "entries" / f"{entry}.json").read_text())


def _exported(bundle: Path, key: str) -> dict:
    return next(item for item in _document(bundle)["items"] if item["key"] == key)


def _edit_nb(root: Path, name: str, edit) -> None:
    path = _unit(root) / name
    notebook = nbformat.read(path, as_version=4)
    edit(notebook.cells)
    nbformat.write(notebook, path)
    stdin_book.demo_book.git_add(root)
    answers.clear_caches()


def _cell(cells, cell_id: str):
    return next(cell for cell in cells if cell.get("id") == cell_id)


def _edit_cases(root: Path, edit) -> None:
    path = _unit(root) / "cases.yaml"
    data = yaml.safe_load(path.read_text())
    edit(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False))
    stdin_book.demo_book.git_add(root)


def _tryit(root: Path, tryit_id: str):
    return next(item for item in tryit_items(root, BOOK, _unit(root)) if item.tryit.id == tryit_id)


# --- the case store: one book-aware loader (Part 1.1) -------------------------------------------


def test_a_try_its_only_cases_yaml_loads_clean_in_a_judge_book(book):
    parsed, findings = unit_cases(_unit(book.root), judge=True)
    assert findings == [] and parsed.exercises == {} and parsed.complete is None
    assert set(parsed.try_its) == {ECHO_ID, ANSWER_ID}
    assert unit_tryits(book.root, BOOK, _unit(book.root))[1] == []
    assert cases_findings(book.root, BOOK, UNIT) == []


@pytest.mark.parametrize("extra", [{"complete": False}, {"exercises": {}}, {"complete": None},
                                   {"complete": True, "exercises": {1: {"stdin": True}}}])
def test_complete_or_exercises_fail_rule_7_by_key_presence(book, tmp_path, extra):
    data = {**extra, "try-its": {}}
    findings = parse_cases(data, "u", judge=True)[1]
    assert [f for f in findings if "fixture rule 7" in f] == findings and len(findings) == 1
    for key in extra:
        assert f"`{key}:`" in findings[0]
    # The same keys are the plain shape outside a judge book.
    root = _copy(book, tmp_path)
    _edit_cases(root, lambda d: d.update(extra))
    assert any("fixture rule 7" in f for f in cases_findings(root, BOOK, UNIT))
    # The export refuses it (the unit's exercises and its Try-its alike).
    with pytest.raises(ExportError, match="fixture rule 7"):
        export_book(root, BOOK, tmp_path / "bundle")
    item = entry_items(root, BOOK, _unit(root), "unit")[0]
    with pytest.raises(ValueError, match="fixture rule 7"):
        answers.case_entry(root, BOOK, item)
    with pytest.raises(ValueError, match="fixture rule 7"):
        tryit_items(root, BOOK, _unit(root))


def test_a_checkpoint_cases_yaml_fails_even_with_only_try_its(book, tmp_path):
    root = _copy(book, tmp_path)
    checkpoint = "checkpoint-01-demo"
    stdin_book.write(root / BOOK / "checkpoints" / checkpoint / "cases.yaml", "try-its: {}\n")
    assert any(f"{checkpoint}: fixture rule 7" in f for f in cases_findings(root, BOOK))


@pytest.mark.parametrize("text", ["try-its: []\n", "try-its: {}\nexercises: {}\n",
                                  "try-its:\n  nope: {concept: print}\n"])
def test_the_export_validates_a_judge_cases_yaml_without_try_it_material(book, tmp_path, text):
    """A malformed unit cases.yaml beside a fixture-backed exercise (unit-01-demo's Exercise 1), in
    a unit with no Try-it material (`has_tryits` is false there for `try-its: []`): the export
    loads it and refuses it, and so does cases-check."""
    root = _copy(book, tmp_path)
    unit = _unit(root, "unit-01-demo")
    stdin_book.write(unit / "cases.yaml", text)
    stdin_book.demo_book.git_add(root)
    with pytest.raises(ExportError) as error:
        export_book(root, BOOK, tmp_path / "bundle")
    assert any("unit-01-demo" in line for line in error.value.findings), error.value.findings
    assert any(f.startswith("FAIL:") for f in cases_findings(root, BOOK, "unit-01-demo"))


def test_fixture_backed_and_short_answer_exercises_export_beside_both_try_it_kinds(book):
    items = {item["key"]: item for item in _document(book.bundle)["items"]}
    assert items[SUM]["check"]["kind"] == "stdin-cases" and len(items[SUM]["cases"]) == 10
    assert items[SHORT]["check"]["kind"] == "answer"
    assert items[ECHO]["kind"] == items[ANSWER]["kind"] == "try-it"
    assert items[ECHO]["check"]["kind"] == "stdin-cases"
    assert items[ANSWER]["check"]["kind"] == "answer"
    # A mixed bundle (a converted exercise and a program Try-it in one unit) passes the answer
    # model, check 8 among its checks.
    assert answer_model_findings(book.root, BOOK, book.bundle) == []


# --- program Try-its: the stdin form for any concept (Part 1.2) ---------------------------------


def test_a_stdin_try_it_of_another_concept_passes_every_gate_in_a_judge_book(book):
    tryit = _tryit(book.root, ECHO_ID).tryit
    assert tryit.concept == "variable" and tryit.form == "stdin"
    assert cases_findings(book.root, BOOK, UNIT) == []
    assert teaching_findings(book.root, BOOK, UNIT) == []
    tryits, _ = unit_tryits(book.root, BOOK, _unit(book.root))
    assert lesson_solutions_policy_findings(_unit(book.root), tryits) == []


def test_the_same_stdin_try_it_fails_outside_a_judge_book(book, tmp_path):
    root = _copy(book, tmp_path)
    books = root / "books.yaml"
    books.write_text(books.read_text().replace("  judge: true\n", ""))
    (root / BOOK / "curriculum" / "fixture-cases.yaml").unlink()
    _edit_cases(root, lambda d: d.update({"complete": False, "exercises": {}}))
    found = cases_findings(root, BOOK, UNIT)
    assert any("a stdin entry needs an exercise whose concepts include `input`" in f
               for f in found), found
    # `check: answer` is a judge book's alone.
    assert any(f"try-it {ANSWER_ID}" in f and "needs a `judge` book" in f for f in found), found
    taught = teaching_findings(root, BOOK, UNIT)
    assert any("uses the stdin form if and only if its concept is input" in f for f in taught)
    assert any("reads input(), but its concept is variable" in f for f in taught), taught


def test_check_answer_parses_only_in_a_judge_book():
    data = {"try-its": {"t1": {"concept": "print", "check": "answer"}}}
    parsed, findings = parse_cases(data, "u", judge=True)
    assert findings == [] and parsed.try_its["t1"].check == "answer"
    _parsed, findings = parse_cases({"complete": True, "exercises": {}, **data}, "u")
    assert any("needs a `judge` book" in f for f in findings), findings
    # D4's single-check list is unchanged elsewhere: a print Try-it is still expected-output.
    _parsed, findings = parse_cases({"complete": True, "exercises": {}, "try-its": {
        "t1": {"concept": "print", "check": "self-check"}}}, "u")
    assert any("is checked by expected-output" in f for f in findings)


def test_a_stdin_try_it_exports_stdin_cases_with_the_lines_format(book):
    item = _exported(book.bundle, ECHO)
    check = item["check"]
    assert check["kind"] == "stdin-cases" and check["match"] == "line" and check["cpu_ms"] == 100
    assert check["answer_format"] == answers.LINES_FORMAT
    assert [case["stdin"] for case in item["cases"]] == stdin_book.ECHO_TRYIT_CASES
    assert "given" not in item and item["starter"] == stdin_book.ECHO_TRYIT_STARTER
    repo = _tryit(book.root, ECHO_ID)
    assert answers.case_format_for(book.root, BOOK, repo) == answers.LINES_FORMAT
    assert answers.stdin_case_source(book.root, BOOK, repo).fixture is False


def _hash(key: str, n: int, stdout: str) -> str:
    run = answers.CaseRun(n, "ok", stdout, "", False, None, "", "", frozenset())
    return case_hash(key, n, answers.case_observation(run, answers.LINES_FORMAT))


def test_a_leading_space_differs_and_a_trailing_space_matches(book):
    """LINES_FORMAT strips trailing spaces only: case 2 (`7`) prints `7` twice."""
    shipped = _exported(book.bundle, ECHO)["cases"][1]
    assert shipped["stdin"] == ["7"]
    assert _hash(ECHO, 2, "7\n7\n") == shipped["hash"]
    assert _hash(ECHO, 2, "7 \n7 \n") == shipped["hash"]
    assert _hash(ECHO, 2, " 7\n 7\n") != shipped["hash"]
    assert _hash(ECHO, 2, "7 7\n") != shipped["hash"]


def _set_sample(root: Path, sample_in: str, sample_out: str) -> None:
    def edit(cells):
        _cell(cells, ECHO_ID).source = stdin_book.tryit_statement(
            "Echo twice", "Read one line and print it twice.", sample_in, sample_out)
    _edit_nb(root, "lesson.ipynb", edit)


@pytest.mark.parametrize(("sample_in", "sample_out", "needle"), [
    ("hi\n", "hi\n", "the Sample Output is not case 1's output"),
    ("hi \n", "hi\nhi\n", "the Sample Input is not case 1's stdin exactly"),
    ("hey\n", "hey\nhey\n", "the Sample Input is not case 1's stdin exactly"),
])
def test_a_wrong_published_sample_fails(book, tmp_path, sample_in, sample_out, needle):
    root = _copy(book, tmp_path)
    _set_sample(root, sample_in, sample_out)
    assert any(needle in f for f in cases_findings(root, BOOK, UNIT))
    with pytest.raises(ValueError, match=needle):
        export_item(root, BOOK, _tryit(root, ECHO_ID))


def test_a_trailing_space_in_the_sample_output_is_the_judges_line_rule(book, tmp_path):
    root = _copy(book, tmp_path)
    _set_sample(root, "hi\n", "hi \nhi\n")
    assert cases_findings(root, BOOK, UNIT) == []


def test_a_stdin_try_it_without_hashed_samples_fails(book, tmp_path):
    root = _copy(book, tmp_path)
    _edit_nb(root, "lesson.ipynb", lambda cells: setattr(
        _cell(cells, ECHO_ID), "source", "#### Try it: Echo twice\n\nRead one line; print it twice."))
    assert any("##### Sample Input" in f for f in cases_findings(root, BOOK, UNIT))


# --- timing: the Try-it fingerprint and `--measure-missing` --------------------------------------


def test_the_try_it_fingerprint_frames_each_case():
    program = "print(input())\n"
    two = answers.tryit_fingerprint(program, [["a"], ["b", "c"]])
    assert two != answers.tryit_fingerprint(program, [["a", "b"], ["c"]])
    assert two == answers.tryit_fingerprint(program, [["a"], ["b", "c"]])
    assert two != answers.tryit_fingerprint(program + "\n", [["a"], ["b", "c"]])
    assert two != answers.tryit_fingerprint(program, [["b", "c"], ["a"]])


def test_a_plain_export_fails_on_a_missing_try_it_timing(book, tmp_path):
    root = _copy(book, tmp_path)
    path = cache_path(root, BOOK)
    data = json.loads(path.read_text())
    del data["items"][ECHO]
    path.write_text(json.dumps(data, sort_keys=True, indent=1) + "\n")
    with pytest.raises(ValueError, match=f"{ECHO}: no timing"):
        export_book(root, BOOK, tmp_path / "bundle")


def _entry_bytes(text: str) -> dict[str, str]:
    """Each cache entry as the file spells it (its lines between `"<key>": {` and `}`)."""
    out = {}
    for match in re.finditer(r'(?m)^  "([^"]+)": \{\n(.*?)^  \}', text, re.DOTALL):
        out[match[1]] = match[2]
    return out


def test_measure_missing_measures_only_missing_or_stale_entries_and_keeps_the_rest(book, tmp_path):
    root = _copy(book, tmp_path)
    path = cache_path(root, BOOK)
    original = path.read_text()
    data = json.loads(original)
    del data["items"][ECHO]
    data["items"][SUM]["fingerprint"] = "sha256:" + "0" * 64  # stale
    path.write_text(json.dumps(data, sort_keys=True, indent=1) + "\n")
    before = _entry_bytes(path.read_text())
    export_book(root, BOOK, tmp_path / "bundle", measure_missing=True)
    after_text = path.read_text()
    after = _entry_bytes(after_text)
    measured = json.loads(after_text)["items"]
    assert measured[ECHO]["cases"] == 10
    assert measured[ECHO]["fingerprint"] == json.loads(original)["items"][ECHO]["fingerprint"]
    assert measured[SUM]["fingerprint"] == json.loads(original)["items"][SUM]["fingerprint"]
    for key, text in before.items():
        if key not in (ECHO, SUM):
            assert after[key] == text, key  # byte for byte, `measured_ms: 20` kept
    assert set(after) == set(before) | {ECHO}
    # Nothing missing: the file is not touched.
    export_book(root, BOOK, tmp_path / "again", measure_missing=True)
    assert path.read_text() == after_text
    # The export it wrote is a plain export's.
    answers.clear_caches()
    export_book(root, BOOK, tmp_path / "plain")


def test_the_cli_takes_measure_missing(book, tmp_path, capsys):
    from tools.cli import main

    root = _copy(book, tmp_path)
    original = cache_path(root, BOOK).read_text()
    code = main(["--root", str(root), "--book", BOOK, "export", "--out", str(tmp_path / "b"),
                 "--measure-missing"])
    assert code == 0, capsys.readouterr()
    assert cache_path(root, BOOK).read_text() == original
    assert "missing timings measured" in capsys.readouterr().out


def _tampered(book, tmp_path: Path, key: str, edit) -> list[str]:
    bundle = tmp_path / "bundle"
    shutil.copytree(book.bundle, bundle)
    path = bundle / "entries" / f"{UNIT}.json"
    doc = json.loads(path.read_text())
    edit(next(item for item in doc["items"] if item["key"] == key))
    path.write_text(json.dumps(doc))
    return answer_model_findings(book.root, BOOK, bundle)


def test_the_timing_tie_holds_a_try_its_cpu_ms(book, tmp_path):
    found = _tampered(book, tmp_path, ECHO, lambda item: item["check"].update(cpu_ms=200))
    assert any(f"{ECHO}: check.cpu_ms is not its entry" in f for f in found), found


def test_check_8_holds_a_stdin_try_it_to_stdin_cases(book, tmp_path):
    def to_self_check(item):
        item["check"] = {"kind": "self-check", "requirements": ["x"], "turtle": False,
                         "confirmed": True}
    found = _tampered(book, tmp_path, ECHO, to_self_check)
    assert any(f"{ECHO}: a judge book's stdin Try-it ships a self-check check" in f
               for f in found), found
    found = _tampered(book, tmp_path / "2", ECHO,
                      lambda item: item["check"]["answer_format"].update(whitespace="collapse"))
    assert any(f"{ECHO}: its stdin-cases answer_format must be exactly" in f for f in found)


# --- short-answer Try-its: `check: answer` (Part 1.3) --------------------------------------------


def _set_solution(root: Path, heading: str | None = None, verify: str | None = None,
                  tags: list[str] | None = None) -> None:
    def edit(cells):
        if heading is not None:
            _cell(cells, "u6m01").source = heading
        if verify is not None:
            _cell(cells, "u6m02").source = verify
        if tags is not None:
            _cell(cells, "u6m02").metadata["tags"] = tags
    _edit_nb(root, "lesson-solutions.ipynb", edit)


def _set_format(root: Path, fmt: dict | None) -> None:
    def edit(cells):
        cell = _cell(cells, ANSWER_ID)
        if fmt is None:
            cell.metadata.pop("answer_format", None)
        else:
            cell.metadata["answer_format"] = fmt
    _edit_nb(root, "lesson.ipynb", edit)


def _code_starter(root: Path) -> None:
    def edit(cells):
        index = cells.index(_cell(cells, "u6l04"))
        cells[index] = nbformat.v4.new_code_cell("# write it here\n", id="u6l04")
    _edit_nb(root, "lesson.ipynb", edit)


def _other_markdown_starter(root: Path) -> None:
    _edit_nb(root, "lesson.ipynb", lambda cells: setattr(_cell(cells, "u6l04"), "source",
                                                         "**Your answer:** ____"))


HEADING = "#### Try it: Base five\n\n{}"
BREAKS = {
    "code starter": (_code_starter, "an answer Try-it is followed by the short-answer line"),
    "other markdown starter": (_other_markdown_starter, "is not followed by its starter"),
    "no answer line": (lambda r: _set_solution(r, heading=HEADING.format("Four plus one.")),
                       "needs exactly one '**Answer:** `<text>`' line (found 0"),
    "two answer lines": (lambda r: _set_solution(
        r, heading=HEADING.format("**Answer:** `101`\n\n**Answer:** `101`")),
        "needs exactly one '**Answer:** `<text>`' line (found 2"),
    "untagged solution cell": (lambda r: _set_solution(r, tags=[]),
                               "one solution cell is tagged `verify`"),
    "no verify cell": (lambda r: _edit_nb(r, "lesson-solutions.ipynb", lambda cells: cells.remove(
        _cell(cells, "u6m02"))), "needs exactly one solution code cell, has 0"),
    "vacuous verify": (lambda r: _set_solution(r, verify='assert True\nassert str(5) == "5"\n'),
                       "no non-vacuous verify assert str(...) == '101'"),
    "mismatched literal": (lambda r: _set_solution(r, verify='assert str(bin(6)[2:]) == "110"\n'),
                           "no non-vacuous verify assert str(...) == '101'"),
    "copied literal": (lambda r: _set_solution(
        r, verify='result = "101"\nassert str(result) == "101"\n'),
        "no non-vacuous verify assert str(...) == '101'"),
    "literal compared": (lambda r: _set_solution(r, verify='assert str("101") == "101"\n'),
                         "no non-vacuous verify assert str(...) == '101'"),
    "no-exec verify": (lambda r: _set_solution(r, tags=["verify", "no-exec"]),
                       "no executed 'verify' cell"),
    "error-demo verify": (lambda r: _set_solution(r, tags=["verify", "error-demo"]),
                          "no executed 'verify' cell"),
    "no authored format": (lambda r: _set_format(r, None),
                           "an answer Try-it authors its answer_format on its try-it cell"),
    "an alias": (lambda r: _set_format(r, {"case": "sensitive", "hint": "a number",
                                           "aliases": {"0b101": "101"}}),
                 "answer_format takes no aliases"),
    "a revealing hint": (lambda r: _set_format(r, {"case": "sensitive", "hint": "like 101"}),
                         "its answer_format hint gives the answer"),
}


@pytest.mark.parametrize("name", sorted(BREAKS))
def test_each_answer_try_it_break_fails_cases_check(book, tmp_path, name):
    root = _copy(book, tmp_path)
    breaker, needle = BREAKS[name]
    breaker(root)
    found = cases_findings(root, BOOK, UNIT)
    assert any(needle in f for f in found), found


@pytest.mark.parametrize("name", ["an alias", "a revealing hint", "copied literal",
                                  "no authored format"])
def test_the_export_refuses_a_broken_answer_try_it(book, tmp_path, name):
    root = _copy(book, tmp_path)
    breaker, needle = BREAKS[name]
    breaker(root)
    with pytest.raises(ValueError, match=re.escape(needle)):
        export_item(root, BOOK, _tryit(root, ANSWER_ID))


def test_a_program_try_it_with_the_short_answer_line_fails(book, tmp_path):
    root = _copy(book, tmp_path)

    def edit(cells):
        index = cells.index(_cell(cells, "u6l06"))
        cells[index] = nbformat.v4.new_markdown_cell(stdin_book.ANSWER_LINE, id="u6l06")
    _edit_nb(root, "lesson.ipynb", edit)
    found = cases_findings(root, BOOK, UNIT)
    assert any(f"Try-it {ECHO_ID}: a cases Try-it needs a code starter" in f for f in found), found


def _item(fmt: dict):
    return SimpleNamespace(key="k", heading_cell=SimpleNamespace(metadata={"answer_format": fmt}))


@pytest.mark.parametrize(("hint", "passes"), [("one letter", True), ("like A or B", False),
                                              ("a letter", False), ("A", False),
                                              ("capital letters", True)])
def test_a_hint_may_describe_the_notation_but_not_hold_the_answer(hint, passes):
    """Answer `A`, case-insensitive: the hint's normalised tokens may not hold `a` as a token."""
    found = answers.tryit_answer_format_findings(_item({"case": "insensitive", "hint": hint}), "A")
    assert (found == []) is passes, found


def test_a_multi_token_answer_must_appear_as_a_run_of_hint_tokens():
    fmt = {"case": "sensitive", "hint": "two numbers, such as 3 then 4"}
    assert answers.tryit_answer_format_findings(_item(fmt), "3 4") == []
    assert answers.tryit_answer_format_findings(_item(fmt), "3 then 4") != []


def test_an_answer_try_it_exports_its_authored_format_and_no_answer(book):
    item = _exported(book.bundle, ANSWER)
    check = item["check"]
    assert check["kind"] == "answer" and check["answer_format"] == stdin_book.ANSWER_FORMAT
    assert check["hash"] == answers.format_hash(ANSWER, "101", stdin_book.ANSWER_FORMAT)
    assert item["starter"] == "" and "cases" not in item
    panel = next(block for block in _document(book.bundle)["lesson"]["blocks"]
                 if block["key"] == f"{ANSWER}#panel")
    assert panel["code"] == "" and stdin_book.ANSWER_LINE not in json.dumps(panel)
    # No answer text, reasoning or verify code anywhere in the bundle (hashes aside).
    for path in sorted(book.bundle.rglob("*")):
        if path.is_file():
            text = re.sub(r"sha256:[0-9a-f]{64}", "", path.read_text(errors="replace"))
            assert not re.search(r"\b101\b", text), path
            assert stdin_book.ANSWER_REASONING not in text and "bits.append" not in text, path


def test_a_verify_cells_concepts_are_not_credited(book):
    repo = _tryit(book.root, ANSWER_ID)
    assert repo.tryit.task_sources() == []
    assert repo.concepts == ["print"]  # the verify cell's `for` loop and names are not credited
    assert _exported(book.bundle, ANSWER)["concepts"] == ["print"]
    assert _is_verify_cell(Path("lesson-solutions.ipynb"), ["verify"], True)
    assert not _is_verify_cell(Path("lesson-solutions.ipynb"), ["verify"], False)


def test_an_answer_try_its_solution_group_is_its_heading_and_verify_cell(book):
    item = _tryit(book.root, ANSWER_ID)
    assert answers.answer_line(item) == "101"
    assert answers.tryit_kind(item, book.root, BOOK) == ("answer", "declared `check: answer` in "
                                                                   "cases.yaml")


# --- completeness ---------------------------------------------------------------------------------


def test_try_its_complete_fails_with_one_try_it_missing(book, tmp_path):
    root = _copy(book, tmp_path)
    books = root / "books.yaml"
    books.write_text(books.read_text() + "  try_its_complete: true\n")
    assert cases_findings(root, BOOK, UNIT) == []

    def drop_lesson(cells):
        for cell_id in (ECHO_ID, "u6l06"):
            cells.remove(_cell(cells, cell_id))

    def drop_solution(cells):
        for cell_id in ("u6m03", "u6m04"):
            cells.remove(_cell(cells, cell_id))
    _edit_nb(root, "lesson.ipynb", drop_lesson)
    _edit_nb(root, "lesson-solutions.ipynb", drop_solution)
    _edit_cases(root, lambda d: d["try-its"].pop(ECHO_ID))
    found = cases_findings(root, BOOK, UNIT)
    assert found == [f"FAIL: {UNIT}: the book flag try_its_complete is set but introduced concept "
                     "variable has no Try-it"], found
