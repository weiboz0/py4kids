"""The `cases.yaml` loader's shape validation (`tools/cases.py`; plan cases-001 Phase A.2)."""

from __future__ import annotations

import copy

import pytest
import yaml

from tools.cases import MIN_CASES, CaseFile, load_cases, parse_cases, unit_cases

SCORES = [95, 85, 75, 65, 100, 90, 80, 70, 0, 89]


def _given_entry() -> dict:
    return {"given": ["score"], "cases": [{"score": s} for s in SCORES]}


def _expression_entry() -> dict:
    return {"cases": [{"setup": f"pts = [(1, 2), (0, {k})]", "expr": "closest(pts) is pts[1]"}
                      for k in range(9)] + [{"expr": "area(2, 3)"}]}


def _stdin_entry() -> dict:
    return {"stdin": True, "cases": [[f"Name{k}", str(k)] for k in range(MIN_CASES)],
            "observe": "count", "files": {"scores.txt": "3\n5\n", "data/more.txt": ""}}


def _valid() -> dict:
    return {
        "complete": True,
        "exercises": {
            5: _given_entry(),
            12: _expression_entry(),
            30: _stdin_entry(),
            9: {"given": ["n", "label"],
                "cases": [{"n": k, "label": f"L{k}"} for k in range(MIN_CASES)],
                "observe": "turtle_segments()",
                "unreachable": [{"line": "else:", "reason": "n is never negative"}]},
        },
        "try-its": {},
    }


def _findings(data) -> list[str]:
    return parse_cases(data, "u03/cases.yaml")[1]


def test_a_valid_file_parses_with_no_findings():
    parsed, findings = parse_cases(_valid(), "u03/cases.yaml")
    assert findings == []
    assert isinstance(parsed, CaseFile) and parsed.complete is True
    assert sorted(parsed.exercises) == [5, 9, 12, 30]
    assert parsed.exercises[5].form == "given-values" and parsed.exercises[5].given == ["score"]
    assert parsed.exercises[12].form == "expression"
    assert parsed.exercises[30].form == "stdin" and parsed.exercises[30].observe == "count"
    assert parsed.exercises[30].files == {"scores.txt": "3\n5\n", "data/more.txt": ""}
    assert parsed.exercises[9].unreachable == [{"line": "else:", "reason": "n is never negative"}]
    assert all(len(e.cases) == MIN_CASES for e in parsed.exercises.values())
    assert parsed.try_its == {}


def test_load_from_yaml_file_and_missing_file(tmp_path):
    path = tmp_path / "cases.yaml"
    path.write_text(yaml.safe_dump(_valid()), encoding="utf-8")
    parsed, findings = load_cases(path)
    assert findings == [] and parsed is not None and 5 in parsed.exercises
    assert unit_cases(tmp_path)[1] == []
    assert load_cases(tmp_path / "absent.yaml") == (None, [])
    (tmp_path / "bad.yaml").write_text("exercises: [\n", encoding="utf-8")
    parsed, findings = load_cases(tmp_path / "bad.yaml")
    assert parsed is None and "not valid YAML" in findings[0]


def test_yaml_flow_form_from_the_plan_parses():
    text = (
        "complete: false\n"
        "exercises:\n"
        "  2: {given: [start, end], cases: [{start: 3, end: 8}, {start: 0, end: 0},\n"
        "      {start: 1, end: 5}, {start: -2, end: 2}, {start: 5, end: 9}, {start: 10, end: 12},\n"
        "      {start: 2, end: 2}, {start: 7, end: 9}, {start: 4, end: 6}, {start: -5, end: -1}]}\n"
        "try-its: {}\n"
    )
    parsed, findings = parse_cases(yaml.safe_load(text), "u05/cases.yaml")
    assert findings == [] and parsed.complete is False
    assert parsed.exercises[2].cases[0] == {"start": 3, "end": 8}


def _mutate(path: list, value=None, delete: bool = False) -> dict:
    data = copy.deepcopy(_valid())
    target = data
    for key in path[:-1]:
        target = target[key]
    if delete:
        del target[path[-1]]
    else:
        target[path[-1]] = value
    return data


@pytest.mark.parametrize("data, needle", [
    ("just text", "must be a mapping"),
    (_mutate(["complete"], "yes"), "`complete` must be true or false"),
    (_mutate(["complete"], delete=True), "`complete` must be true or false"),
    (_mutate(["extra"], 1), "unknown top-level keys"),
    (_mutate(["exercises"], [1, 2]), "`exercises` must map"),
    (_mutate(["exercises", "five"], _given_entry()), "is not an exercise number"),
    (_mutate(["exercises", 0], _given_entry()), "is not an exercise number"),
    (_mutate(["try-its"], {"t1": {}}), "a Try-it entry needs `concept:`"),
    (_mutate(["try-its"], []), "`try-its` must be a mapping"),
    (_mutate(["exercises", 5], "entry"), "an entry must be a mapping"),
])
def test_top_level_shape_findings(data, needle):
    assert any(needle in f for f in _findings(data)), _findings(data)


def _with_entry(entry: dict) -> dict:
    return _mutate(["exercises", 5], entry)


def _given(**changes) -> dict:
    entry = _given_entry()
    entry.update(changes)
    return entry


@pytest.mark.parametrize("entry, needle", [
    # counts and distinctness
    (_given(cases=[{"score": s} for s in SCORES[:9]]), "has 9 cases, needs 10 to 1000"),
    (_given(cases=[{"score": s} for s in SCORES[:9]] + [{"score": 95}]), "case 10 repeats case 1"),
    (_given(cases="lots"), "`cases` must be a list"),
    ({"given": ["score"]}, "missing `cases`"),
    # given-values
    (_given(given=[]), "`given` must be a non-empty list of names"),
    (_given(given="score"), "`given` must be a non-empty list of names"),
    (_given(given=["not a name"]), "`given` must be a non-empty list of names"),
    (_given(given=["score", "score"]), "`given` repeats a name"),
    (_given(cases=[{"score": s, "bonus": 1} for s in SCORES]), "the entry declares ['score']"),
    (_given(cases=[{} for _ in SCORES]), "the entry declares ['score']"),
    (_given(cases=[95] * 10), "maps each given to a value"),
    (_given(cases=[{"score": float("nan")}] + [{"score": s} for s in SCORES[1:]]),
     "has no Python literal form"),
    (_given(stdin=True), "one form"),
    (_given(setup="x = 1"), "keys not allowed in the given-values form: ['setup']"),
    (_given(observe="x ="), "`observe` is not one Python expression"),
    (_given(observe=""), "`observe` is not one Python expression"),
    (_given(files={"../up.txt": "x"}), "must be a safe relative path"),
    (_given(files={".hidden": "x"}), "must be a safe relative path"),
    (_given(files={"/abs.txt": "x"}), "must be a safe relative path"),
    (_given(files={"a.txt": 3}), "must be a safe relative path"),
    (_given(files=["a.txt"]), "`files` maps a relative path"),
    (_given(unreachable=[{"line": "else:"}]), "each `unreachable` item is {line, reason}"),
    (_given(unreachable=[{"line": "else:", "reason": " "}]), "each `unreachable` item"),
    (_given(unreachable="else:"), "`unreachable` is a list"),
])
def test_given_values_findings(entry, needle):
    findings = _findings(_with_entry(entry))
    assert any(needle in f for f in findings), findings
    assert all(f.startswith("FAIL: u03/cases.yaml exercise 5") for f in findings)


def _expression(**changes) -> dict:
    entry = _expression_entry()
    entry.update(changes)
    return entry


@pytest.mark.parametrize("entry, needle", [
    (_expression(observe="x"), "keys not allowed in the expression form: ['observe']"),
    (_expression(cases=[{"setup": "x = 1"}] + _expression_entry()["cases"][1:]),
     "an expression case is {expr} or {setup, expr}"),
    (_expression(cases=[{"expr": "f(", "setup": "x = 1"}] + _expression_entry()["cases"][1:]),
     "`expr` is not one Python expression"),
    (_expression(cases=[{"expr": "x = 1"}] + _expression_entry()["cases"][1:]),
     "`expr` is not one Python expression"),
    (_expression(cases=[{"expr": "f()", "setup": "if:"}] + _expression_entry()["cases"][1:]),
     "`setup` is not Python code"),
    (_expression(cases=[{"expr": "f()", "given": 1}] + _expression_entry()["cases"][1:]),
     "unknown keys ['given']"),
    (_expression(cases=_expression_entry()["cases"][:9] + [_expression_entry()["cases"][0]]),
     "case 10 repeats case 1"),
])
def test_expression_findings(entry, needle):
    findings = _findings(_mutate(["exercises", 12], entry))
    assert any(needle in f for f in findings), findings


def _stdin(**changes) -> dict:
    entry = _stdin_entry()
    entry.update(changes)
    return entry


@pytest.mark.parametrize("entry, needle", [
    (_stdin(stdin="yes"), "`stdin` must be `true`"),
    (_stdin(stdin=False), "`stdin` must be `true`"),
    (_stdin(cases=[[5]] + _stdin_entry()["cases"][1:]), "a stdin case is a list of one-line strings"),
    (_stdin(cases=[["a\nb"]] + _stdin_entry()["cases"][1:]), "a list of one-line strings"),
    (_stdin(cases=["Sam"] + _stdin_entry()["cases"][1:]), "a list of one-line strings"),
    (_stdin(cases=_stdin_entry()["cases"][:9] + [list(_stdin_entry()["cases"][0])]),
     "case 10 repeats case 1"),
    (_stdin(unexpected=1), "keys not allowed in the stdin form: ['unexpected']"),
])
def test_stdin_findings(entry, needle):
    findings = _findings(_mutate(["exercises", 30], entry))
    assert any(needle in f for f in findings), findings


def test_distinctness_compares_canonical_values():
    # Cases are compared by canonical text: 1 and True are distinct cases, but 1.0 and
    # 1.0000000001 are not (floats round to 9 significant digits).
    entry = _given(cases=[{"score": 1}, {"score": True}] + [{"score": s} for s in SCORES[:8]])
    assert _findings(_with_entry(entry)) == []
    entry = _given(cases=[{"score": 1.0}, {"score": 1.0000000001}]
                   + [{"score": s} for s in SCORES[:8]])
    assert any("case 2 repeats case 1" in f for f in _findings(_with_entry(entry)))


def test_the_stdin_form_allows_an_empty_case_and_no_observe():
    entry = _stdin(cases=[[]] + _stdin_entry()["cases"][1:])
    del entry["observe"]
    assert _findings(_mutate(["exercises", 30], entry)) == []


def test_more_than_ten_cases_parse_and_ten_is_the_minimum():
    """Ten cases is a minimum, not an exact count (plan acsl-cases-002)."""
    eleven = _given(cases=[{"score": s} for s in SCORES + [1]])
    parsed, findings = parse_cases({"complete": True, "exercises": {1: eleven}, "try-its": {}}, "x")
    assert findings == [] and len(parsed.exercises[1].cases) == 11
