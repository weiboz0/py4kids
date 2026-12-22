"""The drawn variants of the real ACSL items (plan sav-001 Part 4): what the content gate asked for."""

import re
from pathlib import Path

import pytest

from tools.variants.build import book_variants

ROOT = Path(__file__).resolve().parents[1]
OTHER = {"L": "R", "R": "L"}


@pytest.fixture(scope="module")
def made():
    variants, findings = book_variants(ROOT, "acsl")
    assert findings == []
    return {key.rsplit("/", 1)[-1] if "unit-05" in key else f"u1 {key.rsplit('/', 1)[-1]}": item
            for key, item in variants.items()}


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
    for variant in made["e-012"].variants:
        side, amount, bits = re.search(r"([LR])CIRC-(\d+) ([01]+)", variant.statement_md).groups()
        assert variant.answer == circulate(side, int(amount), bits)
        assert variant.answer != circulate(OTHER[side], int(amount), bits)
    for variant in made["e-016"].variants:
        assert "NOT RCIRC-" in variant.statement_md
        assert variant.answer == right_to_left(variant.values, "R")
        assert variant.answer != right_to_left(variant.values, "L")


def test_right_to_left_keeps_its_answers_varied(made):
    assert len({variant.answer for variant in made["e-016"].variants}) >= 5


def test_undo_the_xor_never_has_a_plain_answer(made):
    for variant in made["e-024"].variants:
        assert set(variant.answer) == {"0", "1"}


def test_octal_fraction_never_repeats_the_lessons_example(made):
    assert all("0.24" not in variant.statement_md for variant in made["u1 e-074"].variants)


def test_no_item_lists_a_boundary_fixture_twice(made):
    for name, item in made.items():
        statements = [fixture.statement_md for fixture in item.boundaries]
        assert len(set(statements)) == len(statements), name
