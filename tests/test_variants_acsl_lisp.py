"""The variants of ACSL Unit 07 against a second method (plan sav-006 Part 3).

`acsl_second_method_lisp.solve` works each question out from its statement alone. Here it judges
every shipped row and 200 more draws of each item. The ranges, the rules and the statements of
`variants.yaml` are defined a second time, from the plan's table and the statement's own text. The
second method's own cases and the interpreter's are at the end.
"""

import ast
import random
import re
import shutil
import sys
from collections import Counter
from collections.abc import Callable, Iterator
from fractions import Fraction
from functools import cache
from importlib import import_module
from itertools import product
from math import prod
from pathlib import Path
from string import ascii_uppercase
from types import SimpleNamespace
from unittest.mock import patch

import acsl_second_method_lisp as second
import pytest

from tools.export.answers import canonical_text
from tools.variants.build import book_variants, short_answers
from tools.variants.check import generator_findings, verifier_findings
from tools.variants.draw import Draw
from tools.variants.markdown import bind_slots
from tools.variants.spec import load_spec

ROOT = Path(__file__).resolve().parents[1]
UNIT = ROOT / "acsl/units/unit-07-lisp"
SPEC = load_spec(UNIT / "variants.yaml")[0]
ENTRIES = {name: entry for name, entry in SPEC.entries.items() if entry.exempt is None}
EXEMPT = {"3ae21c2c", "fdbb272d", "a390adc3", "01430bfd"}
AUTHORED = short_answers(ROOT, "acsl", UNIT)[0]
STATEMENTS = {name: item.statement_md for name, item in AUTHORED.items()}
SLOTS = {name: bind_slots(STATEMENTS[name], entry.bind)[0] for name, entry in ENTRIES.items()}
DRAWS = 200  # of each item
EVERY = 8000  # a space up to this size is tried whole


@pytest.fixture(scope="module")
def made():
    """Item id -> the item's variants and boundary fixtures."""
    variants, findings = book_variants(ROOT, "acsl", UNIT.name)
    assert findings == []
    return {key.rsplit("/", 1)[-1]: item for key, item in variants.items()}


@pytest.fixture(scope="module")
def lisp():
    """The generator module, imported as the confined child does."""
    path = str(ROOT / "acsl/variants")
    sys.path.insert(0, path)
    try:
        yield import_module("lisp")
    finally:
        sys.path.remove(path)
        for name in ("expressions", "assembly", "recursion", "lisp"):
            sys.modules.pop(name, None)


def statement_with(name: str, values: dict[str, str]) -> str:
    """The item's statement with `values` in its slots."""
    out, at = "", 0
    for slot in SLOTS[name]:
        out += STATEMENTS[name][at:slot.start] + values[slot.name]
        at = slot.end
    return out + STATEMENTS[name][at:]


def by_item(names=ENTRIES):
    return pytest.mark.parametrize("name", names)


# --- the ranges of the plan's table --------------------------------------------------------------------


def span(low: int, high: int) -> list[int]:
    return list(range(low, high + 1))


DIGIT = span(1, 9)
RANGES: dict[str, dict[str, list[int]]] = {
    "1547cc11": {"a": span(2, 9), "b": span(2, 9), "c": span(5, 15), "d": DIGIT, "e": span(2, 9)},
    "4cb4ccdd": {"a": DIGIT, "b": span(2, 9), "c": span(2, 9), "d": DIGIT, "e": span(5, 15),
                 "f": DIGIT},
    "21b29780": {"a": DIGIT, "b": span(2, 3), "c": span(2, 4), "d": span(6, 24), "e": DIGIT,
                 "f": DIGIT, "g": span(2, 5)},
    "f4178cbb": {"a": DIGIT, "b": DIGIT, "c": span(2, 12), "d": span(-9, -1)},
    "6f6abb00": {"a": DIGIT, "b": DIGIT, "c": span(-9, -1) + DIGIT, "d": span(2, 9)},
    "e3da1150": {"a": span(2, 9), "b": span(2, 90)},
    "cdfbb60d": dict.fromkeys("abcde", DIGIT),
    "d92ef6da": {"a": span(10, 40), "b": span(2, 9), "c": span(2, 9)},
    "a62d6ba9": dict.fromkeys("abc", DIGIT),
    "5e1d6d7b": {"a": span(2, 9), "b": span(2, 9), "c": span(2, 5)},
    "68c7b70a": dict.fromkeys("abcd", DIGIT),
    "1c562367": dict.fromkeys("abcdef", DIGIT),
    "d2c16617": {"a": DIGIT, "b": DIGIT, "c": span(3, 9)},
    "u07t01": {"a": span(2, 6), "b": DIGIT, "c": DIGIT, "d": DIGIT},
}


def whole(name: str) -> bool:
    return prod(map(len, RANGES[name].values())) <= EVERY


def settings(name: str) -> Iterator[dict[str, str]]:
    """Every setting inside the ranges, or 4000 random ones when there are more than EVERY."""
    pools = RANGES[name]
    if whole(name):
        picks = product(*pools.values())
    else:
        rng = random.Random(name)
        picks = ([rng.choice(pool) for pool in pools.values()] for _ in range(4000))
    for picked in picks:
        yield dict(zip(pools, map(str, picked), strict=True))


# --- the second method's run, call by call ---------------------------------------------------------------


class Open(Exception):
    """A case that the lessons leave open."""


def check_open(function: str, arguments: list[str]) -> None:
    """The open cases that the second method would work out all the same."""
    if any(re.fullmatch("[A-Z]+", argument) and argument != "NIL" for argument in arguments):
        raise Open("a word without a value")
    is_list = arguments[-1] == "NIL" or arguments[-1].startswith("'(")
    if function in ("CONS", "REVERSE") and not is_list:
        raise Open(f"{function} needs a list")
    if function == "ATOM" and arguments[0] == "NIL":
        raise Open("NIL is an atom and a list")
    if function == "EXP":
        base, exponent = map(Fraction, arguments)
        if exponent.denominator > 1 or exponent < 0 or base == exponent == 0:
            raise Open("a power outside the lessons")
    if shortcut := second.SHORTCUT.fullmatch(function):
        value = arguments[0]
        for letter in reversed(shortcut[1]):
            if not value.startswith("'("):
                raise Open("a step into an atom or NIL")
            value = second.step_into(value, letter)


@cache
def run_of(program: str) -> SimpleNamespace | None:
    """The answer and the calls, as (function, arguments, value), or None when a run is not clean."""
    calls = []
    work_out = second.call

    def traced(function, arguments):
        check_open(function, arguments)
        value = work_out(function, arguments)
        calls.append((function, arguments, value))
        return value

    try:
        with patch.object(second, "call", traced):
            value = second.run(program)
        if re.fullmatch("[A-Z]+", value) and value != "NIL":
            raise Open("a word without a value")
        answer = second.written(value)
    except (Open, ZeroDivisionError, ValueError, IndexError, KeyError, AssertionError):
        return None
    texts = [program, *(text for _function, arguments, value in calls for text in [*arguments, value])]
    if any(abs(Fraction(number)) > 9999 for text in texts
           for number in re.findall(r"-?\d+(?:/\d+)?", text)):
        return None
    return SimpleNamespace(program=program, answer=answer, calls=calls)


def program_of(statement: str) -> str:
    return re.search(r"```lisp\n(.*?)\n```", statement, re.DOTALL)[1]


# --- the answers ------------------------------------------------------------------------------------------


def test_14_items_are_registered_and_4_are_exempt(made):
    assert set(made) == set(ENTRIES) == set(RANGES) and len(ENTRIES) == 14 and SPEC.complete
    assert set(SPEC.entries) == set(AUTHORED) == set(ENTRIES) | EXEMPT
    assert {entry.count for entry in ENTRIES.values()} == {10}


@by_item()
def test_the_second_method_gives_every_shipped_answer(made, name):
    item = made[name]
    assert second.solve(STATEMENTS[name]) == canonical_text(AUTHORED[name], "answer")
    assert len(item.variants) == 9 and 1 <= len(item.boundaries) <= 3
    for row in [*item.variants, *item.boundaries]:
        assert second.solve(row.statement_md) == row.answer, row.statement_md


@by_item(sorted(EXEMPT))
def test_both_methods_answer_the_exempt_items(lisp, name):
    answer = canonical_text(AUTHORED[name], "answer")
    assert second.solve(STATEMENTS[name]) == answer
    assert lisp.run_text(program_of(STATEMENTS[name]))["text"] == answer


@by_item()
def test_the_second_method_agrees_on_200_more_draws(lisp, name):
    """200 different draws of the item that keep its rules, or every version when there are fewer."""
    entry, judged = ENTRIES[name], {}
    if whole(name) and len(versions(name)) < DRAWS:
        judged = dict(enumerate(versions(name)))
    for seed in () if judged else range(20 * DRAWS):
        values = lisp.value.sample(Draw(seed), entry.params)
        if all(lisp.value.INVARIANTS[rule](values, entry.params) for rule in entry.invariants):
            judged[tuple(values.items())] = values
        if len(judged) == DRAWS:
            break
    for values in judged.values():
        statement = statement_with(name, values)
        assert lisp.value.answer(values, entry.params) == second.solve(statement), statement
    assert len(judged) == DRAWS or (whole(name) and len(judged) == len(versions(name)))


# --- the tied numbers -----------------------------------------------------------------------------------------


def filled(name: str, values: dict[str, str]) -> str:
    """The whole statement, from the template in `params` and the question as this file knows it."""
    program = ENTRIES[name].params["program"].rstrip("\n")
    fence = f"```lisp\n{program}\n```"
    text = f"Evaluate the following expression.\n\n{fence}"
    if "\n" in program:
        text = (f"Consider the following program.\n\n{fence}\n\n"
                "What is the value of the final statement?")
    return re.sub(r"\{(\w+)\}", lambda slot: values[slot[1]], text)


@by_item()
def test_every_statement_is_its_template_filled(made, name):
    item = made[name]
    assert STATEMENTS[name].strip() == filled(name, ENTRIES[name].example)
    for row in [*item.variants, *item.boundaries]:
        assert row.statement_md.strip() == filled(name, row.values)


@by_item()
def test_a_pattern_allows_the_range_and_nothing_else(name):
    texts = [*map(str, range(-99, 1000)), "", "05", "-0", "X", "NIL"]
    for binding in ENTRIES[name].bind:
        allowed = {text for text in texts if re.fullmatch(binding.pattern, text)}
        assert allowed == set(map(str, RANGES[name][binding.name])), binding.name


# --- the rules --------------------------------------------------------------------------------------------
#
# RULES holds a second definition of every registered invariant, `rule(run, name)`, with the plan's
# numbers. `in_range` and `runs_cleanly` are in `refusals`; the others judge a clean run only.

RULES: dict[str, Callable] = {}


def rule(function):
    RULES[function.__name__] = function
    return function


def results(run, *functions: str) -> list[Fraction]:
    """The values of the calls of these functions."""
    return [Fraction(value) for function, _arguments, value in run.calls if function in functions]


def arguments_of(run, function: str) -> list[Fraction]:
    """The numbers of the one call of a function."""
    found, = [arguments for called, arguments, _value in run.calls if called == function]
    return list(map(Fraction, found))


def every_step(run) -> list[Fraction]:
    return results(run, "ADD", "SUB", "MULT", "DIV", "SQUARE", "EXP")


def literals(run) -> list[str]:
    """The whole numbers of the program, in order."""
    return re.findall(r"-?\d+", run.program)


@rule
def small_steps(run, name):
    limit = {"1547cc11": 150, "21b29780": 300, "a62d6ba9": 100, "u07t01": 150}[name]
    return max(map(abs, every_step(run))) <= limit


@rule
def whole_steps(run, _name):
    return {step.denominator for step in every_step(run)} == {1}


@rule
def negative_step(run, _name):
    return min(every_step(run)) < 0


@rule
def answer_not_zero(run, _name):
    return run.answer != "0"


@rule
def answer_not_whole(run, _name):
    return "." in run.answer


@rule
def short_decimals(run, _name):
    return len(run.answer.partition(".")[2]) <= 3


@rule
def divisor_above_one(run, _name):
    return arguments_of(run, "DIV")[1] > 1


@rule
def difference_not_zero(run, _name):
    return results(run, "SUB") != [0]


@rule
def small_difference(run, _name):
    difference, = results(run, "SUB")
    return -5 <= difference <= 5


@rule
def stored_within(run, _name):
    """`B`, the value of the second line."""
    return 1 <= Fraction(second.run("\n".join(run.program.split("\n")[:2]))) <= 12


@rule
def sign_trap(run, _name):
    """Reading `(SUB a -b)` as a - b gives the opposite verdict."""
    misread = run_of(re.sub(r"(\(SUB \S+ )-", r"\1", run.program))
    return misread is not None and misread.answer != run.answer


@rule
def negative_in_division(run, _name):
    """The number above or the number below is negative."""
    return min(arguments_of(run, "DIV")) < 0


@rule
def division_does_something(run, _name):
    return all(abs(quotient) >= 2 for quotient in results(run, "DIV"))


@rule
def exp_order_matters(run, _name):
    """`(EXP a n)` and `(EXP n a)` differ, or the second has no value."""
    base, exponent = arguments_of(run, "EXP")
    swapped = run_of(f"(EXP {exponent} {base})")
    return swapped is None or Fraction(swapped.answer) != base ** int(exponent)


@rule
def different(run, name):
    """Every number of the program; in three items the two that a student may mix up."""
    held = literals(run)[{"a62d6ba9": slice(1, 3), "5e1d6d7b": slice(0, 2),
                          "d2c16617": slice(1, 3)}.get(name, slice(None))]
    return len(set(held)) == len(held)


PLANNED = {  # the rules of the plan's table, besides the two that every item has
    "1547cc11": {"small_steps"},
    "4cb4ccdd": {"answer_not_whole", "short_decimals", "divisor_above_one"},
    "21b29780": {"whole_steps", "small_steps", "negative_step", "answer_not_zero",
                 "exp_order_matters", "division_does_something"},
    "f4178cbb": {"sign_trap"},
    "6f6abb00": {"difference_not_zero", "negative_in_division"},
    "e3da1150": {"small_difference"},
    "cdfbb60d": {"different"},
    "d92ef6da": {"stored_within"},
    "a62d6ba9": {"small_steps", "answer_not_zero", "different"},
    "5e1d6d7b": {"different"},
    "68c7b70a": {"different"},
    "1c562367": {"different"},
    "d2c16617": {"different"},
    "u07t01": {"small_steps", "answer_not_zero", "exp_order_matters"},
}


def refusals(name: str, values: dict[str, str]) -> set[str]:
    """The item's rules that refuse the values; `runs_cleanly` alone when the run is not clean."""
    run = run_of(program_of(statement_with(name, values)))
    if run is None:
        return {"runs_cleanly"}
    found = {rule for rule in PLANNED[name] if not RULES[rule](run, name)}
    inside = all(int(values[slot]) in pool for slot, pool in RANGES[name].items())
    return found if inside else found | {"in_range"}


@cache
def judged_settings(name: str) -> list[tuple[dict[str, str], set[str]]]:
    return [(values, refusals(name, values)) for values in settings(name)]


def versions(name: str) -> list[dict[str, str]]:
    """Those of `settings` that keep the item's rules."""
    return [values for values, refused in judged_settings(name) if not refused]


@by_item()
def test_the_rules_are_the_plans(name):
    entry = ENTRIES[name]
    assert set(entry.invariants) == {"runs_cleanly", "in_range"} | PLANNED[name]
    assert entry.params["rules"] == list(entry.invariants)


def test_every_registered_rule_has_a_second_definition():
    assert set().union(*PLANNED.values()) == set(RULES)


def outside(name: str) -> Iterator[dict[str, str]]:
    """Settings with some numbers just out of range, tiny or huge."""
    rng = random.Random(name)
    pools = RANGES[name]
    odd = [-12, -1, 0, 1, 2, 3, 7, 10, 16, 25, 91, 150, 10_000]
    for _ in range(400):
        values = {slot: rng.choice(pool) for slot, pool in pools.items()}
        for slot in rng.sample(sorted(pools), rng.randint(1, len(pools))):
            values[slot] = rng.choice([*odd, *pools[slot]])
        yield {slot: str(number) for slot, number in values.items()}


@by_item()
def test_every_rule_refuses_and_means_what_it_says(lisp, name):
    """Each rule agrees with its second definition on values inside and outside the ranges, and
    refuses some of them, but for the `(EXP 3 (SQUARE 2))` of u07t01, which is fixed text. All are
    false on a run that is not clean."""
    entry = ENTRIES[name]
    inside = [values for values, _refused in judged_settings(name)]
    tried = random.Random(name).sample(inside, min(400, len(inside)))
    refused = set()
    for values in [entry.example, *tried, *outside(name)]:
        expected = refusals(name, values)
        found = {rule for rule in entry.invariants
                 if not lisp.value.INVARIANTS[rule](values, entry.params)}
        assert found == (set(entry.invariants) if "runs_cleanly" in expected else expected), values
        refused |= expected
    assert set(entry.invariants) - refused == ({"exp_order_matters"} if name == "u07t01" else set())


# Inside an item's ranges, `in_range` apart. Nothing there divides by 0 or leaves a list too early:
CLEAN = {"runs_cleanly"}
CANNOT_REFUSE = dict.fromkeys(ENTRIES, CLEAN) | {
    # These two divide by a difference that can be 0, and the decimals of the first may never end.
    # Where they end, the divisor is 2, 4, 5, 8 or 10, or cancels to one, so three are enough.
    "4cb4ccdd": {"short_decimals"},
    "21b29780": set(),
    # The largest step is 2 * (2 * 9 - 1) = 34.
    "a62d6ba9": CLEAN | {"small_steps"},
    # The power is fixed text: 81 against 64.
    "u07t01": CLEAN | {"exp_order_matters"},
}


@by_item()
def test_what_no_rule_can_refuse_inside_the_ranges(name):
    refused = set().union(*(found for _values, found in judged_settings(name)))
    assert set(ENTRIES[name].invariants) - refused == {"in_range"} | CANNOT_REFUSE[name]


# --- the same question twice, and the spread of the answers ---------------------------------------------------


@by_item()
def test_no_two_versions_ask_the_same(made, name):
    texts = [STATEMENTS[name].strip(), *(row.statement_md.strip() for row in made[name].variants)]
    assert len(set(texts)) == len(texts)


TWO_ANSWERS = {  # the function answers yes or no; it is practice only
    "f4178cbb": "`EQ` gives true or NIL",
    "6f6abb00": "`POS` gives true or NIL",
    "e3da1150": "`NEG` gives true or NIL",
}


@by_item()
def test_no_answer_is_a_safe_guess(made, name):
    """Over all of an item's versions, the authored one included."""
    answers = Counter([second.solve(STATEMENTS[name]),
                       *(row.answer for row in made[name].variants)])
    most, total = max(answers.values()), answers.total()
    if name in TWO_ANSWERS:
        assert set(answers) == {"true", "NIL"} and 3 * most <= 2 * total, answers
    else:
        assert len(answers) >= 3 and 10 * most <= 6 * total, answers


def test_every_weighted_answer_is_shipped(made):
    weighted = {name for name, entry in ENTRIES.items() if "weights" in entry.params}
    assert weighted == set(TWO_ANSWERS)
    for name in weighted:
        shipped = {row.answer for row in made[name].variants}
        assert shipped == set(ENTRIES[name].params["weights"]) == {"true", "NIL"}


def test_a_difference_of_0_is_a_boundary_fixture(made):
    """e3da1150: 0 is not negative."""
    fixtures = [run_of(program_of(row.statement_md)) for row in made["e3da1150"].boundaries]
    assert "NIL" in [run.answer for run in fixtures if results(run, "SUB") == [0]]


# --- both methods, case by case ----------------------------------------------------------------------------------


def both(lisp, *lines: str) -> str:
    """The answer of the interpreter and of the second method, which must be one."""
    program = "\n".join(lines)
    answer = lisp.run_text(program)["text"]
    assert second.solve(f"```lisp\n{program}\n```") == run_of(program).answer == answer
    return answer


@pytest.mark.parametrize(("lines", "answer"), [
    # A quoted statement is stored before its variable has a value, and evaluated after.
    (["(SETQ A '(ADD B 1))", "(SETQ B 4)", "(EVAL A)"], "5"),
    (["(SETQ B 4)", "(SETQ A '(ADD B 1))", "(SETQ C (EVAL A))", "(MULT C (EVAL A))"], "25"),
    # An argument holds the name of another parameter.
    (["(DEF F (A B) (CONS A B))", "(F 'B '(A 1))"], "(B A 1)"),
    (["(DEF F (A B) (SUB A B))", "(DEF G (B A) (F B A))", "(G 9 2)"], "7"),
    # A list begins with the name of a function.
    (["(CDR '(1 CAR 2))"], "(CAR 2)"),
    (["(REVERSE (CONS '(ADD 1 2) (CDR '(3 (SUB 5 4) REVERSE))))"], "(REVERSE (SUB 5 4) (ADD 1 2))"),
])
def test_quoted_data_is_never_worked_out_too_early(lisp, lines, answer):
    assert both(lisp, *lines) == answer


@pytest.mark.parametrize(("line", "answer"), [
    ("(ADD 1 2 3 -10)", "-4"), ("(+ 1 2)", "3"), ("(MULT 2 3 4)", "24"), ("(* -2 3)", "-6"),
    ("(SUB 3 8)", "-5"), ("(- 3 -8)", "11"), ("(DIV 12 -4)", "-3"), ("(/ 1 8)", "0.125"),
    ("(DIV -7 2)", "-3.5"), ("(MULT (DIV 1 3) 3)", "1"), ("(SQUARE -5)", "25"),
    ("(SQUARE (DIV 1 2))", "0.25"), ("(EXP 2 5)", "32"), ("(EXP -2 3)", "-8"), ("(EXP 7 0)", "1"),
    ("(EXP 0 3)", "0"), ("(EXP (DIV 1 2) 2)", "0.25"),
    ("(EQ 3 (ADD 1 2))", "true"), ("(EQ 3 -3)", "NIL"), ("(POS 1)", "true"), ("(POS 0)", "NIL"),
    ("(POS -1)", "NIL"), ("(NEG -1)", "true"), ("(NEG 0)", "NIL"), ("(NEG 1)", "NIL"),
    ("(ATOM 'X)", "true"), ("(ATOM 7)", "true"), ("(ATOM '(X))", "NIL"),
    ("(CAR '(1 2 3))", "1"), ("(CAR '((1 2) 3))", "(1 2)"), ("(CAR '(NIL 1))", "NIL"),
    ("(CDR '(1 2 3))", "(2 3)"), ("(CDR '(1))", "NIL"), ("(CDR '((1) 2))", "(2)"),
    ("(CADR '(1 2 3))", "2"), ("(CDDR '(1 2 3))", "(3)"), ("(CADDR '(1 2 3))", "3"),
    ("(CAAR '((1 2) 3))", "1"), ("(CDAR '((1 2) 3))", "(2)"), ("(CDDAR '((1 2 4) 3))", "(4)"),
    ("(CONS 1 '(2 3))", "(1 2 3)"), ("(CONS '(1 2) '(3))", "((1 2) 3)"), ("(CONS 'X NIL)", "(X)"),
    ("(CONS '(1) NIL)", "((1))"),
    ("(REVERSE '(1 2 3))", "(3 2 1)"), ("(REVERSE '(1 (2 3) X))", "(X (2 3) 1)"),
    ("(REVERSE NIL)", "NIL"), ("(EVAL '(ADD 1 2))", "3"), ("(EVAL 5)", "5"),
    ("(EVAL (CONS 'ADD '(1 2)))", "3"), ("'X", "X"), ("'(A (B) 1)", "(A (B) 1)"), ("NIL", "NIL"),
    ("-7", "-7"),
])
def test_each_function(lisp, line, answer):
    assert both(lisp, line) == answer


@pytest.mark.parametrize(("lines", "answer"), [
    (["(SETQ A 3)", "(ADD A A)"], "6"), (["(SET 'A 3)", "A"], "3"), (["(SETQ A 3)"], "3"),
    (["(SETQ A '(1 2))", "(CONS A A)"], "((1 2) 1 2)"),
    (["(SETQ A 5)", "(SETQ B 'A)", "(EVAL B)"], "5"),  # EVAL of a stored name
    (["(SETQ A 5)", "(SETQ B '(MULT A 2))", "(EVAL B)"], "10"),  # and of a stored statement
    (["(SETQ A 5)", "(SETQ B '(A 2))", "(EVAL (CAR B))"], "5"),
    (["(DEF F (N) (MULT 2 N))", "(F (F 3))"], "12"),
    (["(DEFUN F (A B) (SUB B A))", "(F 1 9)"], "8"),
])
def test_names_and_definitions(lisp, lines, answer):
    assert both(lisp, *lines) == answer


def doubling(levels: int) -> str:
    """Functions that each call the one before twice, so the work doubles with every level."""
    names = ascii_uppercase[1:levels + 1]
    lines = [f"(DEF {name} (Z) (ADD ({before} Z) ({before} Z)))"
             for before, name in zip("A" + names, names, strict=False)]
    return "\n".join(["(DEF A (Z) (SUB Z Z))", *lines, f"({names[-1]} 1)"])


FAULTS = {  # an open case or a fault of the values -> a clean program, and the one at fault
    "division by 0": ("(DIV 6 2)", "(DIV 6 0)"),
    "decimals that never end": ("(DIV 1 4)", "(DIV 1 3)"),
    "a negative exponent": ("(EXP 2 1)", "(EXP 2 -1)"),
    "an exponent that is not whole": ("(EXP 4 (DIV 4 2))", "(EXP 4 (DIV 1 2))"),
    "0 to the power 0": ("(EXP 0 1)", "(EXP 0 0)"),
    "a sum with a word": ("(ADD 1 (CAR '(2 X)))", "(ADD 1 (CAR '(X 2)))"),
    "a sum with a list": ("(ADD 1 (CAR '(2)))", "(ADD 1 (CDR '(1 2)))"),
    "a product with NIL": ("(MULT 2 3)", "(MULT 2 NIL)"),
    "a square of true": ("(SQUARE 3)", "(SQUARE (POS 3))"),
    "EQ of words": ("(EQ 1 2)", "(EQ 'X 'X)"),
    "EQ of lists": ("(EQ 1 1)", "(EQ '(1) '(1))"),
    "POS of a word": ("(POS 1)", "(POS 'X)"),
    "NEG of NIL": ("(NEG 1)", "(NEG NIL)"),
    "ATOM of NIL": ("(ATOM (CDR '(1 2)))", "(ATOM (CDR '(1)))"),
    "CAR of a word": ("(CAR '(X))", "(CAR 'X)"),
    "CAR of a number": ("(CAR '(5))", "(CAR 5)"),
    "CAR of NIL": ("(CAR (CDR '(1 2)))", "(CAR (CDR '(1)))"),
    "CDR of a word": ("(CDR '(X))", "(CDR 'X)"),
    "CDR of NIL": ("(CDR (CDR '(1 2)))", "(CDR (CDR '(1)))"),
    "a shortcut into an atom": ("(CADR '(1 2))", "(CAAR '(1 2))"),
    "a shortcut past the end": ("(CADDR '(1 2 3))", "(CADDR '(1 2))"),
    "CONS onto a number": ("(CONS 1 '(2))", "(CONS 1 2)"),
    "CONS onto a word": ("(CONS 1 NIL)", "(CONS 1 'X)"),
    "REVERSE of an atom": ("(REVERSE '(X))", "(REVERSE 'X)"),
    "EVAL of a word without a value": ("(SETQ X 1)\n(EVAL 'X)", "(SETQ Y 1)\n(EVAL 'X)"),
    "the same inside a call": ("(CONS (CAR '(X)) '(1))", "(CONS (EVAL 'X) '(1))"),
    "EVAL of a list that is no statement": ("(EVAL '(ADD 1 2))", "(EVAL '(1 2))"),
    "EVAL of a call with too few arguments": ("(EVAL '(SUB 1 2))", "(EVAL '(SUB 1))"),
    "a big value": ("(MULT 99 101)", "(MULT 100 100)"),
    "a big step on the way": ("(DIV (MULT 99 101) 9999)", "(DIV (MULT 100 100) 100)"),
    "too many steps": (doubling(4), doubling(9)),
}
JUDGED = {"places": 9, "stored": {}, "all_different": []}  # what the rules on faults may read
JUDGED |= dict.fromkeys(("step_limit", "difference_limit"), 9999)


@pytest.mark.parametrize("fault", FAULTS)
def test_a_fault_makes_every_rule_false_and_raises_nothing(lisp, fault):
    clean, broken = FAULTS[fault]
    rules = lisp.value.INVARIANTS
    assert rules["runs_cleanly"]({}, {**JUDGED, "program": clean}) is True
    params = {**JUDGED, "program": broken}
    assert [name for name, holds in rules.items() if holds({}, params)] == []
    assert lisp.value.answer({}, params) is None
    assert run_of(clean) is not None and run_of(broken) is None  # this file's `run_of` agrees


@pytest.mark.parametrize("program", [
    "", "(ADD 1 2", "(ADD 1 2))", "(ADD 1)", "(SUB 1 2 3)", "(SQUARE)", "(1 2)", "()x", "(FOO 1)",
    "(add 1 2)", "(ADD 1 05)", "(ADD 1 -0)", "(ADD 1 #)", "' X", "'", "(ADD 1 2) 3", "(ADD ADD 1)",
    "(SETQ 5 1)", "(SETQ CAR 1)", "(SETQ A)", "(SET A 1)", "(DEF F N (ADD N 1))\n(F 1)",
    "(DEF F () 1)\n(F)", "(DEF F (N N) N)\n(F 1 2)", "(DEF CAR (N) N)\n(CAR 1)",
    "(DEF F (N) N)\n(F 1 2)", "(DEF F (N) N)\n(DEF F (M) M)\n(F 1)", "(ADD 1 (DEF F (N) N))",
    # A name set twice, an assignment inside a statement, and a use before its line.
    "(SETQ A 1)\n(SETQ A 2)", "(SETQ A 1)\n(SET 'A 2)",
    "(ADD 1 (SETQ A 2))", "(ADD 1 (SET 'A 2))", "(ADD A 1)\n(SETQ A 2)", "(F 1)\n(DEF F (N) N)",
    "(DEF F (N) (F N))\n(F 1)",
])
def test_an_unknown_construct_raises(lisp, program):
    """Through a rule and through the answer too: a wrong program is no fault of the values."""
    params = {**JUDGED, "program": program}
    for call in (lisp.RULES["runs_cleanly"], lisp.value.answer):
        with pytest.raises(lisp.LispError):
            call({}, params)


def test_a_name_for_a_variable_and_a_function_raises(lisp):
    """The plan's grammar uses no name twice, and text outside it raises in the interpreter too."""
    with pytest.raises(lisp.LispError):
        lisp.parse_program("(SETQ F 1)\n(DEF F (N) N)\n(F 1)")


# --- independence -------------------------------------------------------------------------------------------------------


def test_the_second_method_imports_only_the_standard_library():
    code = ast.parse(Path(second.__file__).read_text(encoding="utf-8"))
    names = {alias.name for node in ast.walk(code) if isinstance(node, ast.Import)
             for alias in node.names}
    names |= {"." * node.level + (node.module or "") for node in ast.walk(code)
              if isinstance(node, ast.ImportFrom)}
    assert names and {name.split(".")[0] for name in names} <= sys.stdlib_module_names


def test_the_independence_scan_covers_the_interpreter_and_the_units_verifier(tmp_path):
    """The real files pass, and each one is named once it reaches for the other side."""
    shutil.copy(ROOT / "books.yaml", tmp_path)
    for folder in ("variants", f"units/{UNIT.name}"):
        shutil.copytree(ROOT / "acsl" / folder, tmp_path / "acsl" / folder)
    generator, verifier = "acsl/variants/lisp.py", f"acsl/units/{UNIT.name}/assets/verify/lisp_eval.py"
    assert generator_findings(tmp_path, "acsl") == verifier_findings(tmp_path, "acsl") == []
    for path, line in ((generator, "import lisp_eval"), (verifier, "from variants import lisp")):
        with (tmp_path / path).open("a", encoding="utf-8") as file:
            file.write(f"\n{line}\n")
    found, = generator_findings(tmp_path, "acsl")
    assert found.startswith(f"FAIL: {generator}: imports lisp_eval")
    found, = verifier_findings(tmp_path, "acsl")
    assert found.startswith(f"FAIL: {verifier}: imports the generators: variants.lisp")
