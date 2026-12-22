"""The generation loop on one item (design 018 D3; plan sav-001 Part 1.7)."""

import re

import pytest
from variants_helpers import FLIP, FORMAT, SAMPLE, build, family, only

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


