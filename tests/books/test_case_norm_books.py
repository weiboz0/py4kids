"""The real books' half of `tests/test_case_norm.py` (plan sep-020)."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import pytest
from test_case_norm import CaseError, _run, cn

ROOT = Path(__file__).resolve().parents[2]
UNITS = ROOT / "python-concepts" / "units"


def _code_cells(path: Path) -> dict[int, list[str]]:
    """Each `## Exercise N`'s code cells (non-empty), in order."""
    cells: dict[int, list[str]] = {}
    current = None
    for cell in json.loads(path.read_text(encoding="utf-8"))["cells"]:
        source = "".join(cell["source"])
        if cell["cell_type"] == "markdown":
            match = re.match(r"## Exercise (\d+)", source)
            if match:
                current = int(match.group(1))
                cells[current] = []
        elif current is not None and source.strip():
            cells[current].append(source)
    return cells


def _starter(unit: str, n: int) -> str:
    return _code_cells(UNITS / unit / "exercises.ipynb")[n][0]


def _solution(unit: str, n: int) -> str:
    return _code_cells(UNITS / unit / "solutions.ipynb")[n][0]


def _leading_givens(starter: str) -> list[str]:
    """The starter's leading run of `name = <literal>` lines (what an author would declare)."""
    names = []
    for line in starter.split("\n"):
        match = re.match(r"(\w+)\s*=(?!=)\s*(.+)$", line)
        if not match:
            break
        try:
            ast.literal_eval(match.group(2))
        except (ValueError, SyntaxError):
            break
        names.append(match.group(1))
    return names


UNIT_03 = "unit-03-decisions"
UNIT_03_NUMBERS = sorted(_code_cells(UNITS / UNIT_03 / "solutions.ipynb"))


def test_unit_03_has_21_single_cell_solutions():
    cells = _code_cells(UNITS / UNIT_03 / "solutions.ipynb")
    assert UNIT_03_NUMBERS == list(range(1, 22))
    assert all(len(cells[n]) == 1 for n in UNIT_03_NUMBERS)


@pytest.mark.parametrize("n", UNIT_03_NUMBERS)
def test_unit_03_solution_through_replace_given_and_strip(n):
    starter, solution = _starter(UNIT_03, n), _solution(UNIT_03, n)
    names = _leading_givens(starter)
    assert names, f"exercise {n} has no leading givens"
    values = cn.given_values(starter, names)
    block, _body = cn.split_given(starter, names)
    assert block and starter.startswith(block)
    # Only top-level asserts: none nested in a block.
    tree = ast.parse(solution)
    nested = [node for stmt in tree.body if not isinstance(stmt, ast.Assert)
              for node in ast.walk(stmt) if isinstance(node, ast.Assert)]
    assert not nested
    transformed = cn.strip_top_level_asserts(cn.replace_given(solution, names, values))
    assert transformed.count("\n") == solution.count("\n")
    new_tree = ast.parse(transformed)
    assert not any(isinstance(s, ast.Assert) for s in new_tree.body)
    assert _run(transformed) == _run(solution)
    assert cn.redefines(cn.split_given(solution, names)[1], names) == []


# --- the five debug starters that do not parse -------------------------------------------------


@pytest.mark.parametrize("unit, n, names, values", [
    ("unit-01-output-and-variables", 6, [], {}),
    ("unit-01-output-and-variables", 20, ["activity_name", "room_name"],
     {"activity_name": "Puzzle Lab", "room_name": "Room B"}),
    ("unit-03-decisions", 6, ["score"], {"score": 90}),
    ("unit-04-loops-and-counting", 22, ["n"], {"n": 3}),
    ("unit-04-loops-and-counting", 23, ["last"], {"last": 3}),
])
def test_the_five_unparsable_debug_starters_split(unit, n, names, values):
    starter = _starter(unit, n)
    with pytest.raises(SyntaxError):
        ast.parse(starter)
    block, body = cn.split_given(starter, names)
    ast.parse(block)  # the Given block itself always parses
    assert cn.given_values(starter, names) == values
    assert body.strip() and body in starter
    assert starter.startswith(block) or not names
    with pytest.raises(SyntaxError):
        ast.parse(body)  # the broken part is the student's to repair
    if not names:
        with pytest.raises(CaseError):
            cn.split_given(starter, ["anything"])
