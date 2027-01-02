"""The real books' half of `tests/test_site_answers.py` (plan sep-020)."""

import re
from pathlib import Path

import nbformat
import pytest

from tools.books import book_path, publication_config
from tools.export import answers
from tools.export.items import entry_content
from tools.publish import answer_key, entries, group_title, item_groups, student_answer_text

ROOT = Path(__file__).resolve().parents[2]


def _appendix_slices(entry: Path, lesson_heading: str | None) -> dict[int, str]:
    """Each odd exercise's text in the Student Book appendix (`answer_key(..., 'student')`)."""
    notebook = nbformat.read(entry / "exercises.ipynb", as_version=4)
    items = [{"number": g["number"], "title": group_title(g, "Exercise")}
             for g in item_groups(notebook.cells, "Exercise")[1]]
    appendix = answer_key(entry, "unit", items, "student", lesson_heading)
    unit = int(re.search(r"unit-(\d+)", entry.name)[1])
    heading = re.compile(rf"^### Unit {unit}, Exercise (\d+)\b.*\n\n```\{{=latex\}}\n\\label\{{ans:"
                         rf"{re.escape(entry.name)}:\d+\}}\n```(?:\n\n|\n?$)", re.MULTILINE)
    marks = list(heading.finditer(appendix))
    slices = {}
    for index, mark in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(appendix)
        slices[int(mark[1])] = appendix[mark.end():end].rstrip("\n").removesuffix("\n")
    assert len(marks) == sum(1 for item in items if item["number"] % 2), entry.name
    return slices


@pytest.mark.parametrize("book", ["python-projects", "python-concepts", "usaco-bronze", "acsl"])
def test_odd_answer_equals_appendix(book):
    lesson_heading = publication_config(ROOT, book).lesson_heading
    checked = 0
    for entry_id, entry in entries(book_path(ROOT, book), "student"):
        if not entry_id.startswith("unit-"):
            continue
        slices = _appendix_slices(entry, lesson_heading)
        for item in entry_content(ROOT, book, entry, "unit").items:
            fields = answers.answer_fields(ROOT, book, item)
            if item.kind == "unit" and item.number % 2:
                text = student_answer_text(entry, item.number, lesson_heading)
                assert text == slices[item.number], item.key
                figures = fields.pop("answer_figures", [])
                assert fields == {"answer_visibility": "after-attempt", "answer_md": text}
                # plan 104 C: a figure exactly per turtle drawing the appendix prints
                assert len(figures) == text.count(r"\begin{tikzpicture}"), item.key
                checked += 1
            else:
                assert fields == {"answer_visibility": "none"}, item.key
    assert checked > 0
