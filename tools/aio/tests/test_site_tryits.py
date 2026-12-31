"""In-class Try-its of an aio book in the site bundle (plan aio-007 Phase D): their panels and items, their
cases, the markers, and what must never leave `lesson-solutions.ipynb`.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from conftest import ROOT
from site_fixture import stream, write_yaml
from test_site_cases import Book
from tryit_fixture import ANSWER, CENTRE, HIDDEN, RANK, SPREAD, cell, tryit, write_cells

pytestmark = pytest.mark.skipif(not (ROOT / "runner" / "packages.json").is_file(),
                                reason="this repository has no runner (py4aio)")

ENTRY_ID = "01-F1-alpha"
PART = "lessons/01-first.ipynb"


def code(name: str, source: str, output: str) -> dict:
    return {**cell(name, "code", source), "outputs": [stream(output)]}


class TryItBook(Book):
    """`test_site_cases.Book` with three Try-its: a function in the overview, and a program and a short
    answer in the session, whose code cells have stored outputs."""

    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        super().__init__(tmp_path, monkeypatch)
        centre, rank, spread = (copy.deepcopy(one) for one in (CENTRE, RANK, SPREAD))
        self.entries = {"t-rank": {**rank["entry"], "concept": "alpha-idea"},
                        "t-centre": {**centre["entry"], "concept": "alpha-idea"},
                        "t-spread": {**spread["entry"], "concept": "beta-idea"}}
        self.lessons = {
            "lesson.ipynb": [
                cell("o0", "markdown", "# F1-alpha — Alpha Basics (Unit Overview)\n\n## Ranks\n\nOVERVIEW."),
                tryit("t-rank", "the best few", "Write `top(values, count)`: where the largest stand."),
                cell("t-rank-code", "code", rank["starter"])],
            PART: [
                cell("a0", "markdown", "# F1-alpha — Session 1: First Steps"),
                cell("a1", "markdown", "## Centring\n\nTake the mean away.", teaches=["alpha-idea"]),
                code("a2", "import numpy as np\n\nraw = np.array([1.0, 2.0])\nprint(raw.mean())", "FIRST\n"),
                tryit("t-centre", "centre the prices", "Set `centred`, and `width`, its range."),
                cell("t-centre-code", "code", centre["starter"]),
                cell("a3", "markdown", "## Spread\n\nThe range.", teaches=["beta-idea"]),
                code("a4", "low = raw.min()\nprint(low)", "SECOND\n"),
                tryit("t-spread", "a range by hand", "What is the range of 2, 9 and 4?"),
                cell("t-spread-answer", "markdown", ANSWER),
                code("a5", "print(raw.max())", "THIRD\n")]}
        self.solutions = [
            cell("s0", "markdown", "# F1-alpha — Lesson solutions"),
            cell("s7", "markdown", "#### Try it: the best few", tryit="t-rank"),
            cell("s8", "code", rank["solution"]),
            cell("s1", "markdown", "#### Try it: centre the prices", tryit="t-centre"),
            cell("s2", "code", centre["solution"]),
            cell("s3", "markdown", f"#### Try it: a range by hand\n\n{spread['heading']}", tryit="t-spread"),
            cell("s4", "code", spread["verify"], tags=["verify"])]

    def find(self, name: str) -> dict:
        return next(one for cells in (*self.lessons.values(), self.solutions) for one in cells
                    if one["id"] == name)

    def write(self) -> None:
        for part, cells in self.lessons.items():
            write_cells(self.unit / part, cells)
        write_cells(self.unit / "lesson-solutions.ipynb", self.solutions)
        super().write()

    def write_cases(self) -> None:
        write_yaml(self.unit / "cases.yaml", {"cases_version": 1, "unit": "F1-alpha", "items": self.items,
                                              "try-its": self.entries})

    def document(self) -> dict:
        self.write()
        self.made = self.exporter()
        return self.made.export().documents[f"entries/{ENTRY_ID}.json"]


@pytest.fixture
def book(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TryItBook:
    return TryItBook(tmp_path, monkeypatch)


# --- its cases ---------------------------------------------------------------------------------------------


def test_a_tryits_cases_read_its_own_cells_and_not_the_lesson(book: TryItBook) -> None:
    book.write()
    cased = book.exporter().cased
    assert set(cased) == {"F1-p03", "F1-p02", "t-rank", "t-centre"}
    centre = cased["t-centre"]
    assert centre.split.given == "import numpy as np\n\nprices = np.array([4.0, 7.0, 10.0])\n"
    assert "raw" not in json.dumps(centre.program()) and HIDDEN not in json.dumps(centre.program())
    assert centre.checklist() == []
