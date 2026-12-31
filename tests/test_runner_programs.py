"""Program checks in the runner's harness, under CPython (plan aio-006 Phase A2).

What a program case means is tested with ``case_program`` (tools/aio/tests/test_case_program.py); here,
what ``runner/py/program_runs.py`` adds: streaming, streams, folders, the process between runs, a
timeout or a Stop midway, and what the reply says when nothing was run. What needs the real packages
runs in Pyodide: runner/test/harness-programs.test.ts.
"""

from __future__ import annotations

import contextlib
import inspect
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runner" / "py"))

import harness


@pytest.fixture
def h(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "path", list(sys.path))
    return harness.Harness(str(tmp_path))


def part(index, observe, **fields):
    return {"index": index, "observe": observe, **fields}


def check(h, code, cases, *, given="", files=(), stop_after=None, program=(), **fields):
    """A program check: its reply, and what was handed over as it came."""
    seen = []

    def emit(text):
        seen.append(json.loads(text))
        if len(seen) == stop_after:
            raise KeyboardInterrupt

    reply = h.run({
        "code": code, "stdin": "", "session": "check", "check": {"kind": "cases"}, "files": list(files),
        "cases": cases, "program": {"given": given, **dict(program)}, **fields}, emit)
    return reply, seen


def outs(seen):
    return {item["index"]: item["out"] for item in seen if "out" in item}


def texts(seen):
    return [(item["index"], item["outcome"]["index"], item["outcome"]["status"], item["outcome"]["text"])
            for item in seen if "outcome" in item]


SET = {"target": "n", "expected": "3", "source": "10"}
CASES = [
    {"set": 1, "parts": [part(0, "double"), part(1, "half")]},
    {"set": 2, "replace": [SET], "parts": [part(0, "double"), part(1, "half")]},
]


def test_each_part_is_handed_over_before_its_set(h):
    reply, seen = check(h, "print('n is', n)\ndouble = 2 * n\nhalf = n / 2", CASES, given="n = 3\n")
    assert [sorted(item) for item in seen] == [["index", "outcome"]] * 2 + [["index", "out"]] + [
        ["index", "outcome"]] * 2 + [["index", "out"]]
    assert texts(seen) == [(0, 0, "value", "6"), (0, 1, "value", "1.5"), (1, 0, "value", "20"),
                           (1, 1, "value", "5")]
    assert [outs(seen)[index]["stdout"] for index in (0, 1)] == ["n is 3\n", "n is 10\n"]
    assert [outcome["text"] for outcome in outs(seen)[1]["outcomes"]] == ["20", "5"]
    assert reply["status"] == "ok" and reply["presence"] == [] and "problems" not in reply


def test_a_correct_part_before_an_error_counts(h):
    reply, seen = check(h, "double = 2 * n\nhalf = n / 0", CASES, given="n = 3\n")
    assert [status for _set, _part, status, _text in texts(seen)] == ["value", "not-reached"] * 2
    out = outs(seen)[0]
    assert out["status"] == "error" and out["outcomes"][1]["detail"].endswith(
        "ZeroDivisionError: division by zero (line 2)")
    assert out["stderr"].startswith("Traceback") and 'File "main.py", line 2' in out["stderr"]
    assert "case_program" not in out["stderr"] and "program_runs" not in out["stderr"]
    assert reply["status"] == "ok"


@pytest.mark.parametrize(("code", "stop_after", "parts", "sets"), [
    ("double = 2 * n\nhalf = n / 2", 1, 1, 0),  # while the first set's parts are graded
    ("double = 2 * n\nhalf = n / 2", 4, 3, 1),  # in the second set
    ("if n > 3:\n    raise KeyboardInterrupt\ndouble = 2 * n\nhalf = n / 2", None, 2, 1),  # in a run
    ("double = 2 * n\nclass H:\n    def __float__(self):\n        raise KeyboardInterrupt\nhalf = 1", 2, 2, 0),
])
def test_a_stop_midway_keeps_what_was_handed_over(h, code, stop_after, parts, sets):
    reply, seen = check(h, code, CASES, given="n = 3\n", stop_after=stop_after)
    assert reply["status"] == "interrupted" and "presence" not in reply
    assert (len(texts(seen)), len(outs(seen))) == (parts, sets)
    after, seen = check(h, "double = 2 * n\nhalf = n / 2", CASES, given="n = 3\n")
    assert after["status"] == "ok" and len(texts(seen)) == 4  # the worker can go on


def test_a_function_that_never_ends_is_stopped_in_its_part(h):
    code = "def f(v):\n    if v:\n        raise KeyboardInterrupt\n    return v"
    reply, seen = check(h, code, [{"set": 1, "parts": [part(0, "f(0)"), part(1, "f(1)"), part(2, "f(0)")]}])
    assert reply["status"] == "interrupted" and texts(seen) == [(0, 0, "value", "0")]


def test_an_input_is_found_below_new_lines_and_a_changed_one_runs_nothing(h):
    late = {"set": 2, "replace": [SET], "parts": [part(0, "m")]}
    _reply, seen = check(h, "# mine\nextra = 1\nn = 3\nm = n + extra", [late])
    assert texts(seen) == [(0, 0, "value", "11")]
    for code, kind in (("n = 4\nm = n", "changed-input"), ("n = 3\nn = 3\nm = n", "input-reassigned")):
        reply, seen = check(h, f"print('ran')\n{code}", [late])
        assert seen == [] and reply["status"] == "ok" and "presence" not in reply
        problem, = reply["problems"]
        assert problem["kind"] == kind and problem["name"] == "n" and "`n`" in problem["message"]


def test_a_ban_runs_nothing_and_names_its_line(h):
    forbid = [{"banned": ["for", "math.prod"], "scope": "editor"}]
    reply, seen = check(h, "import math\nx = 0\nfor i in range(3):\n    x += i", [
        {"set": 1, "parts": [part(0, "x")]}], given="for i in 'ab':\n    pass\n", program={"forbid": forbid})
    assert seen == []
    assert reply["problems"] == [{"kind": "forbidden", "name": "for", "line": 3,
                                  "message": "Line 3: this problem does not allow a `for` loop."}]


def test_presence_and_placeholders(h):
    program = {"placeholders": [{"target": "acc", "source": "0"}], "presence": [
        {"name": "x", "kind": "number"}, {"name": "acc", "kind": "number"}, {"name": "x", "kind": "list"}]}
    reply, seen = check(h, "x = 1\nacc = 0", [{"set": 1, "parts": [part(3, "acc"), part(4, "x")]}],
                        program=program)
    assert [outcome[2] for outcome in texts(seen)] == ["not-set", "value"]
    assert [(item["index"], item["status"]) for item in reply["presence"]] == [
        (0, "value"), (1, "not-set"), (2, "error")]


def test_argument_sets_share_one_run_whose_output_is_shown_once(h):
    code = "print('once')\nlabels = [1]\ndef f(v):\n    print('part')\n    return len(labels) + v"
    cases = [{"set": 2, "arguments": [{"target": "labels", "source": "5"}], "parts": [part(0, "f(labels)")]},
             {"set": 3, "arguments": [{"target": "w", "source": "6"}], "setup": "w += 1",
              "parts": [part(0, "f(w)")]}]
    _reply, seen = check(h, code, cases)
    assert texts(seen) == [(0, 0, "value", "6"), (1, 0, "value", "8")]
    assert [outs(seen)[index]["stdout"] for index in (0, 1)] == ["once\n", ""]


def test_every_run_has_its_own_folder_modules_and_process(h):
    code = ("import os, sys, helper\nhelper.x += n\nseen = os.path.exists('note.txt')\n"
            "open('note.txt', 'w').write('x')\nleak = os.environ.get('LEAK', 'none')\nos.environ['LEAK'] = 'yes'\n"
            "x = helper.x\nroot = os.path.exists(os.path.join(os.environ['AIO_BOOK_ROOT'], 'syllabus.md'))\n"
            "here = os.path.basename(os.getcwd())\n")
    files = [{"path": "units/u/practice/helper.py", "data": "x = 1\n", "encoding": "utf-8"}]
    names = ["x", "seen", "leak", "root", "here", "os.path.exists('note.txt')"]
    cases = [{**case, "parts": [part(i, name) for i, name in enumerate(names)]} for case in CASES]
    _reply, seen = check(h, code, cases, given="n = 3\n", files=files, cwd="units/u/practice", packages=[])
    rows = [[text for number, _part, _status, text in texts(seen) if number == index] for index in (0, 1)]
    assert rows == [[x, "False", '"none"', "True", '"practice"', "True"] for x in ("4", "11")]


def test_a_part_of_one_argument_set_leaves_no_mark_on_the_next(h):
    code = "import os, math\ndef f(v):\n    seen = os.environ.get('MARK'), math.pi > 3\n    os.environ['MARK'] = '1'\n    math.pi = 0\n    return [v, *seen]"
    cases = [{"set": n, "arguments": [{"target": "v", "source": str(n)}], "parts": [part(0, "f(v)")]}
             for n in (2, 3, 4)]
    _reply, seen = check(h, code, cases)
    assert [text for *_rest, text in texts(seen)] == [f"mixed[3] [{n}, nan, True]" for n in (2, 3, 4)]


def test_sets_agree_in_order_in_reverse_and_alone(h):
    code = "import random\nx = random.random() + n\ndef f():\n    return random.random()"
    cases = [{"set": n, "replace": [{**SET, "source": str(n)}], "parts": [part(0, "x"), part(1, "f()")]}
             for n in (2, 3, 4)]
    def grade(some):
        return {some[index]["set"]: out["outcomes"] for index, out in outs(check(h, code, some, given="n = 3\n")[1]).items()}
    forward = grade(cases)
    assert grade(cases[::-1]) == forward
    assert {n: grade([case])[n] for n, case in zip((2, 3, 4), cases, strict=True)} == forward


def test_an_authored_case_that_cannot_be_used_is_an_error_and_grades_nothing(h):
    reply, seen = check(h, "x = 1", [{"set": 2, "parts": [part(0, "x")]}])
    assert seen == [] and reply["status"] == "error" and "printed data" in reply["stderr"]


def test_a_python_books_worker_never_loads_the_program_modules():
    script = ("import sys, json\nsys.path.insert(0, 'runner/py')\nimport harness, tempfile\n"
              "h = harness.Harness(tempfile.mkdtemp())\n"
              "h.run({'code': 'x = 1', 'stdin': '', 'session': 's', 'files': [], 'check': {'kind': 'case'}, "
              "'case': {'n': 1, 'observe': 'x'}})\n"
              "print(sorted({'case_program', 'program_runs', 'pickle', 'decimal'} & set(sys.modules)))\n")
    done = subprocess.run([sys.executable, "-c", script], cwd=ROOT, capture_output=True, text=True, check=True)
    assert done.stdout == "[]\n"


def test_an_input_put_back_to_its_printed_value_calls_the_check_off(h):
    points = {"target": "v", "expected": "[1, 2]", "source": "[5, 6]"}
    cases = [{"set": 1, "parts": [part(0, "w")]}, {"set": 2, "replace": [points], "parts": [part(0, "w")]}]
    reply, seen = check(h, "v[:] = [1, 2]\nw = sum(v)\n", cases, given="v = [1, 2]\n")
    assert texts(seen) == [(0, 0, "value", "3")]  # the printed set had been answered
    problem, = reply["problems"]
    assert reply["status"] == "ok" and "presence" not in reply
    assert (problem["kind"], problem["name"]) == ("input-reassigned", "v")


def test_code_too_deep_to_read_is_a_problem_of_its_own(h):
    reply, seen = check(h, f"double = {'+'.join(['1'] * 600)}\nhalf = 1\n", CASES, given="n = 3\n",
                        program={"forbid": [{"banned": ["for"], "scope": "editor"}]})
    assert seen == [] and [problem["kind"] for problem in reply["problems"]] == ["unreadable"]


def test_a_part_keeps_the_builtins_that_a_student_took(h):
    _reply, seen = check(h, "double = [n, n]\nhalf = 1\nsum = 0\n", [
        {"set": 1, "parts": [part(0, "sum(double)")]}], given="n = 3\n")
    assert texts(seen) == [(0, 0, "value", "6")]


def test_a_builtin_that_the_page_replaced_is_there_for_the_parts(h, monkeypatch):
    # Pyodide's own `input` asks in a browser dialog; whatever stands there when a run starts is kept.
    monkeypatch.setattr("builtins.input", lambda prompt="": "typed")
    monkeypatch.setattr("builtins.open", lambda *_args: "a file")
    code = "import builtins\ndouble = input()\nbuiltins.input = builtins.open = None\ndef half():\n    return input()\n"
    cases = [{**case, "parts": [part(0, "double"), part(1, "half()"), part(2, "open('x')")]} for case in CASES]
    _reply, seen = check(h, code, cases, given="n = 3\n")
    assert [text for *_where, text in texts(seen)] == ['"typed"', '"typed"', '"a file"'] * 2


def test_a_stop_during_a_run_does_not_mark_the_next_check(h):
    limit = sys.getrecursionlimit()
    reply, _seen = check(h, "import sys\nsys.setrecursionlimit(777)\nraise KeyboardInterrupt\n", CASES, given="n = 3\n")
    assert reply["status"] == "interrupted" and sys.getrecursionlimit() == limit


def test_a_run_and_a_part_keep_the_same_new_names():
    # A Python book's worker has `process_state` and not `case_program`, so each has the rule.
    import case_program
    import process_state

    assert inspect.getsource(process_state._from_library) == inspect.getsource(case_program._from_library)


def test_a_worker_keeps_what_a_late_import_adds_and_nothing_else(tmp_path):
    code = """
import sys
sys.path.insert(0, sys.argv[1])
import numpy as np, sklearn.model_selection as ms
import process_state
state = process_state.ProcessState(["numpy", "sklearn"])
assert "sklearn.experimental" not in sys.modules
for _run in range(2):
    from sklearn.experimental import enable_halving_search_cv
    np.marker, np.other = np.linalg, np.mean
    state.restore("/nowhere")
    print(hasattr(np, "marker"), hasattr(np, "other"), hasattr(ms, "HalvingGridSearchCV"))
ms.marker = ms.HalvingGridSearchCV
del ms.HalvingGridSearchCV
state.restore("/nowhere")
print(hasattr(ms, "marker"), hasattr(ms, "HalvingGridSearchCV"))
"""
    pytest.importorskip("sklearn")
    found = subprocess.run([sys.executable, "-W", "ignore", "-c", code, str(ROOT / "runner" / "py")],
                           check=True, capture_output=True, text=True, cwd=tmp_path).stdout
    assert found == "False False True\nFalse False True\nFalse True\n"


@pytest.mark.parametrize("change", [
    "case_program.n1 = lambda *_: '6'", "case_program._scalar = None", "program_runs.run = lambda *_: {}",
    "program_runs._outcome = None", "case_program.Session.grade = lambda *_: []", "case_norm.stdin_stream = None",
    "case_program.Outcome.__getattribute__ = lambda *_: 'x'"])
def test_a_patched_grader_does_not_outlive_its_check(tmp_path, monkeypatch, change):
    monkeypatch.setattr(sys, "path", list(sys.path))
    harness._library("program_runs", "case_program")
    worker = harness.Harness(str(tmp_path), [])  # as `prepare` makes it in a worker with packages
    module = change.partition(".")[0]
    try:
        # Whatever it makes of its own check. (A page's worker is replaced when the check breaks down.)
        with contextlib.suppress(TypeError, AttributeError):
            check(worker, f"import {module}\n{change}\ndouble = 1\nhalf = 2\n", CASES[:1], given="n = 3\n")
        reply, seen = check(worker, "double = 2 * n\nhalf = 1\n", CASES, given="n = 3\n")
    finally:
        worker.restore()  # the tests share this process
    assert reply["status"] == "ok" and texts(seen) == [
        (0, 0, "value", "6"), (0, 1, "value", "1"), (1, 0, "value", "20"), (1, 1, "value", "1")]

