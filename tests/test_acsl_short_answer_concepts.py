"""ACSL short-answer concept overrides (plan acsl-cases-001 Phase A.4).

A unit short answer whose detected concepts are empty takes its unit's `introduces:` concepts at
export (else the book-owned `practices:`). Where that default is wrong, the item's heading cell
carries `metadata.concepts`, which the exporter honours as is. The table of every item is
docs/plans/acsl-cases/companions/acsl-cases-001-attribution.md.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.export.items import entry_items, item_concept_findings

REPO = Path(__file__).resolve().parents[1]
UNITS = REPO / "acsl" / "units"
TRACE = ["acsl-pseudocode", "code-tracing"]

# unit -> {exercise number: authored concepts}; every other short answer takes the default.
OVERRIDES = {
    "unit-00-acsl-foundations": {
        1: ["input-parse", "str-split"],
        3: ["input-parse", "str-split"],
        6: ["input-parse"],
        9: ["input-parse", "str-split", "tuple"],
    },
    "unit-03-wdtpd-branching": {n: TRACE for n in (1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 14, 15, 17)},
    "unit-09-data-structures": {
        n: ["acsl-data-structures"] for n in (1, 2, 3, 4, 5, 6, 9, 10, 13, 14, 15, 18, 19)
    },
    "unit-10-wdtpd-arrays": {n: TRACE for n in (1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 18)},
}


def test_override_count():
    assert sum(len(numbers) for numbers in OVERRIDES.values()) == 41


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
