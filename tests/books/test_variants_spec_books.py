"""The real books' half of `tests/test_variants_spec.py` (plan sep-020)."""

from pathlib import Path

from tools.variants.build import short_answers
from tools.variants.programs import OPCODES, RESERVED
from tools.variants.spec import load_lexicon, load_spec

ROOT = Path(__file__).resolve().parents[2]


def test_every_acsl_unit_with_short_answers_is_complete():
    """Plan sav-009 registered the last ones."""
    items = {unit: short_answers(ROOT, "acsl", unit)[0] for unit in (ROOT / "acsl/units").iterdir()}
    units = {unit for unit, found in items.items() if found}
    assert len(units) == 16
    for unit in units:
        spec, findings = load_spec(unit / "variants.yaml")
        assert findings == [] and spec.complete and set(spec.entries) == set(items[unit]), unit.name


def test_the_books_lexicon_has_entries_for_twelve_units():
    """`-` is an operator in Unit 04 and part of a numeral in Units 01 and 05."""
    units = [path.name for path in (ROOT / "acsl/units").iterdir()]
    lexicon, findings = load_lexicon(ROOT / "acsl/variants", units)
    assert findings == [] and set(lexicon.units) == {
        "unit-00-acsl-foundations",
        "unit-02-recursive-functions", "unit-03-wdtpd-branching", "unit-14-wdtpd-strings",
        "unit-04-prefix-infix-postfix",
        "unit-06-wdtpd-looping", "unit-07-lisp", "unit-10-wdtpd-arrays",
        "unit-08-boolean-algebra", "unit-09-data-structures", "unit-13-digital-electronics",
        "unit-15-assembly-language"}
    for sign in ("*", "/", "-", "↑", "^", "(", ")"):
        assert lexicon.for_unit("unit-04-prefix-infix-postfix").spans(sign) == [(0, 1)]
    for word in ("if", "and", "or", "mod", "abs", "floor", "<", ">", "=", "*", "+"):
        assert lexicon.for_unit("unit-02-recursive-functions").spans(word) == [(0, len(word))]
    for word in (*RESERVED - {"-"}, "true", "'", "(", ")"):
        assert lexicon.for_unit("unit-07-lisp").spans(word) == [(0, len(word))]
    assert lexicon.for_unit("unit-07-lisp").spans("-11") == []
    for word in ("PUSH", "POP", "NIL", "-", "*", "+", "="):
        assert lexicon.for_unit("unit-09-data-structures").spans(word) == [(0, len(word))]
    for sign in ("*", "+", "⊕", "⊙", "~", "(", ")"):
        assert lexicon.for_unit("unit-08-boolean-algebra").spans(sign) == [(0, 1)]
    for word in ("NOT", "AND", "NAND", "OR", "NOR", "XOR", "XNOR", "INPUTS", "GATE"):
        assert lexicon.for_unit("unit-13-digital-electronics").spans(word) == [(0, len(word))]
    for word in OPCODES:
        assert lexicon.for_unit("unit-15-assembly-language").spans(word) == [(0, len(word))]
        assert lexicon.for_unit("unit-03-x").spans(word) == []
    for unit in ("unit-01-computer-number-systems", "unit-05-bit-string-flicking"):
        assert lexicon.for_unit(unit).spans("-11 11/16") == []
