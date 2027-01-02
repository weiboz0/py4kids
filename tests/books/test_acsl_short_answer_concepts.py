"""ACSL short-answer concept overrides (plan acsl-cases-001 Phase A.4).

A unit short answer whose detected concepts are empty takes its unit's `introduces:` concepts at
export (else the book-owned `practices:`). Where that default is wrong, the item's heading cell
carries `metadata.concepts`, which the exporter honours as is. The table of every item is
docs/plans/acsl-cases/companions/acsl-cases-001-attribution.md.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tools.export.items import entry_items, item_concept_findings

REPO = Path(__file__).resolve().parents[2]
UNITS = REPO / "acsl" / "units"
TRACE = ["acsl-pseudocode", "code-tracing"]

# unit -> {exercise number: authored concepts}; every other short answer takes the default.
# A Python-only trace (content review, [codex] MUST 4): the student reads no ACSL pseudocode, so
# `code-tracing` alone (with `grid-2d` for a 2D grid), never `acsl-pseudocode`.
PY = ["code-tracing"]
PY_GRID = ["code-tracing", "grid-2d"]

OVERRIDES = {
    "unit-00-acsl-foundations": {
        1: ["input-parse", "str-split"],
        3: ["input-parse", "str-split"],
        6: ["input-parse"],
        9: ["input-parse", "str-split", "tuple"],
    },
    "unit-03-wdtpd-branching": {
        **{n: TRACE for n in (2, 4, 7, 8, 10, 11, 15)},
        **{n: PY for n in (1, 3, 5, 9, 14, 17)},
        12: PY_GRID,
    },
    "unit-06-wdtpd-looping": {n: PY for n in (2, 5, 9, 13, 15)},
    "unit-09-data-structures": {
        n: ["acsl-data-structures"] for n in (1, 2, 3, 4, 5, 6, 9, 10, 13, 14, 15, 18, 19)
    },
    "unit-10-wdtpd-arrays": {
        **{n: TRACE for n in (1, 3, 4, 6, 7, 10, 11, 18)},
        **{n: PY for n in (2, 5, 9)},
        **{n: PY_GRID for n in (12, 15)},
    },
    "unit-14-wdtpd-strings": {n: PY for n in (2, 5, 9, 12, 15)},
}


def test_override_count():
    assert sum(len(numbers) for numbers in OVERRIDES.values()) == 54


@pytest.mark.parametrize("unit", sorted(OVERRIDES))
def test_overrides_are_authored_and_honoured(unit):
    items = entry_items(REPO, "acsl", UNITS / unit, "unit")
    assert item_concept_findings(REPO, "acsl", items) == []
    # Program items may carry their own authored concepts; only the short answers are counted.
    authored = {item.number: item for item in items
                if "check-answer" in item.heading_cell.metadata.get("tags", [])
                and "concepts" in item.heading_cell.metadata}
    assert sorted(authored) == sorted(OVERRIDES[unit])
    for number, concepts in OVERRIDES[unit].items():
        assert sorted(authored[number].concepts) == sorted(concepts), (unit, number)


# ACSL pseudocode, as the book writes it in a non-Python fence.
PSEUDO = re.compile(r"\b(INPUT|OUTPUT|END IF|END WHILE|THEN|NEXT|ELSE IF)\b|\bFOR \w+ = ")
FENCE = re.compile(r"```([^\n]*)\n(.*?)```", re.DOTALL)


def _reads_acsl_pseudocode(statement: str) -> bool:
    return any("python" not in lang and PSEUDO.search(body) for lang, body in FENCE.findall(statement))


def test_acsl_pseudocode_only_where_the_student_reads_it():
    """Every unit short answer attributed `acsl-pseudocode` shows an ACSL pseudocode program, and
    every short answer that shows one, in a unit that teaches or practises it, carries the id."""
    wrong = []
    units = sorted(UNITS.glob("unit-*"))
    assert units
    for unit in units:
        for item in entry_items(REPO, "acsl", unit, "unit"):
            if "check-answer" not in item.heading_cell.metadata.get("tags", []):
                continue
            pseudo = _reads_acsl_pseudocode(item.statement_source)
            if ("acsl-pseudocode" in item.concepts) != pseudo and (
                    "acsl-pseudocode" in item.concepts or "code-tracing" in item.concepts):
                wrong.append(f"{unit.name} {item.number}: {item.concepts} (pseudocode: {pseudo})")
    assert wrong == []
