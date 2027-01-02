"""The real books' half of `tests/test_variants_programs.py` (plan sep-020)."""

import re
from pathlib import Path

import pytest
from test_variants_programs import (
    UNIT_02,
    UNIT_07,
    UNIT_15,
    definition,
    lisp,
    lisp_problems,
    program,
    recursion_problems,
)

from tools.variants import programs
from tools.variants.build import short_answers
from tools.variants.markdown import MarkdownError, Statement
from tools.variants.spec import load_lexicon

ROOT = Path(__file__).resolve().parents[2]
LEXICON = load_lexicon(ROOT / "acsl/variants", [
    path.name for path in (ROOT / "acsl/units").iterdir()])[0].for_unit(UNIT_15)
LEXICON_02 = load_lexicon(ROOT / "acsl/variants", [
    path.name for path in (ROOT / "acsl/units").iterdir()])[0].for_unit(UNIT_02)
LEXICON_07 = load_lexicon(ROOT / "acsl/variants", [
    path.name for path in (ROOT / "acsl/units").iterdir()])[0].for_unit(UNIT_07)


def test_all_14_programs_of_unit_15_parse():
    items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units" / UNIT_15)
    assert len(items) == 14
    for name, item in items.items():
        fence, = Statement(item.statement_md).fences
        assert programs.grammar_problems(fence.content, "assembly") == [], name


def test_all_10_definitions_of_unit_02_parse():
    """Every short answer of the unit but e07cc1a2, whose fence holds Python."""
    items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units" / UNIT_02)
    refused, parsed = [], 0
    for name, item in items.items():
        try:
            fence, = Statement(item.statement_md, "recursion").fences
        except MarkdownError as error:
            refused.append((name, str(error).rsplit(": ", 1)[1]))
            continue
        assert recursion_problems(fence.content) == [], name
        parsed += 1
    assert parsed == 10
    assert refused == [("e07cc1a2", "a fence with the info string 'python'")]


def test_the_definitions_of_the_lesson_parse():
    """All of them, the Try-it's too."""
    from tools.notebooks import read_nb

    lesson = read_nb(ROOT / "acsl/units" / UNIT_02 / "lesson.ipynb")
    text = "\n".join(cell.source for cell in lesson.cells if cell.cell_type == "markdown")
    fences = [found for found in re.findall(r"```text\n(.*?)\n```", text, re.DOTALL)
              if " = { " in found]
    assert len(fences) == 9
    assert {fence: recursion_problems(fence) for fence in fences} == {fence: [] for fence in fences}


def test_all_18_programs_of_unit_07_parse():
    """The three exempt ones too, which declare nothing."""
    items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units" / UNIT_07)
    assert len(items) == 18
    for name, item in items.items():
        fence, = Statement(item.statement_md, "lisp").fences
        assert lisp_problems(fence.content) == [], name


def test_the_programs_of_the_lesson_parse():
    """All but the one that shows the form of a statement."""
    from tools.notebooks import read_nb

    lesson = read_nb(ROOT / "acsl/units" / UNIT_07 / "lesson.ipynb")
    text = "\n".join(cell.source for cell in lesson.cells if cell.cell_type == "markdown")
    fences = re.findall(r"```lisp\n(.*?)\n```", text, re.DOTALL)
    assert len(fences) == 9
    assert [fence for fence in fences if lisp_problems(fence)] == ["(function arg1 arg2 ... argn)"]


@pytest.mark.parametrize(("binding", "word"), [
    (("ADD", "v", "      ADD"), "ADD"), (("DC", "v", "N     DC"), "DC"),
    (("−", "v", "The input"), "−")])
def test_an_opcode_and_the_prose_sign_are_operators_of_the_unit(tmp_path, binding, word):
    made, problems = program(tmp_path, binding, sample="{'v': '1'}", lexicon=LEXICON)
    assert made is None and f"slot 'v' covers part of the operator {word!r}" in problems


@pytest.mark.parametrize("word", ["if", "and", "or", "mod", "abs", "floor", "<", ">", "=", "*"])
def test_the_words_and_signs_of_a_definition_are_operators_of_the_unit(tmp_path, word):
    made, problems = definition(tmp_path, (word, "v", "f(x) ="), sample="{'v': '1'}",
                                lexicon=LEXICON_02)
    assert made is None and f"slot 'v' covers part of the operator {word!r}" in problems


@pytest.mark.parametrize(("text", "line"), [
    ("SETQ", "(SETQ"), ("SUB", "(SETQ"), ("DEF", "(DEF"), ("CONS", "(DEF"), ("SET", "(SET 'B"),
    ("EVAL", "(-"), ("'", "'X"), ("(", "(SETQ"), (")", "(SETQ")])
def test_the_functions_quotes_and_brackets_are_operators_of_the_unit(tmp_path, text, line):
    made, problems = lisp(tmp_path, (text, "v", line), sample="{'v': '1'}", lexicon=LEXICON_07)
    assert made is None and f"slot 'v' covers part of the operator {text!r}" in problems
