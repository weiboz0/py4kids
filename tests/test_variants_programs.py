"""Program fences: the numbers of an assembly program as slots (design 018 D2 v16; plan sav-004
Part 3)."""

from pathlib import Path

import pytest
from variants_helpers import build, family, only

from tools.variants import programs
from tools.variants.build import short_answers
from tools.variants.markdown import Statement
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
    assert programs.LANGUAGES == ("assembly",)
    with pytest.raises(KeyError):
        programs.grammar_problems(LINES, "lisp")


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
    (("LOOP", "v", "LOOP  PRINT"), {}, "slot 'v' ('LOOP') is not one whole number"),
    (("LOOP", "v", "BL    LOOP"), {}, "slot 'v' ('LOOP') is not one whole number"),
    (("ADD", "v", "      ADD"), {}, "slot 'v' ('ADD') is not one whole number"),
    (("N", "v", "LOAD  N"), {}, "slot 'v' ('N') is not one whole number"),
    (("=", "v", "      ADD"), {}, "slot 'v' ('=') is not one whole number"),
    (("=6", "v", "      ADD"), {}, "slot 'v' ('=6') is not one whole number"),
    (("20", "v", "N     DC"), {}, "slot 'v' ('20') is not one whole number"),  # without its sign
    (("-", "v", "N     DC"), {}, "slot 'v' ('-') is not one whole number"),
    (("-2", "v", "N     DC"), {}, "slot 'v' ('-2') is not one whole number"),
    ((" -20", "v", "N     DC"), {}, "slot 'v' (' -20') is not one whole number"),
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
        "program_fence: the values change more than the program's numbers"]
    numbers = LINES.replace("-20", "7").replace("=6", "=-150")
    assert programs.changed_problems(LINES, numbers, "assembly") == []
