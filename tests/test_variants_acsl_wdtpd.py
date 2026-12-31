"""The variants of ACSL Units 00, 03, 06, 10 and 14, and the Python item of Unit 02, against a second
method (plans sav-007 to sav-009 Part 3).

`acsl_second_method_wdtpd.solve_all` lets Python run the programs that the statements show. Here it
judges every shipped row and 200 more draws of each item. The ranges and the rules of the six
`variants.yaml` are defined a second time in `acsl_wdtpd_items`, the statements here. Both methods,
case by case, and the interpreter's faults are at the end; those of texts, signed numbers and the
other forms of input are in `test_variants_acsl_wdtpd_texts.py`.
"""

import ast
import hashlib
import json
import random
import re
import shutil
import sys
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

import acsl_second_method_wdtpd as second
import pytest
from acsl_wdtpd_items import (
    AUTHORED,
    DRAWS,
    ENTRIES,
    GAPS,
    OFTEN,
    PLANNED,
    RANGES,
    ROOT,
    RULES,
    SPECS,
    STATEMENTS,
    UNITS,
    Strings,
    acsl,
    both,
    generator,
    is_a_fault,
    is_telling,
    judged_settings,
    made_items,
    params_of,
    pools_of,
    python,
    refusals,
    run_of,
    signed,
    span,
    statement_with,
    versions,
    whole,
)

from tools.export.answers import canonical_text
from tools.variants.check import generator_findings
from tools.variants.draw import Draw


@pytest.fixture(scope="module")
def made():
    """Item id -> the item's variants and boundary fixtures."""
    return made_items()


@pytest.fixture(scope="module")
def wdtpd():
    with generator() as module:
        yield module


def by_item(names=ENTRIES):
    return pytest.mark.parametrize("name", names)


# --- the answers ------------------------------------------------------------------------------------------


def test_71_items_are_registered_and_every_unit_is_complete(made):
    assert set(made) == set(RANGES) == set(STATEMENTS) and len(ENTRIES) == 71
    for unit, spec in SPECS.items():
        registered = [name for name in spec.entries if name in ENTRIES]
        assert spec.complete and len(registered) == {
            "unit-00": 5, "unit-02": 1, "unit-03": 18, "unit-14": 15}.get(unit, 16)
        exempt = [name for name, entry in spec.entries.items() if entry.exempt]
        if unit != "unit-02":
            assert exempt == (["1f485ade"] if unit == "unit-14" else [])
            assert [name for name in spec.entries if name not in exempt] == registered
    assert Counter(entry.params["language"] for entry in ENTRIES.values()) == {
        "wdtpd": 43, "python": 28}
    assert {name: entry.count for name, entry in ENTRIES.items() if entry.count != 10} == {
        "cce0ac2b": 5, "7d665dc6": 6, "5290304a": 7, "c50d8794": 8, "59fd0235": 4, "1ee5e3e7": 4,
        "db28ebbe": 8}


def test_the_second_method_gives_every_shipped_answer(made):
    asked = {STATEMENTS[name]: canonical_text(item, "answer") for name, item in AUTHORED.items()}
    for name, item in made.items():
        assert len(item.variants) == ENTRIES[name].count - 1 and 1 <= len(item.boundaries) <= 3
        assert not any(refusals(name, row.values) for row in [*item.variants, *item.boundaries])
        asked |= {row.statement_md: row.answer for row in [*item.variants, *item.boundaries]}
    assert dict(zip(asked, second.solve_all(list(asked)), strict=True)) == asked
    assert {statement: run_of(statement).answer for statement in asked} == asked


@by_item()
def test_the_second_method_agrees_on_200_more_draws(wdtpd, name):
    """200 different draws of the item that keep its rules, or every version when there are fewer."""
    entry, judged = ENTRIES[name], {}
    if whole(name) and len(versions(name)) < DRAWS:
        judged = dict(enumerate(versions(name)))
    for seed in () if judged else range(20 * DRAWS):
        values = wdtpd.output.sample(Draw(seed), entry.params)
        if all(wdtpd.RULES[rule](values, entry.params) for rule in entry.invariants):
            judged[tuple(values.items())] = values
        if len(judged) == DRAWS:
            break
    assert not any(refusals(name, values) for values in judged.values())
    assert len(judged) == DRAWS or (whole(name) and len(judged) == len(versions(name)))
    statements = [statement_with(name, values) for values in judged.values()]
    answers = [wdtpd.output.answer(values, entry.params) for values in judged.values()]
    assert answers == second.solve_all(statements)


@pytest.mark.parametrize(("unit", "digest"), [
    ("unit-02", "27b6ddc45d49420b"), ("unit-06", "41bf496ca022ae92"), ("unit-10", "d5eab3960745d87f"),
    ("unit-03", "726a7bd64c77b55c"), ("unit-14", "1f9aaaac07082af6")])
def test_the_versions_of_the_earlier_units_stay(made, unit, digest):
    """Plans sav-008 and sav-009 changed the interpreter under them, and no row: these are the questions
    and answers of commits 64051552 and 40c0e847. A change of an item on purpose changes its digest."""
    rows = [(name, row.statement_md, row.answer) for name in sorted(SPECS[unit].entries)
            if name in ENTRIES for row in [*made[name].variants, *made[name].boundaries]]
    assert hashlib.sha256(json.dumps(rows).encode()).hexdigest()[:16] == digest


# --- the statements -------------------------------------------------------------------------------------------

BY_HAND = "Work it out by hand first"
EXACTLY = "write the output exactly as it appears."
SLICES = ("Remember ACSL's substring rules: `S[:n]` is the first `n` characters, `S[n:]` is the **last** "
          "`n` characters, and `S[a:b]` is positions `a` **through** `b`, both included.\n"
          "Positions start at 0.")
ALPHABET = "Capital letters compare by their order in the alphabet."
FLOOR = "Remember: ACSL's `int(x)` is the greatest integer less than or equal to `x`."
ABOVE = {  # what stands above the program
    "044994d3": FLOOR,
    "7c9c0e85": "This array starts at position `0`.",
    "56c02bd7": "The array `A` starts at position 1 and holds\n"
                + ", ".join(f"`A({at}) = {{a{at}}}`" for at in span(1, 6)) + ".",
    "db28ebbe": "The 2D array `A` has rows 1 to 4 and columns 1 to 4.",
    "4bb2c8a5": "The 2D array `A` has rows 1 to 3 and columns 1 to 3.\n"
                "Positions in the string `S` start at 0.",
    "024cedca": "This program is in **Python**, so Python's slicing rules apply.",
    **dict.fromkeys(("e640753c", "a54da589", "892676fa"), SLICES),
    **dict.fromkeys(("494f6d6e", "6200941c"), ALPHABET),
    "73827ea2": "The program cuts the word into two halves and deals them out like cards, one from "
                "each half in turn, until the word comes back to how it started.",
}
BELOW = {"0a2a8241": FLOOR}
GIVEN = {"a19d52eb": "{a} {b}", "19293a7c": "{a} {b}", "cb202366": "{a}\n{b}\n{c}\n{d}\n0",
         "7919fee6": "{a} {b} {c}", "97e2a653": "{a} {b} {c} {d} {e} {f}",
         "9b7f57ab": "{n}", "7d665dc6": "{n}", "30181550": "{n}", "35c9216d": "{n}",
         "52d47c0a": "{s}", "d0ccc2d3": "{w}", "8724e18e": "{s}",
         **dict.fromkeys(("5435da91", "b65b7a35", "5290304a", "d58a828d"), "`n = {n}`"),
         "0c40ee09": "`x = {x}`, `y = {y}`", "b396abfe": "`a = {a}`, `b = {b}`",
         "u03t01": "`m = {m}`, `n = {n}`", "u03t02": "`p = {p}`, `q = {q}`",
         "a7c48e1b": '`S = "{s}"`',
         "8825c521": " ".join(f"{{a{at}}}" for at in span(1, 10))}


def filled(name: str, values: dict[str, str]) -> str:
    """The whole statement, from the program in `params` and the question as this file knows it."""
    params, given = ENTRIES[name].params, GIVEN.get(name)
    program = params["program"].rstrip("\n")
    if params["language"] == "python":
        info, shown = "python", f"**Input**\n\n```text\n{given}\n```"
        question = f"What **exactly** does the program print? {BY_HAND}; {EXACTLY}"
    else:
        info, shown = "text", f"**Input{':' if name.startswith('u03t') else '.'}** {given}"
        question = "What **exactly** is output? Trace it by hand, using ACSL's rules; " + EXACTLY
    if name == "56c02bd7":
        shown = "**Input.** None: the array is given above."
    elif not given:
        shown = "**Input.** None: the program reads no input."
    parts = [ABOVE.get(name), f"```{info}\n{program}\n```", BELOW.get(name), shown, question]
    if name == "e07cc1a2":
        parts[3:] = [f"What **exactly** does the program print? {BY_HAND}."]
    text = "\n\n".join(filter(None, parts))
    return re.sub(r"\{(\w+)\}", lambda slot: values[slot[1]], text)


@by_item()
def test_every_statement_is_its_template_filled(made, name):
    item = made[name]
    assert STATEMENTS[name].strip() == filled(name, ENTRIES[name].example)
    for row in [*item.variants, *item.boundaries]:
        assert row.statement_md.strip() == filled(name, row.values)


@pytest.mark.parametrize(("name", "old", "new"), [
    ("c64b4187", "FOR i = 2 TO 30", "FOR i = 2 TO 29"), ("59fd0235", "A(i, 5 - i)", "A(i, 4 - i)"),
    ("cce0ac2b", "FOR j = i TO 5", "FOR j = i TO 6"), ("5435da91", "`n = 7`", "`n = 8`"),
    ("9b7f57ab", "\n40721\n", "\n40722\n"), ("fa934184", "STEP -4", "STEP 4"),
    ("7c9c0e85", ">= big", "> big"), ("c9aeac8c", "using ACSL's rules", "using Python"),
    ("56c02bd7", "`A(3) = 2`", "`A(3) = 3`"), ("56c02bd7", "the array is given above", "it reads no input"),
    ("u03t01", "**Input:**", "**Input.**"), ("0c40ee09", "`y = -9`", "`y = 9`"),
    ("a7c48e1b", '"PROGRAMMING"', '"PROGRAMMER"'), ("b396abfe", "ELSE IF q > r", "ELSE IF q < r"),
    ("b7462ec6", '"AN"', '"NA"'), ("0a2a8241", "a = -17", "a = 17"),
    ("a19d52eb", "\n17 5\n", "\n17 6\n"), ("cb202366", "\n9\n0\n", "\n9\n1\n0\n"),
    ("cb202366", "\n2\n9\n", "\n2 9\n"), ("7919fee6", "a, b = b, a", "b, a = a, b"),
])
def test_one_corrupted_place_is_not_the_template(wdtpd, name, old, new):
    source, entry = STATEMENTS[name], ENTRIES[name]
    assert source.count(old) == 1
    assert wdtpd.output.check_params(entry.example, entry.params, source) == []
    assert wdtpd.output.check_params(entry.example, entry.params, source.replace(old, new)) != []


@by_item()
def test_a_pattern_allows_the_range_and_nothing_else(name):
    """5435da91's allows multiples of 11 too: `in_range` refuses them. That of 30181550 allows no 0.
    For words it is their form: `in_range` knows the list."""
    pools = pools_of(name)
    if name in GAPS:
        slot, other, gaps = GAPS[name]
        pools[slot] = [number + gap for number in RANGES[name][other] for gap in gaps]
    if name == "5435da91":
        pools["n"] = [*pools["n"], 11, 22, 33, 44]
    if name == "30181550":
        pools["n"] = [n for n in pools["n"] if "0" not in str(n)]
    top = 100_100 if name in ("9b7f57ab", "e07cc1a2", "35c9216d") else 1000
    texts = [*map(str, range(-99, top)), "", "05", "-0", "1.5", "x", "1 "]
    for binding in ENTRIES[name].bind:
        pool = pools[binding.name]
        if isinstance(pool, Strings) or isinstance(pool[0], str):
            check_form(binding.pattern, pool)
            continue
        allowed = {text for text in texts if re.fullmatch(binding.pattern, text)}
        assert allowed == set(map(str, pool)), binding.name


def check_form(pattern: str, pool) -> None:
    """The pattern allows words of the pool's sizes and letters, and nothing else."""
    made = isinstance(pool, Strings)
    listed = [pool[at] for at in range(200)] if made else pool
    assert all(re.fullmatch(pattern, word) for word in listed)
    small = str.lower if listed[0][1:].islower() else str
    sizes = {size for size in range(20) if re.fullmatch(pattern, "A" + small("A" * size))}
    assert sizes == {len(word) - 1 for word in listed}
    word = listed[0]
    for bad in (word.swapcase(), f"{word[:-1]}1", f"{word[:-1]} ", f"{word[:3]} {word[4:]}", f'"{word}"',
                *(f"{word[:-1]}{letter}" for letter in "QXZ" if made)):
        assert not re.fullmatch(pattern, bad), bad


# --- the rules --------------------------------------------------------------------------------------------


@by_item()
def test_the_rules_are_the_plans(name):
    entry = ENTRIES[name]
    assert set(entry.invariants) == {"runs_cleanly", "in_range"} | PLANNED[name]
    assert entry.params["rules"] == list(entry.invariants)
    assert entry.params.get("often") == ([OFTEN[name]] if name in OFTEN else None)


def test_every_rule_has_a_second_definition(wdtpd):
    assert set().union(*PLANNED.values(), OFTEN.values()) == set(RULES)
    assert set(RULES) == set(wdtpd.RULES) - {"runs_cleanly", "in_range"}


ODD_WORDS = ["CAT", "ANTS", "SHIP", "ROBOT", "ZIGZAG", "SLIPPERS", "ABABAB", "ABCDEFGH", "NOON", "LEVEL",
             "MISSISSIPPI", "BOOKKEEPER", "ABRACADABRA", "DEEDEEDEED", "ACE", "FILM", "BANANABANDANA"]


def outside(name: str) -> Iterator[dict[str, str]]:
    """Settings with some numbers just out of range, tiny or huge, and with words of no list.
    `STEP 0` as written is a defect, so no step is 0."""
    if name == "dd73c17e":  # the only way to the same three sums
        yield {"a1": "0", "a2": "0", "a3": "0", "a4": "4", "a5": "3"}
    if name == "a74edd6f":  # one pass
        yield {"a": "14", "b": "12", "s": "5"}
    rng = random.Random(name)
    pools = pools_of(name)
    odd = [0, 1, 2, 3, 7, 11, 16, 25, 52, 130, 401, 9999]

    def pick(slot: str):
        pool = pools[slot]
        if isinstance(pool[0], str):
            word = rng.choice(ODD_WORDS)
            return word.capitalize() if name == "d0ccc2d3" else word
        return rng.choice(odd[slot == "s":] + [-1, -8, -70] * signed(name, slot))

    for _ in range(300):
        values = {slot: rng.choice(pool) for slot, pool in pools.items()}
        for slot in rng.sample(sorted(pools), rng.randint(1, len(pools))):
            values[slot] = pick(slot) if rng.random() < 0.5 else rng.choice(pools[slot])
        if name in GAPS:
            slot, other, gaps = GAPS[name]
            values[slot] = rng.randint(3, 9) if rng.random() < 0.5 else values[other] + rng.choice(gaps)
        yield {slot: str(value) for slot, value in values.items()}


NEVER_ALONE = {  # a rule that no clean run breaks
    "0a2a8241": {"quotient_not_whole"}, "u03t01": {"quotient_not_whole"},  # a whole one stops the run
    "a54da589": {"middle_matters"},  # Python's `S[a:b]` is always one letter shorter
}
NO_NUMBER = ("", "03", "2.5", "x", "3 4", "-0", "+3")
NO_WORD = ("", "cAT", "A1", "TWO WORDS", '"CAT"', "ABCDEFGHIJKLMNOP")


@by_item()
def test_every_rule_refuses_and_means_what_it_says(wdtpd, name):
    """Each rule agrees with its second definition on values inside and outside the ranges, and
    refuses some of them. All are false on a run that is not clean, and on a text that does not fit
    its place."""
    entry = ENTRIES[name]
    inside = [values for values, _refused in judged_settings(name)]
    tried = random.Random(name).sample(inside, min(300, len(inside)))
    refused = {"runs_cleanly"} | NEVER_ALONE.get(name, set())  # by the texts below, and by FAULTS
    for values in [entry.example, *tried, *outside(name)]:
        expected = refusals(name, values)
        found = {rule for rule in entry.invariants if not wdtpd.RULES[rule](values, entry.params)}
        assert found == (set(entry.invariants) if "runs_cleanly" in expected else expected), values
        refused |= expected
    assert refused == set(entry.invariants)
    for slot in entry.example:
        texts = NO_NUMBER if entry.example[slot].lstrip("-").isdigit() else (*NO_WORD, "-3")
        for text in (*texts, *(() if signed(name, slot) else ("-3",))):
            values = {**entry.example, slot: text}
            assert not any(wdtpd.RULES[rule](values, entry.params) for rule in entry.invariants), text


@pytest.mark.parametrize("name", ["0a2a8241", "u03t01"])
def test_a_whole_quotient_is_refused(wdtpd, name):
    """Whether ACSL prints `2` or `2.0` is left open, so such a run is not clean."""
    entry = ENTRIES[name]
    values = dict(zip(entry.example, ("-16", "4") if name == "0a2a8241" else ("16", "4"), strict=True))
    assert refusals(name, values) == {"runs_cleanly"}
    assert not any(wdtpd.RULES[rule](values, entry.params) for rule in entry.invariants)


CANNOT_REFUSE = {  # inside an item's ranges, besides `in_range` and `runs_cleanly`
    "d8eacfd1": {"counts_some_passes"},  # the step is no multiple of 3
    "afe7eb96": {"direction_matters"},  # the first loop always starts above its end
    "dd73c17e": {"old_values_matter"},  # the first sum has `A(1)` in it, at least 1
    "59fd0235": {"one_more"},  # the slot follows from the size
    "a74edd6f": {"counts_odd_and_even"},  # the step is odd, and there are three passes at least
    "e640753c": {"apart"},  # the slot follows from `a`
    "a54da589": {"apart", "middle_matters"},
    "024cedca": {"apart"},
    "ac3b3788": {"both_letters", "stored_within"},  # the first list sees to both
    "494f6d6e": {"stored_within"},  # so does this list
    **dict.fromkeys(("0a2a8241", "u03t01"), frozenset({"quotient_not_whole"})),
}
UNCLEAN = {"0a2a8241", "u03t01",  # a whole quotient
           "a54da589"}  # position 7 of a word of 7 letters


@by_item(OFTEN)
def test_telling_versions_are_common_and_keep_the_rules(wdtpd, made, name):
    """An "often" rule agrees with its second definition too, and refuses some versions."""
    params, holds = ENTRIES[name].params, wdtpd.RULES[OFTEN[name]]
    found = [is_telling(name, values) for values in versions(name)]
    assert found == [holds(values, params) for values in versions(name)]
    assert set(found) == {True, False}
    drawn = [wdtpd.output.sample(Draw(seed), params) for seed in range(DRAWS)]
    assert not any(refusals(name, values) for values in drawn)
    shipped = [row.values for row in made[name].variants]
    assert not any(refusals(name, values) for values in shipped)
    assert sum(is_telling(name, values) for values in drawn) > DRAWS / 2
    assert sum(is_telling(name, values) for values in shipped) >= 3


@pytest.mark.parametrize("often", ["no_such_rule", "ties_matter", "passes_within"])
def test_an_often_rule_is_a_further_rule_without_a_parameter(wdtpd, often):
    """Not one that does not exist, that the item has already, or that needs a parameter."""
    entry = ENTRIES["7c9c0e85"]
    params = {**entry.params, "often": [often]}
    found, = wdtpd.output.check_params(entry.example, params, STATEMENTS["7c9c0e85"])
    assert found == f"often names {often}, which is no further rule"


@by_item()
def test_what_no_rule_can_refuse_inside_the_ranges(name):
    refused = set().union(*(found for _values, found in judged_settings(name)))
    assert set(ENTRIES[name].invariants) - refused == (
        {"in_range"} | ({"runs_cleanly"} - ({"runs_cleanly"} if name in UNCLEAN else set()))
        | CANNOT_REFUSE.get(name, set()))


# --- the same question twice, and the spread of the answers ---------------------------------------------------


@by_item()
def test_no_two_versions_ask_the_same(made, name):
    texts = [STATEMENTS[name].strip(), *(row.statement_md.strip() for row in made[name].variants)]
    assert len(set(texts)) == len(texts)
    if name == "c50d8794":  # only the first value is left in the array
        firsts = [ENTRIES[name].example["a1"], *(row.values["a1"] for row in made[name].variants)]
        assert len(set(firsts)) == len(firsts)


@by_item()
def test_no_answer_is_a_safe_guess(made, name):
    """At most a third of an item's versions share an answer, the authored one included. In an item
    with fewer than 9 versions all answers differ."""
    answers = Counter([canonical_text(AUTHORED[name], "answer"),
                       *(row.answer for row in made[name].variants)])
    most, total = max(answers.values()), answers.total()
    assert most == 1 if total < 9 else 3 * most <= total, answers


@by_item([name for name, entry in ENTRIES.items() if entry.count < 10])
def test_a_small_item_ships_every_version(made, name):
    """But for those whose answer stands in the statement."""
    key = "a1" if name == "c50d8794" else "n" if "n" in RANGES[name] else "m"
    shipped = {ENTRIES[name].example[key], *(row.values[key] for row in made[name].variants)}
    left = set(map(str, RANGES[name][key])) - shipped
    assert len(left) == {"5290304a": 2, "c50d8794": 1}.get(name, 0)
    for values in versions(name):
        if values[key] in left:
            statement = statement_with(name, values)
            assert re.search(rf"(?<![\w-]){run_of(statement).answer}(?!\w)", statement)


def test_a_tie_for_the_most_frequent_is_a_boundary_fixture(made):
    """8825c521: the smaller number is printed."""
    tied = []
    for row in made["8825c521"].boundaries:
        counts = Counter(row.values.values())
        most = sorted(number for number in counts if counts[number] == max(counts.values()))
        assert row.answer == f"{most[0]} {counts[most[0]]} {counts['4']}"
        tied.append(len(most) > 1)
    assert any(tied)


# --- both methods, case by case ----------------------------------------------------------------------------------


def loop(head: str, *body: str) -> str:
    """A program that prints what a counted loop adds up."""
    lines = body or ("   s = s * 10 + k",)
    return "\n".join(["s = 0", head, *lines, "NEXT k", "OUTPUT s"])


SWAP = """\
A(1) = 3, A(2) = 1, A(3) = 2
FOR i = 1 TO 2
   t = A(i)
   A(i) = A(i + 1)
   A(i + 1) = t
NEXT i
OUTPUT A(1), A(2), A(3)"""
FIRST = """\
A = [2, 5, 1, 5]
best = 0
for i in range(len(A)):
    if A[i] {} A[best]:
        best = i
print(best)"""
ROWS = """\
G = []
for r in range(2):
    row = []
    row.append(r)
    G.append(row)
G[0][0] = 9
print(G[0][0], G[1][0])"""
CALLS = """\
def f(n, m):
    if n < 1:
        return m
    return f(n - 1, m * 2) - n


print(f(3, 5), f(0, 1))"""
CHOICE = """\
A(1, 2) = 5
A(2, 1) = 7
IF A(1, 2) == A(2, 1) THEN
   x = 1
ELSE
   x = 2
END IF
OUTPUT x, A(2, 1)"""
SIGNS = """\
c = 0
FOR k = 1 TO 3
   IF k <= 2 THEN
      c = c + 1
   END IF
   IF k >= 2 THEN
      c = c + 10
   END IF
   IF k < 2 THEN
      c = c + 100
   END IF
NEXT k
OUTPUT c"""


@pytest.mark.parametrize(("program", "answer"), [
    # `FOR` includes its end, `range` does not; steps that hit the end or pass it.
    (loop("FOR k = 1 TO 4"), "1234"), (loop("FOR k = 1 TO 6 STEP 2"), "135"),
    (loop("FOR k = 1 TO 5 STEP 2"), "135"), (loop("FOR k = 5 TO 1 STEP -2"), "531"),
    (loop("FOR k = 6 TO 1 STEP -2"), "642"), (loop("FOR k = 3 TO 3"), "3"),
    (loop("FOR k = 4 TO 3"), "0"), (loop("FOR k = 3 TO 4 STEP -1"), "0"),
    ("s = 0\nfor k in range(1, 5):\n    s = s * 10 + k\nprint(s)", "1234"),
    ("s = 0\nfor k in range(5, 1, -2):\n    s = s * 10 + k\nprint(s)", "53"),
    ("s = 7\nfor k in range(3):\n    s = s * 10 + k\nprint(s)", "7012"),
    # The bounds are worked out once, a `WHILE` condition before every pass.
    (loop("FOR k = 1 TO int(7 / 2)"), "123"),
    ("x = 3\nc = 0\nWHILE x < 10\n   x = x + 4\n   c = c + 1\nEND WHILE\nOUTPUT x, c", "11 2"),
    ("x = 3\nWHILE x < 3\n   x = 9\nEND WHILE\nOUTPUT x", "3"),
    # Down to the floor, never toward zero.
    ("x = 7\nOUTPUT int((0 - x) / 2), int(x / 2), int(abs(2 - x) / 3)", "-4 3 1"),
    ("x = 7\nprint((0 - x) // 2, x // 2, x // (0 - 2))", "-4 3 -4"),
    ("OUTPUT int(7 / 2 * 2), int(1 / 3 + 2 / 3)", "7 1"),
    # From left to right, `*`, `/` and `%` first.
    ("OUTPUT 10 - 3 - 2, 2 + 3 * 4, 2 * 7 % 5, 17 % 5 * 2, 9 - (3 - 1)", "5 14 4 4 7"),
    ("print(10 - 3 - 2, 2 + 3 * 4, 2 * 7 % 5, 17 // 5 * 2, 9 - (3 - 1))", "5 14 4 6 7"),
    # A tie.
    (FIRST.format(">="), "3"), (FIRST.format(">"), "1"),
    # In place: a later pass reads what an earlier one stored.
    (SWAP, "1 2 3"),
    ("A = [1, 2, 3]\nfor i in range(1, 3):\n    A[i] = A[i] + A[i - 1]\nprint(A[1], A[2])", "3 6"),
    # Two names for one list, and two rows made apart.
    ("A = [1, 2]\nB = A\nB[0] = 5\nB.append(7)\nprint(A[0], len(A))", "5 3"),
    (ROWS, "9 1"),
    # Two calls, each with its own parameter.
    ("def f(n):\n    if n < 2:\n        return n\n    return f(n - 1) + f(n - 2)\n\n\nprint(f(7))", "13"),
    (CALLS, "34 1"),
    # `IF` and `ELSE`, each comparison, and a box with two positions.
    (CHOICE, "2 7"),
    (SIGNS, "122"),
    # A counter's name used again.
    ("s = 0\nFOR k = 1 TO 2\n   s = s + k\nNEXT k\nFOR k = 5 TO 6\n   s = s + k\nNEXT k\nOUTPUT s", "14"),
])
def test_each_construct(wdtpd, program, answer):
    assert both(wdtpd, program) == answer


@pytest.mark.parametrize(("program", "given", "answer"), [
    ("INPUT n\nOUTPUT n * 2", "n = 21", "42"),
    ("n = int(input())\nprint(n % 10)", "40721", "1"),
    # The order of the input.
    ("a = int(input())\nb = int(input())\nprint(a - b)", "9\n4", "5"),
    ("P = input().split()\ns = 0\nfor p in P:\n    s = s * 10 + int(p)\nprint(s, len(P))", "3 1 4",
     "314 3"),
])
def test_the_input(wdtpd, program, given, answer):
    assert both(wdtpd, program, given) == answer


def passes(outer: int, inner: int) -> str:
    return (f"c = 0\nFOR i = 1 TO {outer}\n   FOR j = 1 TO {inner}\n      c = c + 1\n   NEXT j\n"
            "NEXT i\nOUTPUT c")


def calls(count: int) -> str:
    return (f"def f(n):\n    return n\n\n\ns = 0\nfor k in range({count}):\n    s = s + f(k)\n"
            "print(s)")


def deep(levels: int) -> str:
    return ("def f(n):\n    if n < 2:\n        return n\n    return f(n - 1) + 1\n\n\n"
            f"print(f({levels}))")


ITEMS = "A = [4, 5, 6]\ni = 1\n"
TWO_READS = "a = int(input())\nb = int(input())\nprint(a + b)"
FAULTS = {  # a fault of the draw -> a clean program and the one at fault; or one program, two inputs
    "a name without a value": ("x = 1\nOUTPUT x", "x = 1\nOUTPUT y"),
    "a name given in a branch not taken": (
        "x = 1\nIF x < 2 THEN\n   y = 1\nEND IF\nOUTPUT y",
        "x = 2\nIF x < 2 THEN\n   y = 1\nEND IF\nOUTPUT y"),
    "a Python name without a value": ("x = 1\nprint(x)", "x = 1\nprint(y)"),
    "a box without a value": ("A(1) = 1, A(2) = 2\nOUTPUT A(2)", "A(1) = 1, A(2) = 2\nOUTPUT A(3)"),
    "a box before the first": ("A(0) = 1, A(1) = 2\nOUTPUT A(0)", "A(1) = 1, A(2) = 2\nOUTPUT A(0)"),
    "a box of a grid": ("A(1, 2) = 3\nOUTPUT A(1, 2)", "A(1, 2) = 3\nOUTPUT A(2, 1)"),
    "reading past the end": (f"{ITEMS}print(A[i + 1])", f"{ITEMS}print(A[i + 2])"),
    "reading below 0": (f"{ITEMS}print(A[i - 1])", f"{ITEMS}print(A[i - 2])"),
    "writing past the end": (f"{ITEMS}A[i + 1] = 7\nprint(i)", f"{ITEMS}A[i + 2] = 7\nprint(i)"),
    "writing below 0": (f"{ITEMS}A[i - 1] = 7\nprint(i)", f"{ITEMS}A[i - 2] = 7\nprint(i)"),
    "a row past the end": ("G = [[1], [2]]\nprint(G[1][0])", "G = [[1], [2]]\nprint(G[2][0])"),
    "a / by 0": ("x = 1\nOUTPUT int(6 / x)", "x = 0\nOUTPUT int(6 / x)"),
    "a // by 0": ("x = 1\nprint(6 // x)", "x = 0\nprint(6 // x)"),
    "a % by 0": ("x = 1\nOUTPUT 6 % x", "x = 0\nOUTPUT 6 % x"),
    "% of a number below 0": ("x = 2\nOUTPUT (x - 2) % 3", "x = 1\nOUTPUT (x - 2) % 3"),
    "% by a number below 0": ("x = 3\nprint(5 % (x - 2))", "x = 1\nprint(5 % (x - 2))"),
    "a computed step of 0": (loop("FOR k = 1 TO 4 STEP 3 - 2"), loop("FOR k = 1 TO 4 STEP 2 - 2")),
    "a computed step of 0 in Python": tuple(
        f"x = {x}\ns = 0\nfor k in range(1, 4, x):\n    s = s + k\nprint(s)" for x in (1, 0)),
    "input that runs out": ((TWO_READS, "3\n4"), (TWO_READS, "3")),
    "a big value": ("x = 9999\nOUTPUT x * 10 + 9", "x = 9999\nOUTPUT x * 10 + 10"),
    "a value far below 0": ("x = 9999\nprint(0 - x * 10 - 9)", "x = 9999\nprint(0 - x * 10 - 10)"),
    "a big step on the way": ("x = 9999\nOUTPUT int(x * 10 / 10)", "x = 9999\nOUTPUT int(x * 11 / 10)"),
    "a big value never printed": ("x = 9 * 9999\nOUTPUT 1", "x = 11 * 9999\nOUTPUT 1"),
    "over 400 passes in all": (passes(20, 19), passes(20, 20)),  # 400, or 420
    "a loop without end": tuple(
        f"x = 9\nWHILE x > 0\n   x = x - {step}\nEND WHILE\nOUTPUT x" for step in (1, 0)),
    "over 50 calls": (calls(50), calls(51)),
    "calls over 20 deep": (deep(20), deep(21)),
}


@pytest.mark.parametrize("fault", FAULTS)
def test_a_fault_makes_every_rule_false_and_raises_nothing(wdtpd, fault):
    clean, broken = (case if isinstance(case, tuple) else (case,) for case in FAULTS[fault])
    assert is_a_fault(wdtpd, clean, broken)


LOOPS = {  # what a counted loop may not do -> its text in both languages
    "a counter given a value": (acsl("FOR k = 1 TO 3", "   k = 2", "NEXT k"),
                                python("for k in range(3):", "    k = 2")),
    "a bound given a value": (acsl("FOR k = 1 TO x", "   x = 2", "NEXT k"),
                              python("for k in range(x):", "    x = 2")),
    "a counter read after its loop": (acsl("FOR k = 1 TO 3", "   x = k", "NEXT k", "x = k"),
                                      python("for k in range(3):", "    x = k", "x = k")),
    "a counter in its own bounds": (acsl("k = 3", "FOR k = 1 TO k", "   x = 2", "NEXT k"),
                                    python("k = 3", "for k in range(k):", "    x = 2")),
    "a step of 0 as written": (acsl("FOR k = 1 TO 3 STEP 0", "   x = k", "NEXT k"),
                               python("for k in range(1, 3, 0):", "    x = k")),
}
DEFECTS = [
    *(text for texts in LOOPS.values() for text in texts),
    # Pseudocode outside the grammar.
    "", "x = 5", acsl("OUTPUT x"), acsl("x = 2 ^ 4"), acsl("x = !x"), acsl("x = 2 * -3"), acsl("x = 1.5"),
    acsl("x = 05"), acsl("x = 1+2"), acsl("x = x // 2"), acsl("x = int(x / 2 % 2)"), acsl("x = sqrt(x)"),
    acsl("x = (x"), acsl("x = x)"), acsl("x = y z"), acsl("X = 3"), acsl("nA = 3"), acsl("A(1, 2, 3) = 1"),
    acsl("A(1) = 1", "A(1, 2) = 1"), acsl("int = 3"), acsl("  x = 3"), acsl(""), acsl("PRINT x"),
    acsl("IF x <> 3 THEN", "   x = 1", "END IF"), acsl("IF x THEN", "   x = 1", "END IF"),
    acsl("IF x > 1 & x < 9 THEN", "   x = 1", "END IF"), acsl("IF 1 < x < 9 THEN", "   x = 1", "END IF"),
    acsl("IF x > 1 THEN", "   x = 1", "ELSEIF x > 0 THEN", "   x = 2", "END IF"),
    acsl("IF x > 1 THEN", "END IF"), acsl("IF x > 1 THEN", "   x = 1"),
    acsl("IF x > 1 THEN", "  x = 1", "END IF"),
    acsl("WHILE x > 1", "   x = 1", "END IF"), acsl("END WHILE"), acsl("NEXT k"),
    acsl("FOR k = 1 TO 3", "   x = k", "NEXT j"), acsl("FOR k = 3 DOWNTO 1", "   x = k", "NEXT k"),
    "A(1) = 4, A(3) = 5\nOUTPUT A(1)", "A(2) = 4, A(3) = 5\nOUTPUT A(2)", "A(1) = 4, B(2) = 5\nOUTPUT A(1)",
    "OUTPUT 'x'", "OUTPUT",
    # Python outside the allow-list.
    "print()", python("x = 1.5"), python("x = 1e3"), python("x = 3j"),
    python("x = 0x10"), python("x = 1_000"),
    python("x = True"), python("x = None"), python("x = 'a'"), python("x = 2 * -3"), python("x = 6 / 2"),
    python("x = 2 ** 3"), python("x = 1  # one"), python("x = 1; y = 2"),
    python("x += 1"), python("x = y = 1"),
    python("x, y = y, 1, 2"), python("x = A[0:1]"), python("x = A[-1]"), python("x = sum(A)"),
    python("x = max(1, 2)"), python("x = 1 if x > 2 else 3"),
    python("x = [k for k in A]"), python("A.sort()"),
    python("A.append(1, 2)"), python("if x:", "    x = 1"), python("if 1 < x < 9:", "    x = 1"),
    python("if x is 3:", "    x = 1"), python("if x > 1 & x < 9:", "    x = 1"),
    python("if x > 1:", "    x = 1", "elif x:", "    x = 2"), python("if x > 1:", "    pass"),
    python("while x > 1:", "    break"), python("for k in range(3):", "    x = k", "else:", "    x = 1"),
    python("for k in range(1, 2, 3, 4):", "    x = k"), python("for k in [1, 2]:", "    x = k"),
    python("import math"), python("print(x)"), python("x = int(x)"), python("x = int('3')"),
    python("x = len(A, A)"), python("x = abs()"), python("x = g(1)"),
    python("len = 3"), "x = 1\nprint(x, sep='')",
    *(f"{head}\n    return 1\n\n\nprint(f(1))" for head in (
        "def f(n=1):", "def f(*n):", "def f(n, /):", "def f(n: int):", "def f(n) -> int:", "def f(n, n):",
        "@g\ndef f(n):", "def f():", "def f(n, m):")),
    "def f(n):\n    x = n\n    return x\n\n\nprint(f(1))", "def f(n):\n    return x\n\n\nx = 1\nprint(f(1))",
    # A value of the wrong kind.
    python("x = A + 1"), python("x = A", "x = x * 2"), python("x = x[0]"), python("x = len(x)"),
    python("x = abs(A)"), python("x = A[A]"), python("x.append(1)"), python("for k in x:", "    A[0] = k"),
    python("if A > x:", "    x = 1"), "A = [1, 2]\nprint(A)", python("x = A[0][0]"),
    # A list that grows while a loop goes through it, or counts it.
    python("for k in A:", "    A.append(k)"), python("for k in range(len(A)):", "    A.append(k)"),
    python("B = A", "for k in A:", "    B.append(k)"),
    # A function that ends without a value.
    "def f(n):\n    if n < 1:\n        return 1\n\n\nprint(f(3))",
]


@pytest.mark.parametrize("program", DEFECTS)
def test_a_defect_raises(wdtpd, program):
    """Through a rule and through the answer too: a wrong program is no fault of the draw. Without
    the wrong lines the two frames are clean."""
    assert wdtpd.output.answer({}, params_of(acsl())) == "5"
    assert wdtpd.output.answer({}, params_of(python())) == "5"
    for call in (wdtpd.RULES["runs_cleanly"], wdtpd.output.answer):
        with pytest.raises(wdtpd.ProgramError):
            call({}, params_of(program))


@pytest.mark.parametrize(("program", "given"), [
    ("INPUT n\nOUTPUT n", "m = 3"), ("INPUT n\nOUTPUT n", "n = x"), ("INPUT n\nOUTPUT n", "3"),
    ("n = int(input())\nprint(n)", "3 4"), ("n = int(input())\nprint(n)", "1.5"),
    ("P = input().split()\nprint(P[0])", "3 4"),
])
def test_an_input_of_another_form_raises(wdtpd, program, given):
    with pytest.raises(wdtpd.ProgramError):
        wdtpd.output.answer({}, params_of(program, given))


# --- independence -------------------------------------------------------------------------------------------------------


PARTS = ("wdtpd_reading", "wdtpd_running")  # the other files of the generator


def imported(path: Path) -> set[str]:
    """The top names of a file's imports."""
    code = ast.parse(path.read_text(encoding="utf-8"))
    names = {alias.name for node in ast.walk(code) if isinstance(node, ast.Import)
             for alias in node.names}
    names |= {"." * node.level + (node.module or "") for node in ast.walk(code)
              if isinstance(node, ast.ImportFrom)}
    return {name.split(".")[0] for name in names}


def test_neither_method_reaches_for_the_other_or_for_the_traces():
    """The authored answers come from `assets/trace*.py`, which know nothing of either method."""
    checker = Path(second.__file__)
    parts = [ROOT / f"acsl/variants/{part}.py" for part in ("wdtpd", *PARTS)]
    assert imported(checker) and imported(checker) <= sys.stdlib_module_names
    for path in parts:
        assert imported(path) <= (
            sys.stdlib_module_names - {"random", "secrets", "subprocess"} | {"expressions", *PARTS})
    for path in (*parts, checker):
        assert not re.search(r"trace\d|assets|second_method", path.read_text(encoding="utf-8")), path
    traces = [path for unit in UNITS for path in unit.glob("assets/trace*.py")]
    assert len(traces) == 70 and set().union(*map(imported, traces)) <= {"math"}


@pytest.mark.parametrize("part", ["wdtpd", *PARTS])
def test_the_independence_scan_covers_the_interpreter(tmp_path, part):
    shutil.copy(ROOT / "books.yaml", tmp_path)
    shutil.copytree(ROOT / "acsl/variants", tmp_path / "acsl/variants")
    assert generator_findings(tmp_path, "acsl") == []
    with (tmp_path / f"acsl/variants/{part}.py").open("a", encoding="utf-8") as file:
        file.write("\nimport trace1\n")
    found, = generator_findings(tmp_path, "acsl")
    assert found.startswith(f"FAIL: acsl/variants/{part}.py: imports trace1")
