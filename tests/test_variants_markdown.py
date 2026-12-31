"""Slots and the visible text of a statement (design 018 D3.1; plan sav-001 Part 1.4)."""

import re
from pathlib import Path

import pytest

from tools.variants import commands
from tools.variants.build import short_answers
from tools.variants.markdown import MarkdownError, Statement, bind_slots
from tools.variants.spec import Binding

ROOT = Path(__file__).resolve().parents[1]


def place(source: str, *bindings: tuple, language: str | None = None):
    """`(text, name, at[, keep])` bindings placed in `source`."""
    made = [Binding(text, name, tuple(at), "x", tuple(*keep)) for text, name, at, *keep in bindings]
    slots, problems = bind_slots(source, made)
    assert not problems, problems
    return Statement(source, language).place(slots)


def owned(rendered) -> list[str]:
    """The visible text of each slot, by the characters' owners."""
    out = [""] * len(rendered.slots)
    for char, owner in zip(rendered.text, rendered.owners, strict=True):
        if owner is not None:
            out[owner] += char
    return out


def test_amount_and_operand_are_separate_slots():
    placed = place("Evaluate `LCIRC-11 1011001`.\n", ("11", "k", [1]), ("1011001", "x", [1]))
    rendered = placed.render({"k": "9", "x": "0000111"})
    assert rendered.source == "Evaluate `LCIRC-9 0000111`.\n"
    assert rendered.text == "Evaluate LCIRC-9 0000111."
    assert owned(rendered) == ["9", "0000111"]
    assert [rendered.source[s.start:s.end] for s in rendered.slots] == ["9", "0000111"]


def test_repeated_value_leaves_no_stale_example():
    placed = place("A card says 1C5₁₆.\nWhat is 1C5₁₆ in base 10?", ("1C5", "n", [1, 2]))
    rendered = placed.render({"n": "0AF"})
    assert rendered.text == "A card says 0AF₁₆. What is 0AF₁₆ in base 10?"
    assert owned(rendered) == ["0AF", "0AF"]


@pytest.mark.parametrize(("source", "text", "shown"), [
    ("Keep 2 * 57 here.", "57", "Keep 2 * 99 here."),
    ("A **bold\n  57** end", "57", "A bold 99 end"),
    ("- first 12\n- second\n  line 57\n", "57", "first 12\nsecond line 99"),
    ("one  \n57 two", "57", "one\n99 two"),
    ("1. a\n2. `` ` 57 ``", "57", "a\n` 99"),
    ("*a* __57__ snake_case", "57", "a 99 snake_case"),
])
def test_slots_are_placed_exactly(source, text, shown):
    rendered = place(source, (text, "n", [1])).render({"n": "99"})
    assert rendered.text == shown
    assert owned(rendered) == ["99"]
    assert rendered.source == source.replace(text, "99")


@pytest.mark.parametrize(("source", "text", "value"), [
    ("Total:\n57 apples", "57", "1."),  # a new list item, inside a paragraph or starting one
    ("57 apples", "57", "1."),
    ("Say `57`", "57", " 9 "),
    ("Say `57` now", "57", "`"),
    ("Say 57 and 3*", "57", "*9"),
])
def test_a_value_may_change_only_the_slots_text(source, text, value):
    placed = place(source, (text, "n", [1]))
    with pytest.raises(MarkdownError, match="change more than the slots' text"):
        placed.render({"n": value})


@pytest.mark.parametrize(("source", "construct"), [
    ("See [the graph](https://x.org/57).", "link"),
    ("```python\n57\n```", "a fence with the info string 'python'"),
    ("```\n57\n```", "a fence with the info string ''"),
    ("```text x\n57\n```", "a fence with the info string 'text x'"),
    # The site strips the opening line's indent from the content, so an indented fence's lines are
    # not the source's; this one's content line has none to strip.
    ("Run:\n\n  ```text\n57\n  ```", "a fence that does not start at the left edge"),
    ("- Run:\n\n  ```text\n  57\n  ```", "a fence that does not start at the left edge"),
    ("```text\n57\n  ```", "a fence that is not closed at the left edge"),
    ("```text\n57\n", "a fence that is not closed at the left edge"),
    ("```text", "a fence that is not closed at the left edge"),
    ("```text\n5 < 7\n```", "a `<`"),
    ("    57", "code_block"),
    ("Find $57$.", "`\\$` math"),
    ("Find \\*57.", "a backslash escape"),
    ("Find &amp; 57.", "an entity"),
    ("Find <!-- 57 -->.", "an HTML comment"),
    ("::: {.notice}\n57\n:::", "a `:::` container"),
    ("Find `57`{=latex}.", "a raw `{=…}` span"),
    ("Is 3 < 57?", "a `<`"),
    ("| a | b |\n|---|---|\n| 57 |", "a table row with 1 cells under a header with 2"),
    ("| a | b |\n|---|---|\n| 5 | 7 | 9 |", "a table row with 3 cells under a header with 2"),
    ("| a | b |\n|---|---|\n| 5 | 7 |\nAsk.", "a table row with 1 cells under a header with 2"),
    ("| a |\n|---|\n| 5\\|7 |", "a `\\\\\\|` in a table"),
    ("| a\\|b |\n|---|\n| 57 |", "a `\\\\\\|` in a table"),
    ("# 57", "heading"),
    ("Is ~~57~~ it?", "strikethrough"),
    ("![57](a.png)", "image"),
    ("Find 57.\n\n[57]: https://x.org", "a link reference definition"),
])
def test_unsupported_constructs_fail_by_name(source, construct):
    with pytest.raises(MarkdownError, match=f"unsupported Markdown in the statement: {construct}"):
        Statement(source)


FENCE = "Run it.\n\n```text\nPUSH(5)\nPUSH(12)\nPUSH(5)\n```\n\nWhat is on top?"


def test_a_fence_is_one_run_with_its_line_breaks():
    placed = place(FENCE, ("5", "x", [2], [1]))
    assert [run.content for run in placed.statement.fences] == ["PUSH(5)\nPUSH(12)\nPUSH(5)"]
    rendered = placed.render({"x": "40"})  # the second of two equal lines
    assert rendered.source == FENCE.replace("PUSH(5)\n```", "PUSH(40)\n```")
    # The site drops the fence's last line break, so the paragraph follows after one.
    assert rendered.text == "Run it.\nPUSH(5)\nPUSH(12)\nPUSH(40)\nWhat is on top?"
    assert owned(rendered) == ["40"]


@pytest.mark.parametrize("value", ["5)\n```", "5)\n```\n(", "5)\n\n```\n\n- (7"])
def test_a_value_that_closes_the_fence_fails(value):
    with pytest.raises(MarkdownError, match="change more than the slots' text"):
        place(FENCE, ("5", "x", [2], [1])).render({"x": value})


def test_an_origin_is_the_authored_offset_of_a_fixed_character():
    source = "Say `57` or **no**.\n\n| a |\n|---|\n| 57 |"
    rendered = place(source, ("57", "n", [1], [2])).render({"n": "123"})
    assert rendered.text == "Say 123 or no.\na\n57"
    for char, owner, origin in zip(rendered.text, rendered.owners, rendered.origins, strict=True):
        assert origin is None if owner is not None or char == "\n" else source[origin] == char


TABLE = """Look:

| M | A | `B` |
|---|:---:|---|
|**A**|  0 | 1 |
| | 1 |   |
B | `1` | **0**

Then stop."""


def test_a_tables_cells_are_placed_one_by_one():
    placed = place(TABLE, ("1", "x", [2], [1, 3]), ("0", "y", [1, 2]))
    rendered = placed.render({"x": "7", "y": "9"})
    assert rendered.source == TABLE.replace("| | 1", "| | 7").replace("0", "9")
    # An empty cell still has its separators.
    assert rendered.text == "Look:\nM A B\nA 9 1\n 7 \nB 1 9\nThen stop."
    assert owned(rendered) == ["9", "7", "9"]


@pytest.mark.parametrize("table", ["| | a |\n|---|---|\n| b | 57 |", "|| a |\n|---|---|\n| b | 57 |"])
def test_an_empty_first_header_cell_may_not_open_the_statement(table):
    """The site's visible text has one space less there. After other text the two agree."""
    message = "a table with an empty first header cell at the statement's start"
    with pytest.raises(MarkdownError, match=message):
        Statement(table)
    rendered = place(f"Look:\n\n{table}", ("57", "n", [1])).render({"n": "8"})
    assert rendered.text == "Look:\n a\nb 8"
    assert place("| a | |\n|---|---|\n| | 57 |", ("57", "n", [1])).render({"n": "8"}).text == "a \n 8"


def test_a_header_cell_may_hold_a_slot():
    rendered = place("| M | 57 |\n|---|---|\n| 1 | 2 |", ("57", "n", [1])).render({"n": "8"})
    assert rendered.text == "M 8\n1 2"


@pytest.mark.parametrize("value", ["1 | 2", "|", "1|", "|1", "1\\"])
def test_a_value_that_splits_a_cell_fails(value):
    for source in ("| a | b |\n|---|---|\n|57|3|", "| a | b |\n|---|---|\n|3|57|"):
        with pytest.raises(MarkdownError):
            place(source, ("57", "n", [1])).render({"n": value})


def test_the_matrix_of_unit_12_varies_cell_by_cell():
    """Unit 12 e-026: the `1` of the rule text is kept, and each row's cells are told apart."""
    unit = ROOT / "acsl/units/unit-12-graph-theory"
    source = short_answers(ROOT, "acsl", unit)[0]["e-026"].statement_md
    zero, one = ([m.start() for m in re.finditer(digit, source)] for digit in "01")
    assert (len(zero), len(one)) == (10, 7)
    cells = sorted([(at, "0", n) for n, at in enumerate(zero, 1)]
                   + [(at, "1", n) for n, at in enumerate(one[1:], 2)])
    names = [row + column for row in "ABCD" for column in "ABCD"]
    others = {"0": range(1, 11), "1": range(1, 8)}
    bindings = [(digit, name, [n], [k for k in others[digit] if k != n])
                for name, (_at, digit, n) in zip(names, cells, strict=True)]
    placed = place(source, *bindings)
    authored = {name: digit for name, (_at, digit, _n) in zip(names, cells, strict=True)}
    assert placed.render(authored).source == source
    rendered = placed.render({**authored, "AD": "0", "DA": "1"})
    assert "is 1 when" in rendered.text
    assert "\nM A B C D\nA 0 1 0 0\nB 0 0 1 0\nC 1 0 0 1\nD 1 1 0 0\nHow" in rendered.text


@pytest.mark.parametrize(("source", "slot", "value", "shown"), [
    ("Simplify `~(A ⊕ B) ⊙ C`.", "⊕", "⊙", "Simplify ~(A ⊙ B) ⊙ C."),
    ("Run:\n\n```text\nINPUTS A B\nout = NOR(B, B)\n```\n\nWhen is `out` 1?", "B, B", "A, B",
     "Run:\nINPUTS A B\nout = NOR(A, B)\nWhen is out 1?"),
    (("The FSA starts in `q0`:\n\n| state | a | b |\n|---|---|---|\n| **q0** | `q1` | — |\n\n"
      "Which are accepted?\n\n- **(A)** `ab`\n- **(B)** λ"), "`ab`", "`ba`",
     "The FSA starts in q0:\nstate a b\nq0 q1 —\nWhich are accepted?\n(A) ba\n(B) λ"),
])
def test_the_visible_text_of_units_08_11_and_13(source, slot, value, shown):
    """As the site's `visibleText` reads its own page (plan sav-003 Part 3, parity)."""
    bound = (slot.strip("`"), "x", [1])
    rendered = place(source, bound).render({"x": value.strip("`")})
    assert rendered.text == shown and owned(rendered) == [value.strip("`")]


def test_the_visible_text_of_an_assembly_fence():
    """The columns stay, spaces at a line's start included, as the site's `visibleText` reads its
    own page (plan sav-004 Part 3, parity)."""
    source = ("After it runs, what is `N`?\n\n```text\nN     DC    20\nLOOP  LOAD  N\n"
              "      SUB   =6\n      STORE N\n      BG    LOOP\n      END\n```\n")
    rendered = place(source, ("20", "n", [1]), ("6", "step", [1])).render({"n": "-7", "step": "12"})
    assert rendered.text == ("After it runs, what is N?\nN     DC    -7\nLOOP  LOAD  N\n"
                             "      SUB   =12\n      STORE N\n      BG    LOOP\n      END")
    assert owned(rendered) == ["-7", "12"]


CASES = ("f(x) = { f(x - 2) + 3        if x > 4 and x != 7\n"
         "       { x * x - 1           if x <= 4\n"
         "       { 0                   if x < 9 and x = 7")


def test_the_visible_text_of_a_recursive_definition():
    """`<`, `<=` and `!=` as written, and the columns stay, as the site's `visibleText` reads its own
    page (plan sav-005 Part 3, parity)."""
    source = f"```text\n{CASES}\n```\n\nFind `f(11)`.\n"
    slots, problems = bind_slots(source, [Binding("4", "limit", (1, 2), "x"),
                                          Binding("11", "asked", (1,), "x")])
    assert not problems
    rendered = Statement(source, "recursion").place(slots).render({"limit": "6", "asked": "-20"})
    assert rendered.text == ("f(x) = { f(x - 2) + 3        if x > 6 and x != 7\n"
                             "       { x * x - 1           if x <= 6\n"
                             "       { 0                   if x < 9 and x = 7\nFind f(-20).")
    assert owned(rendered) == ["6", "6", "-20"]


@pytest.mark.parametrize(("source", "construct"), [
    (f"Is 3 < 4?\n\n```text\n{CASES}\n```", "a `<`"),  # in the prose, before or after
    (f"```text\n{CASES}\n```\n\nIs `3 < 4`?", "a `<`"),
    (f"```text\n{CASES}\n```\n\n```text\n{CASES}\n```", "a `<`"),  # two fences
    (f"```text\n{CASES}\n```\n\n```text\nx\n```", "a `<`"),
    ("Is 3 < 4?", "a `<`"),  # no fence
    ("    3 < 4", "a `<`"),
    (f"```text <\n{CASES}\n```", "a `<`"),
    (f"```text\n{CASES}", "a `<`"),  # its last line is not a closing one
    (f"```cases\n{CASES}\n```", "a fence with the info string 'cases'"),
    (f"  ```text\n{CASES}\n  ```", "a fence that does not start at the left edge: '  ```text'"),
    (f"```text\n{CASES}\n$x\n```", "`$` math"),
    (f"```text\n{CASES}\n<!-- x -->\n```", "an HTML comment"),
    (f"```text\n{CASES}\n:::\n```", "a `:::` container"),
    (f"```text\n{CASES}\n{{=x}}\n```", "a raw `{=…}` span"),
    (f"```text\n{CASES}\r\n```", "a carriage return"),
])
def test_a_declared_program_fence_allows_an_angle_bracket_inside_it_alone(source, construct):
    with pytest.raises(MarkdownError) as error:
        Statement(source, "recursion")
    assert str(error.value) == f"unsupported Markdown in the statement: {construct}"


def test_an_undeclared_fence_with_an_angle_bracket_is_refused():
    source = f"```text\n{CASES}\n```"
    assert Statement(source, "recursion").fences[0].content == CASES
    with pytest.raises(MarkdownError, match="unsupported Markdown in the statement: a `<`"):
        Statement(source)


def test_the_visible_text_of_a_lisp_fence():
    """A quote, a list and a negative number as written, as the site's `visibleText` reads its own
    page (plan sav-006 Part 3, parity)."""
    source = ("Consider the following program.\n\n```lisp\n(SETQ A '(RED (7 -12)))\n"
              "(CONS 'X (CDR A))\n```\n\nWhat is the value?\n")
    slots, problems = bind_slots(source, [Binding("7", "n", (1,), "x"), Binding("-12", "m", (1,), "x"),
                                          Binding("RED", "word", (1,), "x")])
    assert not problems
    rendered = Statement(source, "lisp").place(slots).render({"n": "-3", "m": "40", "word": "GREEN"})
    assert rendered.text == ("Consider the following program.\n(SETQ A '(GREEN (-3 40)))\n"
                             "(CONS 'X (CDR A))\nWhat is the value?")
    assert owned(rendered) == ["GREEN", "-3", "40"]


PYTHON = ("def f(n):\n    if n <= 12:\n        return n % 5\n    return f(n // 2)\n\n\n"
          "A = [[1, 2],\n     [3, 4]]\nfor i in range(9, 0, -2):\n    A[0][1] = A[1][0] + f(i)\n"
          "print(len(A), A[0][1])")


def test_the_visible_text_of_a_python_fence_and_its_input():
    """The indents and the empty lines stay, and the input is a line of its own, as the site's
    `visibleText` reads its own page (plan sav-007 Part 3, parity)."""
    source = f"```python\n{PYTHON}\n```\n\n**Input**\n\n```text\n3 1 4\n```\n\nWhat is\nprinted?\n"
    rendered = place(source, ("12", "limit", [1]), ("9", "start", [1]), ("4", "last", [2], [1]),
                     language="python").render({"limit": "20", "start": "7", "last": "60"})
    program = PYTHON.replace("12", "20").replace("9", "7")
    assert rendered.text == f"{program}\nInput\n3 1 60\nWhat is printed?"
    assert owned(rendered) == ["20", "7", "60"]


def test_the_visible_text_of_a_python_fence_with_texts():
    """The quotes stay, also around a text without letters."""
    program = ('import math\n\nS = "HAPPY PANDA"\nout = ""\nif not (S[0] != "a") or "AN" in S and '
               'len(S) > 3:\n    out = S[1:].lower() + "@"\nelif S[0] >= "N":\n'
               '    out = S.replace("A", "+")\nprint(out, -7)')
    source = f"```python\n{program}\n```\n\n**Input**\n\n```text\nZebra\n```\n\nWhat is printed?\n"
    rendered = place(source, ("PANDA", "word", [1]), ("Zebra", "input", [1]),
                     language="python").render({"word": "OTTER", "input": "Tiger"})
    program = program.replace("PANDA", "OTTER")
    assert rendered.text == f"{program}\nInput\nTiger\nWhat is printed?"
    assert owned(rendered) == ["OTTER", "Tiger"]


def test_the_visible_text_of_an_input_of_several_lines():
    """One number on each line, read until the 0 (plan sav-009 Part 3, parity)."""
    program = ("n = int(input())\nlast = (0, 0)\nwhile n != 0:\n    last = (n, last[0] + 1)\n"
               "    n = int(input())\na, b = last[1], last[0]\nprint(a, b)")
    source = f"```python\n{program}\n```\n\n**Input**\n\n```text\n5\n1\n9\n0\n```\n\nWhat is printed?\n"
    rendered = place(source, ("5", "a", [1]), ("9", "c", [1]),
                     language="python").render({"a": "12", "c": "7"})
    assert rendered.text == f"{program}\nInput\n12\n1\n7\n0\nWhat is printed?"
    assert owned(rendered) == ["12", "7"]


def test_the_visible_text_of_pseudocode_and_its_input_span():
    program = "INPUT n\nWHILE n < 40\n   n = n * 3\nEND WHILE\nOUTPUT n"
    source = f"```text\n{program}\n```\n\n**Input.** `n = 7`\n\nWhat **exactly** is output?\n"
    rendered = place(source, ("40", "limit", [1]), ("7", "n", [1]), language="wdtpd").render(
        {"limit": "50", "n": "11"})
    assert rendered.text == f"{program.replace('40', '50')}\nInput. n = 11\nWhat exactly is output?"
    assert owned(rendered) == ["50", "11"]


@pytest.mark.parametrize(("info", "language"), [
    ("lisp", None), ("lisp", "assembly"), ("lisp", "recursion"), ("text", "lisp"), ("", "lisp"),
    ("LISP", "lisp"), ("lisp x", "lisp"), ("python", "lisp"), ("python", "wdtpd"), ("text", "python"),
    ("Python", "python"), ("python", None)])
def test_a_fence_has_the_info_string_of_its_language(info, language):
    with pytest.raises(MarkdownError) as error:
        Statement(f"```{info}\n(ADD 1 2)\n```", language)
    assert str(error.value) == ("unsupported Markdown in the statement: a fence with the info string "
                                f"{info!r}")


def test_a_lisp_fence_stands_closed_at_the_left_edge():
    assert Statement("```lisp\n(ADD 1 2)\n```", "lisp").fences[0].content == "(ADD 1 2)"
    for source, construct in (("  ```lisp\n(ADD 1 2)\n  ```", "does not start at the left edge"),
                              ("```lisp\n(ADD 1 2)", "is not closed at the left edge")):
        with pytest.raises(MarkdownError, match=f"a fence that {construct}"):
            Statement(source, "lisp")


def test_a_slot_across_two_runs_fails():
    slots, problems = bind_slots("a 5**7** b", [Binding("5**7", "n", (1,), "x")])
    assert not problems
    with pytest.raises(MarkdownError, match="slot 'n' .* is not wholly inside one run"):
        Statement("a 5**7** b").place(slots)


def test_every_occurrence_is_accounted_for():
    source = "LCIRC-11 1011001 and 11"
    amount, operand = Binding("11", "k", (1,), "x"), Binding("1011001", "x", (1,), "x")
    _slots, problems = bind_slots(source, [amount, operand])
    # The second `11` lies in the operand's slot; the third is nowhere.
    assert len(problems) == 1
    assert problems[0].startswith("binding 'k': occurrence 3 of '11' is unaccounted for")
    kept = Binding("11", "k", (1,), "x", (3,))
    assert bind_slots(source, [kept, operand])[1] == []


def test_overlapping_and_missing_occurrences_fail():
    _slots, problems = bind_slots("abc", [Binding("ab", "l", (1,), "x"), Binding("bc", "r", (1,), "x")])
    assert problems == ["slots 'l' and 'r' overlap at 'abc'"]
    _slots, problems = bind_slots("abc", [Binding("ab", "l", (1, 2), "x")])
    assert problems == ["binding 'l': 'ab' has no occurrence 2 in the statement (1 found)"]


def test_the_input_of_a_program_is_placed():
    """A Python program keeps its indentation and its `<`; the input's own fence is a run too."""
    program = "n = int(input())\nwhile n < 50:\n    n = n * 3\nprint(n)"
    source = f"```python\n{program}\n```\n\n**Input**\n\n```text\n7 12\n```\n\nWhat is printed?\n"
    slots, problems = bind_slots(source, [Binding("50", "end", (1,), "x"),
                                          Binding("7", "n", (1,), "x")])
    assert not problems
    statement = Statement(source, "python")
    assert [fence.content for fence in statement.fences] == [program]
    assert [(shown.form, shown.text) for shown in statement.inputs] == [("python", "7 12")]
    rendered = statement.place(slots).render({"end": "80", "n": "40721"})
    assert rendered.text == ("n = int(input())\nwhile n < 80:\n    n = n * 3\nprint(n)\nInput\n"
                             "40721 12\nWhat is printed?")
    assert owned(rendered) == ["80", "40721"]


def test_the_input_of_pseudocode_is_placed():
    source = "```text\nINPUT n\nOUTPUT n\n```\n\n**Input.** `n = 7`\n\nWhat is output?\n"
    slots, problems = bind_slots(source, [Binding("7", "n", (1,), "x")])
    assert not problems
    statement = Statement(source, "wdtpd")
    assert [(shown.form, shown.text) for shown in statement.inputs] == [("wdtpd", "n = 7")]
    rendered = statement.place(slots).render({"n": "100"})
    assert rendered.text == "INPUT n\nOUTPUT n\nInput. n = 100\nWhat is output?"
    assert owned(rendered) == ["100"]
    assert Statement(source, "assembly").inputs == []


RUN = "```python\nn = int(input())\nprint(n < 3)\n```"


@pytest.mark.parametrize(("source", "construct"), [
    (f"**Input**\n\n```text\n7\n```\n\n{RUN}", "an input before the program"),
    (f"**Input.** None: the program reads no input.\n\n{RUN}", "an input before the program"),
    (f"{RUN}\n\n**Input**\n\n```text\n<7\n```", "a `<`"),
    (f"{RUN}\n\n{RUN}\n\n**Input**\n\n```text\n7\n```", "a `<`"),
    (f"{RUN}\n\n```text\n7\n```", "a `<`"),  # a second fence that is no input
    (f"{RUN}\n\n**Input**\n\nHere:\n\n```text\n7\n```", "a `<`"),
    (f"{RUN.replace('<', '+')}\n\n**Input**\n\nHere:\n\n```text\n7\n```",
     "a fence with the info string 'text'"),
    (f"{RUN.replace('<', '+')}\n\n**Input**\n\n```\n7\n```", "a fence with the info string ''"),
    (f"{RUN.replace('<', '+')}\n\n**Input**\n\n```python\n7\n```",
     "a fence with the info string 'python'"),
])
def test_an_input_fence_stands_after_the_program_and_its_paragraph(source, construct):
    with pytest.raises(MarkdownError) as error:
        Statement(source, "python")
    assert str(error.value) == f"unsupported Markdown in the statement: {construct}"


def test_an_input_of_several_names_is_placed():
    source = 'INPUT\n\n```text\nINPUT x, S\nOUTPUT x\n```\n\n**Input:** `x = -4`, `S = "CAT"`\n'
    slots, problems = bind_slots(source, [Binding("-4", "x", (1,), "x"),
                                          Binding("CAT", "word", (1,), "x")])
    assert not problems
    statement = Statement(source, "wdtpd", try_it=True)
    assert [(shown.form, shown.text) for shown in statement.inputs] == [
        ("wdtpd", 'x = -4, S = "CAT"')]
    assert [run.content for run in statement.inputs[0].runs] == ["x = -4", 'S = "CAT"']
    rendered = statement.place(slots).render({"x": "12", "word": "OTTER"})
    assert rendered.text.endswith('\nInput: x = 12, S = "OTTER"')
    assert owned(rendered) == ["12", "OTTER"]
    assert Statement(source, "wdtpd").inputs[0].form is None  # an exercise writes `**Input.**`


def test_an_array_above_the_program_is_placed():
    program = "```text\nOUTPUT A(1)\n```\n"
    source = f"The array `A` holds\n`A(1) = 4`, `A(2) = 9`.\n\n{program}"
    statement = Statement(source, "wdtpd")
    assert [array.text for array in statement.arrays] == ["A(1) = 4, A(2) = 9"]
    slots, problems = bind_slots(source, [Binding("9", "v", (1,), "x")])
    rendered = statement.place(slots).render({"v": "7"})
    assert not problems and "The array A holds A(1) = 4, A(2) = 7.\n" in rendered.text
    for other in (f"Use `A`, `B`.\n\n{program}", f"`A(1) = 4`; `A(2) = 9`\n\n{program}",
                  f"{program}\n`A(1) = 4`, `A(2) = 9`.\n"):
        assert Statement(other, "wdtpd").arrays == []
    assert Statement(source, "assembly").arrays == []


def test_every_statement_of_the_units_with_variants_is_supported():
    """Every short answer of the sixteen units, the exempt ones too, but for three of Unit 08.
    Units 00, 02, 03, 06, 07, 10 and 14 are read with their declared fences, the exempt items of
    Units 07 and 14 too: a definition and a program hold `<`, and LISP and Python have their own
    info strings."""
    seen, refused = 0, {}
    languages = {"unit-02": "recursion", "unit-06": "wdtpd", "unit-07": "lisp", "unit-10": "wdtpd",
                 "unit-03": "wdtpd", "unit-14": "wdtpd"}
    for unit in ("unit-00-acsl-foundations", "unit-01-computer-number-systems",
                 "unit-02-recursive-functions",
                 "unit-03-wdtpd-branching", "unit-14-wdtpd-strings",
                 "unit-04-prefix-infix-postfix", "unit-05-bit-string-flicking",
                 "unit-06-wdtpd-looping", "unit-07-lisp", "unit-08-boolean-algebra",
                 "unit-09-data-structures", "unit-10-wdtpd-arrays", "unit-11-fsas-regular-expressions",
                 "unit-12-graph-theory", "unit-13-digital-electronics",
                 "unit-15-assembly-language"):
        items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units" / unit)
        for name, item in items.items():
            python = "```python" in item.statement_md
            try:
                statement = Statement(item.statement_md, "python" if python else languages.get(unit[:7]))
            except MarkdownError as error:
                refused[unit[:7], name] = str(error).rsplit(": ", 1)[1]
                continue
            assert statement.place(()).render({}).source == item.statement_md
            seen += 1
    # sav-002's five units, then 08, 11, 13, 15, 02, 07, 06, 10, 03, 14, 00
    assert seen == 98 + 21 + 16 + 18 + 14 + 11 + 18 + 16 + 16 + 18 + 16 + 5
    assert refused == {("unit-08", "e-002"): "a `<`", ("unit-08", "e-020"): "`$` math",
                       ("unit-08", "e-034"): "`$` math"}


def test_every_fence_of_unit_09_holds_commands_alone():
    items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units/unit-09-data-structures")
    fences = {name: fence.content for name, item in items.items()
              for fence in Statement(item.statement_md).fences}
    assert set(fences) == {"e-002", "e-004", "e-006", "e-018", "e-020", "u09t01"}
    assert {name: commands.grammar_problems(text) for name, text in fences.items()} == {
        name: [] for name in fences}
