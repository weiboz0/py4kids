"""Operator slots of a Boolean expression, and a family's `key` (design 018 D2 v15; plan sav-003
Part 3)."""

from pathlib import Path

import pytest
from variants_helpers import build, family, only

from tools.variants.build import short_answers
from tools.variants.markdown import Slot, Statement
from tools.variants.operators import OPERATORS, is_expression
from tools.variants.spec import Lexicon, load_lexicon

ROOT = Path(__file__).resolve().parents[1]
UNIT_08 = "unit-08-boolean-algebra"
LEXICON = load_lexicon(ROOT / "acsl/variants", [
    path.name for path in (ROOT / "acsl/units").iterdir()])[0].for_unit(UNIT_08)
ALL = list(OPERATORS)
# The result column of `l o r`, worked with Python's own operators. It never raises, so a wrong value
# reaches the builder.
TOP = """
def column(values):
    if values['o'] not in tuple('*+⊕⊙') or not {values.get('l', 'A'), values.get('r', 'B')} <= {'A', 'B'}:
        return '0000'
    work = {'*': lambda a, b: a & b, '+': lambda a, b: a | b,
            '⊕': lambda a, b: a ^ b, '⊙': lambda a, b: 1 - (a ^ b)}[values['o']]
    rows = [dict(A=a, B=b) for a in (0, 1) for b in (0, 1)]
    return ''.join(str(work(row[values.get('l', 'A')], row[values.get('r', 'B')])) for row in rows)
"""
KEY = "values['o'].join(sorted([values['l'], values['r']]))"
SPREAD = "{'l': draw.pick('AB'), 'o': draw.pick('*+⊕⊙'), 'r': draw.pick('AB')}"
DISTINCT = "{'domain': lambda v, p: v['l'] != v['r']}"


def slot(text: str, name: str, at: list[int], *keep: int, **syntax) -> dict:
    return {"text": text, "as": name, "at": at, "keep": list(keep),
            **(syntax or {"pattern": "[A-D]"})}


def whole(tmp_path, sample: str = SPREAD, **changes):
    """`A * B` with both letters and the operator as slots."""
    parts = {name: changes.pop(name) for name in ("key", "invariants", "answer")
             if name in changes}
    code = family(sample, parts.pop("answer", "column(values)"), top=TOP,
                  boundaries="[{'l': 'A', 'o': '+', 'r': 'B'}]",
                  **{"invariants": DISTINCT, **parts})
    changes = {"statement": "Give the result column of `A * B`.", "canonical": "0001",
               "bind": [slot("A", "l", [1]), slot("*", "o", [1], operators=ALL),
                        slot("B", "r", [1])],
               "example": {"l": "A", "o": "*", "r": "B"}, "lexicon": LEXICON, **changes}
    return build(tmp_path, code, **changes)


def one(tmp_path, statement: str, sample: str = "{'o': draw.pick('*+⊕⊙')}", *, at: int = 1,
        keep: tuple = (), more: tuple = (), text: str = "*", **changes):
    """An item with one operator slot, and `more` bindings."""
    example = {"o": text, **{binding["as"]: binding["text"] for binding in more}}
    code = family(sample, "column(values)", top=TOP, boundaries=f"[{example!r}]")
    return build(tmp_path, code, **{
        "statement": statement, "canonical": "0001", "count": 4, "lexicon": LEXICON,
        "bind": [slot(text, "o", [at], *keep, operators=ALL), *more], "example": example,
        **changes})


# --- the expression --------------------------------------------------------------------------------


@pytest.mark.parametrize("text", [
    "A", "~A", "A * B", "~A + A * ~B", "~(~(A * ~B) + ~(B + C)) + ~A * ~~C", "(A ⊙ B) ⊕ C * ~A",
    "(A)", "A*B"])
def test_a_boolean_expression(text):
    assert is_expression(text)


@pytest.mark.parametrize("text", [
    "", " ", "A *", "* A", "A * + B", "AB", "A B", "A ~B", "A~", "(A", "A)", "()", ")A(", "(A,B)",
    "A = 1", "A & B", "A - B", "a * b", "A * 1", "A AND B", "~", "(A) (B)", "A\n* B"])
def test_no_boolean_expression(text):
    assert not is_expression(text)


def test_every_expression_registered_in_unit_08_parses():
    """The 19 items of plan sav-003: each statement holds one code span with an operator."""
    items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units" / UNIT_08)
    exempt = {"e-002", "e-010", "e-016", "e-020", "e-034"}
    assert exempt <= set(items) and len(items) == 24
    for name in set(items) - exempt:
        statement = Statement(items[name].statement_md)
        spans = {statement.code_around(Slot("o", at, at + 1))
                 for at, sign in enumerate(statement.source) if sign in OPERATORS}
        assert len(spans) == 1 and is_expression(spans.pop()), name


# --- the slots ---------------------------------------------------------------------------------------


def test_an_operator_slot_takes_every_listed_operator(tmp_path):
    made, problems = whole(tmp_path, count=8)
    assert problems == []
    assert {variant.values["o"] for variant in made.variants} == set(ALL)
    for variant in made.variants:
        values = variant.values
        assert variant.text == (
            f"Give the result column of {values['l']} {values['o']} {values['r']}.")


def test_the_other_operators_stay_in_their_places(tmp_path):
    source = "Give the column of `~(A + B) * (A * B)`, not `A + B`."
    made, problems = one(tmp_path, source, keep=(2,))
    assert problems == []
    assert {variant.values["o"] for variant in made.variants} == {"+", "⊕", "⊙"}
    for variant in made.variants:
        assert variant.statement_md == source.replace(") * (", f") {variant.values['o']} (")


def test_a_real_statement_with_every_operator_as_a_slot(tmp_path):
    """Unit 08 e-042: seven operators, brackets and NOT signs, and `(A,B,C,D)` in the prose."""
    items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units" / UNIT_08)
    source = items["e-042"].statement_md
    signs = [sign for sign in source if sign in OPERATORS]
    assert signs == ["⊕", "*", "+", "+", "+", "*", "*"]
    # Each slot is one occurrence of its sign, and the sign's other slots account for the rest.
    bind = [slot(sign, f"o{number}", [signs[:number + 1].count(sign)], operators=ALL)
            for number, sign in enumerate(signs)]
    example = {binding["as"]: binding["text"] for binding in bind}
    sample = f"{{name: draw.pick('*+⊕⊙') for name in {list(example)!r}}}"
    code = family(sample, f"'ok' if values == {example!r} else 'no'", boundaries=f"[{example!r}]")
    made, problems = build(tmp_path, code, statement=source, canonical="ok", bind=bind,
                           example=example, answer_pattern="ok|no", lexicon=LEXICON)
    assert problems == [] and len(made.variants) == 9
    for variant in made.variants:
        shown = iter(variant.values[f"o{number}"] for number in range(7))
        assert variant.statement_md == "".join(
            next(shown) if sign in OPERATORS else sign for sign in source)


@pytest.mark.parametrize(("statement", "changes", "message"), [
    ("Work out A * B.", {}, "operator slot 'o' is not in a code span"),
    ("Work out **A * B**.", {}, "operator slot 'o' is not in a code span"),
    ("Work out `3 * 4`.", {}, "slot 'o': operators: '3 * 4' is not a Boolean expression"),
    ("Work out `AB * C`.", {}, "slot 'o': operators: 'AB * C' is not a Boolean expression"),
    ("Is `A * B = 1`?", {}, "slot 'o': operators: 'A * B = 1' is not a Boolean expression"),
    ("Work out `(A * B`.", {}, "slot 'o': operators: '(A * B' is not a Boolean expression"),
    ("Run it.\n\n```text\nA * B\n```", {}, "the statement has a fence, and the entry has no"),
])
def test_an_operator_slot_outside_an_expression_fails(tmp_path, statement, changes, message):
    made, problems = one(tmp_path, statement, **changes)
    assert made is None and any(message in problem for problem in problems)


@pytest.mark.parametrize(("text", "at", "covered"), [
    ("*", 1, "*"), ("+", 1, "+"), ("~", 1, "~"), ("(", 1, "("), (")", 1, ")"), ("⊙", 1, "⊙"),
    ("A * B", 1, "*"),
])
def test_an_undeclared_slot_over_an_operator_fails(tmp_path, monkeypatch, text, at, covered):
    monkeypatch.setattr("tools.variants.spec.pattern_problem", lambda pattern: None)
    made, problems = build(tmp_path, statement="Work out `~(A * B) + C ⊙ D`.", lexicon=LEXICON,
                           bind=[{"text": text, "as": "x", "at": [at], "pattern": r"[\s\S]{1,9}"}],
                           example={"x": text})
    assert made is None
    assert f"slot 'x' covers part of the operator {covered!r}" in problems


def test_an_undeclared_slot_may_not_take_an_operator(tmp_path):
    made, problems = whole(tmp_path, "{'l': '*', 'o': '+', 'r': 'A'}",
                           bind=[slot("A", "l", [1], pattern="[A*]"),
                                 slot("*", "o", [1], operators=ALL), slot("B", "r", [1])])
    assert made is None
    assert only(problems) == ("variant 2, attempt 0: the value '*' of 'l' holds an operator of the "
                              "lexicon")


@pytest.mark.parametrize("value", ["~", "&", "* ~", "(", ""])
def test_an_operator_slot_takes_no_other_value(tmp_path, value):
    made, problems = one(tmp_path, "Work out `A * B`.", f"{{'o': {value!r}}}")
    assert made is None and f"the value {value!r} of 'o' does not match its pattern" in only(problems)


@pytest.mark.parametrize(("value", "message"), [
    ("AB", "'AB * B' is not a Boolean expression"),
    ("7", "'7 * B' is not a Boolean expression"),
    ("~A", "the values change a NOT sign or a bracket of 'A * B'"),
    ("(A)", "the values change a NOT sign or a bracket of 'A * B'"),
])
def test_the_expression_is_checked_again_with_its_values(tmp_path, value, message):
    """Even without the lexicon, which would refuse a sign first."""
    more = (slot("A", "l", [1], pattern="[A-Z0-9~()]{1,3}"),)
    made, problems = one(tmp_path, "Work out `A * B`.", f"{{'o': '*', 'l': {value!r}}}", more=more,
                         lexicon=Lexicon(frozenset(), ()))
    assert made is None
    assert only(problems).startswith("variant 2, attempt 0: ") and message in only(problems)


def test_a_value_may_not_complete_a_keyword_outside_the_slots(tmp_path):
    made, problems = build(tmp_path, family("{'x': 'D'}", "'0100'", boundaries="[{'x': 'E'}]"),
                           statement="Is it `ANY`?", example={"x": "Y"},
                           bind=[slot("Y", "x", [1], pattern="[A-Z]")])
    assert made is None
    assert only(problems) == ("variant 2, attempt 0: the values change the lexicon's operators "
                              "outside the operator slots")


# --- `key` ----------------------------------------------------------------------------------------------


def reasons(made) -> set[str]:
    return {reason for _, _, reason in made.rejected}


def test_swapped_operands_are_one_question(tmp_path):
    """Two letters and four operators show eight statements, of four questions."""
    assert len(whole(tmp_path, count=8)[0].variants) == 7
    made, problems = whole(tmp_path, count=4, key=KEY)
    assert problems == [] and "duplicate" in reasons(made)
    assert {variant.values["o"] for variant in made.variants} == {"+", "⊕", "⊙"}
    _, problems = whole(tmp_path, count=5, key=KEY)
    assert "variant 5: no draw is accepted in 1000 attempts (duplicate" in only(problems)


def test_a_swap_of_the_authored_question_is_a_duplicate(tmp_path):
    sample = ("dict(zip('lor', draw.pick(['B*A', 'A+B', 'B⊕A', 'A⊙B'])))")
    made, problems = whole(tmp_path, sample, count=4, key=KEY)
    assert problems == [] and "duplicate" in reasons(made)
    assert "*" not in {variant.values["o"] for variant in made.variants}


def test_a_family_without_a_key_builds_as_before(tmp_path):
    """A key that tells every statement apart changes nothing either."""
    plain, _ = whole(tmp_path, count=8)
    keyed, _ = whole(tmp_path, count=8, key="''.join(values[name] for name in 'lor')")
    assert plain == keyed


@pytest.mark.parametrize("key", ["[values['o']]", "None", "7"])
def test_a_key_is_a_string(tmp_path, key):
    made, problems = whole(tmp_path, key=key)
    assert made is None
    assert only(problems).startswith("the example: the generator's key ")
    assert only(problems).endswith("is not a string")


def test_a_drawn_key_is_a_string(tmp_path):
    made, problems = whole(tmp_path, "{'l': 'A', 'o': '+', 'r': 'B'}",
                           key="'and' if values['o'] == '*' else ['or']")
    assert made is None
    assert only(problems) == "variant 2, attempt 0: the generator's key ['or'] is not a string"


def test_a_key_is_never_asked_where_an_invariant_fails(tmp_path):
    made, problems = whole(tmp_path, count=4,
                           key=f"{KEY} if values['l'] != values['r'] else [][0]")
    assert problems == [] and "invariant domain" in reasons(made)


def test_a_key_that_raises_fails(tmp_path):
    _, problems = whole(tmp_path, key="[][0]")
    assert "the example: the generator failed: IndexError" in only(problems)
