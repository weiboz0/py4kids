"""The generation loop on one item (design 018 D3; plan sav-001 Part 1.7)."""

import re
from dataclasses import replace

import pytest
from variants_helpers import FLIP, FORMAT, LEXICON, SAMPLE, build, family, only

from tools.variants.spec import Lexicon

# A draw from a small, known value space.
ONE_OF = "{{'x': draw.pick({!r})}}"


def test_an_item_gets_its_variants(tmp_path):
    made, problems = build(tmp_path)
    assert problems == []
    assert [variant.n for variant in made.variants] == list(range(2, 11))
    statements = {variant.statement_md for variant in made.variants}
    assert len(statements | {made.statement_md}) == 10
    for variant in made.variants:
        value = variant.values["x"]
        assert variant.statement_md == f"Evaluate `NOT {value}`."
        assert variant.answer == "".join("10"[int(bit)] for bit in value)
        assert [variant.statement_md[s.start:s.end] for s in variant.slots] == [value]
    assert [made.statement_md[s.start:s.end] for s in made.slots] == ["1011"]
    assert [(b.statement_md, b.answer) for b in made.boundaries] == [("Evaluate `NOT 1111`.", "0000")]


def test_count_sets_the_number_of_variants(tmp_path):
    made, _ = build(tmp_path, count=4)
    assert [variant.n for variant in made.variants] == [2, 3, 4]


def test_a_rebuild_rejects_the_same_draws(tmp_path):
    """The export and the audit call the same build; a draw that renders as its own answer uses up
    the same attempt in both."""
    code = family(ONE_OF.format(["1001", "0001", "0011", "0111"]), FLIP)
    shown = {"case": "sensitive", "hint": "not `0110`"}
    first, second = (build(tmp_path, code, count=4, answer_format=shown)[0] for _ in range(2))
    assert first == second
    assert {"duplicate", "shows its answer"} <= {reason for _, _, reason in first.rejected}


# --- before any draw --------------------------------------------------------------------------


@pytest.mark.parametrize(("changes", "message"), [
    ({"title": "Flip 1011"}, "the example value '1011' of 'x' is in the title"),
    ({"bind": [{"text": "1011", "as": "x", "at": [1], "pattern": "[01]{5}"}]},
     "the example value '1011' of 'x' does not match its pattern"),
    ({"statement": "Evaluate `NOT 1011` and 1011."}, "occurrence 2 of '1011' is unaccounted for"),
    ({"statement": "Find $1011$."}, "unsupported Markdown in the statement: `$` math"),
    ({"bind": [{"text": "OT", "as": "x", "at": [1], "pattern": "OT"}],
      "example": {"x": "OT"}}, "slot 'x' covers part of the operator 'NOT'"),
    ({"statement": "Write 1011₂ in base 8.",
      "bind": [{"text": "1011₂", "as": "x", "at": [1], "pattern": "[01]{4}₂"}],
      "example": {"x": "1011₂"}}, "slot 'x' covers part of the operator '₂'"),
    ({"generator": "other.item"}, "generator 'other.item': no variants/other.py"),
    ({"canonical": "0101"}, "the generator answers the example with '0100', not the authored"),
    ({"answer_pattern": "1[01]{3}"}, "the authored answer does not match answer_pattern"),
])
def test_authored_checks(tmp_path, changes, message):
    made, problems = build(tmp_path, **changes)
    assert made is None
    assert message in only(problems)


def test_a_title_match_folds_case_with_the_format(tmp_path):
    changes = {"statement": "Say `ab`.", "title": "The AB card", "canonical": "x",
               "bind": [{"text": "ab", "as": "x", "at": [1], "pattern": "[a-z]{2}"}],
               "example": {"x": "ab"}, "answer_pattern": "x"}
    code = family("{'x': 'cd'}", "'x'")
    assert not any("in the title" in p for p in build(tmp_path, code, **changes)[1])
    folded = {"case": "insensitive", "hint": "one word"}
    assert "is in the title" in only(build(tmp_path, code, answer_format=folded, **changes)[1])


def test_or_is_not_found_inside_xor(tmp_path):
    # A slot over XOR's own letters is refused for XOR, never for OR.
    _, problems = build(tmp_path, statement="Evaluate `XOR 1011`.",
                        bind=[{"text": "OR", "as": "x", "at": [1], "pattern": "OR"}],
                        example={"x": "OR"})
    assert only(problems) == "slot 'x' covers part of the operator 'XOR'"


@pytest.mark.parametrize(("parts", "changes", "message"), [
    ({"check": "['the statement shows base 2'] if params['base'] != 2 else []"},
     {"params": {"base": 8}}, "check_params: the statement shows base 2"),
    ({"invariants": "{'domain': lambda v, p: v['x'][0] == '0'}"}, {},
     "invariant domain is false on the example"),
    ({"invariants": "{'other': lambda v, p: True}"}, {}, "the family has no invariant domain"),
])
def test_agreement_checks(tmp_path, parts, changes, message):
    made, problems = build(tmp_path, family(SAMPLE, FLIP, **parts), **changes)
    assert made is None
    assert message in only(problems)


def test_the_answer_keeps_the_authored_form(tmp_path):
    """Lowercase hex would hash the same under `insensitive`, and still disagrees."""
    _, problems = build(tmp_path, family(SAMPLE, "'5e'"), canonical="5E", answer_pattern="[0-9A-F]+",
                        answer_format={"case": "insensitive", "hint": "hex"})
    assert "answers the example with '5e', not the authored answer" in only(problems)


# --- draws that are retried ---------------------------------------------------------------------


def reasons(made) -> set[str]:
    return {reason for _, _, reason in made.rejected}


def test_a_draw_with_no_unique_answer_is_retried(tmp_path):
    made, _ = build(tmp_path, family(SAMPLE, f"None if values['x'][0] == '0' else {FLIP}"), count=5)
    assert "no unique answer" in reasons(made)
    assert all(variant.values["x"][0] == "1" for variant in made.variants)


def test_an_invariant_is_retried_and_holds_on_every_variant(tmp_path):
    """The teaching point, and a domain such as "no negative difference"; the answer of a draw that
    fails one is never judged (here it would not match `answer_pattern`)."""
    code = family(SAMPLE, f"'-1' if values['x'][0] == '0' else {FLIP}",
                  invariants="{'domain': lambda v, p: v['x'][0] == '1'}")
    made, problems = build(tmp_path, code, count=5)
    assert problems == []
    assert "invariant domain" in reasons(made)
    assert all(variant.values["x"][0] == "1" for variant in made.variants)


def test_duplicates_are_retried_as_the_page_shows_them(tmp_path, monkeypatch):
    """Two values that differ only in the width of a space look the same once rendered.
    No pattern may take a space, so that rule is off here."""
    monkeypatch.setattr("tools.variants.spec.pattern_problem", lambda pattern: None)
    code = family("{'x': draw.pick(['1  1', '1 1', '0 1', '1 0', '0 0'])}",
                  "values['x'].replace(' ', '')", boundaries="[{'x': '0 0'}]")
    made, problems = build(tmp_path, code, statement="Join `1 1`.", canonical="11", count=4,
                           bind=[{"text": "1 1", "as": "x", "at": [1],
                                  "pattern": "[01] {1,2}[01]"}],
                           example={"x": "1 1"}, answer_pattern="[01]{2}")
    assert problems == []
    assert "duplicate" in reasons(made)
    assert "1  1" not in [variant.values["x"] for variant in made.variants]


@pytest.mark.parametrize("changes", [
    {"answer_format": {"case": "sensitive", "hint": "as in `00110`, not `0110`"}},
    {"title": "The 0110 card"},
    {"statement": "Evaluate `NOT 1011`. It is not 0110."},
])
def test_a_prompt_that_shows_the_answer_is_retried(tmp_path, changes):
    code = family(ONE_OF.format(["1001", "0001", "0011", "0111"]), FLIP)
    made, problems = build(tmp_path, code, count=4, **changes)
    assert problems == []
    assert "shows its answer" in reasons(made)
    assert "0110" not in [variant.answer for variant in made.variants]


def test_an_answer_split_by_markup_is_seen_as_rendered(tmp_path):
    code = family(ONE_OF.format(["1001", "0001", "0011", "0111"]),
                  "' '.join('10'[int(bit)] for bit in values['x'])")
    made, problems = build(tmp_path, code, count=4, canonical="0 1 0 0", answer_pattern="[01 ]{7}",
                           statement="Evaluate `NOT 1011`. It is not 0 **1** 1 0.")
    assert problems == []
    assert "shows its answer" in reasons(made)
    assert "0 1 1 0" not in [variant.answer for variant in made.variants]


def test_an_answer_across_a_slot_edge_is_seen(tmp_path):
    """The value's last token and the fixed text after it together show the answer."""
    code = family(ONE_OF.format(["0001", "0010", "0011", "0100"]),
                  "values['x'] + ' 7' if values['x'] == '0001' else values['x'][::-1] + ' 8'")
    made, problems = build(tmp_path, code, count=4, statement="Join 1011 7.", canonical="1101 8",
                           answer_pattern="[01]{4} [78]")
    assert problems == []
    assert "shows its answer" in reasons(made)
    assert "0001" not in [variant.values["x"] for variant in made.variants]


def test_an_allowed_match_lies_wholly_inside_one_slot(tmp_path):
    echo = family(SAMPLE, "values['x']")
    changes = {"canonical": "1011", "statement": "Say `1011`."}
    _, problems = build(tmp_path, echo, **changes)
    assert "no draw is accepted in 1000 attempts" in only(problems)
    allowed = {"answer_in_prompt": {"slots": "the operand may be its own answer"}}
    made, problems = build(tmp_path, echo, **changes, **allowed)
    assert problems == [] and len(made.variants) == 9
    # Never in the fixed text, the hint or the title.
    for shown in ({"statement": "Say `1011`, not 0110."},
                  {"answer_format": {**FORMAT, "hint": "like 0110"}}, {"title": "Not 0110"}):
        made, problems = build(tmp_path, family(ONE_OF.format(["0110", "0111", "0011", "0001"]),
                                                "values['x']"), **{**changes, **shown}, **allowed,
                               count=4)
        assert problems == []
        assert "shows its answer" in reasons(made)


# --- `answer_in_prompt`: fixed text, and choices ---------------------------------------------------

MATRIX = "A cell is 1 when `x` is odd:\n\n| x | 1011 | y |\n|---|---|---|\n| **odd** | 0 | 2 |"


def shown_with(tmp_path, answer: str, allowed: dict | None, **changes) -> bool:
    """Whether a draw of `MATRIX` whose answer is always `answer` is ever refused as shown."""
    changes = {"statement": MATRIX, "canonical": "9", "answer_pattern": ".*", **changes}
    code = family(SAMPLE, f"'9' if values['x'] == '1011' else {answer}")
    made, problems = build(tmp_path, code, count=4, answer_in_prompt=allowed, **changes)
    if made is not None:
        return False
    assert re.fullmatch(r"variant 2: no draw is accepted in 1000 attempts "
                        r"\((duplicate, )?shows its answer\)", only(problems))
    return True


BY_SLOT, BY_TEXT = {"slots": "why"}, {"fixed": "why"}


@pytest.mark.parametrize(("answer", "allowing"), [
    ("values['x']", BY_SLOT),  # in a matrix cell
    ("'1'", BY_TEXT),  # in "is 1 when"
    ("'0'", BY_TEXT),  # in a cell that never varies
])
def test_each_exception_allows_its_own_place_alone(tmp_path, answer, allowing):
    refusing = BY_TEXT if allowing == BY_SLOT else BY_SLOT
    assert shown_with(tmp_path, answer, None)
    assert shown_with(tmp_path, answer, refusing)
    assert not shown_with(tmp_path, answer, allowing)
    assert not shown_with(tmp_path, answer, {**BY_SLOT, **BY_TEXT})


@pytest.mark.parametrize("answer", ["'x ' + values['x']", "values['x'] + ' y'"])
def test_a_match_across_a_slot_edge_is_never_allowed(tmp_path, answer):
    """A varying cell with the fixed one before it, and with the one after it."""
    assert shown_with(tmp_path, answer, {**BY_SLOT, **BY_TEXT})


def test_the_title_and_the_hint_have_no_fixed_or_slots_exception(tmp_path):
    both = {**BY_SLOT, **BY_TEXT}
    assert not shown_with(tmp_path, "'7'", both)
    assert shown_with(tmp_path, "'7'", both, title="Card 7")
    assert shown_with(tmp_path, "'7'", both, answer_format={**FORMAT, "hint": "like 7"})


ASK = "Is `1011` odd? Answer `YES` or `NO`."
YES_NO = {**FORMAT, "hint": "`YES` or `NO`, in capitals."}
OPTIONS = [{"text": "`YES` or `NO`", "at": [1]}]
PARITY = "'YES' if values['x'][-1] == '1' else 'NO'"


def ask(tmp_path, spans: dict, **changes):
    changes = {"statement": ASK, "canonical": "YES", "answer_pattern": "YES|NO",
               "answer_format": YES_NO, **changes}
    return build(tmp_path, family(SAMPLE, PARITY), count=10, **changes,
                 answer_in_prompt={"choices": "the prompt names both", "choice_spans": spans})


def test_choices_are_ignored_inside_their_spans(tmp_path):
    made, problems = ask(tmp_path, {"statement": OPTIONS, "hint": OPTIONS})
    assert problems == []
    assert {variant.answer for variant in made.variants} == {"YES", "NO"}
    assert "shows its answer" not in reasons(made)


@pytest.mark.parametrize(("spans", "changes"), [
    ({"statement": OPTIONS, "hint": OPTIONS}, {"statement": f"{ASK} Expected: YES"}),
    ({"statement": OPTIONS, "hint": OPTIONS},
     {"answer_format": {**YES_NO, "hint": "`YES` or `NO`. Expected: YES"}}),
    ({"statement": OPTIONS, "hint": OPTIONS}, {"title": "The YES card"}),
    ({"statement": OPTIONS}, {}),  # the hint's own list is not declared
    ({"hint": OPTIONS}, {}),
    ({"statement": [{"text": "`NO`", "at": [1]}], "hint": OPTIONS}, {}),
])
def test_a_choice_outside_the_spans_is_refused(tmp_path, spans, changes):
    made, problems = ask(tmp_path, spans, **changes)
    if made is None:
        assert "shows its answer" in only(problems)
    else:
        assert "shows its answer" in reasons(made)
        assert {variant.answer for variant in made.variants} == {"NO"}


@pytest.mark.parametrize(("spans", "message"), [
    ({"statement": [{"text": "`YES` or `NO`", "at": [2]}]},
     "choice_spans: '`YES` or `NO`' has no occurrence 2 in the statement (1 found)"),
    ({"statement": OPTIONS, "hint": [{"text": "YES or NO", "at": [1]}]},
     "choice_spans: 'YES or NO' has no occurrence 1 in the hint (0 found)"),
    ({"statement": [{"text": "`1011` odd", "at": [1]}]}, "slot 'x' covers part of a choice span"),
])
def test_a_choice_span_that_does_not_fit_fails(tmp_path, spans, message):
    made, problems = ask(tmp_path, spans)
    assert made is None and only(problems) == message


# --- command fences --------------------------------------------------------------------------------

STACK = "```text\nPUSH(5)\nPUSH(K)\nX = POP()\nPUSH(X - 5)\nPUSH(5)\n```"


def commands(tmp_path, *bindings: tuple, sample: str = "{'n': str(draw.below(90) + 10)}",
             fence: str = STACK, **changes):
    """A build whose bindings are `(text, name, at[, keep])` in `fence`. Their pattern takes any
    text, which no real one may, so the fence's own rules must refuse a value."""
    bind = [{"text": text, "as": name, "at": at, "keep": list(*keep), "pattern": r"[\s\S]{1,16}"}
            for text, name, at, *keep in bindings]
    changes = {"command_fence": True, "example": {name: text for text, name, *_ in bindings},
               "canonical": "ok", "answer_pattern": "ok|no", **changes}
    boundary = sample.replace("draw.below(90)", "7")
    values = "values.get('n', values.get('v'))"
    code = family(sample, f"'ok' if {values} in {list(changes['example'].values())} else 'no'",
                  boundaries=f"[{boundary}]")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("tools.variants.spec.pattern_problem", lambda pattern: None)
        return build(tmp_path, code, statement=f"Run it.\n\n{fence}\n\nWhat is `X`?",
                     bind=bind, **changes)


def test_a_command_slot_varies_one_of_two_equal_lines(tmp_path):
    made, problems = commands(tmp_path, ("5", "n", [3], [1, 2]))
    assert problems == []
    for variant in made.variants:
        value = variant.values["n"]
        assert STACK.replace("PUSH(5)\n```", f"PUSH({value})\n```") in variant.statement_md
        assert f"PUSH(5)\nPUSH(K)\nX = POP()\nPUSH(X - 5)\nPUSH({value})\n" in variant.text


def test_a_command_slot_may_be_an_operand_or_a_pushed_letter(tmp_path):
    made, problems = commands(tmp_path, ("5", "n", [2], [1, 3]), ("K", "l", [1]),
                              sample="{'n': str(draw.below(90) + 10), 'l': 'C'}")
    assert problems == []
    assert "PUSH(C)\nX = POP()\nPUSH(X - " in made.variants[0].text


@pytest.mark.parametrize(("bindings", "changes", "message"), [
    ([("5", "n", [1, 2, 3])], {"command_fence": None},
     "the statement has a fence, and the entry has no `command_fence: true`"),
    ([("5", "n", [1, 2, 3])], {"fence": "No fence, 5 5 5"},
     "command_fence: the statement has 0 fences, not one"),
    ([("5", "n", [1, 2, 3])], {"fence": f"{STACK}\n\n```text\nPUSH(7)\n```"},
     "command_fence: the statement has 2 fences, not one"),
    ([("K", "n", [1])], {"fence": "```text\n```\nK"}, "command_fence: '' is not a PUSH or POP"),
    ([("5", "n", [1])], {"fence": "```text\nPUSH(5)\nx = 3\n```"},
     "command_fence: 'x = 3' is not a PUSH or POP command"),
    ([("5", "n", [1])], {"fence": "```text\nPUSH(5)\nPUSH(f(3))\n```"},
     "command_fence: 'PUSH(f(3))' is not a PUSH or POP command"),
    ([("5", "n", [1])], {"fence": "```text\nPUSH(5)\n\n```"}, "command_fence: '' is not a PUSH"),
    ([("5", "n", [1])], {"fence": "```text\nPUSH(5)\nPUSH(100)\n```"}, "'PUSH(100)' is not a"),
    ([("-", "n", [1])], {}, "slot 'n' ('-') is not a whole number"),
    ([("X", "n", [1], [2, 3])], {}, "slot 'n' ('X') is not a whole number"),  # the assigned name
    ([("X", "n", [2], [1, 3])], {}, "slot 'n' ('X') is not a whole number"),  # a reference to it
    ([("X", "n", [3], [1, 2])], {}, "slot 'n' varies a name that the commands assign"),
    ([("PUSH", "n", [1], [2, 3, 4])], {}, "slot 'n' ('PUSH') is not a whole number"),
    ([("K)", "n", [1])], {}, "slot 'n' ('K)') is not a whole number"),
    ([("1", "n", [1])], {"fence": "```text\nPUSH(12)\n```"}, "slot 'n' ('1') is not a whole"),
    ([("K", "n", [1])], {"fence": "```text\nPUSH(K + 1)\n```"}, "slot 'n' ('K') is not a whole"),
])
def test_a_command_fence_is_checked_before_any_draw(tmp_path, bindings, changes, message):
    made, problems = commands(tmp_path, *bindings, lexicon=Lexicon(frozenset(), ()), **changes)
    assert made is None and message in only(problems)


@pytest.mark.parametrize(("text", "at", "keep", "value", "message"), [
    ("5", [3], [1, 2], "f(3)", "'PUSH(f(3))' is not a PUSH or POP command"),
    ("5", [3], [1, 2], "100", "'PUSH(100)' is not a PUSH or POP command"),
    ("5", [1], [2, 3], "5)\n```", "change more than the slots' text"),
    ("5", [1], [2, 3], "<", "unsupported Markdown in the statement: a `<`"),
    ("K", [1], [], "X", "the values change an operator, a name or a reference"),
    ("5", [2], [1, 3], "X", "the values change an operator, a name or a reference"),
    ("5", [1], [2, 3], "X * 2", "the values change an operator, a name or a reference"),
    ("5", [1], [2, 3], "1)\nPUSH(2", "change more than the slots' text"),
])
def test_a_command_fence_is_checked_again_with_its_values(tmp_path, text, at, keep, value, message):
    made, problems = commands(tmp_path, (text, "v", at, keep), sample=f"{{'v': {value!r}}}",
                              lexicon=Lexicon(frozenset(), ()))
    assert made is None and only(problems).startswith("variant 2, attempt 0: ")
    assert message in only(problems)


def test_a_units_operator_is_refused_there_alone(tmp_path):
    """`-` is an operator in Unit 04, and part of a numeral in Units 01 and 05."""
    book = replace(LEXICON, units={"unit-04": Lexicon(frozenset(), ("-",))})
    code = family("{'x': '-' + format(draw.bits(4), '04b')}", "values['x'][1:].translate(str.maketrans('01', '10'))",
                  boundaries="[{'x': '-1111'}]")
    changes = {"canonical": "100", "answer_pattern": "[01]{3,4}", "bind": bind("-?[01]{4}")}
    made, problems = build(tmp_path, code, lexicon=book.for_unit("unit-05"), **changes)
    assert problems == [] and len(made.variants) == 9
    made, problems = build(tmp_path, code, lexicon=book.for_unit("unit-04"), **changes)
    assert made is None and "holds an operator of the lexicon" in only(problems)


def test_exhausted_retries_fail(tmp_path):
    _, problems = build(tmp_path, family(ONE_OF.format(["1011", "0000"]), FLIP))
    assert only(problems) == "variant 3: no draw is accepted in 1000 attempts (duplicate)"


# --- defects that fail at once --------------------------------------------------------------------


# Answers that never raise, right on the example, and valid for the later draws.
FIXED = "'0100' if values.get('x') == '1011' else '0000'"


def bind(pattern: str) -> list[dict]:
    return [{"text": "1011", "as": "x", "at": [1], "pattern": pattern}]


@pytest.mark.parametrize(("sample", "answer", "changes", "message"), [
    (ONE_OF.format(["101", "0000", "0001", "0010", "0011"]), FIXED, {},
     "the value '101' of 'x' does not match its pattern '[01]{4}'"),
    (SAMPLE, f"'0' if values['x'][0] == '0' else {FLIP}", {},
     "the answer '0' does not match answer_pattern '[01]{4}'"),
    (SAMPLE, f"'0ab0' if values['x'][0] == '0' else {FLIP}", {"answer_pattern": "[01A-F]{4}",
     "answer_format": {"case": "insensitive", "hint": "hex"}},
     "the answer '0ab0' does not match answer_pattern"),
    ("{'x': 7}", FIXED, {}, "the value 7 of 'x' does not match its pattern"),
    ("{'x': '0000', 'base': '8'}", FIXED, {}, "gives ['base', 'x'], the bindings are ['x']"),
    ("{}", FIXED, {}, "gives [], the bindings are ['x']"),
    ("{'x': ['0', '1'][2]}", FIXED, {}, "the generator failed: IndexError"),
    ("{'x': '1+01'}", FIXED, {"bind": bind("[01+]{4}")},
     "the value '1+01' of 'x' holds an operator of the lexicon"),
    ("{'x': 'NOT'}", FIXED, {"bind": bind("[01]{4}|NOT")},
     "the value 'NOT' of 'x' holds an operator of the lexicon"),
    ("{'x': '`01`'}", FIXED, {"bind": bind("[01`]{4}")}, "change more than the slots' text"),
])
def test_a_malformed_draw_fails_at_once(tmp_path, sample, answer, changes, message):
    """Nothing is retried, although (in the first three rows) a later draw is valid."""
    made, problems = build(tmp_path, family(sample, answer), **changes)
    assert made is None
    problem = only(problems)
    assert re.match(r"variant \d+, attempt \d+: ", problem) and message in problem


def test_half_the_answers_must_differ(tmp_path):
    parity = "str(values['x'].count('1') // 4)"
    _, problems = build(tmp_path, family(SAMPLE, parity), canonical="0", answer_pattern="[01]",
                        statement="Count `1011`.")
    assert re.fullmatch(r"only [01] of 9 variants have another answer than the authored item "
                        r"\(at least half must\)", only(problems))


# --- boundary fixtures -------------------------------------------------------------------------------


def test_boundaries_are_filtered_per_item(tmp_path):
    code = family(SAMPLE, f"None if values['x'] == '1111' else {FLIP}",
                  invariants="{'domain': lambda v, p: v['x'] != '0000'}",
                  boundaries="[{'x': '0000'}, {'x': '1111'}, {'x': '1000'}]")
    made, problems = build(tmp_path, code)
    assert problems == []
    assert [b.values for b in made.boundaries] == [{"x": "1000"}]


def test_an_item_needs_a_boundary(tmp_path):
    code = family(SAMPLE, FLIP, invariants="{'domain': lambda v, p: v['x'] != '1111'}")
    _, problems = build(tmp_path, code)
    assert only(problems) == "no boundary fixture satisfies the item's invariants"


def test_a_malformed_boundary_fails(tmp_path):
    _, problems = build(tmp_path, family(SAMPLE, FLIP, boundaries="[{'x': '11111'}]"))
    assert only(problems).startswith("boundary 1: the value '11111' of 'x' does not match")


