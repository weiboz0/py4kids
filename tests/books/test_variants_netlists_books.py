"""The real books' half of `tests/test_variants_netlists.py` (plan sep-020)."""

from pathlib import Path

from test_variants_netlists import FEW, UNIT_13, circuit

from tools.variants import netlists
from tools.variants.build import short_answers
from tools.variants.markdown import Statement
from tools.variants.spec import load_lexicon

ROOT = Path(__file__).resolve().parents[2]
LEXICON = load_lexicon(ROOT / "acsl/variants", [
    path.name for path in (ROOT / "acsl/units").iterdir()])[0].for_unit(UNIT_13)
REGISTERED = ("e-002", "e-004", "e-006", "e-008", "e-014", "e-026", "e-028", "e-030", "e-032",
              "e-034", "e-042", "u13t01")


def test_every_registered_fence_of_unit_13_is_a_netlist():
    items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units" / UNIT_13)
    assert len(items) == 18
    for name in REGISTERED:
        fence, = Statement(items[name].statement_md).fences
        assert netlists.grammar_problems(fence.content) == [], name


def test_a_gate_name_is_an_operator_of_the_unit(tmp_path):
    made, problems = circuit(tmp_path, ("NOR", "v", [1]), sample=FEW, lexicon=LEXICON)
    assert made is None and "slot 'v' covers part of the operator 'NOR'" in problems
