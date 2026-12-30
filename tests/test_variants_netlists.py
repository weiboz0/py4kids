"""Netlist fences: the wiring of a circuit as slots (design 018 D2 v15; plan sav-003 Part 3)."""

from pathlib import Path

import pytest
from variants_helpers import build, family, only

from tools.variants import netlists
from tools.variants.build import short_answers
from tools.variants.markdown import Statement
from tools.variants.spec import Lexicon, load_lexicon

ROOT = Path(__file__).resolve().parents[1]
UNIT_13 = "unit-13-digital-electronics"
LEXICON = load_lexicon(ROOT / "acsl/variants", [
    path.name for path in (ROOT / "acsl/units").iterdir()])[0].for_unit(UNIT_13)
REGISTERED = ("e-002", "e-004", "e-006", "e-008", "e-014", "e-026", "e-028", "e-030", "e-032",
              "e-034", "e-042", "u13t01")
LINES = "INPUTS A B C D\np = NOR(A, B)\nq = AND(p, C)\nout = OR(q, D)"
FENCE = f"```text\n{LINES}\n```"


def statement(fence: str) -> str:
    return f"When is `(A,B,C,D)` a solution, if `p` is 1?\n\n{fence}\n\nCount them."


def circuit(tmp_path, *bindings: tuple, sample: str, fence: str = FENCE, key: str | None = None,
            **changes):
    """A build whose bindings are `(text, name, at)` in `fence`; every other occurrence is kept. The
    pattern takes any text, which no real one may, so the fence's own rules must refuse a value."""
    source = statement(fence)
    bind = [{"text": text, "as": name, "at": at, "pattern": r"[\s\S]{1,16}",
             "keep": [n for n in range(1, source.count(text) + 1) if n not in at]}
            for text, name, at in bindings]
    example = {text_name[1]: text_name[0] for text_name in bindings}
    code = family(sample, f"'ok' if values == {example!r} else 'no'", key=key,
                  boundaries=f"[{example!r}]")
    changes = {"netlist_fence": True, "canonical": "ok", "answer_pattern": "ok|no",
               "lexicon": LEXICON, **changes}
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("tools.variants.spec.pattern_problem", lambda pattern: None)
        return build(tmp_path, code, statement=source, bind=bind, example=example, **changes)


def at(text: str, line: str, fence: str = FENCE, nth: int = 1) -> int:
    """Which occurrence of `text` in the statement is the `nth` one inside the brackets of `line`."""
    source = statement(fence)
    start = source.index(line) + line.index("(")
    for _ in range(nth - 1):
        start = source.index(text, start) + 1
    return source.count(text, 0, source.index(text, start)) + 1


A, B = ("A", "a", [at("A", "p = NOR(A, B)")]), ("B", "b", [at("B", "p = NOR(A, B)")])
C, D = ("C", "c", [at("C", "q = AND(p, C)")]), ("D", "d", [at("D", "out = OR(q, D)")])
SHUFFLE = ("dict(zip('abcd', draw.pick([a + b + c + d for a in 'ABCD' for b in 'ABCD' "
           "for c in 'ABCD' for d in 'ABCD' if len({a, b, c, d}) == 4])))")


# --- the grammar --------------------------------------------------------------------------------------


def test_every_registered_fence_of_unit_13_is_a_netlist():
    items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units" / UNIT_13)
    assert len(items) == 18
    for name in REGISTERED:
        fence, = Statement(items[name].statement_md).fences
        assert netlists.grammar_problems(fence.content) == [], name


@pytest.mark.parametrize(("lines", "problem"), [
    ("", "'' is not an INPUTS line"),
    ("p = NOT(A)\nout = NOT(p)", "'p = NOT(A)' is not an INPUTS line"),
    ("INPUTS A\nout = NOT(A)", "'INPUTS A' is not an INPUTS line"),
    ("INPUTS A C\nout = OR(A, C)", "'INPUTS A C' is not an INPUTS line"),
    ("INPUTS A B C D E\nout = OR(A, B)", "'INPUTS A B C D E' is not an INPUTS line"),
    ("INPUTS A, B\nout = OR(A, B)", "'INPUTS A, B' is not an INPUTS line"),
    ("INPUTS A B\nout = BUFFER(A)", "'out = BUFFER(A)' is not a gate line"),
    ("INPUTS A B\nout = GATE(A, B)", "'out = GATE(A, B)' is not a gate line"),
    ("INPUTS A B\nout = OR(A,B)", "'out = OR(A,B)' is not a gate line"),
    ("INPUTS A B\nout = OR(A, B) ", "'out = OR(A, B) ' is not a gate line"),
    ("INPUTS A B\nout = AND(A, B, A)", "'out = AND(A, B, A)' is not a gate line"),
    ("INPUTS A B\nout = OR(A, 1)", "'out = OR(A, 1)' is not a gate line"),
    ("INPUTS A B\nout = OR(A, NOT(B))", "'out = OR(A, NOT(B))' is not a gate line"),
    ("INPUTS A B\nP = OR(A, B)\nout = NOT(A)", "'P = OR(A, B)' is not a gate line"),
    ("INPUTS A B\nxy = OR(A, B)\nout = NOT(A)", "'xy = OR(A, B)' is not a gate line"),
    ("INPUTS A B\n\nout = OR(A, B)", "'' is not a gate line"),
    ("INPUTS A B\nout = NOT(A, B)", "'out': NOT takes 1 input, not 2"),
    ("INPUTS A B\nout = AND(A)", "'out': AND takes 2 inputs, not 1"),
    ("INPUTS A B\nout = OR(A, C)", "'out' uses 'C', which is no circuit input or earlier signal"),
    ("INPUTS A B\nout = OR(A, out)", "'out' uses 'out', which is no circuit input or earlier signal"),
    ("INPUTS A B\np = NOT(A)\np = NOT(p)\nout = OR(p, B)", "'p' is defined twice"),
    ("INPUTS A B\np = NOT(A)\nout = OR(A, B)", "'p' is used by no later line"),
    ("INPUTS A B", "the last line does not define 'out'"),
])
def test_each_fault_of_a_netlist_is_named(lines, problem):
    assert netlists.grammar_problems(lines) == [f"netlist_fence: {problem}"]


def test_the_wiring_faults_are_all_named():
    assert netlists.grammar_problems("INPUTS A B\np = NOT(q)\nq = NOT(A)\nr = OR(p, B)") == [
        f"netlist_fence: {problem}" for problem in (
            "'p' uses 'q', which is no circuit input or earlier signal",
            "the last line does not define 'out'", "'q' is used by no later line",
            "'r' is used by no later line")]
    assert netlists.grammar_problems("INPUTS A B\nout = NOT(A)\nout = OR(out, B)") == [
        "netlist_fence: 'out' is defined twice"]


# --- the slots ----------------------------------------------------------------------------------------


def test_the_wiring_varies_and_nothing_else(tmp_path):
    made, problems = circuit(tmp_path, A, B, C, D, sample=SHUFFLE)
    assert problems == [] and len(made.variants) == 9
    for variant in made.variants:
        a, b, c, d = (variant.values[name] for name in "abcd")
        lines = f"INPUTS A B C D\np = NOR({a}, {b})\nq = AND(p, {c})\nout = OR(q, {d})"
        assert variant.statement_md == statement(f"```text\n{lines}\n```")
        assert variant.text == ("When is (A,B,C,D) a solution, if p is 1?\n"
                                f"{lines}\nCount them.")


def test_one_slot_may_be_both_inputs_of_a_gate(tmp_path):
    """The inverter of Unit 13 e-032."""
    fence = "```text\nINPUTS A B C\np = NOR(A, A)\nq = NOR(p, B)\nout = NOR(q, C)\n```"
    line = "p = NOR(A, A)"
    slots = (("A", "a", [at("A", line, fence), at("A", line, fence, 2)]),
             ("B", "b", [at("B", "q = NOR(p, B)", fence)]),
             ("C", "c", [at("C", "out = NOR(q, C)", fence)]))
    made, problems = circuit(tmp_path, *slots, fence=fence, count=6, sample=(
        "dict(zip('abc', draw.pick(['ACB', 'BAC', 'BCA', 'CAB', 'CBA'])))"))
    assert problems == []
    for variant in made.variants:
        a, b, c = (variant.values[name] for name in "abc")
        assert f"p = NOR({a}, {a})\nq = NOR(p, {b})\nout = NOR(q, {c})\n" in variant.statement_md


FEW = "{'v': 'A'}"


@pytest.mark.parametrize(("binding", "changes", "message"), [
    (A, {"netlist_fence": None},
     "the entry has no `command_fence: true`, `netlist_fence: true` or"),
    (A, {"netlist_fence": None, "command_fence": True},
     "command_fence: 'INPUTS A B C D' is not a PUSH or POP command"),
    (("A", "v", [1]), {"fence": "No fence."}, "netlist_fence: the statement has 0 fences, not one"),
    (A, {"fence": f"{FENCE}\n\n{FENCE}"}, "netlist_fence: the statement has 2 fences, not one"),
    (A, {"fence": FENCE.replace("q = AND(p, C)", "x = 3")}, "'x = 3' is not a gate line"),
    (("NOR", "v", [1]), {}, "slot 'v' ('NOR') is not one whole input of a gate"),
    (("OR", "v", [2]), {}, "slot 'v' ('OR') is not one whole input of a gate"),
    (("INPUTS", "v", [1]), {}, "slot 'v' ('INPUTS') is not one whole input of a gate"),
    (("A", "v", [2]), {}, "slot 'v' ('A') is not one whole input of a gate"),  # the INPUTS line
    (("p", "v", [2]), {}, "slot 'v' ('p') is not one whole input of a gate"),  # the left side
    (("out", "v", [1]), {}, "slot 'v' ('out') is not one whole input of a gate"),
    (("A, B", "v", [1]), {}, "slot 'v' ('A, B') is not one whole input of a gate"),
    (("D)", "v", [2]), {}, "slot 'v' ('D)') is not one whole input of a gate"),
    (("A", "v", [1]), {}, "slot 'v' varies a name that the netlist defines"),  # in the prose
    (("p", "v", [1]), {}, "slot 'v' varies a name that the netlist defines"),
])
def test_a_netlist_fence_is_checked_before_any_draw(tmp_path, binding, changes, message):
    made, problems = circuit(tmp_path, binding, sample=FEW,
                             **{"lexicon": Lexicon(frozenset(), ()), **changes})
    assert made is None and message in problems[0]


def test_a_gate_name_is_an_operator_of_the_unit(tmp_path):
    made, problems = circuit(tmp_path, ("NOR", "v", [1]), sample=FEW)
    assert made is None and "slot 'v' covers part of the operator 'NOR'" in problems


@pytest.mark.parametrize(("binding", "value", "message"), [
    (A, "q", "'p' uses 'q', which is no circuit input or earlier signal"),
    (A, "p", "'p' uses 'p', which is no circuit input or earlier signal"),
    (("q", "v", [at("q", "out = OR(q, D)")]), "p", "'q' is used by no later line"),
    (A, "C", "the values use the circuit inputs B, C, D, the authored netlist uses A, B, C, D"),
    (A, "1", "'p = NOR(1, B)' is not a gate line"),
    (A, "NOT(A)", "'p = NOR(NOT(A), B)' is not a gate line"),
    (B, "B, C", "'p = NOR(A, B, C)' is not a gate line"),
    (D, "D)\n```", "change more than the slots' text"),
    (A, "A, B)\nr = OR(A", "change more than the slots' text"),
])
def test_a_netlist_fence_is_checked_again_with_its_values(tmp_path, binding, value, message):
    text, _name, where = binding
    made, problems = circuit(tmp_path, (text, "v", where), sample=f"{{'v': {value!r}}}",
                             lexicon=Lexicon(frozenset(), ()))
    assert made is None and only(problems).startswith("variant 2, attempt 0: ")
    assert message in only(problems)


@pytest.mark.parametrize("changed", [
    LINES.replace("INPUTS A B C D", "INPUTS A B C").replace("D)", "C)"),
    LINES.replace("NOR", "OR"),
    LINES.replace("q", "r"),
    LINES.replace("AND(p, C)", "NOT(p)").replace("(q, D)", "(q, C)"),
])
def test_the_gates_and_the_names_stay(changed):
    assert netlists.grammar_problems(changed) == []
    assert "the values change the INPUTS line, a signal name, a gate" in (
        netlists.changed_problems(LINES, changed)[0])


# --- `key` ----------------------------------------------------------------------------------------------


# `(NOR(a, b) AND c) OR d`: only the inputs of `p` may change places.
KEY = "''.join(sorted(values['a'] + values['b'])) + values['c'] + values['d']"


def test_swapped_gate_inputs_are_one_circuit(tmp_path):
    made, problems = circuit(tmp_path, A, B, C, D, sample=SHUFFLE, key=KEY)
    assert problems == []
    questions = [(frozenset(v.values["a"] + v.values["b"]), v.values["c"]) for v in made.variants]
    assert len({*questions, (frozenset("AB"), "C")}) == 10


def test_a_swap_of_the_authored_circuit_is_a_duplicate(tmp_path):
    sample = "dict(zip('abcd', draw.pick(['BACD', 'ABDC', 'ACBD', 'BCAD'])))"
    made, problems = circuit(tmp_path, A, B, C, D, sample=sample, key=KEY, count=4)
    assert problems == [] and "duplicate" in {reason for _, _, reason in made.rejected}
    assert "BACD" not in {"".join(v.values[name] for name in "abcd") for v in made.variants}
