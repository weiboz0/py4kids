"""The drawn variants of the real ACSL items (plan sav-001 Part 4): what the content gate asked for."""

import importlib.util
import re
from pathlib import Path

import pytest
import yaml

from tools.variants.build import book_variants

ROOT = Path(__file__).resolve().parents[2]
UNIT_01 = ROOT / "acsl" / "units" / "unit-01-computer-number-systems"
SPEC = importlib.util.spec_from_file_location("acsl_variants_base", ROOT / "acsl/variants/base.py")
OTHER = {"L": "R", "R": "L"}


@pytest.fixture(scope="module")
def made():
    variants, findings = book_variants(ROOT, "acsl")
    assert findings == []
    items = {(key.split("/")[1][:7], key.rsplit("/", 1)[-1]): item
             for key, item in variants.items()}
    assert len(items) == len(variants)  # item ids repeat across units
    return items


def circulate(side: str, amount: int, bits: str) -> str:
    turn = (amount if side == "L" else -amount) % len(bits)
    return bits[turn:] + bits[:turn]


def right_to_left(values: dict, side: str) -> str:
    """`LSHIFT{s} NOT {side}CIRC{r} {a}`, worked here without the generator."""
    turned = circulate(side, int(values["r"][1:]), values["a"])
    flipped = turned.translate(str.maketrans("01", "10"))
    shift = int(values["s"][1:])
    return flipped[shift:] + "0" * shift


def test_circulating_the_wrong_way_changes_the_answer(made):
    for variant in made["unit-05", "e-012"].variants:
        side, amount, bits = re.search(r"([LR])CIRC-(\d+) ([01]+)", variant.statement_md).groups()
        assert variant.answer == circulate(side, int(amount), bits)
        assert variant.answer != circulate(OTHER[side], int(amount), bits)
    for variant in made["unit-05", "e-016"].variants:
        assert "NOT RCIRC-" in variant.statement_md
        assert variant.answer == right_to_left(variant.values, "R")
        assert variant.answer != right_to_left(variant.values, "L")


def test_every_circulate_item_but_one_keeps_the_direction_rule():
    """e-032's authored values do not meet it, so it cannot register it."""
    path = ROOT / "acsl/units/unit-05-bit-string-flicking/variants.yaml"
    items = yaml.safe_load(path.read_text(encoding="utf-8"))["items"]
    circulates = {name for name, entry in items.items() if "CIRC" in str(entry.get("params"))}
    ruled = {name for name, entry in items.items() if "direction_matters" in entry["invariants"]}
    assert circulates - ruled == {"e-032"} and ruled <= circulates


def test_right_to_left_keeps_its_answers_varied(made):
    assert len({variant.answer for variant in made["unit-05", "e-016"].variants}) >= 5


def test_undo_the_xor_never_has_a_plain_answer(made):
    for variant in made["unit-05", "e-024"].variants:
        assert set(variant.answer) == {"0", "1"}


@pytest.mark.parametrize(("item", "family", "params", "values"), [
    ("e-048", "add", {"taught": [{"a": "1011", "b": "110"}]}, {"a": "1011", "b": "110"}),
    ("e-074", "fraction_to_decimal", {"taught": [{"n": "0.24"}]}, {"n": "0.24"}),
    ("e-076", "fraction_to_decimal", {"taught": [{"n": "0.4C"}]}, {"n": "0.4C"}),
])
def test_no_version_repeats_what_the_lesson_works_out(made, item, family, params, values):
    assert all(variant.values != values for variant in made["unit-01", item].variants)
    base = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(base)
    check = getattr(base, family).INVARIANTS["not_taught"]
    assert not check(values, params) and check(values, {})
    registered = yaml.safe_load((UNIT_01 / "variants.yaml").read_text(encoding="utf-8"))["items"]
    entry = registered[item]
    assert entry["params"]["taught"] == params["taught"] and "not_taught" in entry["invariants"]


def test_no_item_lists_a_boundary_fixture_twice(made):
    for name, item in made.items():
        statements = [fixture.statement_md for fixture in item.boundaries]
        assert len(set(statements)) == len(statements), name
