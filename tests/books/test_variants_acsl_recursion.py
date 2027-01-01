"""The variants of ACSL Unit 02 against a second method (plan sav-005 Part 3).

`acsl_second_method_recursion.solve` works each question out from its statement alone. Here it judges
every shipped row and 200 more draws of each item, but for e07cc1a2: that one holds a Python program,
and tests/books/test_variants_acsl_wdtpd.py has it. The ranges, the rules and the questions of
`variants.yaml` are defined a second time, from the plan's table and the statement's own text. The
interpreter itself is at the end.
"""

import ast
import random
import re
import sys
from collections import Counter
from collections.abc import Callable, Iterator
from functools import cache
from importlib import import_module
from itertools import product
from math import prod
from pathlib import Path
from types import SimpleNamespace

import acsl_second_method_recursion as second
import pytest

from tools.export.answers import canonical_text
from tools.variants.build import book_variants, short_answers
from tools.variants.check import variants_findings
from tools.variants.draw import Draw
from tools.variants.markdown import bind_slots
from tools.variants.spec import load_spec

ROOT = Path(__file__).resolve().parents[2]
UNIT = ROOT / "acsl/units/unit-02-recursive-functions"
SPEC = load_spec(UNIT / "variants.yaml")[0]
ENTRIES = {name: entry for name, entry in SPEC.entries.items()
           if entry.generator.startswith("recursion.")}
AUTHORED = short_answers(ROOT, "acsl", UNIT)[0]
STATEMENTS = {name: item.statement_md for name, item in AUTHORED.items()}
SLOTS = {name: bind_slots(STATEMENTS[name], entry.bind)[0] for name, entry in ENTRIES.items()}
DRAWS = 200  # of each item
EVERY = 11000  # a space up to this size is tried whole


@pytest.fixture(scope="module")
def made():
    """Item id -> the item's variants and boundary fixtures."""
    variants, findings = book_variants(ROOT, "acsl", UNIT.name)
    assert findings == []
    return {key.rsplit("/", 1)[-1]: item for key, item in variants.items()}


@pytest.fixture(scope="module")
def recursion():
    """The generator module, imported as the confined child does."""
    path = str(ROOT / "acsl/variants")
    sys.path.insert(0, path)
    try:
        yield import_module("recursion")
    finally:
        sys.path.remove(path)
        for name in ("expressions", "assembly", "recursion"):
            sys.modules.pop(name, None)


def family_of(recursion, name: str):
    return getattr(recursion, ENTRIES[name].generator.split(".")[1])


def statement_with(name: str, values: dict[str, str]) -> str:
    """The item's statement with `values` in its slots."""
    out, at = "", 0
    for slot in SLOTS[name]:
        out += STATEMENTS[name][at:slot.start] + values[slot.name]
        at = slot.end
    return out + STATEMENTS[name][at:]


def by_item(names=ENTRIES):
    return pytest.mark.parametrize("name", names)


# --- the ranges of the plan's table --------------------------------------------------------------------


def span(low: int, high: int) -> list[int]:
    return list(range(low, high + 1))


RANGES: dict[str, dict[str, list[int]]] = {
    "75f972fa": {"plus": span(2, 9), "minus": span(1, 9), "limit": span(3, 7), "n": span(9, 20)},
    "0ff04372": {"plus": span(1, 9), "limit": span(4, 6), "n": span(7, 13)},
    "fe9dfebf": {"plus": span(1, 9), "x": span(12, 40), "y": span(1, 5)},
    "80863612": {"minus": span(1, 5), "plus": span(1, 5), "n": span(6, 8)},
    "033f1c90": {"n": span(27, 242)},
    "d4d3e97c": {"plus": span(1, 9), "base": span(1, 9), "factor": [2, 3], "gplus": span(1, 9),
                 "n": span(6, 12)},
    "5f23eb55": {"taken": span(5, 9), "plus": span(1, 9), "limit": span(3, 7), "base": span(1, 9),
                 "n": span(-40, -15)},
    "8a598b28": {"n": span(4, 9)},
    "3151445d": {"x": span(2, 5), "y": span(2, 6)},
    "u02t01": {"factor": span(2, 5), "plus": span(1, 9), "limit": span(5, 8), "n": span(14, 30)},
}
ASKED = ("n", "x", "y")  # the slots of the asked call; the others stand in the definition


def with_named(name: str, values: dict[str, str]) -> dict[str, str]:
    """The values, with the two calls that the prose of "Counting the Calls" names after `f(n)`."""
    if name != "8a598b28":
        return values
    return {**values, "less_one": str(int(values["n"]) - 1), "less_two": str(int(values["n"]) - 2)}


# "Around Zero" with the answer 0: 4 of its 52,650 settings, so chance would miss it.
RARE = {"5f23eb55": {"taken": "9", "plus": "1", "limit": "3", "base": "1", "n": "-15"}}


def settings(name: str) -> Iterator[dict[str, str]]:
    """Every setting inside the ranges, or 3000 random ones when there are more than EVERY."""
    pools = RANGES[name]
    if prod(map(len, pools.values())) <= EVERY:
        picks = product(*pools.values())
    else:
        yield RARE[name]
        rng = random.Random(name)
        picks = ([rng.choice(pool) for pool in pools.values()] for _ in range(3000))
    for picked in picks:
        yield with_named(name, dict(zip(pools, map(str, picked), strict=True)))


# --- the second method's run ---------------------------------------------------------------------------


def asked_call(statement: str) -> tuple[str, tuple[int, ...]]:
    found = re.search(r"(?:Find|When) `(\w)\(([-\d, ]+)\)`", statement)
    return found[1], tuple(map(int, found[2].split(", ")))


@cache
def run_of(statement: str) -> SimpleNamespace | None:
    """What the second method finds for the asked call, or None when it is not clean: a call without
    one fitting row or without an end, more than 3,000 calls, a depth above 60, or a number beyond
    9,999."""
    functions, asked = second.definitions(statement), asked_call(statement)
    try:
        values, counts = second.tables(functions, asked)
    except (second.Undefined, ZeroDivisionError):
        return None
    children = {call: second.expand(functions, *call)[2] for call in values}
    rows = {call: second.fitting_rows(functions, *call)[0] for call in values}
    depths = {}
    for call in values:  # a call comes after those it makes
        depths[call] = 1 + max((depths[inner] for inner in children[call]), default=0)
    numbers = [*values.values(), *(number for _name, arguments in values for number in arguments)]
    if counts[asked] > 3000 or depths[asked] > 60 or max(map(abs, numbers)) > 9999:
        return None
    return SimpleNamespace(value=values[asked], count=counts[asked], children=children,
                           rows={(name, row) for (name, _arguments), row in rows.items()})


# --- the answers ------------------------------------------------------------------------------------------


def test_11_items_are_registered_and_one_is_of_another_family(made):
    """The unit is complete: e07cc1a2, which holds a Python program, came with plan sav-007."""
    assert set(made) == set(AUTHORED) == set(SPEC.entries) == set(ENTRIES) | {"e07cc1a2"}
    assert SPEC.complete is True and set(ENTRIES) == set(RANGES) and len(ENTRIES) == 10
    assert SPEC.entries["e07cc1a2"].generator == "wdtpd.output"
    assert variants_findings(ROOT, "acsl", UNIT.name) == []
    assert {name: entry.count for name, entry in ENTRIES.items() if entry.count != 10} == {
        "8a598b28": 5, "3151445d": 8}


@by_item()
def test_the_second_method_gives_every_shipped_answer(made, name):
    item = made[name]
    assert second.solve(STATEMENTS[name]) == canonical_text(AUTHORED[name], "answer")
    assert len(item.variants) == ENTRIES[name].count - 1 and 1 <= len(item.boundaries) <= 3
    for row in [*item.variants, *item.boundaries]:
        assert second.solve(row.statement_md) == row.answer, row.statement_md


@by_item()
def test_the_second_method_agrees_on_200_more_draws(recursion, name):
    """200 different draws of the item that keep its rules, or every version when there are fewer.
    033f1c90 has more, but its sampler draws the weighted answers alone."""
    entry, family = ENTRIES[name], family_of(recursion, name)
    judged = versions(name)
    if len(judged) >= DRAWS and "weights" not in entry.params:
        found = {}
        for seed in range(20 * DRAWS):
            values = family.sample(Draw(seed), entry.params)
            if all(family.INVARIANTS[rule](values, entry.params) for rule in entry.invariants):
                found[tuple(values.items())] = values
            if len(found) == DRAWS:
                break
        judged = list(found.values())
        assert len(judged) == DRAWS
    for values in judged:
        statement = statement_with(name, values)
        assert family.answer(values, entry.params) == second.solve(statement), statement


# --- the tied numbers -----------------------------------------------------------------------------------------

FORMAT = "Give your answer as a plain whole number"
VALUE = f"Find `{{call}}`.\n\n{FORMAT}, like `42` or `-7`."
QUESTIONS = {
    "8a598b28": ("When `f({n})` is worked out by following the definition exactly, `f` is called many "
                 "times: `f({n})` itself, then `f({less_one})` and `f({less_two})`, and so on, with the "
                 "same argument often called more than once.\n\nHow many calls to `f` are made in "
                 f"total, counting the first call `f({{n}})`?\n\n{FORMAT}."),
    "3151445d": ("Find `f({x}, {y})`.\n\nHint: build a table with one row for each `x` from 0 to {x} "
                 "and one column for each `y` from 0 to {y}, and fill it in from the base cases.\n\n"
                 f"{FORMAT}, like `42` or `-7`."),
}


def filled(name: str, values: dict[str, str]) -> str:
    """The whole statement, from the template in `params` and the question as this file knows it."""
    params = ENTRIES[name].params
    question = QUESTIONS.get(name, VALUE.replace("{call}", params["call"]))
    text = f"```text\n{params['definition'].rstrip()}\n```\n\n{question}"
    return re.sub(r"\{(\w+)\}", lambda slot: values[slot[1]], text)


@by_item()
def test_every_statement_is_its_template_filled(made, name):
    item = made[name]
    assert STATEMENTS[name].strip() == filled(name, ENTRIES[name].example)
    for row in [*item.variants, *item.boundaries]:
        assert row.statement_md.strip() == filled(name, row.values)


@pytest.mark.parametrize(("name", "old", "new"), [
    *(("8a598b28", place, "f(7)") for place in (0, 1, 2)),
    ("8a598b28", "`f(5)`", "`f(4)`"), ("8a598b28", "`f(4)`", "`f(3)`"),
    ("3151445d", "0 to 3 and one column for each `y` from 0 to 4",
     "0 to 4 and one column for each `y` from 0 to 3"),
    ("3151445d", "f(3, 4)", "f(4, 3)"),
    ("75f972fa", "if x <= 4", "if x <= 5"),
])
def test_one_corrupted_place_is_not_the_template(recursion, name, old, new):
    """`old` is a text, or which of the three `f(6)`."""
    source, entry = STATEMENTS[name], ENTRIES[name]
    if isinstance(old, int):
        parts = source.split("f(6)")
        assert len(parts) == 4
        broken = "f(6)".join(parts[:old + 1]) + new + "f(6)".join(parts[old + 1:])
    else:
        broken = source.replace(old, new)
    assert broken != source and broken.strip() != filled(name, entry.example)
    check = family_of(recursion, name).check_params
    assert check(entry.example, entry.params, source) == []
    assert check(entry.example, entry.params, broken) != []


@pytest.mark.parametrize(("limits", "asked"), [((5, 4), "12"), ((3, 4), "11")])
def test_a_threshold_fixed_in_one_row_only_is_refused(recursion, limits, asked):
    """75f972fa with a gap at 5, or with two rows for 4, which the asked call steps over. Template and
    statement agree on the mistake, and the run is clean, so only `one_row_fits` can tell."""
    entry = ENTRIES["75f972fa"]
    first, last = limits
    definition = entry.params["definition"].replace("x > {limit}", f"x > {first}").replace(
        "x <= {limit}", f"x <= {last}")
    params = {**entry.params, "definition": definition}
    statement = STATEMENTS["75f972fa"].replace("x > 4", f"x > {first}").replace(
        "x <= 4", f"x <= {last}").replace("f(11)", f"f({asked})")
    values = {"plus": "3", "minus": "1", "n": asked}
    assert run_of(statement) is not None
    assert not rows_cover(statement[:statement.index("\n```\n") + 5])
    rules = recursion.value.INVARIANTS
    assert rules["runs_cleanly"](values, params) and not rules["one_row_fits"](values, params)


@by_item()
def test_a_slot_in_a_definition_is_one_digit(name):
    """Its pattern allows nothing else, so no `if` can move."""
    end = STATEMENTS[name].index("\n```\n")
    inside = {slot.name for slot in SLOTS[name] if slot.start < end}
    assert inside == set(RANGES[name]) - set(ASKED)
    texts = [str(number) for number in range(-99, 1000)] + ["", " 5", "05", "5 ", "x"]
    for binding in ENTRIES[name].bind:
        allowed = {text for text in texts if re.fullmatch(binding.pattern, text)}
        if binding.name in inside:
            assert allowed == set(map(str, RANGES[name][binding.name]))
            assert all(len(text) == 1 for text in allowed)
        elif binding.name in RANGES[name]:
            assert allowed == set(map(str, RANGES[name][binding.name]))


# --- the rules --------------------------------------------------------------------------------------------
#
# RULES holds a second definition of every registered invariant, `rule(run, statement, name)`, with the
# plan's numbers. `in_range` and `runs_cleanly` are in `refusals`; the others judge a clean run only.

RULES: dict[str, Callable] = {}
CALLS = {"75f972fa": (3, 7), "0ff04372": (3, 7), "fe9dfebf": (4, 8), "033f1c90": (4, 5),
         "d4d3e97c": (4, 8), "5f23eb55": (3, 7), "u02t01": (3, 5)}
MOST = {"75f972fa": 200, "0ff04372": 1000, "fe9dfebf": 200, "80863612": 200, "d4d3e97c": 500,
        "3151445d": 700, "u02t01": 200}


def rule(function):
    RULES[function.__name__] = function
    return function


@cache
def rows_cover(fence: str) -> bool:
    """Exactly one row fits each whole number from 0 to 50, from -50 where the definition takes sizes,
    and each pair from 0 to 10."""
    functions = second.definitions(fence)
    for name, (variables, _rows) in functions.items():
        numbers = range(-50 if "abs(" in fence else 0, 51) if len(variables) == 1 else range(11)
        for arguments in product(numbers, repeat=len(variables)):
            try:
                if len(second.fitting_rows(functions, name, arguments)) != 1:
                    return False
            except second.Undefined:
                return False
    return True


@rule
def one_row_fits(_run, statement, _name):
    return rows_cover(statement[:statement.index("\n```\n") + 5])


@rule
def call_count(run, _statement, name):
    low, high = CALLS[name]
    return low <= run.count <= high


@rule
def answer_in_limits(run, _statement, name):
    return run.value <= MOST[name] and (name != "80863612" or run.value >= -200)


@rule
def answer_not_zero(run, _statement, _name):
    return run.value != 0


@rule
def rows_used(run, _statement, _name):
    """Both rows of "Odd, Even and Threes" that call `f` again."""
    return sum("f(" in row for _function, row in run.rows) == 2


@rule
def base_is_negative(run, _statement, _name):
    """The call that makes no other has an argument below 0."""
    (_function, (argument,)), = [call for call, inner in run.children.items() if not inner]
    return argument < 0


@rule
def abs_matters(run, statement, _name):
    """Reading `abs(x)` as `x` gives another value, or none."""
    other = run_of(statement.replace("abs(", "("))
    return other is None or other.value != run.value


@rule
def children_named(run, statement, _name):
    """The prose names the asked call three times, and between them the arguments less 1 and less 2,
    which the asked call does call."""
    asked, again, *named, last = map(int, re.findall(r"`f\((-?\d+)\)`", statement))
    return asked == again == last and named == [asked - 1, asked - 2] and run.count > 1


PLANNED = {  # the rules of the plan's table, besides the three that every item has
    "75f972fa": {"call_count", "answer_in_limits"},
    "0ff04372": {"call_count", "rows_used", "answer_in_limits"},
    "fe9dfebf": {"call_count", "answer_in_limits"},
    "80863612": {"answer_in_limits"},
    "033f1c90": {"call_count"},
    "d4d3e97c": {"call_count", "answer_in_limits"},
    "5f23eb55": {"call_count", "base_is_negative", "abs_matters", "answer_not_zero"},
    "8a598b28": {"children_named"},
    "3151445d": {"answer_in_limits"},
    "u02t01": {"call_count", "answer_in_limits"},
}


def refusals(name: str, values: dict[str, str]) -> set[str]:
    """The item's rules that refuse the values; `runs_cleanly` alone when the run is not clean."""
    statement = statement_with(name, values)
    run = run_of(statement)
    if run is None:
        return {"runs_cleanly"}
    found = {rule for rule in PLANNED[name] | {"one_row_fits"}
             if not RULES[rule](run, statement, name)}
    inside = all(int(values[slot]) in pool for slot, pool in RANGES[name].items())
    return found if inside else found | {"in_range"}


@cache
def judged_settings(name: str) -> list[tuple[dict[str, str], set[str]]]:
    return [(values, refusals(name, values)) for values in settings(name)]


def versions(name: str) -> list[dict[str, str]]:
    """Those of `settings` that keep the item's rules."""
    return [values for values, refused in judged_settings(name) if not refused]


@by_item()
def test_the_rules_are_the_plans(name):
    entry = ENTRIES[name]
    assert set(entry.invariants) == {"runs_cleanly", "in_range", "one_row_fits"} | PLANNED[name]
    assert entry.params["rules"] == list(entry.invariants)


def test_every_registered_rule_has_a_second_definition():
    assert set().union(*PLANNED.values()) | {"one_row_fits"} == set(RULES)


def outside(name: str) -> Iterator[dict[str, str]]:
    """Settings with some digits of the definition, or the asked numbers, anywhere."""
    rng = random.Random(name)
    pools = RANGES[name]
    far = [0, 1, 2, 3, 5, 10, 13, 16] + ([26, 45, 61, 130, 243] if "n" in pools else [24, 33])
    # The second method refuses a negative number in a `mod` that a row holds but does not work out.
    far += [729, 10_000] if name == "033f1c90" else [-1, -3, -14, -41]
    for _ in range(400):
        values = {slot: str(rng.choice(pool)) for slot, pool in pools.items()}
        for slot in rng.sample(sorted(pools), rng.randint(1, len(pools))):
            values[slot] = str(rng.choice(far if slot in ASKED else range(10)))
        values = with_named(name, values)
        if name == "8a598b28" and rng.random() < 0.5:
            values[rng.choice(["less_one", "less_two"])] = str(rng.randint(2, 9))
        yield values


@by_item()
def test_every_rule_refuses_and_means_what_it_says(recursion, name):
    """Each rule agrees with its second definition on values inside and outside the ranges, and
    refuses some of them, but for `one_row_fits`: a threshold is one slot in all its rows, so only
    another template can leave a gap, as in the test above. All are false on a run that is not clean."""
    entry, family = ENTRIES[name], family_of(recursion, name)
    inside = [values for values, _refused in judged_settings(name)]
    tried = random.Random(name).sample(inside, min(300, len(inside)))
    refused = set()
    for values in [entry.example, *tried, *outside(name)]:
        expected = refusals(name, values)
        found = {rule for rule in entry.invariants
                 if not family.INVARIANTS[rule](values, entry.params)}
        assert found == (set(entry.invariants) if "runs_cleanly" in expected else expected), values
        refused |= expected
    assert set(entry.invariants) - refused == {"one_row_fits"}


# Inside an item's ranges. `one_row_fits` stands apart, since no item's slots can break it, and so
# does `in_range`. The calls of every item but two end for each setting, few enough to be clean:
CLEAN = {"runs_cleanly"}
CANNOT_REFUSE = {
    # The largest answers stay below the limit.
    "75f972fa": CLEAN | {"answer_in_limits"},
    "fe9dfebf": CLEAN | {"answer_in_limits"},
    "80863612": CLEAN | {"answer_in_limits"},
    # The same, and of three numbers in a row two are no multiple of 3.
    "0ff04372": CLEAN | {"answer_in_limits", "rows_used"},
    # From 27 to 242 a number has four or five digits in base 3.
    "033f1c90": CLEAN | {"call_count"},
    "d4d3e97c": CLEAN,
    # `x + base` is below 0 for a negative number read without `abs`, and the answer is not that.
    # The calls can go round in a circle, when the number taken is twice one above the threshold.
    "5f23eb55": {"abs_matters"},
    # The two named calls follow from the asked one.
    "8a598b28": CLEAN | {"children_named"},
    # `f(5, 6)` needs more than 3,000 calls.
    "3151445d": set(),
    "u02t01": CLEAN,
}


@by_item()
def test_what_no_rule_can_refuse_inside_the_ranges(name):
    refused = set().union(*(found for _values, found in judged_settings(name)))
    assert set(ENTRIES[name].invariants) - refused == (
        {"in_range", "one_row_fits"} | CANNOT_REFUSE[name])


# --- the same question twice, and the spread of the answers ---------------------------------------------------


def question_key(name: str, statement: str):
    """Equal for two statements with the same working: the rows the run uses and the asked call."""
    function, arguments = asked_call(statement)
    if name == "3151445d":  # the two variables may change places
        arguments = tuple(sorted(arguments))
    used = {(called, value, condition)
            for called, (_variables, rows) in second.definitions(statement).items()
            for value, condition in rows if (called, value) in run_of(statement).rows}
    return function, arguments, frozenset(used)


@by_item()
def test_no_two_versions_ask_the_same(made, name):
    keys = [question_key(name, text)
            for text in [STATEMENTS[name], *(row.statement_md for row in made[name].variants)]]
    assert len(set(keys)) == len(keys)


@by_item()
def test_the_key_tells_the_same_questions_apart(recursion, name):
    entry, family = ENTRIES[name], family_of(recursion, name)
    pairs = {(family.key(values, entry.params), question_key(name, statement_with(name, values)))
             for values in versions(name)}
    assert len(pairs) == len({key for key, _ours in pairs}) == len({ours for _key, ours in pairs})
    if name in ("3151445d", "d4d3e97c"):
        assert len(pairs) < len(versions(name))


# The plan's counts, the authored question included; those of 033f1c90 have a weighted answer.
VERSIONS = {"033f1c90": 151, "8a598b28": 6, "3151445d": 11}


@by_item(VERSIONS)
def test_the_versions_of_the_small_items(name):
    texts = [statement_with(name, values) for values in versions(name)]
    weights = ENTRIES[name].params.get("weights")
    found = {question_key(name, text) for text in texts
             if weights is None or second.solve(text) in weights}
    assert question_key(name, STATEMENTS[name]) in found and len(found) == VERSIONS[name]


@by_item()
def test_no_answer_is_a_safe_guess(made, name):
    """Over all of an item's versions, the authored one included."""
    answers = Counter([second.solve(STATEMENTS[name]),
                       *(row.answer for row in made[name].variants)])
    assert len(answers) >= 3 and 10 * max(answers.values()) <= 6 * answers.total(), answers


def test_every_weighted_answer_is_shipped(made):
    """033f1c90: ten answers can be reached, and 3 and 7 always stand in the statement."""
    assert [name for name, entry in ENTRIES.items() if "weights" in entry.params] == ["033f1c90"]
    weights = ENTRIES["033f1c90"].params["weights"]
    assert {row.answer for row in made["033f1c90"].variants} == set(weights) == set("45689")
    reached = {second.solve(statement_with("033f1c90", values)) for values in versions("033f1c90")}
    assert reached == set(map(str, range(1, 11)))
    assert all(shown in STATEMENTS["033f1c90"] for shown in ("x / 3", "`-7`"))


# --- the interpreter ------------------------------------------------------------------------------------------------


def cases(*rows: str, head: str = "f(x)") -> str:
    """The definition of rows such as "x + 1 if x < 5"."""
    pairs = [row.split(" if ") for row in rows]
    lines = [f"{{ {value}   if {condition}" for value, condition in pairs]
    return f"{head} = " + ("\n" + " " * (len(head) + 3)).join(lines)


def both(recursion, definition: str, call: str) -> dict:
    """The interpreter's run, after the second method has given the same value and number of calls."""
    functions = recursion.parse_definition(definition)
    found = recursion.execute(functions, *recursion.parse_call(call, functions))
    asked = asked_call(f"Find `{call}`")
    values, counts = second.tables(second.definitions(f"```text\n{definition}\n```"), asked)
    assert (found["value"], len(found["calls"])) == (values[asked], counts[asked])
    return found


@pytest.mark.parametrize(("value", "asked", "expected"), [
    ("7", "2", 7), ("x", "-2", -2), ("x + 3 * x", "2", 8), ("10 - x - 1", "4", 5),
    ("10 - (x - 1)", "4", 7), ("(x + 3) * x", "2", 10), ("2 * x * x - 1", "-3", 17),
    ("abs(x)", "-4", 4), ("abs(x - 9) + 1", "4", 6), ("5 - abs(x)", "-7", -2),
    ("(x mod 3)", "8", 2), ("4 * (x mod 5) + 1", "13", 13), ("(x mod 9)", "0", 0),
    ("floor(x / 3)", "8", 2), ("floor(x / 2) + x", "9", 13), ("floor(x / 2)", "-3", -2),
    ("floor(100 / x)", "7", 14), ("abs(x mod 3) + 1", "8", 3),
])
def test_the_values_of_a_row(recursion, value, asked, expected):
    definition = cases(f"{value} if x < 99", "0 if x >= 99")
    assert both(recursion, definition, f"f({asked})")["value"] == expected


@pytest.mark.parametrize(("condition", "fits"), [
    ("x < 4", {2, 3}), ("x <= 4", {2, 3, 4}), ("x > 4", {5, 6}), ("x >= 4", {4, 5, 6}),
    ("x = 4", {4}), ("x != 4", {2, 3, 5, 6}), ("x mod 2 = 0", {2, 4, 6}), ("0 != x mod 3", {2, 4, 5}),
    ("x > 2 and x < 5", {3, 4}), ("x < 3 or x > 5", {2, 6}), ("x + 1 = 2 * 2", {3}),
    ("abs(x - 4) <= 1", {3, 4, 5}), ("floor(x / 2) = 2", {4, 5}),
])
def test_which_numbers_a_condition_fits(recursion, condition, fits):
    """One row alone: the others have no value."""
    functions = recursion.parse_definition(cases(f"1 if {condition}"))
    asked = second.definitions(f"```text\n{cases(f'1 if {condition}')}\n```")
    for number in range(2, 7):
        assert recursion.fitting_rows(functions["f"], (number,)) == ([1] if number in fits else [])
        assert (second.fitting_rows(asked, "f", (number,)) == ["1"]) == (number in fits)


FIBONACCI = cases("f(x - 1) + f(x - 2) if x > 1", "x if x <= 1")
PAIR = cases("g(x - 1) + 2 if x > 0", "1 if x <= 0") + "\n\n" + cases(
    "2 * f(x - 2) if x > 1", "x + 3 if x <= 1", head="g(x)")


def test_every_call_counts_repeats_included(recursion):
    found = both(recursion, FIBONACCI, "f(6)")
    assert (found["value"], len(found["calls"])) == (8, 25)
    assert len({call["arguments"] for call in found["calls"]}) == 7
    assert found["calls"][0] == {"name": "f", "arguments": (6,), "row": 1, "children": [(5,), (4,)]}


@pytest.mark.parametrize(("asked", "value", "calls", "base"), [
    ("f(9)", 22, 7, ("f", (0,))), ("f(7)", 26, 6, ("g", (0,))), ("g(2)", 2, 2, ("f", (0,)))])
def test_two_functions_reach_either_base_row(recursion, asked, value, calls, base):
    found = both(recursion, PAIR, asked)
    last = found["calls"][-1]
    assert (found["value"], len(found["calls"])) == (value, calls)
    assert (last["name"], last["arguments"], last["row"]) == (*base, 2)


def test_mod_alone_is_a_whole_argument(recursion):
    found = both(recursion, cases("f(x mod 3) + 1 if x >= 3", "x if x < 3"), "f(8)")
    assert found["value"] == 3 and [call["arguments"] for call in found["calls"]] == [(8,), (2,)]


def test_two_variables(recursion):
    definition = cases("f(x - y, y + 1) + 2 if x > y", "x * y if x <= y", head="f(x, y)")
    found = both(recursion, definition, "f(20, 2)")
    assert [call["arguments"] for call in found["calls"]] == [(20, 2), (18, 3), (15, 4), (11, 5), (6, 6)]
    assert found["value"] == 44


FAULTS = {  # what is wrong -> the definition, a clean value of `n`, and one at fault
    "two rows fit": (cases("1 if x > 3", "2 if x < 5"), "3", "4"),
    "no row fits": (cases("1 if x > 3", "2 if x < 3"), "4", "3"),
    "no row fits further on": (cases("f(x - 2) if x > 3", "2 if x < 3"), "6", "7"),
    "mod of a negative number": (cases("(x mod 3) if x < 9", "1 if x >= 9"), "0", "-1"),
    "mod by 0": (cases("(7 mod x) if x < 9", "1 if x >= 9"), "2", "0"),
    "floor by 0": (cases("floor(7 / x) if x < 9", "1 if x >= 9"), "2", "0"),
    "an `and` whose second side has no value": (
        cases("1 if x >= 0 and x mod 3 = 0", "2 if x >= 0 and x mod 3 != 0", "3 if x < 0"), "1", "-1"),
    "a loop without end": (cases("f(x + 1) if x > 0", "2 if x <= 0"), "0", "1"),
    "a circle": (cases("f(abs(x) - 4) if x != 0", "0 if x = 0"), "4", "2"),
    "a big value": (cases("999 * x if x > 0", "1 if x <= 0"), "10", "11"),
    "too deep": (cases("f(x - 1) if x > 0", "0 if x <= 0"), "59", "60"),
    "too many calls": (FIBONACCI, "15", "16"),  # 1,973 calls, or 3,193
}
JUDGED = {"call": "f({n})", "ranges": {}, "fits_over": [0, 50], "call_limits": [0, 9999],
          "answer_limits": [None, None], "must_use": {}, "children": []}  # for every rule


@pytest.mark.parametrize("fault", FAULTS)
def test_a_fault_makes_every_rule_false_and_raises_nothing(recursion, fault):
    definition, clean, broken = FAULTS[fault]
    params = {**JUDGED, "definition": definition}
    for family in (recursion.value, recursion.calls):
        rules = family.INVARIANTS
        assert rules["runs_cleanly"]({"n": clean}, params) is True
        assert [name for name, holds in rules.items() if holds({"n": broken}, params)] == []
        assert family.answer({"n": broken}, params) is None
    for asked in (clean, broken):  # and this file's own `run_of` tells the two apart
        found = run_of(f"```text\n{definition}\n```\n\nFind `f({asked})`.")
        assert (found is None) == (asked == broken)


@pytest.mark.parametrize("definition", [
    "f(x) = x + 1", "f(x) = { x + 1", "f(x) = { x   if x > 0\n  { 1   if x <= 0",
    cases("1 if x > 0") + "\n\n" + cases("2 if x > 0"), "F(x) = { 1   if x > 0",
    "f(x) = { 1   otherwise", cases("2x if x > 0"), cases("-x if x > 0"), cases("y if x > 0"),
    cases("h(x) if x > 0"), cases("f(x, 1) if x > 0"), cases("f(f(x - 1)) if x > 0"),
    cases("x + x mod 3 if x > 0"), cases("(x mod 3 + 1) if x > 0"), cases("x / 2 if x > 0"),
    cases("floor(x) if x > 0"), cases("x ^ 2 if x > 0"), cases("07 if x > 0"), cases("1.5 if x > 0"),
    cases("(x + 1 if x > 0"), cases("x if f(x) > 0"), cases("x if x"), cases("x if x == 0"),
    cases("x if 0 < x < 5"), cases("x if x > 0 and x < 5 and x != 3"), cases("x if not x > 0"),
])
def test_an_unknown_construct_raises(recursion, definition):
    """Through a rule and through an answer too: a wrong definition is no fault of the values."""
    params = {**JUDGED, "definition": definition}
    with pytest.raises(recursion.DefinitionError):
        recursion.parse_definition(definition)
    for call in (recursion.RULES["runs_cleanly"], recursion.value.answer, recursion.calls.answer):
        with pytest.raises(recursion.DefinitionError):
            call({"n": "3"}, params)


@pytest.mark.parametrize("call", ["g(3)", "f(3, 4)", "f(x)", "f(03)", "f(3)+1", "f()"])
def test_an_unknown_call_raises(recursion, call):
    with pytest.raises(recursion.DefinitionError):
        recursion.parse_call(call, recursion.parse_definition(FIBONACCI))


def test_the_second_method_imports_only_the_standard_library():
    code = ast.parse(Path(second.__file__).read_text(encoding="utf-8"))
    names = {alias.name for node in ast.walk(code) if isinstance(node, ast.Import)
             for alias in node.names}
    names |= {"." * node.level + (node.module or "") for node in ast.walk(code)
              if isinstance(node, ast.ImportFrom)}
    assert names and {name.split(".")[0] for name in names} <= sys.stdlib_module_names
