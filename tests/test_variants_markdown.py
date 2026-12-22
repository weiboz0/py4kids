"""Slots and the visible text of a statement (design 018 D3.1; plan sav-001 Part 1.4)."""

from pathlib import Path

import pytest

from tools.variants.build import short_answers
from tools.variants.markdown import MarkdownError, Statement, bind_slots
from tools.variants.spec import Binding

ROOT = Path(__file__).resolve().parents[1]


def place(source: str, *bindings: tuple):
    """`(text, name, at[, keep])` bindings placed in `source`."""
    made = [Binding(text, name, tuple(at), "x", tuple(*keep)) for text, name, at, *keep in bindings]
    slots, problems = bind_slots(source, made)
    assert not problems, problems
    return Statement(source).place(slots)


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
    ("```text\n57\n```", "fence"),
    ("Find $57$.", "`\\$` math"),
    ("Find \\*57.", "a backslash escape"),
    ("Find &amp; 57.", "an entity"),
    ("Find <!-- 57 -->.", "an HTML comment"),
    ("::: {.notice}\n57\n:::", "a `:::` container"),
    ("Find `57`{=latex}.", "a raw `{=…}` span"),
    ("Is 3 < 57?", "a `<`"),
    ("| a |\n|---|\n| 57 |", "table"),
    ("# 57", "heading"),
    ("Is ~~57~~ it?", "strikethrough"),
    ("![57](a.png)", "image"),
    ("Find 57.\n\n[57]: https://x.org", "a link reference definition"),
])
def test_unsupported_constructs_fail_by_name(source, construct):
    with pytest.raises(MarkdownError, match=f"unsupported Markdown in the statement: {construct}"):
        Statement(source)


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


def test_every_pilot_statement_is_supported():
    seen = 0
    for unit in ("unit-01-computer-number-systems", "unit-05-bit-string-flicking"):
        items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units" / unit)
        for item in items.values():
            statement = Statement(item.statement_md)
            assert statement.place(()).render({}).source == item.statement_md
            seen += 1
    assert seen == 37
