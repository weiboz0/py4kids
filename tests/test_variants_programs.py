"""Program fences: the literals of an assembly program, a recursive definition or a LISP program as
slots (design 018 D2 v16 to v18; plans sav-004 to sav-006, Part 3)."""

import re
from pathlib import Path

import pytest
from variants_helpers import build, family, only

from tools.variants import programs
from tools.variants.build import short_answers
from tools.variants.markdown import MarkdownError, Statement
from tools.variants.spec import Lexicon, load_lexicon

ROOT = Path(__file__).resolve().parents[1]
UNIT_15 = "unit-15-assembly-language"
LEXICON = load_lexicon(ROOT / "acsl/variants", [
    path.name for path in (ROOT / "acsl/units").iterdir()])[0].for_unit(UNIT_15)
NO_LEXICON = Lexicon(frozenset(), ())
LINES = """\
N     DC    -20
LOOP  PRINT N
      LOAD  N
      ADD   =6
      STORE N
      BL    LOOP
DONE  END"""
FENCE = f"```text\n{LINES}\n```"


def statement(fence: str) -> str:
    return f"The input is −45, and `N` is a name. What does this print?\n\n{fence}\n\nWrite it."


def program(tmp_path, *bindings: tuple, sample: str, fence: str = FENCE, **changes):
    """A build whose bindings are `(text, name, line)`: the first `text` at or after `line` is the
    slot, and every other occurrence is kept. The pattern takes any text, which no real one may, so
    the fence's own rules must refuse a value."""
    source = statement(fence)
    bind = []
    for text, name, line in bindings:
        at = source.count(text, 0, source.index(text, source.index(line))) + 1
        bind.append({"text": text, "as": name, "at": [at], "pattern": r"[\s\S]{1,16}",
                     "keep": [n for n in range(1, source.count(text) + 1) if n != at]})
    example = {name: text for text, name, _line in bindings}
    code = family(sample, f"'ok' if values == {example!r} else 'no'", boundaries=f"[{example!r}]")
    changes = {"program_fence": "assembly", "canonical": "ok", "answer_pattern": "ok|no",
               "lexicon": LEXICON, **changes}
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("tools.variants.spec.pattern_problem", lambda pattern: None)
        return build(tmp_path, code, statement=source, bind=bind, example=example, **changes)


START, STEP = ("-20", "n", "N     DC"), ("6", "step", "      ADD")


# --- the grammar --------------------------------------------------------------------------------------


def test_all_14_programs_of_unit_15_parse():
    items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units" / UNIT_15)
    assert len(items) == 14
    for name, item in items.items():
        fence, = Statement(item.statement_md).fences
        assert programs.grammar_problems(fence.content, "assembly") == [], name


@pytest.mark.parametrize(("line", "problem"), [
    ("", "'' at column 7 is not an opcode"),
    ("     LOAD  N", "'OAD  N' at column 7 is not an opcode"),
    ("       LOAD  N", "' LOAD' at column 7 is not an opcode"),
    ("X DC 7", "'' at column 7 is not an opcode"),
    ("\tLOAD  N", "' N' at column 7 is not an opcode"),
    ("      JUMP  N", "'JUMP' at column 7 is not an opcode"),
    ("      load  N", "'load' at column 7 is not an opcode"),
    ("      LOAD N", "'LOAD N' at column 7 is not an opcode"),
    ("      LOAD   N", "' N' is not a name of 1 to 5 capital letters"),
    ("      LOAD  N ", "'N ' is not a name of 1 to 5 capital letters"),
    ("      LOAD", "'' is not a name of 1 to 5 capital letters"),
    ("      LOAD  n", "'n' is not a name of 1 to 5 capital letters"),
    ("      LOAD  ABCDEF", "'ABCDEF' is not a name of 1 to 5 capital letters"),
    ("      LOAD  5", "'5' is not a name of 1 to 5 capital letters"),
    ("      LOAD  ADD", "the opcode 'ADD' is not a name"),
    ("      BU    END", "the opcode 'END' is not a name"),
    ("      STORE =5", "'=5' is not a name of 1 to 5 capital letters"),
    ("      READ  =5", "'=5' is not a name of 1 to 5 capital letters"),
    ("      PRINT =5", "'=5' is not a name of 1 to 5 capital letters"),
    ("      BG    =5", "'=5' is not a name of 1 to 5 capital letters"),
    ("ABCDEFLOAD  N", "'ABCDEF' is not a label of 1 to 5 capital letters"),
    ("X1    LOAD  N", "'X1' is not a label of 1 to 5 capital letters"),
    (" X    LOAD  N", "' X' is not a label of 1 to 5 capital letters"),
    ("ADD   LOAD  N", "the opcode 'ADD' is not a label"),
    ("DC    DC    7", "the opcode 'DC' is not a label"),
    ("      DC    7", "DC needs a label"),
    ("X     DC", "DC takes a number, not ''"),
    ("X     DC    N", "DC takes a number, not 'N'"),
    ("X     DC    =7", "DC takes a number, not '=7'"),
    ("X     DC    07", "DC takes a number, not '07'"),
    ("X     DC    -0", "DC takes a number, not '-0'"),
    ("X     DC    -07", "DC takes a number, not '-07'"),
    ("X     DC    +7", "DC takes a number, not '+7'"),
    ("X     DC    −7", "DC takes a number, not '−7'"),
    ("X     DC    ٣", "DC takes a number, not '٣'"),
    ("X     DC    1000", "DC takes a number, not '1000'"),
    ("X     DC    1.5", "DC takes a number, not '1.5'"),
    ("      ADD   =", "`=` takes a number, not ''"),
    ("      ADD   = 7", "`=` takes a number, not ' 7'"),
    ("      ADD   =N", "`=` takes a number, not 'N'"),
    ("      ADD   =00", "`=` takes a number, not '00'"),
    ("      ADD   =-0", "`=` takes a number, not '-0'"),
    ("      ADD   =-1000", "`=` takes a number, not '-1000'"),
    ("      END   N", "END ends its line"),
    ("      END ", "END ends its line"),
])
def test_each_fault_of_a_line_is_named(line, problem):
    text = LINES.replace("      LOAD  N", line)
    assert programs.grammar_problems(text, "assembly") == [f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize(("old", "new", "problem"), [
    ("\nDONE  END", "", "the last line is not END"),
    ("      LOAD  N", "      END", "an END stands before the last line"),
    ("DONE", "LOOP", "the label 'LOOP' is defined twice"),
    ("LOOP  PRINT", "N     PRINT", "the label 'N' is defined twice"),
    ("BL    LOOP", "BL    N", "'BL N' does not go to the label of an instruction"),
    ("BL    LOOP", "BU    AWAY", "'BU AWAY' does not go to the label of an instruction"),
    ("STORE N", "STORE LOOP", "'STORE LOOP' writes to the label of an instruction"),
    ("STORE N", "READ  DONE", "'READ DONE' writes to the label of an instruction"),
    ("LOAD  N", "LOAD  M", "'LOAD M' reads a name without a DC, STORE or READ"),
    ("PRINT N", "PRINT M", "'PRINT M' reads a name without a DC, STORE or READ"),
    ("LOAD  N", "DIV   LOOP", "'DIV LOOP' reads a name without a DC, STORE or READ"),
])
def test_each_fault_between_lines_is_named(old, new, problem):
    text = LINES.replace(old, new, 1)
    assert text != LINES
    assert f"program_fence: {problem}" in programs.grammar_problems(text, "assembly")


@pytest.mark.parametrize("lines", [
    "      READ  X\n      PRINT X\n      END",  # a location made by READ
    "      LOAD  =-999\n      STORE X\n      PRINT X\n      END",  # and one made by STORE
    "      LOAD  X\nX     DC    0\n      END",  # a DC line may follow its use
    "      BU    DONE\nDONE  END",
    "      END",
])
def test_other_programs_of_the_language_parse(lines):
    assert programs.grammar_problems(lines, "assembly") == []


def test_the_names_and_the_numbers_of_a_program():
    text = "A     DC    -4\n      READ  B\nTOP   ADD   =12\n      STORE C\n      BU    TOP\n      END"
    assert programs.assigned_names(text, "assembly") == {"A", "B", "C", "TOP"}
    assert programs.skeleton(text, "assembly") == text.replace("-4", "").replace("12", "")


def test_a_language_without_a_grammar_has_no_rules():
    assert programs.LANGUAGES == ("assembly", "recursion", "lisp", "wdtpd", "python")
    assert [programs.info_string(name) for name in programs.LANGUAGES] == [
        "text", "text", "lisp", "text", "python"]
    assert [name for name in programs.LANGUAGES if programs.takes_input(name)] == ["wdtpd", "python"]
    with pytest.raises(KeyError):
        programs.grammar_problems(LINES, "java")


# --- the slots ----------------------------------------------------------------------------------------


def test_the_numbers_vary_and_nothing_else(tmp_path):
    sample = "{'n': str(-10 - draw.below(40)), 'step': str(3 + draw.below(7))}"
    made, problems = program(tmp_path, START, STEP, ("45", "input", "The input"),
                             sample=sample.replace("}", ", 'input': str(1 + draw.below(9))}"))
    assert problems == [] and len(made.variants) == 9
    for variant in made.variants:
        lines = LINES.replace("-20", variant.values["n"]).replace("=6", f"={variant.values['step']}")
        assert variant.statement_md == statement(f"```text\n{lines}\n```").replace(
            "45", variant.values["input"], 1)
        assert f"\n{lines}\n" in variant.text


@pytest.mark.parametrize(("binding", "changes", "message"), [
    (START, {"program_fence": None}, "`netlist_fence: true` or `program_fence: <language>`"),
    (START, {"program_fence": None, "netlist_fence": True},
     "netlist_fence: 'N     DC    -20' is not an INPUTS line"),
    (("45", "v", "The input"), {"fence": "No fence."},
     "program_fence: the statement has 0 fences, not one"),
    (START, {"fence": f"{FENCE}\n\n{FENCE}"}, "program_fence: the statement has 2 fences, not one"),
    (START, {"fence": FENCE.replace("=6", "= 6")}, "'      ADD   = 6': `=` takes a number"),
    (("LOOP", "v", "LOOP  PRINT"), {}, "slot 'v' ('LOOP') is not one whole literal"),
    (("LOOP", "v", "BL    LOOP"), {}, "slot 'v' ('LOOP') is not one whole literal"),
    (("ADD", "v", "      ADD"), {}, "slot 'v' ('ADD') is not one whole literal"),
    (("N", "v", "LOAD  N"), {}, "slot 'v' ('N') is not one whole literal"),
    (("=", "v", "      ADD"), {}, "slot 'v' ('=') is not one whole literal"),
    (("=6", "v", "      ADD"), {}, "slot 'v' ('=6') is not one whole literal"),
    (("20", "v", "N     DC"), {}, "slot 'v' ('20') is not one whole literal"),  # without its sign
    (("-", "v", "N     DC"), {}, "slot 'v' ('-') is not one whole literal"),
    (("-2", "v", "N     DC"), {}, "slot 'v' ('-2') is not one whole literal"),
    ((" -20", "v", "N     DC"), {}, "slot 'v' (' -20') is not one whole literal"),
    (("N", "v", "`N` is"), {}, "slot 'v' varies a name that the program defines"),  # in the prose
])
def test_a_program_fence_is_checked_before_any_draw(tmp_path, binding, changes, message):
    made, problems = program(tmp_path, binding, sample="{'v': '1'}",
                             **{"lexicon": NO_LEXICON, **changes})
    assert made is None and message in problems[0]


@pytest.mark.parametrize(("binding", "word"), [
    (("ADD", "v", "      ADD"), "ADD"), (("DC", "v", "N     DC"), "DC"),
    (("−", "v", "The input"), "−")])
def test_an_opcode_and_the_prose_sign_are_operators_of_the_unit(tmp_path, binding, word):
    made, problems = program(tmp_path, binding, sample="{'v': '1'}")
    assert made is None and f"slot 'v' covers part of the operator {word!r}" in problems


@pytest.mark.parametrize(("binding", "value", "message"), [
    (START, "07", "DC takes a number, not '07'"),
    (START, "-0", "DC takes a number, not '-0'"),
    (START, "1000", "DC takes a number, not '1000'"),
    (START, "N", "DC takes a number, not 'N'"),
    (STEP, "06", "`=` takes a number, not '06'"),
    (STEP, "-0", "`=` takes a number, not '-0'"),
    (STEP, "-1234", "`=` takes a number, not '-1234'"),
    (STEP, "6 ", "`=` takes a number, not '6 '"),
    (STEP, "6\n```", "change more than the slots' text"),
    (START, "1\nM     DC    2", "change more than the"),
])
def test_a_program_fence_is_checked_again_with_its_values(tmp_path, binding, value, message):
    text, _name, line = binding
    made, problems = program(tmp_path, (text, "v", line), sample=f"{{'v': {value!r}}}",
                             lexicon=NO_LEXICON)
    assert made is None and only(problems).startswith("variant 2, attempt 0: ")
    assert message in only(problems)


@pytest.mark.parametrize(("old", "new"), [
    ("ADD   =6", "SUB   =6"), ("ADD   =6", "ADD   N"), ("LOOP", "TOP "), ("BL ", "BG "),
    ("      LOAD  N\n      ADD   =6", "      ADD   =6\n      LOAD  N"),
    ("-20\n", "-20\nM     DC    2\n"),
])
def test_everything_but_the_numbers_stays(old, new):
    changed = LINES.replace(old, new).replace("BL    TOP ", "BL    TOP")
    assert changed != LINES and programs.grammar_problems(changed, "assembly") == []
    assert programs.changed_problems(LINES, changed, "assembly") == [
        "program_fence: the values change more than the program's literals"]
    numbers = LINES.replace("-20", "7").replace("=6", "=-150")
    assert programs.changed_problems(LINES, numbers, "assembly") == []


# --- recursion ----------------------------------------------------------------------------------------

UNIT_02 = "unit-02-recursive-functions"
LEXICON_02 = load_lexicon(ROOT / "acsl/variants", [
    path.name for path in (ROOT / "acsl/units").iterdir()])[0].for_unit(UNIT_02)
CASES = """\
f(x) = { g(x - 2) + 13      if x > 4 and x mod 3 != 0
       { 2 * x - 1    if x <= 4 or x mod 3 = 0

g(x) = { f(floor(x / 2)) + (x mod 5)     if abs(x) >= 7
       { x                               if abs(x) < 7"""


def cases(value: str = "x", condition: str = "x > 4") -> str:
    """Two functions; the first row of `f` has the value and the condition."""
    return (f"f(x) = {{ {value}   if {condition}\n       {{ 1   if x <= 4\n\n"
            "g(x, y) = { x * y   if x < y\n          { f(x - y)   if x >= y")


def recursion_problems(text: str) -> list[str]:
    return programs.grammar_problems(text, "recursion")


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


@pytest.mark.parametrize("text", [
    CASES,  # its `if`s need not stand under one another
    "f(x) = { x  if x = 0",
    "t(n) = { t(n - 1)   if n > 0\n       { 0   if n <= 0",
    cases("999 - 0 * (x + (1 - x)) * abs(x - 5)"),
    cases("f(x - 1) + f(abs(x) - 7) * f(floor(x / 3)) - g(x - 1, 2)"),
    cases("f(x mod 3) + g(x mod 3, 1) + abs(x mod 3)"),
    cases("(abs(x) mod 3) + ((x + 1) mod 3)"),
    cases("(floor((x + 1) / 2) mod 3)"),
    cases("abs(f(x - 1))"),  # `abs` and `floor` are no calls
    cases("x", "3 * x - 1 >= (x mod 2) + 1"),
    cases("x", "1 = x mod 2"),
])
def test_other_definitions_of_the_notation_parse(text):
    assert recursion_problems(text) == []


MOD = "`mod` stands alone inside brackets or on one side of a comparison"
CALL = "a call's argument holds a call"


@pytest.mark.parametrize(("value", "problem"), [
    ("x mod 3", MOD),
    ("x + x mod 3", MOD),
    ("(x mod 3 + 1)", MOD),
    ("(1 + x mod 3)", MOD),
    ("(x mod 3 mod 2)", MOD),
    ("(x mod 3 * 2)", MOD),
    ("floor(x mod 3 / 2)", MOD),
    ("f(x mod 3 - 1)", MOD),
    ("-x", "a `-` stands without an operand before it"),
    ("(-1)", "a `-` stands without an operand before it"),
    ("f(-1)", "a `-` stands without an operand before it"),
    ("x - -1", "a `-` stands without an operand before it"),
    ("x * - 1", "a `-` stands without an operand before it"),
    ("f(f(x - 1))", CALL),
    ("f(x - f(1))", CALL),
    ("f(abs(f(x - 1)))", CALL),
    ("f(floor(f(x - 1) / 2))", CALL),
    ("g(1, f(x))", CALL),
    ("h(x - 1)", "the function 'h' is not defined"),
    ("x(3)", "the function 'x' is not defined"),
    ("max(x)", "the function 'max' is not defined"),
    ("f(x, 1)", "the number of arguments of 'f' is 1, not 2"),
    ("g(x)", "the number of arguments of 'g' is 2, not 1"),
    ("y", "'y' is not a variable of the function"),
    ("f", "'f' is not a variable of the function"),
    ("xx", "'xx' is not a variable of the function"),
    ("2x", "an operator is missing before 'x'"),
    ("2(x + 1)", "an operator is missing before '(x + 1)'"),
    ("(x + 1)(x - 1)", "an operator is missing before '(x - 1)'"),
    ("(x + 1)2", "an operator is missing before '2'"),
    ("2f(x - 1)", "an operator is missing before 'f(x - 1)'"),
    ("07", "'07' is not a whole number from 0 to 999, written plainly"),
    ("x + 1000", "'1000' is not a whole number from 0 to 999, written plainly"),
    ("1.5", "'.5' does not belong there"),
    ("x / 2", "`/` stands only in `floor(… / …)`, between two operands"),
    ("floor(x + 1 / 2)", "' / ' is missing before ' + 1 / 2)'"),
    ("floor(x)", "' / ' is missing before ')'"),
    ("floor(x / 2 / 2)", "')' is missing before ' / 2)'"),
    ("abs x", "'(' is missing before ' x'"),
    ("abs(x, 1)", "')' is missing before ', 1)'"),
    ("(x + 1", "')' is missing before ''"),
    ("x + 1)", "')' does not belong there"),
    ("x +", "' +' does not belong there"),
    ("f()", "a number, a variable, a call or a bracket is missing before ')'"),
    ("x+1", "'+1' does not belong there"),
    ("x -1", "' -1' does not belong there"),
    ("x − 1", "' − 1' does not belong there"),
    ("x ^ 2", "' ^ 2' does not belong there"),
    ("X", "a number, a variable, a call or a bracket is missing before 'X'"),
    ("٣", "a number, a variable, a call or a bracket is missing before '٣'"),
    ("x > 1", "' > 1' does not belong there"),
])
def test_each_fault_of_a_value_is_named(value, problem):
    line = f"f(x) = {{ {value}   if x > 4"
    assert recursion_problems(cases(value)) == [f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize(("condition", "problem"), [
    ("x > 0 and x < 9 and x != 5", "a condition has more than two comparisons"),
    ("x > 0 and x < 9 or x = 20", "a condition has more than two comparisons"),
    ("f(x - 1) > 0", "a condition holds a call"),
    ("x > 0 and abs(f(1)) = 0", "a condition holds a call"),
    ("x mod 3 + 1 = 0", MOD),
    ("x > 1 + x mod 3", MOD),
    ("x > -3", "a `-` stands without an operand before it"),
    ("2x > 3", "an operator is missing before 'x > 3'"),
    ("x > 04", "'04' is not a whole number from 0 to 999, written plainly"),
    ("0 < x < 9", "' < 9' does not belong there"),
    ("x", "a comparison is missing before ''"),
    ("x == 3", "a comparison is missing before ' == 3'"),
    ("x ≥ 3", "a comparison is missing before ' ≥ 3'"),
    ("(x > 3)", "')' is missing before ' > 3)'"),
    ("x > 4 ", "' ' does not belong there"),
    ("x > 4 and", "' and' does not belong there"),
    ("y > 4", "'y' is not a variable of the function"),
])
def test_each_fault_of_a_condition_is_named(condition, problem):
    line = f"f(x) = {{ x   if {condition}"
    assert recursion_problems(cases(condition=condition)) == [f"program_fence: {line!r}: {problem}"]


STARTS = "a definition starts with `f(x) = { ` or `f(x, y) = { `, in small letters"
SHAPE = "a row is a value, two or more spaces, and `if` with its condition"
BRACE = "the brace does not stand under the first one"


@pytest.mark.parametrize(("text", "line", "problem"), [
    ("", "", STARTS),
    ("F(x) = { x   if x > 4", "F(x) = { x   if x > 4", STARTS),
    ("ff(x) = { x   if x > 4", "ff(x) = { x   if x > 4", STARTS),
    ("f(x,y) = { x   if x > 4", "f(x,y) = { x   if x > 4", STARTS),
    ("f(x, y, z) = { x   if x > 4", "f(x, y, z) = { x   if x > 4", STARTS),
    ("f(3) = { x   if x > 4", "f(3) = { x   if x > 4", STARTS),
    ("f(x) = x + 1", "f(x) = x + 1", STARTS),
    (f"\n{CASES}", "", STARTS),
    (f"{CASES}\n\n", "", STARTS),
    (CASES.replace("\n\n", "\n\n\n"), "", STARTS),
    ("f(x) = { x   if x > 4\n", "", BRACE),
    ("f(x) = { x   if x > 4\n      { 1   if x <= 4", "      { 1   if x <= 4", BRACE),
    ("f(x) = { x   if x > 4\n        { 1   if x <= 4", "        { 1   if x <= 4", BRACE),
    ("f(x) = { x   if x > 4\ng(x) = { x   if x > 4", "g(x) = { x   if x > 4", BRACE),
    ("f(x) = { x", "f(x) = { x", "the row has no condition"),
    ("f(x) = { x   if x > 4\n       { 1", "       { 1", "the row has no condition"),
    ("f(x) = { x   if x > 4\n       { 1   otherwise", "       { 1   otherwise",
     "`otherwise` is not supported"),
    ("f(x) = { x if x > 4", "f(x) = { x if x > 4", SHAPE),
    ("f(x) = {  x   if x > 4", "f(x) = {  x   if x > 4", SHAPE),
    ("f(x) = { x   if  x > 4", "f(x) = { x   if  x > 4", SHAPE),
    ("f(x) = {    if x > 4", "f(x) = {    if x > 4", SHAPE),
    ("f(x) = { x   if", "f(x) = { x   if", SHAPE),
])
def test_a_line_of_another_form_is_named(text, line, problem):
    assert f"program_fence: {line!r}: {problem}" in recursion_problems(text)


@pytest.mark.parametrize(("text", "problem"), [
    ("f(x) = { 1  if x > 4\n\nf(x) = { 2  if x > 4", "the function 'f' is defined twice"),
    ("f(x, x) = { 1  if x > 4", "the function 'f' has one variable twice"),
    ("f(f) = { 1  if f > 4", "'f' is a function and a variable"),
    ("f(g) = { 1  if g > 4\n\ng(x) = { 1  if x > 4", "'g' is a function and a variable"),
])
def test_each_fault_between_definitions_is_named(text, problem):
    assert recursion_problems(text) == [f"program_fence: {problem}"]


def test_the_names_and_the_numbers_of_a_definition():
    text = cases("x + 12", "x > 40")
    assert programs.assigned_names(text, "recursion") == {"f", "g", "x", "y"}
    assert programs.skeleton(text, "recursion") == re.sub("[0-9]", "", text)


CASES_FENCE = f"```text\n{CASES}\n```\n\nFind `f(-20)`."


def definition(tmp_path, *bindings: tuple, sample: str, fence: str = CASES_FENCE, **changes):
    return program(tmp_path, *bindings, sample=sample, fence=fence,
                   **{"program_fence": "recursion", "lexicon": LEXICON_02, **changes})


def test_the_numbers_of_a_definition_vary_and_nothing_else(tmp_path):
    """The threshold's two places are one binding; the asked number is a slot in the prose."""
    source = statement(CASES_FENCE)
    fours = [source.count("4", 0, source.index(text)) + 1 for text in ("4 and", "4 or")]
    bind = [{"text": "4", "as": "limit", "at": fours, "pattern": "[1-9]",
             "keep": [n for n in range(1, source.count("4") + 1) if n not in fours]},
            {"text": "-20", "as": "asked", "at": [1], "pattern": "-?[1-9][0-9]?"}]
    example = {"limit": "4", "asked": "-20"}
    code = family("{'limit': str(1 + draw.below(9)), 'asked': str(-10 - draw.below(40))}",
                  f"'ok' if values == {example!r} else 'no'", boundaries=f"[{example!r}]")
    made, problems = build(tmp_path, code, statement=source, bind=bind, example=example,
                           program_fence="recursion", canonical="ok", answer_pattern="ok|no",
                           lexicon=LEXICON_02)
    assert problems == [] and len(made.variants) == 9 and len(fours) == 2
    for variant in made.variants:
        limit = variant.values["limit"]
        lines = CASES.replace("x > 4", f"x > {limit}").replace("x <= 4", f"x <= {limit}")
        assert variant.statement_md == statement(
            f"```text\n{lines}\n```\n\nFind `f({variant.values['asked']})`.")
        assert f"\n{lines}\n" in variant.text


@pytest.mark.parametrize(("binding", "changes", "message"), [
    (("13", "v", "f(x) ="), {"program_fence": None}, "unsupported Markdown in the statement: a `<`"),
    (("13", "v", "f(x) ="), {"program_fence": "assembly"}, "is not an opcode"),
    (("45", "v", "The input"), {"fence": "No fence."},
     "program_fence: the statement has 0 fences, not one"),
    (("45", "v", "The input"), {"fence": CASES_FENCE.replace("13", "f(f(x))")}, CALL),
    (("-", "v", "f(x) ="), {}, "slot 'v' ('-') is not one whole literal"),
    (("- 2", "v", "f(x) ="), {}, "slot 'v' ('- 2') is not one whole literal"),
    ((" 2", "v", "f(x) ="), {}, "slot 'v' (' 2') is not one whole literal"),
    (("1", "v", "+ 13"), {}, "slot 'v' ('1') is not one whole literal"),  # half a number
    (("3", "v", "13 "), {}, "slot 'v' ('3') is not one whole literal"),
    (("+", "v", "f(x) ="), {}, "slot 'v' ('+') is not one whole literal"),
    (("g", "v", "f(x) ="), {}, "slot 'v' ('g') is not one whole literal"),
    (("x", "v", "f(x) ="), {}, "slot 'v' ('x') is not one whole literal"),
    (("mod", "v", "f(x) ="), {}, "slot 'v' ('mod') is not one whole literal"),
    (("<=", "v", "f(x) ="), {}, "slot 'v' ('<=') is not one whole literal"),
    (("(x mod 5)", "v", "f(x) ="), {}, "slot 'v' ('(x mod 5)') is not one whole literal"),
    (("f(-20)", "v", "Find"), {}, "slot 'v' varies a name that the program defines"),
])
def test_a_definition_is_checked_before_any_draw(tmp_path, binding, changes, message):
    made, problems = definition(tmp_path, binding, sample="{'v': '1'}",
                                **{"lexicon": NO_LEXICON, **changes})
    assert made is None and any(message in problem for problem in problems)


@pytest.mark.parametrize("word", ["if", "and", "or", "mod", "abs", "floor", "<", ">", "=", "*"])
def test_the_words_and_signs_of_a_definition_are_operators_of_the_unit(tmp_path, word):
    made, problems = definition(tmp_path, (word, "v", "f(x) ="), sample="{'v': '1'}")
    assert made is None and f"slot 'v' covers part of the operator {word!r}" in problems


@pytest.mark.parametrize(("value", "message"), [
    ("07", "'07' is not a whole number"),
    ("1000", "'1000' is not a whole number"),
    ("-3", "a `-` stands without an operand before it"),
    ("x", "change more than the program's literals"),
    ("3 + 1", "change more than the program's literals"),
    ("3 ", "change more than the program's literals"),  # it would move the `if`
    ("f(f(x))", CALL),
    ("3\n```", "change more than the slots' text"),
])
def test_a_definition_is_checked_again_with_its_values(tmp_path, value, message):
    made, problems = definition(tmp_path, ("13", "v", "f(x) ="), sample=f"{{'v': {value!r}}}",
                                lexicon=NO_LEXICON)
    assert made is None and only(problems).startswith("variant 2, attempt 0: ")
    assert message in only(problems)


def test_a_value_brings_no_angle_bracket_into_the_prose(tmp_path):
    made, problems = definition(tmp_path, ("-20", "v", "Find"), sample="{'v': '<3'}",
                                lexicon=NO_LEXICON)
    assert made is None
    assert only(problems) == "variant 2, attempt 0: unsupported Markdown in the statement: a `<`"


@pytest.mark.parametrize(("old", "new"), [
    ("x > 4", "x < 4"), ("+ 13", "- 13"), (" and ", " or "), ("g(x)", "h(x)"), ("abs(x) <", "x <"),
    ("     if abs", "    if abs"), ("2 * x - 1", "x * 2 - 1"),
])
def test_everything_but_the_numbers_of_a_definition_stays(old, new):
    changed = CASES.replace(old, new).replace("{ g(", "{ h(" if old == "g(x)" else "{ g(")
    assert changed != CASES and recursion_problems(changed) == []
    assert programs.changed_problems(CASES, changed, "recursion") == [
        "program_fence: the values change more than the program's literals"]
    numbers = CASES.replace("4", "7").replace("13", "58")
    assert programs.changed_problems(CASES, numbers, "recursion") == []


# --- lisp ---------------------------------------------------------------------------------------------

UNIT_07 = "unit-07-lisp"
LEXICON_07 = load_lexicon(ROOT / "acsl/variants", [
    path.name for path in (ROOT / "acsl/units").iterdir()])[0].for_unit(UNIT_07)
LISP = """\
(SETQ A '(SUB 20 (MULT -3 4) RED A))
(DEF F (L N) (CONS 'X (CDR L)))
(SET 'B (F A 13))
(- (EVAL A) 5)"""


def lisp_problems(text: str) -> list[str]:
    return programs.grammar_problems(text, "lisp")


def literals(text: str) -> list[str]:
    return [text[start:end] for start, end in sorted(programs.GRAMMARS["lisp"].literals(text))]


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


@pytest.mark.parametrize("text", [
    LISP, "7", "NIL", "'X", "'-7", "'(A (B 0) NIL ADD)",
    "(+ 1 2 3 4 5)", "(* -1 2)", "(/ 1 0)", "(CDDAR '((1 2 3)))", "(ATOM NIL)", "(CAR 5)",
    "(SETQ X 5)\nX", "(SETQ X 5)\n(SETQ Y X)\n(EVAL 'Y)",
    "(DEF F (A B) (SUB A B))\n(DEFUN G (A B) (F B A))\n(G 1 2)",  # each has its own A and B
])
def test_other_programs_of_lisp_parse(text):
    assert lisp_problems(text) == []


NUMBER_OR_NAME = "is not a number of up to 3 digits, NIL or a name with a value here"
DATA = "is not a number of up to 3 digits or a word of capital letters"


@pytest.mark.parametrize(("line", "problem"), [
    ("", "an item is missing before ''"),
    ("(ADD  1 2)", "an item is missing before ' 1 2)'"),
    ("( ADD 1 2)", "an item is missing before ' ADD 1 2)'"),
    ("(ADD 1 2 )", "an item is missing before ')'"),
    ("()", "an item is missing before ')'"),
    ("'()", "an item is missing before ')'"),
    ("'(1  2)", "an item is missing before ' 2)'"),
    ("' X", "an item is missing before ' X'"),
    ("((ADD) 1 2)", "an item is missing before '(ADD) 1 2)'"),
    ("(ADD 1 2", "')' is missing before ''"),
    ("(ADD 1(SUB 2 1))", "')' is missing before '(SUB 2 1))'"),
    ("'(1 2", "')' is missing before ''"),
    ("(ADD 1 2))", "')' does not belong there"),
    ("(ADD 1 2) ", "' ' does not belong there"),
    ("(ADD 1 2) (ADD 1 2)", "' (ADD 1 2)' does not belong there"),
    (" (ADD 1 2)", "an item is missing before ' (ADD 1 2)'"),
    ("(ADD 07 1)", f"'07' {NUMBER_OR_NAME}"),
    ("(ADD -0 1)", f"'-0' {NUMBER_OR_NAME}"),
    ("(ADD +7 1)", f"'+7' {NUMBER_OR_NAME}"),
    ("(ADD 1000 1)", f"'1000' {NUMBER_OR_NAME}"),
    ("(ADD 1.5 1)", f"'1.5' {NUMBER_OR_NAME}"),
    ("(ADD −7 1)", f"'−7' {NUMBER_OR_NAME}"),
    ("(ADD ٣ 1)", f"'٣' {NUMBER_OR_NAME}"),
    ("(ADD X 1)", f"'X' {NUMBER_OR_NAME}"),
    ("(ADD T 1)", f"'T' {NUMBER_OR_NAME}"),
    ("(ADD ADD 1)", f"'ADD' {NUMBER_OR_NAME}"),
    ("'x", f"'x' {DATA}"),
    ("'(07)", f"'07' {DATA}"),
    ("'(A1)", f"'A1' {DATA}"),
    ("'(+ 1 2)", f"'+' {DATA}"),
    ("''X", "quoted data holds a quote"),
    ("'(A 'B)", "quoted data holds a quote"),
    ("(add 1 2)", "'add' is not a function of the lessons or of an earlier line"),
    ("(1 2)", "'1' is not a function of the lessons or of an earlier line"),
    ("(LIST 1 2)", "'LIST' is not a function of the lessons or of an earlier line"),
    ("(ADD 1)", "the number of arguments of ADD is 2 or more, not 1"),
    ("(* 1)", "the number of arguments of * is 2 or more, not 1"),
    ("(SUB 1 2 3)", "the number of arguments of SUB is 2, not 3"),
    ("(- 1)", "the number of arguments of - is 2, not 1"),
    ("(CAR)", "the number of arguments of CAR is 1, not 0"),
    ("(CDDR '(1 2) 1)", "the number of arguments of CDDR is 1, not 2"),
    ("(ADD 1 (SETQ X 2))", "SETQ stands only as a whole line, `(SETQ …)`"),
    ("(ADD 1 (SET 'X 2))", "SET stands only as a whole line, `(SET …)`"),
    ("(CAR (DEF F (A) A))", "DEF stands only as a whole line, `(DEF …)`"),
    ("(DEF F (A) (DEFUN G (B) B))", "DEFUN stands only as a whole line, `(DEFUN …)`"),
    ("(SETQ X (SETQ Y 2))", "SETQ stands only as a whole line, `(SETQ …)`"),
    ("(SET X 5)", "\"'\" is missing before 'X 5)'"),
    ("(SETQ 'X 5)", "an item is missing before \"'X 5)\""),
    ("(SETQ X)", "' ' is missing before ')'"),
    ("(SETQ X 5 6)", "')' is missing before ' 6)'"),
    ("(SETQ X X)", f"'X' {NUMBER_OR_NAME}"),  # it has its value from the next line on
    ("(SETQ x 5)", "'x' is not a name of a variable or a function"),
    ("(SETQ NIL 5)", "'NIL' is not a name of a variable or a function"),
    ("(SETQ T 5)", "'T' is not a name of a variable or a function"),
    ("(SET 'CAR 5)", "'CAR' is not a name of a variable or a function"),
    ("(DEF ADD (A) A)", "'ADD' is not a name of a variable or a function"),
    ("(DEF SETQ (A) A)", "'SETQ' is not a name of a variable or a function"),
    ("(DEF F (CDR) 1)", "'CDR' is not a name of a variable or a function"),
    ("(DEF F () 1)", "an item is missing before ') 1)'"),
    ("(DEF F A 1)", "' (' is missing before ' A 1)'"),
    ("(DEF F (A))", "') ' is missing before '))'"),
    ("(DEF F (A) A A)", "')' is missing before ' A)'"),
    ("(DEF F (A A) A)", "the name 'A' is used twice"),
    ("(DEF F (F) F)", "the name 'F' is used twice"),
    ("(DEF F (A) (F A))", "'F' is not a function of the lessons or of an earlier line"),
    ("(DEF F (A) B)", f"'B' {NUMBER_OR_NAME}"),
])
def test_each_fault_of_a_statement_is_named(line, problem):
    assert lisp_problems(line) == [f"program_fence: {line!r}: {problem}"]
    after = f"(SETQ OTHER 1)\n{line}\n(ADD 1 2)"
    assert lisp_problems(after) == [f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize(("text", "line", "problem"), [
    ("X\n(SETQ X 5)", "X", f"'X' {NUMBER_OR_NAME}"),  # used before its line
    ("(F 1)\n(DEF F (A) A)", "(F 1)", "'F' is not a function of the lessons or of an earlier line"),
    ("(SETQ X 5)\n(SETQ X 6)", "(SETQ X 6)", "the name 'X' is used twice"),
    ("(SETQ X 5)\n(SET 'X 6)", "(SET 'X 6)", "the name 'X' is used twice"),
    ("(SETQ F 5)\n(DEF F (A) A)", "(DEF F (A) A)", "the name 'F' is used twice"),
    ("(DEF F (A) A)\n(DEFUN F (B) B)", "(DEFUN F (B) B)", "the name 'F' is used twice"),
    ("(SETQ A 5)\n(DEF F (A) A)", "(DEF F (A) A)", "the name 'A' is used twice"),
    ("(DEF F (A) A)\n(SETQ A 5)", "(SETQ A 5)", "the name 'A' is used twice"),
    ("(SETQ X 5)\n(DEF F (A) (ADD A X))", "(DEF F (A) (ADD A X))", f"'X' {NUMBER_OR_NAME}"),
    ("(DEF F (A) A)\nA", "A", f"'A' {NUMBER_OR_NAME}"),  # a parameter outside its body
    ("(DEF F (A) A)\nF", "F", f"'F' {NUMBER_OR_NAME}"),
    ("(SETQ X 5)\n(X 1)", "(X 1)", "'X' is not a function of the lessons or of an earlier line"),
    ("(DEF F (A B) A)\n(F 1)", "(F 1)", "the number of arguments of F is 2, not 1"),
    ("(ADD 1 2)\n", "", "an item is missing before ''"),
    ("(ADD 1\n2)", "(ADD 1", "')' is missing before ''"),
])
def test_each_fault_of_a_scope_is_named(text, line, problem):
    assert lisp_problems(text) == [f"program_fence: {line!r}: {problem}"]


def test_the_names_and_the_literals_of_a_lisp_program():
    """`RED` and `X` are data without a meaning; `SUB` is a function, and `A` a variable."""
    assert programs.assigned_names(LISP, "lisp") == {"A", "B", "F", "L", "N"}
    assert literals(LISP) == ["20", "-3", "4", "RED", "X", "13", "5"]
    assert programs.skeleton(LISP, "lisp") == """\
(SETQ A '(SUB  (MULT  ) RED A))
(DEF F (L N) (CONS ' (CDR L)))
(SET 'B (F A ))
(- (EVAL A) )""".replace("RED", "")


@pytest.mark.parametrize(("text", "found"), [
    ("(SET 'X 5)\n(SETQ Y '(X 7))", ["5", "7"]),  # as in 5e1d6d7b
    ("(SETQ Y '(X 7))\n(SET 'X 5)", ["7", "5"]),  # a later line gives it a meaning too
    ("(CONS 'X (CDR (CAR '((LEFT) RIGHT))))", ["X", "LEFT", "RIGHT"]),  # as in 3ae21c2c
    ("'(NIL CAR SETQ F)\n(DEF F (P) 1)\n'P", ["1"]),
])
def test_a_word_is_a_literal_only_without_a_meaning(text, found):
    assert lisp_problems(text) == [] and literals(text) == found


LISP_FENCE = f"```lisp\n{LISP}\n```"


def lisp(tmp_path, *bindings: tuple, sample: str, fence: str = LISP_FENCE, **changes):
    return program(tmp_path, *bindings, sample=sample, fence=fence,
                   **{"program_fence": "lisp", "lexicon": LEXICON_07, **changes})


def test_the_literals_of_a_lisp_program_vary_and_nothing_else(tmp_path):
    """A value may be longer than the authored one: it moves only the rest of its line."""
    sample = "{'n': str(-4 - draw.below(200)), 'word': ['GREEN', 'SKY', 'TOP'][draw.below(3)]}"
    made, problems = lisp(tmp_path, ("-3", "n", "(SETQ A"), ("RED", "word", "(SETQ A"), sample=sample)
    assert problems == [] and len(made.variants) == 9
    for variant in made.variants:
        lines = LISP.replace("-3", variant.values["n"]).replace("RED", variant.values["word"])
        assert variant.statement_md == statement(f"```lisp\n{lines}\n```")
        assert f"\n{lines}\n" in variant.text


@pytest.mark.parametrize(("binding", "changes", "message"), [
    (("20", "v", "(SETQ"), {"program_fence": None},
     "unsupported Markdown in the statement: a fence with the info string 'lisp'"),
    (("20", "v", "(SETQ"), {"program_fence": "recursion"},
     "unsupported Markdown in the statement: a fence with the info string 'lisp'"),
    (("20", "v", "(SETQ"), {"fence": LISP_FENCE.replace("```lisp", "```text")},
     "unsupported Markdown in the statement: a fence with the info string 'text'"),
    (("45", "v", "The input"), {"fence": "No fence."},
     "program_fence: the statement has 0 fences, not one"),
    (("45", "v", "The input"), {"fence": f"{LISP_FENCE}\n\n{LISP_FENCE}"},
     "program_fence: the statement has 2 fences, not one"),
    (("45", "v", "The input"), {"fence": LISP_FENCE.replace("13", "''X")}, "holds a quote"),
    (("SUB", "v", "(SETQ"), {}, "slot 'v' ('SUB') is not one whole literal"),  # a function
    (("- ", "v", "(- "), {}, "slot 'v' ('- ') is not one whole literal"),
    (("F", "v", "(F A"), {}, "slot 'v' ('F') is not one whole literal"),
    (("A", "v", "(SETQ"), {}, "slot 'v' ('A') is not one whole literal"),  # a variable
    (("A", "v", "RED"), {}, "slot 'v' ('A') is not one whole literal"),  # and in data
    (("B", "v", "(SET 'B"), {}, "slot 'v' ('B') is not one whole literal"),
    (("L", "v", "(L N)"), {}, "slot 'v' ('L') is not one whole literal"),  # a parameter
    (("'", "v", "'X"), {}, 'slot \'v\' ("\'") is not one whole literal'),
    (("'X", "v", "'X"), {}, 'slot \'v\' ("\'X") is not one whole literal'),
    (("(", "v", "(SETQ"), {}, "slot 'v' ('(') is not one whole literal"),
    (("2", "v", "20"), {}, "slot 'v' ('2') is not one whole literal"),  # half a number
    (("3", "v", "-3"), {}, "slot 'v' ('3') is not one whole literal"),  # without its sign
    (("RE", "v", "RED"), {}, "slot 'v' ('RE') is not one whole literal"),
    (("20 (MULT -3", "v", "(SETQ"), {}, "slot 'v' ('20 (MULT -3') is not one whole literal"),
    (("N", "v", "`N` is"), {}, "slot 'v' varies a name that the program defines"),  # in the prose
])
def test_a_lisp_program_is_checked_before_any_draw(tmp_path, binding, changes, message):
    made, problems = lisp(tmp_path, binding, sample="{'v': '1'}",
                          **{"lexicon": NO_LEXICON, **changes})
    assert made is None and any(message in problem for problem in problems)


@pytest.mark.parametrize(("text", "line"), [
    ("SETQ", "(SETQ"), ("SUB", "(SETQ"), ("DEF", "(DEF"), ("CONS", "(DEF"), ("SET", "(SET 'B"),
    ("EVAL", "(-"), ("'", "'X"), ("(", "(SETQ"), (")", "(SETQ")])
def test_the_functions_quotes_and_brackets_are_operators_of_the_unit(tmp_path, text, line):
    made, problems = lisp(tmp_path, (text, "v", line), sample="{'v': '1'}")
    assert made is None and f"slot 'v' covers part of the operator {text!r}" in problems


@pytest.mark.parametrize(("text", "value", "message"), [
    ("13", "07", f"'07' {NUMBER_OR_NAME}"),
    ("13", "-0", f"'-0' {NUMBER_OR_NAME}"),
    ("13", "1000", f"'1000' {NUMBER_OR_NAME}"),
    ("13", "X", f"'X' {NUMBER_OR_NAME}"),
    ("13", "'X", None),
    ("13", "NIL", None),
    ("13", "A", None),
    ("13", "(ADD 1 2)", None),
    ("13", "1 2", "the number of arguments of F is 2, not 3"),
    ("13", "1))\n(ADD 1 2", "change more than the slots' text"),
    ("13", "13\n```", "change more than the slots' text"),
    ("RED", "Red", f"'Red' {DATA}"),
    ("RED", "'B", "quoted data holds a quote"),
    ("RED", "A", None),  # a variable's name
    ("RED", "F", None),
    ("RED", "CAR", None),
    ("RED", "NIL", None),
    ("RED", "BLUE SKY", None),
    ("RED", "(SKY)", None),
])
def test_a_lisp_program_is_checked_again_with_its_values(tmp_path, text, value, message):
    made, problems = lisp(tmp_path, (text, "v", text), sample=f"{{'v': {value!r}}}",
                          lexicon=NO_LEXICON)
    assert made is None and only(problems).startswith("variant 2, attempt 0: ")
    assert (message or "change more than the program's literals") in only(problems)
