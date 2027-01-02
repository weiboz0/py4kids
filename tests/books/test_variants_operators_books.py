"""The real books' half of `tests/test_variants_operators.py` (plan sep-020)."""

from pathlib import Path

import pytest
from test_variants_operators import UNIT_08
from variants_helpers import build

from tools.variants.build import short_answers
from tools.variants.markdown import Slot, Statement
from tools.variants.operators import OPERATORS, is_expression
from tools.variants.spec import load_lexicon

ROOT = Path(__file__).resolve().parents[2]
LEXICON = load_lexicon(ROOT / "acsl/variants", [
    path.name for path in (ROOT / "acsl/units").iterdir()])[0].for_unit(UNIT_08)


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
