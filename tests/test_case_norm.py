"""`runner/py/case_norm.py`, the case module both runtimes use (plan cases-001 Phase A).

It is loaded here the way the exporter loads it: with `importlib`, under a unique module name.
The real notebooks are exercised too: the five debug starters that do not parse split line by
line, and all 21 unit-3 solutions survive `replace_given` + `strip_top_level_asserts` unchanged
in behaviour on their own worked samples.
"""

from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import json
import random
import re
import sys
from pathlib import Path

import pytest

from tools.export.normalise import case_hash

ROOT = Path(__file__).resolve().parents[1]
RUNNER_PY = ROOT / "runner" / "py"
UNITS = ROOT / "python-concepts" / "units"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cn = _load("py4kids_case_norm_test", RUNNER_PY / "case_norm.py")
runner_turtle = _load("py4kids_fake_turtle_test", RUNNER_PY / "fake_turtle.py")
CaseError = cn.CaseError


# --- notebook helpers --------------------------------------------------------------------------


def _code_cells(path: Path) -> dict[int, list[str]]:
    """Each `## Exercise N`'s code cells (non-empty), in order."""
    cells: dict[int, list[str]] = {}
    current = None
    for cell in json.loads(path.read_text(encoding="utf-8"))["cells"]:
        source = "".join(cell["source"])
        if cell["cell_type"] == "markdown":
            match = re.match(r"## Exercise (\d+)", source)
            if match:
                current = int(match.group(1))
                cells[current] = []
        elif current is not None and source.strip():
            cells[current].append(source)
    return cells


def _starter(unit: str, n: int) -> str:
    return _code_cells(UNITS / unit / "exercises.ipynb")[n][0]


def _solution(unit: str, n: int) -> str:
    return _code_cells(UNITS / unit / "solutions.ipynb")[n][0]


def _run(source: str, namespace: dict | None = None) -> str:
    """Run `source` in a fresh namespace and return its stdout."""
    out = io.StringIO()
    ns = {"__name__": "__main__"} if namespace is None else namespace
    with contextlib.redirect_stdout(out):
        exec(compile(source, "<case>", "exec"), ns)  # noqa: S102 - running reference code
    return out.getvalue()


def _leading_givens(starter: str) -> list[str]:
    """The starter's leading run of `name = <literal>` lines (what an author would declare)."""
    names = []
    for line in starter.split("\n"):
        match = re.match(r"(\w+)\s*=(?!=)\s*(.+)$", line)
        if not match:
            break
        try:
            ast.literal_eval(match.group(2))
        except (ValueError, SyntaxError):
            break
        names.append(match.group(1))
    return names


# --- split_given and given_values --------------------------------------------------------------


def test_split_given_simple():
    block, body = cn.split_given("score = 95\n\n# Print the medal.\n", ["score"])
    assert block == "score = 95\n"
    assert body == "# Print the medal.\n"


def test_split_given_several_names_with_comments_and_multiline_literals():
    starter = ("# Given values\nwidth = 8  # metres\n\npoints = [\n    (1, -2),\n    (0, 1),\n]\n"
               "name = 'Ann'\nprint(width)\n")
    block, body = cn.split_given(starter, ["width", "points", "name"])
    assert block == "# Given values\nwidth = 8  # metres\n\npoints = [\n    (1, -2),\n    (0, 1),\n]\nname = 'Ann'\n"
    assert body == "print(width)\n"
    assert cn.given_values(starter, ["width", "points", "name"]) == {
        "width": 8, "points": [(1, -2), (0, 1)], "name": "Ann"}


def test_split_given_without_names_keeps_the_source():
    assert cn.split_given("print('hi')\n", []) == ("", "print('hi')\n")
    assert cn.given_values("print('hi')\n", []) == {}


@pytest.mark.parametrize("starter, names", [
    ("total = 0\nscore = 95\n", ["score"]),           # not the next leading assignment
    ("score = 95\ntotal = 0\n", ["total", "score"]),   # wrong order
    ("score = int('95')\n", ["score"]),                # not a literal
    ("score == 95\n", ["score"]),                      # a comparison, not an assignment
    ("score = 95\n", ["score", "bonus"]),              # runs out of lines
    ("score = [1,\n", ["score"]),                      # never parses
    ("score = bonus = 95\n", ["score"]),               # not a single target
])
def test_split_given_rejects(starter, names):
    with pytest.raises(CaseError):
        cn.split_given(starter, names)


@pytest.mark.parametrize("unit, n, names, values", [
    ("unit-01-output-and-variables", 6, [], {}),
    ("unit-01-output-and-variables", 20, ["activity_name", "room_name"],
     {"activity_name": "Puzzle Lab", "room_name": "Room B"}),
    ("unit-03-decisions", 6, ["score"], {"score": 90}),
    ("unit-04-loops-and-counting", 22, ["n"], {"n": 3}),
    ("unit-04-loops-and-counting", 23, ["total", "n"], {"total": 0, "n": 1}),
])
def test_the_five_unparsable_debug_starters_split(unit, n, names, values):
    starter = _starter(unit, n)
    with pytest.raises(SyntaxError):
        ast.parse(starter)
    block, body = cn.split_given(starter, names)
    ast.parse(block)  # the Given block itself always parses
    assert cn.given_values(starter, names) == values
    assert body.strip() and body in starter
    assert starter.startswith(block) or not names
    with pytest.raises(SyntaxError):
        ast.parse(body)  # the broken part is the student's to repair
    if not names:
        with pytest.raises(CaseError):
            cn.split_given(starter, ["anything"])


# --- replace_given -----------------------------------------------------------------------------

MEDALS = ('score = 95\nif score >= 90:\n    line = "Gold"\nelif score >= 80:\n    line = "Silver"\n'
          'else:\n    line = "Bronze"\nprint(line)\nassert line == "Gold"\n')


def test_replace_given_sets_the_case_values_and_keeps_the_rest():
    out = cn.replace_given(MEDALS, ["score"], {"score": 85})
    assert out.split("\n")[0] == "score = 85"
    assert out.split("\n")[1:] == MEDALS.split("\n")[1:]


def test_replace_given_keeps_accumulators_and_line_numbers():
    source = "last = [\n    1,\n    2,\n]\namount = 3\ntotal = 0\ntotal = total + amount\nprint(total, last)\n"
    out = cn.replace_given(source, ["last", "amount"], {"last": [-1, (2, 3)], "amount": 7})
    assert out.count("\n") == source.count("\n")
    assert out.split("\n")[:6] == ["last = [-1, (2, 3)]", "", "", "", "amount = 7", "total = 0"]
    assert _run(out) == "7 [-1, (2, 3)]\n"


@pytest.mark.parametrize("names, values", [
    (["score"], {"score": 85, "bonus": 1}),   # an undeclared value
    (["score"], {}),                          # a missing value
    (["score"], {"score": object()}),         # no literal form
    (["score"], {"score": float("nan")}),     # nan has no literal form
    (["line"], {"line": "x"}),                # not the first statement
])
def test_replace_given_rejects(names, values):
    with pytest.raises(CaseError):
        cn.replace_given(MEDALS, names, values)


def test_replace_given_rejects_order_shared_lines_and_bad_solutions():
    with pytest.raises(CaseError):
        cn.replace_given("a = 1\nb = 2\n", ["b", "a"], {"a": 1, "b": 2})
    with pytest.raises(CaseError):
        cn.replace_given("a = 1; b = 2\n", ["a"], {"a": 5})
    with pytest.raises(CaseError):
        cn.replace_given("a = 1\nif a = 1:\n    pass\n", ["a"], {"a": 5})
    with pytest.raises(CaseError):
        cn.replace_given("a = f(1)\n", ["a"], {"a": 5})


@pytest.mark.parametrize("value", [-7, 2.5, "it's \"quoted\"\n", True, None, (1,), [[1, 2], {"k": (3,)}],
                                   {3, 1}, b"x"])
def test_replace_given_round_trips_literal_values(value):
    out = cn.replace_given("v = 0\nprint(repr(v))\n", ["v"], {"v": value})
    assert _run(out) == repr(value) + "\n"


# --- strip_top_level_asserts and definitions_only ----------------------------------------------


def test_strip_top_level_asserts_exact_spans():
    source = ('x = 1\nassert x == 1\nassert (\n    x > 0\n)\nif x:\n    assert x\ny = 2; assert y == 2\n'
              's = "é"; assert s == "é"  # note\nprint(x, y)\n')
    out = cn.strip_top_level_asserts(source)
    assert out.count("\n") == source.count("\n")
    lines = out.split("\n")
    assert lines[1:5] == ["", "", "", ""]
    assert lines[6] == "    assert x"  # only top-level asserts are removed
    assert lines[7] == "y = 2; pass"
    assert lines[8] == 's = "é"; pass  # note'
    assert _run(out) == "1 2\n"
    assert cn.strip_top_level_asserts("assert False\n") == "\n"


def test_strip_top_level_asserts_removes_the_sample_check_wherever_it_sits():
    source = 'state = "red"\nline = "Stop"\nassert line == "Stop"\nprint(line)\n'
    out = cn.replace_given(source, ["state"], {"state": "green"})
    assert _run(cn.strip_top_level_asserts(out)) == "Stop\n"
    with pytest.raises(AssertionError):
        _run(source.replace('line = "Stop"', 'line = "Go"'))


def test_definitions_only():
    source = ("import math\nfrom random import choice\nRATE = 2.5\nNAMES = ['a', 'b']\n"
              "count: int = 0\nfirst, second = 1, 2\n\n@staticmethod\ndef area(w, h):\n"
              "    return w * h\n\nclass Box:\n    def size(self):\n        return 3\n\n"
              "print(area(2, 3))\nresult = area(4, 5)\nassert result == 20\nfor i in range(2):\n"
              "    print(i)\n")
    out = cn.definitions_only(source)
    assert out.count("\n") == source.count("\n")
    tree = ast.parse(out)
    assert [type(s).__name__ for s in tree.body] == [
        "Import", "ImportFrom", "Assign", "Assign", "AnnAssign", "Assign", "FunctionDef",
        "ClassDef"]
    assert "print" not in out and "result" not in out and "assert" not in out
    ns: dict = {}
    _run(out, ns)
    assert ns["area"].__func__.__code__.co_firstlineno == 8  # line numbers (and decorators) kept
    assert cn.definitions_only("print(1); x = 2") == "pass; x = 2"


# --- canonical ---------------------------------------------------------------------------------


@pytest.mark.parametrize("value, text", [
    (None, "None"), (True, "True"), (5, "5"), ("Gold", "'Gold'"), (b"a", "b'a'"),
    (0.1 + 0.2, "0.3"), (1 / 3, "0.333333333"), (2.0, "2.0"), (-0.0, "-0.0"),
    (1e20, "1e+20"), (123456789.123, "123456789.0"), (float("inf"), "inf"),
    (complex(1 / 3, 2), "(0.333333333+2j)"),
    ([0.1 + 0.2, (1 / 3,)], "[0.3, (0.333333333,)]"), ((), "()"), ((1,), "(1,)"),
    ({"b": 1, "a": 0.1 + 0.2}, "{'a': 0.3, 'b': 1}"), (set(), "set()"), ({3, 1, 2}, "{1, 2, 3}"),
    (frozenset(), "frozenset()"), (frozenset({"b", "a"}), "frozenset({'a', 'b'})"),
    ([], "[]"), ({}, "{}"),
])
def test_canonical_values(value, text):
    assert cn.canonical(value) == text


def test_canonical_mixed_type_keys_never_raise_and_ignore_insertion_order():
    one = {1: "a", "1": "b", None: 0, (1, 2): [3], 2.5: True}
    two = dict(reversed(list(one.items())))
    assert cn.canonical(one) == cn.canonical(two)
    assert cn.canonical(one) == "{'1': 'b', (1, 2): [3], 1: 'a', 2.5: True, None: 0}"
    assert cn.canonical({1, "1", None}) == "{'1', 1, None}"


def test_canonical_self_reference():
    loop: list = [1]
    loop.append(loop)
    assert cn.canonical(loop) == "[1, [...]]"


class _Plain:
    pass


class _Point:
    def __init__(self, x):
        self.x = x

    def __repr__(self):
        return f"Point({self.x})"


def test_canonical_default_repr_raises():
    with pytest.raises(CaseError):
        cn.canonical(_Plain())
    with pytest.raises(CaseError):
        cn.canonical([1, {"k": _Plain()}])
    with pytest.raises(CaseError):
        cn.canonical(len.__call__)  # a repr with a memory address
    with pytest.raises(CaseError):
        cn.canonical(lambda: 0)
    assert cn.canonical([_Point(1)]) == "[Point(1)]"
    assert cn.canonical(range(3)) == "range(0, 3)"


# --- the case namespace ------------------------------------------------------------------------


def test_input_override_reads_lines_without_a_prompt_then_eof():
    ns = {"input": cn.input_override(["Sam", "12"])}
    out = _run("name = input('Name? ')\nage = int(input('Age? '))\nprint(name, age + 1)\n"
               "try:\n    input('more? ')\nexcept EOFError as error:\n    print('EOF:', error)\n", ns)
    assert out == "Sam 13\nEOF: EOF when reading a line\n"
    assert cn.input_override([])  # an empty case reads nothing


@pytest.mark.parametrize("lines", [[5], ["a\nb"], ["a\r"]])
def test_input_override_rejects_non_lines(lines):
    with pytest.raises(CaseError):
        cn.input_override(lines)


def test_turtle_binding_reads_the_recorder_and_reset_clears_it():
    binding = cn.turtle_binding(runner_turtle)
    assert set(binding) == {"turtle_segments"}
    runner_turtle.reset()
    runner_turtle.forward(100)
    runner_turtle.left(90)
    runner_turtle.forward(50)
    segments = binding["turtle_segments"]()
    assert segments == runner_turtle.segments() and len(segments) == 2
    assert cn.canonical(segments[0]) == "(0.0, 0.0, 100.0, 0.0, 'black', 1)"
    runner_turtle.reset()  # callers reset before each case: the recorder is module-level
    assert binding["turtle_segments"]() == []


def test_turtle_binding_defaults_to_the_sibling_fake_turtle(monkeypatch):
    monkeypatch.setattr(sys, "path", [str(RUNNER_PY)] + sys.path)
    monkeypatch.delitem(sys.modules, "fake_turtle", raising=False)
    binding = cn.turtle_binding()
    sibling = sys.modules["fake_turtle"]
    assert Path(sibling.__file__).resolve() == (RUNNER_PY / "fake_turtle.py").resolve()
    sibling.reset()
    sibling.forward(10)
    assert len(binding["turtle_segments"]()) == 1
    sibling.reset()


def test_case_seed_and_prelude():
    assert [cn.case_seed(n) for n in (1, 2, 10)] == [1, 2, 10]
    for bad in (0, -1, True, "1", 1.0):
        with pytest.raises(CaseError):
            cn.case_seed(bad)
    prelude = cn.case_prelude(3)
    assert prelude == cn.CASE_PRELUDE.format(seed=3) and prelude.count("\n") == 1
    draws = []
    for _ in range(2):
        ns: dict = {}
        _run(prelude, ns)
        assert set(ns) == {"__builtins__"}  # binds no name in the case namespace
        draws.append(random.random())
    assert draws[0] == draws[1]
    _run(cn.case_prelude(4), {})
    assert random.random() != draws[0]


# --- analysis ----------------------------------------------------------------------------------


@pytest.mark.parametrize("source, expected", [
    ("score = 95\nprint(score)\n", ["score"]),
    ("n = n // 10\nprint(n)\n", []),                       # the right side reads first
    ("n += 1\n", []),
    ("print(score)\nscore = 3\n", []),
    ("if score > 5:\n    score = 3\n", []),
    ("for score in range(3):\n    print(score)\n", ["score"]),
    ("for i in range(score):\n    score = i\n", []),
    ("def show():\n    score = 1\n    print(score)\nshow()\n", []),  # a body is not run here
    ("def score():\n    return 1\n", ["score"]),
    ("def f(x=score):\n    return x\n", []),
    ("best = [score for score in [1, 2]]\n", []),          # a comprehension's own scope
    ("best = [s for s in [score]]\n", []),
    ("import score\n", ["score"]),
    ("if (score := 3) > 2:\n    pass\n", ["score"]),
    ("with open('f') as score:\n    pass\n", ["score"]),
    ("try:\n    pass\nexcept ValueError as score:\n    pass\n", ["score"]),
    ("del score\n", ["score"]),
    ("score: int = 4\n", ["score"]),
    ("score: int\nprint(score)\n", []),
    ("if score = 90:\n    pass\n", []),                    # does not parse: nothing to report
    ("print('no givens used')\n", []),
])
def test_redefines(source, expected):
    assert cn.redefines(source, ["score"]) == expected


def test_redefines_reports_in_declared_order():
    source = "b = 2\nprint(a)\na = 1\nc = c + 1\n"
    assert cn.redefines(source, ["c", "b", "a"]) == ["b"]
    assert cn.redefines("y = 1\nx = 2\n", ["x", "y"]) == ["x", "y"]


@pytest.mark.parametrize("expr, names", [
    ("closest_point(pts, (0, 0)) is pts[1]", ["closest_point", "pts"]),
    ("len(inventory) + total", ["inventory", "total"]),
    ("Rect(3, 4).area()", ["Rect"]),
    ("[x * k for x in xs]", ["k", "xs"]),
    ("{k: v for k, v in pairs.items()}", ["pairs"]),
    ("(lambda a, *rest, b=default: a + b + c)(1)", ["c", "default"]),
    ("turtle_segments()", ["turtle_segments"]),
])
def test_globals_read(expr, names):
    assert cn.globals_read(expr) == names


def test_globals_read_rejects_statements():
    with pytest.raises(CaseError):
        cn.globals_read("x = 1")


def test_globals_bound():
    setup = ("pts = [(1, 2), (0, 1)]\ninventory = {}; add_item(inventory, 'pen')\na, (b, c) = 1, (2, 3)\n"
             "for i in range(2):\n    pass\nimport os.path\ndef f():\n    hidden = 1\n")
    assert cn.globals_bound(setup) == ["a", "b", "c", "f", "i", "inventory", "os", "pts"]


# --- the observation encoding ------------------------------------------------------------------


def test_frame_observation_format():
    assert cn.frame_observation("Gold\nSilver", False, None) == "o1\n11\nGold\nSilver\n0"
    assert cn.frame_observation("", True, "[1, 2]") == "o1\n0\n\n1\n[1, 2]"
    assert cn.frame_observation("🎉", False, None) == "o1\n1\n🎉\n0"  # code points


def test_observed_none_differs_from_no_observation():
    observed_none = cn.frame_observation("", True, cn.canonical(None))
    nothing = cn.frame_observation("", False, None)
    assert observed_none != nothing
    key = "python-concepts/unit-04-loops-and-counting/exercises/u04e22"
    assert case_hash(key, 1, observed_none) != case_hash(key, 1, nothing)


def test_frame_observation_has_no_collisions_through_stdout():
    # Naive `stdout + "\n" + ("1\n" + c | "0")` gives "a\n1\n0" for both of these.
    observed = cn.frame_observation("a", True, "0")
    spelled = cn.frame_observation("a\n1", False, None)
    assert observed != spelled
    # A stdout spelling a whole frame stays distinct from that frame.
    inner = cn.frame_observation("abc", False, None)
    assert cn.frame_observation(inner, False, None) != inner


def test_frame_observation_rejects_inconsistent_arguments():
    with pytest.raises(CaseError):
        cn.frame_observation("", True, None)
    with pytest.raises(CaseError):
        cn.frame_observation("", False, "None")


# --- all 21 unit-3 solutions -------------------------------------------------------------------

UNIT_03 = "unit-03-decisions"
UNIT_03_NUMBERS = sorted(_code_cells(UNITS / UNIT_03 / "solutions.ipynb"))


def test_unit_03_has_21_single_cell_solutions():
    cells = _code_cells(UNITS / UNIT_03 / "solutions.ipynb")
    assert UNIT_03_NUMBERS == list(range(1, 22))
    assert all(len(cells[n]) == 1 for n in UNIT_03_NUMBERS)


@pytest.mark.parametrize("n", UNIT_03_NUMBERS)
def test_unit_03_solution_through_replace_given_and_strip(n):
    starter, solution = _starter(UNIT_03, n), _solution(UNIT_03, n)
    names = _leading_givens(starter)
    assert names, f"exercise {n} has no leading givens"
    values = cn.given_values(starter, names)
    block, _body = cn.split_given(starter, names)
    assert block and starter.startswith(block)
    # Only top-level asserts: none nested in a block.
    tree = ast.parse(solution)
    nested = [node for stmt in tree.body if not isinstance(stmt, ast.Assert)
              for node in ast.walk(stmt) if isinstance(node, ast.Assert)]
    assert not nested
    transformed = cn.strip_top_level_asserts(cn.replace_given(solution, names, values))
    assert transformed.count("\n") == solution.count("\n")
    new_tree = ast.parse(transformed)
    assert not any(isinstance(s, ast.Assert) for s in new_tree.body)
    assert _run(transformed) == _run(solution)
    assert cn.redefines(cn.split_given(solution, names)[1], names) == []
