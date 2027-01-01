"""The real books' half of `tests/test_variants_markdown.py` (plan sep-020)."""

from pathlib import Path

from tools.variants import commands
from tools.variants.build import short_answers
from tools.variants.markdown import MarkdownError, Statement

ROOT = Path(__file__).resolve().parents[2]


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
