"""In-class Try-its, Phase A (design 015 D4; plan tryit-001 A.1-A.7): the notebook form, the one
enumerator, `cases.yaml` `try-its:`, the cases-check and teaching-check rules, the
`lesson-solutions.ipynb` policy and the notebook checks.

The fixture book `tb` (`build`) has three units, each one Try-it form:

- `unit-01-start` (the first unit): a `print` expected-output Try-it and a `comment` self-check
  Try-it in `## Lesson 1` (Unit 1's Lesson-1 exception), and an `input` stdin Try-it whose
  solution cell is tagged `stdin-case`;
- `unit-02-choices`: two given-values Try-its, one per introduced concept, with
  `try-its-complete: true`;
- `unit-03-turtle`: a turtle Try-it whose solution is `assets/solutions_tryit_u03t1.py`, run
  through the stub and observed with `turtle_segments()`.

Every rule test breaks the clean fixture in one place and expects that rule's `FAIL:`.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import nbformat
import pytest
import yaml
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

from tools.cases import parse_cases
from tools.export import answers
from tools.notebooks import (
    exec_lessons_findings,
    exec_solutions_findings,
    hygiene_findings,
    lesson_outputs_findings,
    solutions_structure_findings,
)
from tools.teaching import teaching_findings
from tools.tryits import lesson_tryits, notebook_tryits, starter_ids, unit_tryits

BOOK = "tb"
U1, U2, U3 = "unit-01-start", "unit-02-choices", "unit-03-turtle"
NAMES = ["Sam", "Ada", "Lin", "Bo", "Kai", "Mo", "Zoe", "Ivy", "Raj", "Eli"]
TEMPS = [30, 10, 26, 25, 0, 40, 100, -5, 24, 50]
CONCEPTS = ["run-program", "print", "string-literal", "comment", "variable", "input",
            "if-statement", "comparison", "elif-else", "for-loop", "turtle-drawing",
            "turtle-basics", "import-statement", "f-string", "boolean", "type-conversion"]


def md(cell_id, source, tags=(), **metadata):
    cell = new_markdown_cell(source, id=cell_id)
    if tags:
        cell.metadata["tags"] = list(tags)
    cell.metadata.update(metadata)
    return cell


def code(cell_id, source, tags=()):
    cell = new_code_cell(source, id=cell_id)
    if tags:
        cell.metadata["tags"] = list(tags)
    return cell


def tryit(cell_id, title, body):
    return md(cell_id, f"#### Try it: {title}\n\n{body}", tags=["try-it"])


def heading(cell_id, title, tryit_id):
    return md(cell_id, f"#### Try it: {title}", tryit=tryit_id)


def write_nb(path: Path, cells) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    notebook = new_notebook(cells=cells)
    notebook.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3",
                                       "language": "python"}
    nbformat.write(notebook, path)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# --- unit 1: expected-output, self-check, stdin ----------------------------------------------------

U1_LESSON = [
    md("u1l00", "# Start\n\nA hook that opens the unit."),
    md("u1l01", "### You will learn\n\n- print\n- ask for input"),
    md("u1l02", "## Lesson 1: Printing"),
    md("u1l03", "### Printing\n\n`print` shows text.", teaches=["print"]),
    code("u1l04", "print('Hi')"),
    tryit("u01t1", "Say hello", "Print exactly `Hello, world!`."),
    code("u1l06", "# Print the greeting.\n"),
    md("u1l07", "### Comments\n\nA `#` line is a note.", teaches=["comment"]),
    code("u1l08", "# a note\nprint('Hi')"),
    tryit("u01t3", "A comment", "Write a comment above this line:\n\n```python\nprint('Hi')\n```"),
    code("u1l10", "print('Hi')\n"),
    md("u1l11", "### Strings\n\nText in quotes.", teaches=["string-literal"]),
    code("u1l12", "print('a string')"),
    md("u1l13", "## Lesson 2: Names"),
    md("u1l14", "### Variables\n\nA name for a value.", teaches=["variable"]),
    code("u1l15", "name = 'Ada'\nprint(name)"),
    md("u1l16", "### Asking\n\n`input()` reads a line.", teaches=["input"]),
    code("u1l17", "name = input('Name? ')\nprint(name)", tags=["no-exec"]),
    tryit("u01t2", "Echo", "Read a name, print `Hello`, then the name.\n\nFor `Sam` it prints "
          "`Hello` then `Sam`."),
    code("u1l19", "name = input()\n\n# Print Hello, then the name.\n", tags=["no-exec"]),
]
U1_SOLUTIONS = [
    md("u1s00", "# Lesson solutions"),
    heading("u1s01", "Say hello", "u01t1"), code("u1s02", "print('Hello, world!')\n"),
    heading("u1s03", "A comment", "u01t3"), code("u1s04", "# Say hi\nprint('Hi')\n"),
    heading("u1s05", "Echo", "u01t2"),
    code("u1s06", "name = input()\nprint('Hello')\nprint(name)\n", tags=["stdin-case"]),
]
U1_CASES = {
    "complete": False, "exercises": {},
    "try-its": {
        "u01t1": {"concept": "print", "check": "expected-output"},
        "u01t3": {"concept": "comment", "check": "self-check"},
        "u01t2": {"concept": "input", "stdin": True, "cases": [[n] for n in NAMES]},
    },
}

# --- unit 2: given-values, complete ----------------------------------------------------------------

HOT = "temp = 30\nif temp > 25:\n    print('hot')\nassert temp == 30\n"
HOT_OR_MILD = ("temp = 30\nif temp > 25:\n    print('hot')\nelse:\n    print('mild')\n"
               "assert temp == 30\n")
U2_LESSON = [
    md("u2l00", "# Choices\n\nA hook that opens the unit."),
    md("u2l01", "### You will learn\n\n- choose with `if`"),
    md("u2l02", "## Lesson 1: Choosing"),
    md("u2l03", "### Choosing with `if`\n\nAn `if` runs its block when the test is true.",
       teaches=["if-statement"]),
    code("u2l04", "x = 1\nif x > 0:\n    print('positive')"),
    tryit("u02t1", "Hot day", "Print `hot` when `temp` is above 25.\n\nFor `temp = 30` it prints "
          "`hot`."),
    code("u2l06", "temp = 30\n\n# Print hot when temp is above 25.\n"),
    md("u2l07", "### Otherwise, with `else`\n\nAn `else` runs when the test is false.",
       teaches=["elif-else"]),
    code("u2l08", "x = 0\nif x > 0:\n    print('positive')\nelse:\n    print('not positive')"),
    tryit("u02t2", "Hot or mild", "Print `hot` above 25, else `mild`.\n\nFor `temp = 30` it "
          "prints `hot`."),
    code("u2l10", "temp = 30\n\n# Print hot or mild.\n"),
    md("u2l11", "## Lesson 2: More choices"),
    md("u2l12", "### Recap\n\nWe chose."),
]
U2_SOLUTIONS = [
    md("u2s00", "# Lesson solutions"),
    heading("u2s01", "Hot day", "u02t1"), code("u2s02", HOT),
    heading("u2s03", "Hot or mild", "u02t2"), code("u2s04", HOT_OR_MILD),
]
U2_CASES = {
    "complete": False, "exercises": {}, "try-its-complete": True,
    "try-its": {
        "u02t1": {"concept": "if-statement", "given": ["temp"],
                  "cases": [{"temp": t} for t in TEMPS]},
        "u02t2": {"concept": "elif-else", "given": ["temp"],
                  "cases": [{"temp": t} for t in TEMPS]},
    },
}

# --- unit 3: turtle --------------------------------------------------------------------------------

SQUARE_ASSET = ("side = 50\ngap = 20\n\nimport turtle\n\nturtle.penup()\nturtle.forward(gap)\n"
                "turtle.pendown()\nfor _ in range(4):\n    turtle.forward(side)\n"
                "    turtle.left(90)\nturtle.done()\n")
STUB_CELL = ("from runpy import run_path\nimport sys\nfrom tools import fake_turtle\n\n"
             "fake_turtle.reset()\nsys.modules[\"turtle\"] = fake_turtle\n"
             "run_path(\"assets/solutions_tryit_u03t1.py\")\ntrace = fake_turtle.state()\n\n"
             "assert trace[\"moves\"] == 5\n")
U3_LESSON = [
    md("u3l00", "# Turtle\n\nA hook that opens the unit."),
    md("u3l01", "### You will learn\n\n- lift the pen"),
    md("u3l02", "## Lesson 1: The pen"),
    md("u3l03", "### Pen up and down\n\n`penup()` lifts the pen.", teaches=["turtle-drawing"]),
    code("u3l04", "import turtle\nturtle.penup()\nturtle.forward(20)\nturtle.pendown()\n"
         "turtle.forward(50)\nturtle.done()", tags=["no-exec"]),
    tryit("u03t1", "Gap then square", "Given `side` and `gap`, move `gap` with the pen up, then "
          "draw a square of side `side`."),
    code("u3l06", "side = 50\ngap = 20\n\nimport turtle\n\n# Lift the pen, move gap, then draw "
         "the square.\n", tags=["no-exec"]),
]
U3_SOLUTIONS = [
    md("u3s00", "# Lesson solutions"),
    heading("u3s01", "Gap then square", "u03t1"), code("u3s02", STUB_CELL),
]
U3_CASES = {
    "complete": False, "exercises": {},
    "try-its": {
        "u03t1": {"concept": "turtle-drawing", "given": ["side", "gap"],
                  "observe": "turtle_segments()",
                  "cases": [{"side": s, "gap": g} for s, g in
                            [(50, 20), (10, 5), (30, 0), (40, 10), (60, 15), (70, 25), (20, 30),
                             (80, 1), (90, 2), (100, 3)]]},
    },
}

UNITS = {
    U1: (U1_LESSON, U1_SOLUTIONS, U1_CASES,
         {"introduces": ["print", "comment", "string-literal", "variable", "input"],
          "requires": [], "practices": []}),
    U2: (U2_LESSON, U2_SOLUTIONS, U2_CASES,
         {"introduces": ["if-statement", "elif-else"],
          "requires": ["print", "variable", "comparison"], "practices": []}),
    U3: (U3_LESSON, U3_SOLUTIONS, U3_CASES,
         {"introduces": ["turtle-drawing"],
          "requires": ["print", "variable", "for-loop", "import-statement", "turtle-basics"],
          "practices": []}),
}


def unit_dir(root: Path, unit: str) -> Path:
    return root / BOOK / "units" / unit


def git_add(root: Path) -> None:
    if not (root / ".git").exists():
        subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)


def build(root: Path, flags=("test_cases", "teaching_markers")) -> Path:
    book = root / BOOK
    write(root / "books.yaml", yaml.safe_dump({"books_version": 2, "books": [
        {"id": BOOK, "number": 1, "root": BOOK, "title": "T", "subtitle": "t", "depends_on": [],
         **{flag: True for flag in flags}}]}))
    write(book / "curriculum" / "concepts.yaml", yaml.safe_dump({"concepts_version": 1, "concepts": [
        {"id": c, "name": c, "category": "x"} for c in CONCEPTS]}))
    write(book / "curriculum" / "coverage-map.yaml", yaml.safe_dump({"map_version": 1, "entries": [
        {"id": unit, "kind": "unit", **manifest} for unit, (*_rest, manifest) in UNITS.items()]}))
    for unit, (lesson, solutions, cases, manifest) in UNITS.items():
        entry = unit_dir(root, unit)
        write(entry / "manifest.yaml", yaml.safe_dump({"id": unit, "kind": "unit",
                                                       "concepts": manifest}))
        write_nb(entry / "lesson.ipynb", [nbformat.from_dict(c) for c in lesson])
        write_nb(entry / "lesson-solutions.ipynb", [nbformat.from_dict(c) for c in solutions])
        write_nb(entry / "exercises.ipynb", [md(f"{unit[5:7]}e0", "# Exercises")])
        write_nb(entry / "solutions.ipynb", [md(f"{unit[5:7]}s0", "# Solutions")])
        write(entry / "cases.yaml", yaml.safe_dump(cases, sort_keys=False))
    write(unit_dir(root, U3) / "assets" / "solutions_tryit_u03t1.py", SQUARE_ASSET)
    for part in ("checkpoints", "projects"):
        (book / part).mkdir(exist_ok=True)
    git_add(root)
    answers.clear_caches()
    return root


@pytest.fixture
def root(tmp_path):
    return build(tmp_path / "root")


def edit_nb(root: Path, unit: str, name: str, edit) -> None:
    path = unit_dir(root, unit) / name
    notebook = nbformat.read(path, as_version=4)
    edit(notebook.cells)
    nbformat.write(notebook, path)
    git_add(root)
    answers.clear_caches()


def edit_cases(root: Path, unit: str, edit) -> None:
    path = unit_dir(root, unit) / "cases.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    edit(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    answers.clear_caches()


def cell(cells, cell_id):
    return next(c for c in cells if c.get("id") == cell_id)


def fails(findings):
    return [f for f in findings if f.startswith("FAIL:")]


def cases_fails(root, unit):
    from tools.cases import cases_findings

    return fails(cases_findings(root, BOOK, unit))


def teaching_fails(root, unit):
    return fails(teaching_findings(root, BOOK, unit))


def tryit_structure(root, unit):
    return [f for f in fails(solutions_structure_findings(root, BOOK, unit))
            if "Try-it" in f or "lesson-solutions" in f or "Try it" in f]


# --- the clean fixture --------------------------------------------------------------------------


@pytest.mark.parametrize("unit", [U1, U2, U3])
def test_the_clean_fixture_passes_cases_check(root, unit):
    assert cases_fails(root, unit) == []


def test_the_clean_fixture_passes_teaching_structure_and_hygiene(root):
    assert teaching_fails(root, None) == []
    for unit in UNITS:
        assert tryit_structure(root, unit) == []
    assert fails(hygiene_findings(root, BOOK)) == []


# --- A.1 the notebook form ------------------------------------------------------------------------


def test_lesson_form_finds_tryits_and_their_starters(root):
    cells = nbformat.read(unit_dir(root, U1) / "lesson.ipynb", as_version=4).cells
    found, findings = lesson_tryits(cells)
    assert findings == []
    assert [(t.id, t.title, t.starter.get("id")) for t in found] == [
        ("u01t1", "Say hello", "u1l06"), ("u01t3", "A comment", "u1l10"),
        ("u01t2", "Echo", "u1l19")]
    assert starter_ids(nbformat.read(unit_dir(root, U1) / "lesson.ipynb", as_version=4)) == {
        "u1l06", "u1l10", "u1l19"}


@pytest.mark.parametrize("edit, needle", [
    (lambda cells: cells.pop(6), "is not followed by its starter code cell"),
    (lambda cells: cells.insert(7, code("extra", "x = 1")), "more than one starter code cell"),
    (lambda cells: cell(cells, "u01t1").update(source="Try this: say hello"),
     "a Try-it begins `#### Try it: <title>`"),
    (lambda cells: cell(cells, "u01t1").metadata.update(tags=[]),
     "a `#### Try it:` heading without the `try-it` tag"),
])
def test_lesson_form_findings(root, edit, needle):
    edit_nb(root, U1, "lesson.ipynb", edit)
    assert any(needle in f for f in cases_fails(root, U1)), cases_fails(root, U1)
    assert any(needle in f for f in tryit_structure(root, U1)), tryit_structure(root, U1)


def test_a_starter_with_outputs_or_a_count_fails_hygiene(root):
    def edit(cells):
        starter = cell(cells, "u2l06")
        starter.outputs = [nbformat.v4.new_output("stream", name="stdout", text="x\n")]
        starter.execution_count = 3
    edit_nb(root, U2, "lesson.ipynb", edit)
    found = fails(hygiene_findings(root, BOOK, U2))
    assert any("starter cell u2l06 has outputs" in f for f in found), found
    assert any("starter cell u2l06 is executed" in f for f in found), found


def test_a_starter_never_runs_in_exec_lessons_or_lesson_outputs(root):
    """A starter rebinding a later demo's name would break that demo if it ran."""
    def edit(cells):
        cell(cells, "u2l06").source = "x = 'oops'\ntemp = 30\n"
        cell(cells, "u2l08").source = "assert x == 1\nprint(x)"
    # u2l04 binds x = 1; the starter (dropped) would rebind it.
    edit_nb(root, U2, "lesson.ipynb", edit)
    assert exec_lessons_findings(root, BOOK, U2) == []
    assert lesson_outputs_findings(root, BOOK, U2) in ([], ["SKIP (plan 086)"])


# --- A.2 the enumerator: one-to-one ---------------------------------------------------------------


def test_the_enumerator_matches_every_place(root):
    tryits, findings = unit_tryits(root, BOOK, unit_dir(root, U3))
    assert findings == []
    [only] = tryits
    assert (only.id, only.concept, only.check, only.form) == ("u03t1", "turtle-drawing", "cases",
                                                              "given-values")
    assert only.asset == unit_dir(root, U3) / "assets" / "solutions_tryit_u03t1.py"
    assert only.item(BOOK).key == f"{BOOK}/{U3}/lesson/u03t1"
    assert [where for where, _text in only.task_sources()] == [
        "starter u3l06", "assets/solutions_tryit_u03t1.py"]


@pytest.mark.parametrize("edit_solutions, edit_yaml, needle", [
    (lambda cells: cells.__delitem__(slice(1, 3)), None, "Try-it u01t1 has no solution in"),
    (None, lambda data: data["try-its"].pop("u01t1"), "Try-it u01t1 has no `try-its:` entry"),
    (None, lambda data: data["try-its"].update(ghost={"concept": "print",
                                                      "check": "expected-output"}),
     "`try-its:` entry ghost has no `try-it` cell in the lesson"),
    (lambda cells: cells.extend([heading("dup", "Say hello", "u01t1"), code("dupc", "print(1)")]),
     None, "has Try-it u01t1 2 times"),
    (lambda cells: cells.extend([heading("orph", "Lost", "lost"), code("orphc", "print(1)")]),
     None, "Try-it lost has no `try-it` cell in the lesson"),
])
def test_the_enumerator_fails_missing_duplicate_and_orphan_ids(root, edit_solutions, edit_yaml,
                                                                needle):
    if edit_solutions:
        edit_nb(root, U1, "lesson-solutions.ipynb", edit_solutions)
    if edit_yaml:
        edit_cases(root, U1, edit_yaml)
    _tryits, findings = unit_tryits(root, BOOK, unit_dir(root, U1))
    assert any(needle in f for f in findings), findings
    assert any(needle in f for f in cases_fails(root, U1))


# --- A.3 cases.yaml try-its: and the check contract ------------------------------------------------


def test_try_its_parse_with_their_forms():
    parsed, findings = parse_cases(U1_CASES | {"try-its-complete": True}, "u01/cases.yaml")
    assert findings == []
    assert parsed.try_its_complete is True
    assert parsed.try_its["u01t1"].check == "expected-output"
    assert parsed.try_its["u01t1"].entry is None
    assert parsed.try_its["u01t3"].check == "self-check"
    stdin = parsed.try_its["u01t2"]
    assert (stdin.concept, stdin.check, stdin.entry.form) == ("input", "cases", "stdin")


@pytest.mark.parametrize("entry, needle", [
    ({"check": "expected-output"}, "needs `concept:`"),
    ({"concept": "if-statement", "check": "self-check"}, "only D4's single-check concepts"),
    ({"concept": "print", "check": "check-self"}, "`check` is one of expected-output, self-check"),
    ({"concept": "print", "check": "self-check"}, "a print Try-it is checked by expected-output"),
    ({"concept": "comment", "check": "self-check", "cases": []}, "takes no other keys"),
    ({"concept": "if-statement", "given": ["t"], "cases": [{"t": 1}]}, "has 1 cases"),
    ("text", "a Try-it entry must be a mapping"),
])
def test_try_it_entry_shape_findings(entry, needle):
    data = {"complete": False, "exercises": {}, "try-its": {"t1": entry}}
    findings = parse_cases(data, "u/cases.yaml")[1]
    assert any(needle in f for f in findings), findings


def test_try_its_complete_must_be_a_bool_and_keys_cell_ids():
    data = {"complete": False, "exercises": {}, "try-its": {"bad id": {"concept": "print",
                                                                       "check": "expected-output"}},
            "try-its-complete": "yes"}
    findings = parse_cases(data, "u/cases.yaml")[1]
    assert any("is not a cell id" in f for f in findings)
    assert any("`try-its-complete` must be true or false" in f for f in findings)


def test_a_case_backed_try_it_runs_d3_rules(root):
    """Rule 3 (a given never read) and rule 5 (coverage) on a Try-it."""
    edit_nb(root, U2, "lesson-solutions.ipynb",
            lambda cells: cell(cells, "u2s02").update(source="temp = 30\nprint('hot')\n"
                                                             "assert temp == 30\n"))
    found = cases_fails(root, U2)
    assert any("u02t1: rule 3: the task never reads the given(s) temp" in f for f in found), found
    edit_cases(root, U2, lambda d: d["try-its"]["u02t1"].update(
        cases=[{"temp": t} for t in (30, 31, 32, 33, 34, 35, 36, 37, 38, 39)]))
    edit_nb(root, U2, "lesson-solutions.ipynb",
            lambda cells: cell(cells, "u2s02").update(source=HOT_OR_MILD))
    found = cases_fails(root, U2)
    assert any("u02t1: rule 5" in f for f in found), found


def test_an_expected_output_try_it_needs_a_printing_solution(root):
    edit_nb(root, U1, "lesson-solutions.ipynb",
            lambda cells: cell(cells, "u1s02").update(source="x = 1\n"))
    assert any("u01t1: an expected-output Try-it's solution must print a stable output" in f
               for f in cases_fails(root, U1))


# --- A.4 placement, closure, Lesson-1 exception, exact stdin (teaching-check) -----------------------


def _move(cells, tryit_id, before_id):
    """Move a Try-it and its starter to just before `before_id`."""
    index = next(i for i, c in enumerate(cells) if c.get("id") == tryit_id)
    pair = cells[index:index + 2]
    del cells[index:index + 2]
    target = next(i for i, c in enumerate(cells) if c.get("id") == before_id)
    cells[target:target] = pair


@pytest.mark.parametrize("before, why", [
    ("u2l03", "before its marker"),
    ("u2l11", "after the next marker"),
])
def test_placement_fails_outside_the_marker_band(root, before, why):
    edit_nb(root, U2, "lesson.ipynb", lambda cells: _move(cells, "u02t1", before))
    found = teaching_fails(root, U2)
    assert any("Try-it u02t1 (if-statement) must sit after its teaches marker" in f
               for f in found), (why, found)


def test_placement_ends_at_the_lesson_band_and_recap(root):
    def edit(cells):
        _move(cells, "u02t2", "u2l11")
        cells.insert(next(i for i, c in enumerate(cells) if c.get("id") == "u02t2"),
                     md("recap", "### Recap\n\nWe chose."))
    edit_nb(root, U2, "lesson.ipynb", edit)
    assert any("Try-it u02t2 (elif-else) must sit after" in f for f in teaching_fails(root, U2))


def test_a_try_it_of_a_concept_without_a_marker_fails(root):
    edit_cases(root, U2, lambda d: d["try-its"]["u02t1"].update(concept="comparison"))
    assert any("Try-it u02t1 declares concept comparison, which no single teaches marker" in f
               for f in teaching_fails(root, U2))


def test_closure_fails_on_a_later_concept_in_the_solution(root):
    """u02t1 sits before `elif-else`'s marker, so its solution may not use `else`."""
    edit_nb(root, U2, "lesson-solutions.ipynb",
            lambda cells: cell(cells, "u2s02").update(source=HOT_OR_MILD))
    found = teaching_fails(root, U2)
    assert any("Try-it u02t1: its lesson-solutions.ipynb cell u2s02 uses elif-else" in f
               for f in found), found


def test_closure_fails_on_a_later_concept_in_the_starter(root):
    edit_nb(root, U2, "lesson.ipynb", lambda cells: cell(cells, "u2l06").update(
        source="temp = 30\nif temp > 25:\n    pass\nelse:\n    pass\n"))
    assert any("Try-it u02t1: its starter u2l06 uses elif-else" in f
               for f in teaching_fails(root, U2))


def test_closure_scans_the_turtle_asset_not_the_stub_cell(root):
    """The stub cell imports `runpy` and `sys` (harness); the asset is the task source."""
    assert teaching_fails(root, U3) == []
    asset = unit_dir(root, U3) / "assets" / "solutions_tryit_u03t1.py"
    asset.write_text(SQUARE_ASSET + "print(f'{side}')\n", encoding="utf-8")
    found = teaching_fails(root, U3)
    assert any("Try-it u03t1: its assets/solutions_tryit_u03t1.py uses f-string" in f
               for f in found), found


def test_manual_only_concepts_are_exempt(root):
    """`boolean` and `type-conversion` are MANUAL_ONLY: detection finds them in this solution, and
    neither is taught anywhere in the book, yet the automated closure check does not fail it
    (their closure is the reviewers' duty)."""
    from tools.concept_scan import MANUAL_ONLY

    assert {"boolean", "type-conversion"} <= MANUAL_ONLY
    edit_nb(root, U2, "lesson-solutions.ipynb", lambda cells: cell(cells, "u2s02").update(
        source="temp = 30\nwarm = True\nif temp > int('25'):\n    print('hot')\n"
               "assert warm\n"))
    assert teaching_fails(root, U2) == []
    # The same solution with a detected, non-exempt later concept fails (the check is live).
    edit_nb(root, U2, "lesson-solutions.ipynb", lambda cells: cell(cells, "u2s02").update(
        source="temp = 30\nif temp > int('25'):\n    print(f'{temp}')\nassert temp\n"))
    assert any("uses f-string" in f for f in teaching_fails(root, U2))


def test_the_lesson_one_exception_is_narrow(root):
    """u01t1 (print, Lesson 1 of the first unit) uses string literals before `string-literal`'s
    marker: allowed. The same Try-it in a later unit is not."""
    assert teaching_fails(root, U1) == []
    # Without the exception: give the book another first unit, so unit 1 is no longer first.
    path = root / BOOK / "curriculum" / "coverage-map.yaml"
    data = yaml.safe_load(path.read_text())
    data["entries"].insert(0, {"id": "unit-00-zero", "kind": "unit", "introduces": []})
    path.write_text(yaml.safe_dump(data))
    found = teaching_fails(root, U1)
    assert any("Try-it u01t1: its lesson-solutions.ipynb cell u1s02 uses string-literal" in f
               for f in found), found


def test_the_lesson_one_exception_covers_only_its_concepts(root):
    """A Try-it of another concept in Lesson 1 gets no exception."""
    def lesson(cells):
        cell(cells, "u1l03").metadata["teaches"] = ["print", "variable"]
        cell(cells, "u1l14").metadata.pop("teaches")
    edit_nb(root, U1, "lesson.ipynb", lesson)
    edit_cases(root, U1, lambda d: d["try-its"].update(
        u01t1={"concept": "variable", "given": ["word"],
               "cases": [{"word": w} for w in NAMES]}))
    edit_nb(root, U1, "lesson.ipynb", lambda cells: cell(cells, "u1l06").update(
        source="word = 'Sam'\n\n# Print the word.\n"))
    edit_nb(root, U1, "lesson-solutions.ipynb", lambda cells: cell(cells, "u1s02").update(
        source="word = 'Sam'\nprint(word)\nassert word == 'Sam'\n"))
    found = teaching_fails(root, U1)
    assert any("Try-it u01t1: its starter u1l06 uses string-literal" in f for f in found), found


COUNTER = "i = 0\nwhile i < 3:\n    i = i + 1\n"


def _loop_counter_fixture(root: Path, marker_cell: str, solution_head: str) -> None:
    """Register `loop-counter`, `while-loop` and `accumulator`; open the first two at
    `marker_cell` of unit 2 (with `if-statement` at u2l03, `elif-else` at u2l07); and prefix
    u02t1's solution with `solution_head`. `accumulator` is never taught."""
    path = root / BOOK / "curriculum" / "concepts.yaml"
    data = yaml.safe_load(path.read_text())
    data["concepts"] += [{"id": c, "name": c, "category": "x"}
                         for c in ("loop-counter", "while-loop", "accumulator")]
    path.write_text(yaml.safe_dump(data))
    manifest = unit_dir(root, U2) / "manifest.yaml"
    data = yaml.safe_load(manifest.read_text())
    data["concepts"]["introduces"] += ["loop-counter", "while-loop"]
    manifest.write_text(yaml.safe_dump(data))

    def lesson(cells):
        teaches = cell(cells, marker_cell).metadata["teaches"]
        teaches += ["loop-counter", "while-loop"]
    edit_nb(root, U2, "lesson.ipynb", lesson)
    edit_nb(root, U2, "lesson-solutions.ipynb", lambda cells: cell(cells, "u2s02").update(
        source=solution_head + HOT))


def test_an_exact_counter_after_the_loop_counter_marker_is_not_accumulator(root):
    """Plan tryit-002 Phase 0: `i = i + 1` is the K2 exact counter, so where `loop-counter` is
    already taught it does not count as `accumulator` in Try-it closure."""
    _loop_counter_fixture(root, "u2l03", COUNTER)
    assert teaching_fails(root, U2) == []


@pytest.mark.parametrize("head", [
    "i = 0\nwhile i < 3:\n    i += 1\n",
    "total = 0\nx = 2\ntotal = total + x\n",
    COUNTER + "total = 0\nx = 2\ntotal = total + x\n",
], ids=["augmented", "accumulator", "counter-and-accumulator"])
def test_other_read_modify_writes_stay_accumulator(root, head):
    """Only exact counters are exempt, and only when every read-modify-write is one."""
    _loop_counter_fixture(root, "u2l03", head)
    found = teaching_fails(root, U2)
    assert any("Try-it u02t1: its lesson-solutions.ipynb cell u2s02 uses accumulator" in f
               for f in found), found


def test_an_exact_counter_before_the_loop_counter_marker_is_accumulator(root):
    """Before `loop-counter`'s marker the exact counter gets no exemption."""
    _loop_counter_fixture(root, "u2l07", "i = 0\ni = i + 1\n")
    found = teaching_fails(root, U2)
    assert any("Try-it u02t1: its lesson-solutions.ipynb cell u2s02 uses accumulator" in f
               for f in found), found


INIT_ONLY = "class Box:\n    def __init__(self, size):\n        self.size = size\n\n"
WITH_METHOD = ("class Box:\n    def __init__(self, size):\n        self.size = size\n\n"
               "    def double(self):\n        return self.size * 2\n\n")


def _class_fixture(root: Path, solution_cell: str, solution_head: str) -> None:
    """Register `class-def`, `init-method`, `attributes` and `methods`; open the first three at
    unit 2's u2l03 marker (with `if-statement`: u02t1's band, the "Lesson 1" of the classes) and
    `methods` at u2l07 (with `elif-else`: u02t2's band); prefix `solution_cell` with
    `solution_head`."""
    path = root / BOOK / "curriculum" / "concepts.yaml"
    data = yaml.safe_load(path.read_text())
    data["concepts"] += [{"id": c, "name": c, "category": "x"}
                         for c in ("class-def", "init-method", "attributes", "methods")]
    path.write_text(yaml.safe_dump(data))
    manifest = unit_dir(root, U2) / "manifest.yaml"
    data = yaml.safe_load(manifest.read_text())
    data["concepts"]["introduces"] += ["class-def", "init-method", "attributes", "methods"]
    manifest.write_text(yaml.safe_dump(data))

    def lesson(cells):
        cell(cells, "u2l03").metadata["teaches"] += ["class-def", "init-method", "attributes"]
        cell(cells, "u2l07").metadata["teaches"] += ["methods"]
    edit_nb(root, U2, "lesson.ipynb", lesson)
    body = HOT if solution_cell == "u2s02" else HOT_OR_MILD
    edit_nb(root, U2, "lesson-solutions.ipynb", lambda cells: cell(cells, solution_cell).update(
        source=solution_head + body))


def test_an_init_only_class_before_the_methods_marker_is_not_methods(root):
    """Plan tryit-004 Phase 0: an `__init__`-only class in the band where `init-method` is
    taught but `methods` is not does not count as `methods` in Try-it closure."""
    _class_fixture(root, "u2s02", INIT_ONLY)
    assert teaching_fails(root, U2) == []


@pytest.mark.parametrize("head", [
    WITH_METHOD,
    (INIT_ONLY + "class Bag:\n    def __init__(self, n):\n        self.n = n\n\n"
     "    def empty(self):\n        return self.n == 0\n\n"),
    ("class Box:\n    def __init__(self, size):\n        self.size = size\n\n"
     "    class Lid:\n        def open(self):\n            return True\n\n"),
    "class Box:\n    @staticmethod\n    def __init__(size):\n        pass\n\n",
], ids=["second-method", "two-classes", "nested-class-method", "decorated-init"])
def test_any_other_method_before_the_methods_marker_is_methods(root, head):
    """A class with any method but an undecorated `__init__`, in any class body of the source,
    is still `methods` before its marker."""
    _class_fixture(root, "u2s02", head)
    found = teaching_fails(root, U2)
    assert any("Try-it u02t1: its lesson-solutions.ipynb cell u2s02 uses methods" in f
               for f in found), found


def test_a_second_method_after_the_methods_marker_passes(root):
    _class_fixture(root, "u2s04", WITH_METHOD)
    assert teaching_fails(root, U2) == []


def test_stdin_is_exact_an_input_try_it_needs_the_stdin_form(root):
    edit_cases(root, U1, lambda d: d["try-its"]["u01t2"].update(concept="variable"))
    found = teaching_fails(root, U1)
    assert any("Try-it u01t2: a Try-it uses the stdin form if and only if its concept is input"
               in f for f in found), found
    assert any("Try-it u01t2: its starter u1l19 reads input(), but its concept is variable" in f
               for f in found), found


def test_stdin_is_exact_no_other_try_it_reads_input(root):
    edit_nb(root, U2, "lesson-solutions.ipynb", lambda cells: cell(cells, "u2s02").update(
        source="temp = 30\nif temp > 25:\n    print(input())\nassert temp == 30\n"))
    found = teaching_fails(root, U2)
    assert any("Try-it u02t1: its lesson-solutions.ipynb cell u2s02 reads input(), but its "
               "concept is if-statement" in f for f in found), found


def test_stdin_in_an_asset_is_caught(root):
    asset = unit_dir(root, U3) / "assets" / "solutions_tryit_u03t1.py"
    asset.write_text(SQUARE_ASSET.replace("gap = 20", "gap = int(input())"), encoding="utf-8")
    assert any("its assets/solutions_tryit_u03t1.py reads input()" in f
               for f in teaching_fails(root, U3))


def test_a_comment_naming_input_is_not_a_read(root):
    edit_nb(root, U2, "lesson.ipynb", lambda cells: cell(cells, "u2l06").update(
        source="temp = 30\n\n# No input() here: temp is given.\n"))
    assert teaching_fails(root, U2) == []


def test_try_it_cells_earn_no_teaching_credit(root):
    """Detection first finding `elif-else` in a Try-it cell does not move its section: the
    cross-check skips Try-it cells, so no warning names the Try-it's cells."""
    edit_nb(root, U2, "lesson.ipynb", lambda cells: cell(cells, "u2l06").update(
        source="temp = 30\n# if temp > 25: ... else: ...\n"))
    findings = teaching_findings(root, BOOK, U2)
    assert not any("u2l06" in f or "u02t1" in f for f in findings), findings


def test_try_its_need_the_teaching_markers_flag(tmp_path):
    root = build(tmp_path / "r", flags=("test_cases",))
    assert any("Try-its need the 'teaching_markers' book flag" in f
               for f in teaching_findings(root, BOOK, U2))


def test_try_its_need_the_test_cases_flag(tmp_path):
    root = build(tmp_path / "r", flags=("teaching_markers",))
    assert cases_fails(root, U2) == [
        f"FAIL: {U2}: cases.yaml needs the 'test_cases' book flag"]
    (unit_dir(root, U2) / "cases.yaml").unlink()
    assert cases_fails(root, U2) == [f"FAIL: {U2}: Try-its need the 'test_cases' book flag"]


# --- A.4 the starter rules (cases-check) --------------------------------------------------------------


def test_a_broken_starter_fails(root):
    edit_nb(root, U2, "lesson.ipynb", lambda cells: cell(cells, "u2l06").update(
        source="temp = 30\nprint(undefined_name)\n"))
    assert any("Try-it u02t1: the starter does not run clean" in f
               for f in cases_fails(root, U2))


def test_an_unparsable_no_exec_starter_fails(root):
    edit_nb(root, U3, "lesson.ipynb", lambda cells: cell(cells, "u3l06").update(
        source="side = 50\ngap = 20\nimport turtle\nturtle.forward(side\n"))
    assert any("Try-it u03t1: the starter does not parse" in f for f in cases_fails(root, U3))


def test_an_error_demo_starter_is_exempt_from_parse_and_run(root):
    def edit(cells):
        starter = cell(cells, "u2l06")
        starter.source = "temp = 30\nif temp > 25\n    print('hot')\n"
        starter.metadata["tags"] = ["error-demo"]
    edit_nb(root, U2, "lesson.ipynb", edit)
    found = cases_fails(root, U2)
    assert not any("does not parse" in f or "does not run clean" in f for f in found), found


def test_a_case_backed_starter_holding_the_solution_fails(root):
    edit_nb(root, U2, "lesson.ipynb", lambda cells: cell(cells, "u2l06").update(
        source="temp = 30\nif temp > 25:\n    print('hot')\n"))
    assert any("Try-it u02t1: the starter passes every case: it holds the solution" in f
               for f in cases_fails(root, U2))


def test_a_turtle_starter_holding_the_solution_fails(root):
    edit_nb(root, U3, "lesson.ipynb", lambda cells: cell(cells, "u3l06").update(
        source=SQUARE_ASSET))
    assert any("Try-it u03t1: the starter passes every case" in f for f in cases_fails(root, U3))


def test_a_stdin_starter_holding_the_solution_fails(root):
    edit_nb(root, U1, "lesson.ipynb", lambda cells: cell(cells, "u1l19").update(
        source="name = input()\nprint('Hello')\nprint(name)\n"))
    assert any("Try-it u01t2: the starter passes every case" in f for f in cases_fails(root, U1))


def test_an_expected_output_starter_holding_the_solution_fails(root):
    edit_nb(root, U1, "lesson.ipynb", lambda cells: cell(cells, "u1l06").update(
        source="print('Hello, world!')\n"))
    assert any("Try-it u01t1: the starter prints the solution's output" in f
               for f in cases_fails(root, U1))


def test_a_self_check_starter_with_a_solution_line_fails(root):
    edit_nb(root, U1, "lesson.ipynb", lambda cells: cell(cells, "u1l10").update(
        source="print('Hi')\nprint('extra')\n"))
    assert any("Try-it u01t3: a self-check starter holds only comments and the statement's lines"
               in f for f in cases_fails(root, U1))


# --- A.4 staged completeness ------------------------------------------------------------------------


def test_try_its_complete_needs_every_introduced_concept(root):
    edit_nb(root, U2, "lesson.ipynb", lambda cells: cells.__delitem__(slice(9, 11)))
    edit_nb(root, U2, "lesson-solutions.ipynb", lambda cells: cells.__delitem__(slice(3, 5)))
    edit_cases(root, U2, lambda d: d["try-its"].pop("u02t2"))
    found = cases_fails(root, U2)
    assert found == [(f"FAIL: {U2}: try-its-complete: true but introduced concept elif-else has "
                      "no Try-it")], found
    edit_cases(root, U2, lambda d: d.update({"try-its-complete": False}))
    assert cases_fails(root, U2) == []


def _flag_try_its_complete(root: Path) -> None:
    path = root / "books.yaml"
    data = yaml.safe_load(path.read_text())
    data["books"][0]["try_its_complete"] = True
    path.write_text(yaml.safe_dump(data))
    answers.clear_caches()


def _drop_u02t2(root: Path) -> None:
    edit_nb(root, U2, "lesson.ipynb", lambda cells: cells.__delitem__(slice(9, 11)))
    edit_nb(root, U2, "lesson-solutions.ipynb", lambda cells: cells.__delitem__(slice(3, 5)))
    edit_cases(root, U2, lambda d: (d["try-its"].pop("u02t2"),
                                    d.update({"try-its-complete": False})))


def _add_bare_unit(root: Path, unit: str, introduces: list[str]) -> Path:
    """A unit with a lesson and exercises but no cases.yaml and no Try-it material."""
    entry = unit_dir(root, unit)
    write(entry / "manifest.yaml", yaml.safe_dump({"id": unit, "kind": "unit", "concepts": {
        "introduces": introduces, "requires": [], "practices": []}}))
    write_nb(entry / "lesson.ipynb", [md(f"{unit[5:7]}l0", "# Bare\n\nA hook.")])
    write_nb(entry / "exercises.ipynb", [md(f"{unit[5:7]}e0", "# Exercises")])
    write_nb(entry / "solutions.ipynb", [md(f"{unit[5:7]}s0", "# Solutions")])
    git_add(root)
    answers.clear_caches()
    return entry


def test_the_book_flag_overrides_a_units_try_its_complete_false(root):
    """Plan tryit-004 Phase 0.3: in a `try_its_complete` book a concept without a Try-it fails
    even where the unit says `try-its-complete: false`."""
    _drop_u02t2(root)
    assert cases_fails(root, U2) == []
    _flag_try_its_complete(root)
    found = cases_fails(root, U2)
    assert found == [(f"FAIL: {U2}: the book flag try_its_complete is set but introduced concept "
                      "elif-else has no Try-it")], found


def test_the_book_flag_reaches_a_unit_with_no_cases_and_no_try_its(root):
    unit = "unit-04-bare"
    _add_bare_unit(root, unit, ["for-loop"])
    assert cases_fails(root, unit) == []
    _flag_try_its_complete(root)
    found = cases_fails(root, unit)
    assert found == [(f"FAIL: {unit}: the book flag try_its_complete is set but introduced "
                      "concept for-loop has no Try-it")], found


def test_the_book_flag_reports_a_malformed_cases_yaml(root):
    unit = "unit-04-bare"
    entry = _add_bare_unit(root, unit, [])
    write(entry / "cases.yaml", "exercises: [unclosed\n")
    _flag_try_its_complete(root)
    found = cases_fails(root, unit)
    assert any("not valid YAML" in f for f in found), found


def test_the_book_flag_adds_no_cases_yaml_rule(root):
    """A unit introducing nothing needs no cases.yaml under the flag."""
    unit = "unit-04-bare"
    _add_bare_unit(root, unit, [])
    _flag_try_its_complete(root)
    assert cases_fails(root, unit) == []


# --- A.5 the lesson-solutions.ipynb policy -------------------------------------------------------


def test_the_assert_floor(root):
    edit_nb(root, U2, "lesson-solutions.ipynb", lambda cells: cell(cells, "u2s02").update(
        source="temp = 30\nif temp > 25:\n    print('hot')\n"))
    assert any("Try-it u02t1: a case-backed Try-it's solution needs a top-level non-vacuous assert"
               in f for f in tryit_structure(root, U2))


def test_a_self_check_solution_has_no_asserts(root):
    edit_nb(root, U1, "lesson-solutions.ipynb", lambda cells: cell(cells, "u1s04").update(
        source="# Say hi\nprint('Hi')\nassert 1 + 1 == 2 or print\n"))
    assert any("Try-it u01t3: a self-check Try-it's solution has no asserts" in f
               for f in tryit_structure(root, U1))


def test_the_stdin_case_exemption_needs_the_stdin_form(root):
    edit_cases(root, U1, lambda d: d["try-its"].update(
        u01t2={"concept": "input", "given": ["name"], "cases": [{"name": n} for n in NAMES]}))
    found = tryit_structure(root, U1)
    assert any("Try-it u01t2: `stdin-case` needs the stdin form" in f for f in found), found
    assert any("Try-it u01t2: the solution calls input()" in f for f in found), found


def test_an_untagged_input_solution_fails(root):
    edit_nb(root, U1, "lesson-solutions.ipynb",
            lambda cells: cell(cells, "u1s06").metadata.update(tags=[]))
    assert any("Try-it u01t2: the solution calls input()" in f for f in tryit_structure(root, U1))


def test_the_structure_mirrors_the_lesson(root):
    def reorder(cells):
        cells[1:3], cells[3:5] = cells[3:5], cells[1:3]
    edit_nb(root, U1, "lesson-solutions.ipynb", reorder)
    assert any("are not in the lesson's order" in f for f in tryit_structure(root, U1))


def test_the_structure_mirrors_titles_and_needs_one_solution_cell(root):
    def edit(cells):
        cell(cells, "u1s01").source = "#### Try it: Say goodbye"
        cells.insert(3, code("more", "print(2)"))
    edit_nb(root, U1, "lesson-solutions.ipynb", edit)
    found = tryit_structure(root, U1)
    assert any("titles it 'Say goodbye', the lesson 'Say hello'" in f for f in found), found
    assert any("Try-it u01t1: needs exactly one solution code cell, has 2" in f for f in found)


def test_a_turtle_asset_must_exist_and_be_run(root):
    (unit_dir(root, U3) / "assets" / "solutions_tryit_u03t1.py").rename(
        unit_dir(root, U3) / "assets" / "solutions_tryit_other.py")
    found = tryit_structure(root, U3)
    assert any("Try-it u03t1: missing assets/solutions_tryit_u03t1.py" in f for f in found), found
    assert any("assets/solutions_tryit_other.py is no Try-it's solution" in f for f in found)


ORPHAN_NEEDLES = {
    "id": "lesson-solutions.ipynb Try-it ghost has no `try-it` cell in the lesson",
    "heading": "a `#### Try it:` heading without `tryit:` metadata",
    "asset": "assets/solutions_tryit_ghost2.py is no Try-it's solution",
}


def _add_orphans(entry: Path, kind: str) -> None:
    """One orphan of `kind` in the unit: a `tryit:` id with no lesson Try-it, a `#### Try it:`
    heading without `tryit:` metadata, or a Try-it asset no lesson Try-it runs."""
    path = entry / "lesson-solutions.ipynb"
    notebook = (nbformat.read(path, as_version=4) if path.is_file()
                else new_notebook(cells=[md("ls0", "# Lesson solutions")]))
    if kind == "id":
        notebook.cells += [heading("gh0", "Ghost", "ghost"), code("gh1", "print(1)\n")]
    elif kind == "heading":
        notebook.cells += [md("gh0", "#### Try it: Ghost")]
    else:
        write(entry / "assets" / "solutions_tryit_ghost2.py", "print(2)\n")
    write_nb(path, notebook.cells)


@pytest.mark.parametrize("kind", sorted(ORPHAN_NEEDLES))
@pytest.mark.parametrize("lesson", ["with Try-its", "without Try-its", "absent"])
def test_structure_check_fails_orphan_try_it_material_without_the_flag(tmp_path, kind, lesson):
    """structure-check enumerates any Try-it material in every book: an orphan `tryit:` id, a
    `#### Try it:` heading without `tryit:` metadata, or an orphan `assets/solutions_tryit_*.py`
    fails it even in a book without `test_cases` (no cases-check runs there) and whatever the
    unit's lesson holds."""
    root = build(tmp_path / "r", flags=("teaching_markers",))
    entry = unit_dir(root, U2)
    if lesson == "without Try-its":
        write_nb(entry / "lesson.ipynb", [md("u2l00", "# Choices\n\nA hook.")])
        (entry / "lesson-solutions.ipynb").unlink()
    elif lesson == "absent":
        (entry / "lesson.ipynb").unlink()
        (entry / "lesson-solutions.ipynb").unlink()
    _add_orphans(entry, kind)
    found = tryit_structure(root, U2)
    assert any(ORPHAN_NEEDLES[kind] in f for f in found), found


def test_structure_check_passes_the_clean_fixture_without_the_flag(tmp_path):
    root = build(tmp_path / "r", flags=("teaching_markers",))
    assert [tryit_structure(root, unit) for unit in (U1, U2, U3)] == [[], [], []]


def test_exec_solutions_runs_lesson_solutions_without_stdin_cases(root):
    """The `stdin-case` cell would raise on `input()`; exec-solutions drops it and runs the rest."""
    assert [f for f in exec_solutions_findings(root, BOOK, U1)
            if "lesson-solutions" in f] == []
    edit_nb(root, U1, "lesson-solutions.ipynb", lambda cells: cell(cells, "u1s02").update(
        source="print('Hello, world!')\nassert False, 'boom'\n"))
    assert any("lesson-solutions.ipynb execution failed" in f
               for f in exec_solutions_findings(root, BOOK, U1))


def test_the_asset_reference_check_covers_lesson_solutions(root):
    from tools.notebooks import _assets_reference_findings

    edit_nb(root, U3, "lesson-solutions.ipynb", lambda cells: cell(cells, "u3s02").update(
        source=STUB_CELL.replace("solutions_tryit_u03t1.py", "solutions_tryit_nope.py")))
    names = ("lesson.ipynb", "exercises.ipynb", "solutions.ipynb", "lesson-solutions.ipynb")
    assert any("references missing assets/solutions_tryit_nope.py" in f
               for f in _assets_reference_findings(unit_dir(root, U3), names))
    import inspect

    from tools import notebooks
    assert '"lesson-solutions.ipynb"' in inspect.getsource(notebooks.layout_findings)


def test_notebook_tryits_needs_no_cases_yaml(root):
    (unit_dir(root, U2) / "cases.yaml").unlink()
    tryits, findings = notebook_tryits(unit_dir(root, U2))
    assert findings == [] and [t.id for t in tryits] == ["u02t1", "u02t2"]
    assert any("Try-it u02t1 has no `try-its:` entry" in f for f in cases_fails(root, U2))
