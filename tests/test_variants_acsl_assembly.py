"""The variants of ACSL Unit 15 against a second method (plan sav-004 Part 3).

`acsl_second_method_assembly.solve` works each question out from its statement alone. Here it judges
every shipped row and 200 more draws of each item. The ranges and the rules of `variants.yaml` are
defined a second time, from the plan's table and the second method's run of the statement. The
interpreter itself, and the two exempt programs, are at the end.
"""

import ast
import importlib
import random
import re
import shutil
import sys
from collections import Counter
from collections.abc import Callable, Iterator
from fractions import Fraction
from itertools import product
from math import prod, trunc
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import acsl_second_method_assembly as second
import pytest

from tools.export.answers import canonical_text
from tools.variants.build import book_variants, short_answers
from tools.variants.check import generator_findings, verifier_findings
from tools.variants.draw import Draw
from tools.variants.markdown import bind_slots
from tools.variants.spec import load_spec

ROOT = Path(__file__).resolve().parents[1]
UNIT = ROOT / "acsl/units/unit-15-assembly-language"
SPEC = load_spec(UNIT / "variants.yaml")[0].entries
ENTRIES = {name: entry for name, entry in SPEC.items() if entry.exempt is None}
AUTHORED = short_answers(ROOT, "acsl", UNIT)[0]
STATEMENTS = {name: item.statement_md for name, item in AUTHORED.items()}
SLOTS = {name: bind_slots(STATEMENTS[name], entry.bind)[0] for name, entry in ENTRIES.items()}
DRAWS = 200  # of each item
EVERY = 8000  # a space up to this size is tried whole


@pytest.fixture(scope="module")
def made():
    """Item id -> the item's variants and boundary fixtures."""
    variants, findings = book_variants(ROOT, "acsl", UNIT.name)
    assert findings == []
    return {key.rsplit("/", 1)[-1]: item for key, item in variants.items()}


@pytest.fixture(scope="module")
def assembly():
    """The generator module, imported as the confined child does."""
    path = str(ROOT / "acsl/variants")
    sys.path.insert(0, path)
    try:
        yield importlib.import_module("assembly")
    finally:
        sys.path.remove(path)
        for name in ("expressions", "assembly"):
            sys.modules.pop(name, None)


def family_of(assembly, name: str):
    return getattr(assembly, ENTRIES[name].generator.split(".")[1])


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


def sized(low: int, high: int) -> list[int]:
    """A number of that size with either sign."""
    return [*span(-high, -low), *span(low, high)]


RANGES: dict[str, dict[str, list[int]]] = {
    "83de04e8": {"x": sized(2, 12), "y": sized(2, 12), "z": sized(2, 9)},
    "891dbd65": {"p": sized(11, 60), "q": sized(2, 9), "w": sized(2, 6), "plus": span(1, 9),
                 "by": span(2, 5)},
    "u15t01": {"m": span(5, 15), "n": sized(2, 9), "start": span(1, 9), "by": sized(2, 9)},
    "518903aa": {"a": span(2, 9), "start": span(6, 20), "times": sized(2, 9)},
    "40bc78e9": {"first": span(2, 15), "last": span(2, 15), "times": span(2, 6),
                 "negtimes": span(-6, -2), "zero": span(1, 200)},
    "987a91ab": {"i": [1, 3, 5, 7], "stop": span(6, 20)},
    "a8bb3f09": {"n": span(10, 40), "step": span(3, 9)},
    "e9a45b95": {"a": span(1, 10), "b": span(6, 20), "c": span(1, 10), "d": span(6, 20),
                 "after": span(1, 20)},
    "06930b7c": {"a": span(20, 99), "b": span(10, 60)},
    "31700519": {"n": span(16, 63)},
    "ff71d45c": {"stop": span(3, 8)},
    "c5ddc410": {"n": span(4, 24), "lim": span(15, 40)},
}


def settings(name: str) -> Iterator[dict[str, str]]:
    """Every setting inside the ranges, or 4000 random ones when there are more than EVERY."""
    pools = RANGES[name]
    if prod(map(len, pools.values())) <= EVERY:
        picks = product(*pools.values())
    else:
        rng = random.Random(name)
        picks = ([rng.choice(pool) for pool in pools.values()] for _ in range(4000))
    for picked in picks:
        yield dict(zip(pools, map(str, picked), strict=True))


# --- the second method's run, line by line ----------------------------------------------------------------


def clean_run(source: str, inputs: list[int]) -> SimpleNamespace | None:
    """The run of the second method with its history, or None when it is not clean: a division by 0,
    no input left, a name without a value, a value beyond 999,999 or more than 2,000 steps."""
    rows = [(line[:6].strip(), line[6:12].strip(), line[12:]) for line in source.split("\n")]
    labels = {label: number for number, (label, _opcode, _operand) in enumerate(rows) if label}
    table = [second.step(opcode, operand, number + 1, labels)
             for number, (_label, opcode, operand) in enumerate(rows)]
    written = [int(operand.lstrip("=")) for _label, opcode, operand in rows
               if opcode == "DC" or operand.startswith("=")]
    machine = second.Machine(inputs)
    machine.places = {label: int(operand) for label, opcode, operand in rows if opcode == "DC"}
    seen, reached, quotients, divisors, at = [0], Counter(), [], set(), 0
    try:
        for _ in range(2000):
            label, opcode, operand = rows[at]
            reached[label] += 1
            if opcode == "DIV":
                divisors.add(machine.value(operand))
                quotients.append(Fraction(machine.acc, machine.value(operand)))
            at = table[at](machine)
            seen.append(machine.acc)
            if at is None:
                clean = all(abs(number) <= 999_999 for number in [*seen, *written, *inputs])
                return SimpleNamespace(acc=seen, reached=reached, quotients=quotients,
                                       divisors=divisors, places=machine.places,
                                       printed=machine.printed) if clean else None
    except (ZeroDivisionError, StopIteration, KeyError):
        return None
    return None


def run_of(statement: str) -> SimpleNamespace | None:
    return clean_run(second.program(statement), second.listed_inputs(statement))


# --- the answers ------------------------------------------------------------------------------------------


def test_12_items_are_registered_and_2_are_exempt(made):
    assert set(made) == set(ENTRIES) == set(RANGES) and len(ENTRIES) == 12
    assert set(SPEC) - set(ENTRIES) == {"7b738935", "9c30192d"} and set(SPEC) == set(AUTHORED)
    assert {name: entry.count for name, entry in ENTRIES.items() if entry.count != 10} == {
        "ff71d45c": 5}


@by_item()
def test_the_second_method_gives_every_shipped_answer(made, name):
    item = made[name]
    assert second.solve(STATEMENTS[name]) == canonical_text(AUTHORED[name], "answer")
    assert len(item.variants) == ENTRIES[name].count - 1 and 1 <= len(item.boundaries) <= 3
    for row in [*item.variants, *item.boundaries]:
        assert second.solve(row.statement_md) == row.answer, row.statement_md


def versions(name: str) -> list[dict[str, str]]:
    """Those of `settings` that keep the item's rules, as defined below."""
    return [values for values in settings(name) if not refusals(name, values)]


@by_item()
def test_the_second_method_agrees_on_200_more_draws(assembly, name):
    """200 different draws of the item that keep its rules, or every version when there are fewer."""
    entry, family = ENTRIES[name], family_of(assembly, name)
    judged = versions(name)
    if len(judged) >= DRAWS:
        judged = {}
        for seed in range(20 * DRAWS):
            values = family.sample(Draw(seed), entry.params)
            if all(family.INVARIANTS[rule](values, entry.params) for rule in entry.invariants):
                judged[tuple(values.items())] = values
            if len(judged) == DRAWS:
                break
        judged = list(judged.values())
        assert len(judged) == DRAWS
    for values in judged:
        statement = statement_with(name, values)
        assert family.answer(values, entry.params) == second.solve(statement), statement


def filled(name: str, values: dict[str, str]) -> str:
    """The whole statement, from the template in `params` and the question as this file knows it."""
    params = ENTRIES[name].params
    listed = [text.replace("-", "\N{MINUS SIGN}") for text in params.get("inputs", [])]
    prose = f"After this program runs, what number is in the location `{params.get('location')}`?"
    if "location" not in params:
        prose = "What does this program print?"
    if len(listed) == 1:
        prose = f"The input number is {listed[0]}. {prose}"
    elif listed:
        prose = f"The input numbers are {', '.join(listed[:-1])} and {listed[-1]}, in that order. {prose}"
    text = f"{prose}\n\n```text\n{params['program'].rstrip()}\n```"
    return re.sub(r"\{(\w+)\}", lambda slot: values[slot[1]], text)


@by_item()
def test_every_statement_is_its_template_filled(made, name):
    """So a number that a binding misses or puts elsewhere is seen (plan sav-005 Part 3)."""
    item = made[name]
    assert STATEMENTS[name].strip() == filled(name, ENTRIES[name].example)
    for row in [*item.variants, *item.boundaries]:
        assert row.statement_md.strip() == filled(name, row.values)


# --- the rules --------------------------------------------------------------------------------------------
#
# RULES holds a second definition of every registered invariant, `rule(run, name)`, with the plan's
# numbers. `in_range` and `runs_cleanly` are in `refusals`; the others judge a clean run only.

RULES: dict[str, Callable] = {}


def rule(function):
    RULES[function.__name__] = function
    return function


def asked(run, name: str):
    """What the question asks for."""
    params = ENTRIES[name].params
    return run.places[params["location"]] if "location" in params else run.printed


@rule
def small_acc(run, _name):
    return -200 <= min(run.acc) and max(run.acc) <= 200


@rule
def answer_not_zero(run, name):
    return asked(run, name) != 0


@rule
def divisions_leave_remainder(run, _name):
    return all(quotient.denominator > 1 for quotient in run.quotients)


@rule
def negative_quotient(run, _name):
    """Below 0 once the fraction is dropped."""
    return min(map(trunc, run.quotients)) < 0


@rule
def divisor_not_one(run, _name):
    """Dividing by 1 or -1 asks for nothing."""
    return not run.divisors & {1, -1}


@rule
def quotient_not_zero(run, _name):
    """The average of "Read Until Zero" does not round to 0."""
    return all(abs(quotient) >= 1 for quotient in run.quotients)


@rule
def rounding_matters(run, name):
    """Rounding every quotient down gives another answer."""
    with patch.dict(second.ARITHMETIC, DIV=lambda acc, value: acc // value):
        return asked(run_of(run.statement), name) != asked(run, name)


@rule
def prints_all_different(run, _name):
    return len(set(run.printed)) == 3


@rule
def print_count(run, name):
    low, high = {"a8bb3f09": (4, 7), "c5ddc410": (3, 6)}[name]
    return low <= len(run.printed) <= high


@rule
def prints_each_of(run, _name):
    return set(run.printed) == {0, 1}


@rule
def line_runs(run, name):
    label, low, high = {"987a91ab": ("TOP", 3, 6), "06930b7c": ("LOOP", 3, 7)}[name]
    return low <= run.reached[label] <= high


@rule
def line_reached(run, _name):
    return run.reached["SWAP"] > 0


@rule
def final_above(run, _name):
    return run.places["A"] > 1


PLANNED = {  # the rules of the plan's table, besides the two that every item has
    "83de04e8": {"small_acc", "answer_not_zero"},
    "891dbd65": {"divisions_leave_remainder", "negative_quotient", "rounding_matters",
                 "answer_not_zero"},
    "u15t01": {"divisions_leave_remainder", "negative_quotient", "answer_not_zero"},
    "518903aa": {"small_acc", "divisor_not_one"},
    "40bc78e9": {"prints_all_different"},
    "987a91ab": {"line_runs"},
    "a8bb3f09": {"print_count"},
    "e9a45b95": {"divisions_leave_remainder", "negative_quotient", "quotient_not_zero"},
    "06930b7c": {"line_runs", "line_reached", "final_above"},
    "31700519": {"prints_each_of"},
    "ff71d45c": set(),
    "c5ddc410": {"print_count"},
}


def refusals(name: str, values: dict[str, str]) -> set[str]:
    """The item's rules that refuse the values; `runs_cleanly` alone when the run is not clean."""
    statement = statement_with(name, values)
    run = run_of(statement)
    if run is None:
        return {"runs_cleanly"}
    run.statement = statement
    found = {rule for rule in PLANNED[name] if not RULES[rule](run, name)}
    inside = all(int(values[slot]) in pool for slot, pool in RANGES[name].items())
    return found if inside else found | {"in_range"}


@by_item()
def test_the_rules_are_the_plans(name):
    entry = ENTRIES[name]
    assert set(entry.invariants) == {"runs_cleanly", "in_range"} | PLANNED[name]
    assert entry.params["rules"] == list(entry.invariants)


def test_every_registered_rule_has_a_second_definition():
    assert set().union(*PLANNED.values()) == set(RULES)


def outside(name: str) -> Iterator[dict[str, str]]:
    """The authored values and drawn ones with some numbers just out of range, tiny or huge."""
    rng = random.Random(name)
    pools = RANGES[name]
    shown = second.listed_inputs(STATEMENTS[name])
    signs = [-1, 1] if not shown else [1]  # the sign of a listed input is no part of its slot
    odd = [str(sign * size) for size in (0, 1, 2, 50, 999, 1_000_000) for sign in signs if size or sign > 0]
    edges = {slot: [str(edge) for edge in (min(pool) - 1, max(pool) + 1)]
             for slot, pool in pools.items()}
    for _ in range(300):
        values = {slot: str(rng.choice(pool)) for slot, pool in pools.items()}
        for slot in rng.sample(sorted(pools), rng.randint(1, len(pools))):
            values[slot] = rng.choice([*edges[slot], *odd, ENTRIES[name].example[slot]])
        yield values


@by_item()
def test_every_rule_refuses_and_means_what_it_says(assembly, name):
    """Each rule agrees with its second definition on values inside and outside the ranges, and
    refuses some of them. All are false on a run that is not clean."""
    entry, family = ENTRIES[name], family_of(assembly, name)
    inside = list(settings(name))
    tried = random.Random(name).sample(inside, min(300, len(inside)))
    refused = set()
    for values in [entry.example, *tried, *outside(name)]:
        expected = refusals(name, values)
        found = {rule for rule in entry.invariants
                 if not family.INVARIANTS[rule](values, entry.params)}
        assert found == (set(entry.invariants) if "runs_cleanly" in expected else expected), values
        refused |= expected
    assert refused == set(entry.invariants)


CANNOT_REFUSE = {  # inside an item's ranges
    # No line divides, reads or loops, and no number gets near 999,999.
    "83de04e8": {"runs_cleanly"},
    # The divisors are slots without a 0.
    "891dbd65": {"runs_cleanly"},
    "u15t01": {"runs_cleanly"},
    # `B` is at most 18 and `A` at most 9 times that, so `ACC` ends below 200. `B` can be 0.
    "518903aa": {"small_acc"},
    # Three inputs are read, and three are listed.
    "40bc78e9": {"runs_cleanly"},
    # The loops end: each goes a fixed way to its limit, which every start in range allows.
    "987a91ab": {"runs_cleanly"},
    "a8bb3f09": {"runs_cleanly"},
    "06930b7c": {"runs_cleanly"},
    "31700519": {"runs_cleanly"},
    "ff71d45c": {"runs_cleanly"},
    "c5ddc410": {"runs_cleanly"},
    # The 0 always comes fifth, so four numbers are counted.
    "e9a45b95": {"runs_cleanly"},
}


@by_item()
def test_what_no_rule_can_refuse_inside_the_ranges(name):
    refused = set().union(*(refusals(name, values) for values in settings(name)))
    assert refused == ({"runs_cleanly"} | PLANNED[name]) - CANNOT_REFUSE[name]


@pytest.mark.parametrize(("name", "implied"), [
    ("e9a45b95", "quotient_not_zero"), ("u15t01", "answer_not_zero")])
def test_a_negative_quotient_implies_one_that_is_not_zero(name, implied):
    """These two rules refuse nothing that `negative_quotient` lets through: one division a run."""
    refused = [found for values in settings(name) if implied in (found := refusals(name, values))]
    assert refused and all("negative_quotient" in found for found in refused)


# --- the same question twice, and the spread of the answers ---------------------------------------------------

SAME_RUN = {"987a91ab", "c5ddc410"}  # many settings give one answer, so that is the key


@by_item()
def test_no_two_versions_ask_the_same(made, name):
    keys = [second.solve(text) if name in SAME_RUN else text
            for text in [STATEMENTS[name], *(row.statement_md for row in made[name].variants)]]
    assert len(set(keys)) == len(keys)


# The plan's counts that its 3,000 draws found whole: by the key, the authored question included.
VERSIONS = {"987a91ab": 16, "a8bb3f09": 140, "31700519": 46, "ff71d45c": 6, "c5ddc410": 25}


@by_item(VERSIONS)
def test_the_versions_of_the_small_items(name):
    found = {second.solve(text) if name in SAME_RUN else text
             for text in (statement_with(name, values) for values in versions(name))}
    assert len(found) == VERSIONS[name]


@by_item()
def test_the_key_is_the_answer_or_the_values(assembly, name):
    entry, family = ENTRIES[name], family_of(assembly, name)
    sample = versions(name)[:300]
    keys = [family.key(values, entry.params) for values in sample]
    if name in SAME_RUN:
        assert keys == [second.solve(statement_with(name, values)) for values in sample]
        assert len(set(keys)) < len(keys)
    else:
        assert len(set(keys)) == len({tuple(values.items()) for values in sample})


@by_item()
def test_no_answer_is_a_safe_guess(made, name):
    """Over all of an item's versions, the authored one included."""
    answers = Counter([second.solve(STATEMENTS[name]),
                       *(row.answer for row in made[name].variants)])
    assert len(answers) >= 3 and 10 * max(answers.values()) <= 6 * answers.total(), answers


def test_a_quarter_of_the_countdowns_end_on_0(assembly, made):
    """Unit 15 a8bb3f09, where `BG` stops at 0 as well as below it: the sampler's share of draws."""
    entry = ENTRIES["a8bb3f09"]
    assert entry.params["zero_share"] == [1, 4]
    ends = [assembly.printed.sample(Draw(seed), entry.params) for seed in range(400)]
    on_zero = sum(second.solve(statement_with("a8bb3f09", values)).endswith(" 0") for values in ends)
    assert 70 <= on_zero <= 130
    shipped = [row.answer.endswith(" 0") for row in made["a8bb3f09"].variants]
    assert 1 <= sum(shipped) < len(shipped)


# --- programs for the interpreter ------------------------------------------------------------------------------


def text_of(*rows: str) -> str:
    """The program of rows such as "LOOP LOAD N" or "ADD =1", in the unit's columns."""
    lines = []
    for row in rows:
        words = row.split()
        label = "" if words[0] in OPCODES else words.pop(0)
        lines.append(f"{label:<6}{words[0]:<6}{''.join(words[1:])}".rstrip())
    return "\n".join(lines)


OPCODES = ("DC", "LOAD", "STORE", "ADD", "SUB", "MULT", "DIV", "BE", "BG", "BL", "BU", "READ",
           "PRINT", "END")


def both(assembly, source: str, inputs=()) -> dict:
    """The interpreter's run, after the second method's has given the same places and numbers."""
    found = assembly.execute(assembly.parse_program(source), list(inputs))
    machine = second.run(source, list(inputs))
    assert (found["memory"], found["printed"]) == (machine.places, machine.printed)
    assert found["acc"][-1] == machine.acc
    return found


# --- the two exempt programs --------------------------------------------------------------------------------------


def doubled(times: int) -> int:
    number = 1
    for _ in range(times):
        number += number
    return number


ENDS = (-1000, -999, -8, -3, -1, 0, 1, 3, 8, 999, 1000)
EXEMPT = {  # the inputs, and what each description says of the number printed for them
    "7b738935": (list(product(ENDS, repeat=2)), {
        "A": lambda out, x, y: out == max(x, y),
        "B": lambda out, x, y: out == abs(x - y),
        "C": lambda out, x, y: out == x - y,
        "D": lambda out, x, y: out == max(x - y, y - x),
        "E": lambda out, x, y: out == 0 or not x < y,
    }),
    "9c30192d": ([(n,) for n in range(20)], {
        "A": lambda out, n: out == 2 * n,
        "B": lambda out, n: out == 2 ** n,
        "C": lambda out, n: out == n * n,
        "D": lambda out, n: out == doubled(n),
        "E": lambda out, n: out == n + 1,
    }),
}


@pytest.mark.parametrize("name", EXEMPT)
def test_an_exempt_program_does_what_its_right_descriptions_say(assembly, name):
    """Every right description fits every input, and some input refutes each wrong one."""
    grid, descriptions = EXEMPT[name]
    printed = {}
    for inputs in grid:
        printed[inputs], = both(assembly, second.program(STATEMENTS[name]), inputs)["printed"]
    fitting = [label for label, fits in descriptions.items()
               if all(fits(out, *inputs) for inputs, out in printed.items())]
    assert ", ".join(fitting) == canonical_text(AUTHORED[name], "answer") == "B, D"


# --- the interpreter ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("rows", "inputs", "memory", "printed", "acc"), [
    (["A DC -4", "END"], [], {"A": -4}, [], [0]),
    (["A DC 7", "LOAD A", "LOAD =-3", "END"], [], {"A": 7}, [], [0, 7, -3]),
    (["STORE R", "END"], [], {"R": 0}, [], [0]),  # ACC starts at 0, and STORE makes a location
    (["R DC 7", "LOAD =2", "STORE R", "END"], [], {"R": 2}, [], [0, 2]),
    (["A DC 7", "ADD A", "ADD =-9", "END"], [], {"A": 7}, [], [0, 7, -2]),
    (["A DC 7", "SUB A", "SUB =-9", "END"], [], {"A": 7}, [], [0, -7, 2]),
    (["A DC 7", "ADD =3", "MULT A", "MULT =-2", "END"], [], {"A": 7}, [], [0, 3, 21, -42]),
    (["A DC 4", "ADD =90", "DIV A", "DIV =-3", "END"], [], {"A": 4}, [], [0, 90, 22, -7]),
    (["READ A", "READ B", "PRINT B", "PRINT A", "END"], [5, -6], {"A": 5, "B": -6}, [-6, 5], [0]),
    (["A DC 1", "READ A", "PRINT A", "END"], [8, 9], {"A": 8}, [8], [0]),  # an input may be left over
    (["BU ON", "LOAD =1", "ON END"], [], {}, [], [0]),
    (["LOAD =2", "A DC 5", "ADD A", "END"], [], {"A": 5}, [], [0, 2, 7]),  # a DC is done beforehand
])
def test_what_each_opcode_does(assembly, rows, inputs, memory, printed, acc):
    found = both(assembly, text_of(*rows), inputs)
    assert (found["memory"], found["printed"], found["acc"]) == (memory, printed, acc)


@pytest.mark.parametrize(("left", "right", "quotient"), [
    (17, 5, 3), (-17, 5, -3), (17, -5, -3), (-17, -5, 3),
    (15, 5, 3), (-15, 5, -3), (15, -5, -3), (-15, -5, 3),
    (2, 5, 0), (-2, 5, 0), (2, -5, 0), (-2, -5, 0), (0, -5, 0),
])
def test_div_drops_the_fraction(assembly, left, right, quotient):
    source = text_of(f"LOAD ={left}", f"DIV ={right}", "STORE R", "END")
    assert both(assembly, source)["memory"] == {"R": quotient}


@pytest.mark.parametrize(("opcode", "taken"), [
    ("BE", {0}), ("BG", {1}), ("BL", {-1}), ("BU", {-1, 0, 1})])
@pytest.mark.parametrize("acc", [-1, 0, 1])
def test_when_a_branch_is_taken(assembly, opcode, taken, acc):
    source = text_of("STAY DC 0", f"LOAD ={acc}", f"{opcode} ON", "PRINT STAY", "ON STORE R", "END")
    found = both(assembly, source)
    assert found["printed"] == ([] if acc in taken else [0])
    assert found["memory"]["R"] == acc and found["acc"] == [0, acc]  # and ACC is left alone


@pytest.mark.parametrize("row", ["STORE A", "READ A", "PRINT A"])
def test_what_leaves_acc_alone(assembly, row):
    found = both(assembly, text_of("A DC 4", "LOAD =9", row, "STORE R", "END"), [6])
    assert found["acc"] == [0, 9] and found["memory"]["R"] == 9


def test_every_executed_line_is_counted(assembly):
    """A pass for each run of the line, the last one included."""
    found = both(assembly, text_of("LOAD =3", "TOP SUB =1", "BG TOP", "BU ON", "SKIP LOAD =5", "ON END"))
    assert found["runs"] == {"TOP": 3, "SKIP": 0, "ON": 1}


FAULTS = {  # what is wrong -> the rows, the inputs, a clean value of the slot, and one at fault
    "division by 0": (["LOAD =9", "DIV ={x}", "STORE R", "END"], [], "2", "0"),
    "no input left": (["LOOP READ N", "LOAD N", "BG LOOP", "STORE R", "END"], ["{x}"], "0", "1"),
    "no value": (["LOAD ={x}", "BG ON", "STORE N", "ON LOAD N", "STORE R", "END"], [], "0", "1"),
    "a big result": (["LOAD ={x}", "MULT =1000", "STORE R", "END"], [], "-999", "-1000"),
    "a big DC": (["R DC {x}", "END"], [], "999999", "1000000"),
    "a big immediate": (["STORE R", "BU ON", "LOAD ={x}", "ON END"], [], "999999", "-1000000"),
    "a big input": (["READ R", "END"], ["{x}"], "999999", "1000000"),
    "no end": (["LOOP LOAD ={x}", "BE LOOP", "STORE R", "END"], [], "1", "0"),
    # 4 lines a pass, and 3 more: 1,999 steps, or 2,003.
    "too many steps": (["N DC {x}", "LOOP LOAD N", "SUB =1", "STORE N", "BG LOOP", "STORE R", "END"],
                       [], "499", "500"),
}
JUDGED = {"location": "R", "acc_limit": 200, "prints": [0, 9], "must_print": [],  # for every rule
          "line_limits": {}, "must_reach": [], "above": {}}


@pytest.mark.parametrize("fault", FAULTS)
def test_a_fault_makes_every_rule_false_and_raises_nothing(assembly, fault):
    rows, inputs, clean, broken = FAULTS[fault]
    params = {**JUDGED, "program": text_of(*rows), "inputs": inputs}
    for family in (assembly.location, assembly.printed):
        assert family.INVARIANTS["runs_cleanly"]({"x": clean}, params) is True
        assert [name for name, holds in family.INVARIANTS.items() if holds({"x": broken}, params)] == []
        assert family.answer({"x": broken}, params) is None
    for value in (clean, broken):  # and the second method's own `clean_run` tells the two apart
        listed = [int(number.replace("{x}", value)) for number in inputs]
        found = clean_run(params["program"].replace("{x}", value), listed)
        assert (found is None) == (value == broken)


def test_the_last_allowed_step(assembly):
    """2,000 steps, `END` included, are allowed."""
    loop = ["LOOP LOAD N", "SUB =1", "STORE N", "BG LOOP"]
    for extra, allowed in ((1, True), (2, False)):
        source = text_of("N DC 499", *["LOAD N"] * (extra + 1), *loop, "END")
        lines = assembly.parse_program(source)
        assert (clean_run(source, []) is not None) == allowed
        if allowed:
            assembly.execute(lines, [])
        else:
            with pytest.raises(assembly.Fault):
                assembly.execute(lines, [])


@pytest.mark.parametrize("rows", [
    ["HALT A", "END"], ["LOAD =1"], ["END", "END"], ["LOOP JUMP LOOP", "END"], ["STORE =5", "END"],
    ["PRINT =5", "END"], ["READ", "END"], ["DC 5", "END"], ["A DC N", "END"], ["A DC =5", "END"],
    ["LOAD =05", "END"], ["LOAD =-0", "END"], ["LOAD =1.5", "END"], ["ADD ADD", "END"],
    ["END A"], ["BU ON", "END"], ["A DC 5", "BU A", "END"], ["A DC 5", "A LOAD A", "END"],
    ["TOP STORE TOP", "END"], ["TOP READ TOP", "END"], ["load N", "END"], ["LONGER LOAD =1", "END"],
])
def test_an_unknown_construct_raises(assembly, rows):
    """Through a rule and through an answer too: a wrong program is no fault of the values."""
    params = {**JUDGED, "program": text_of(*rows)}
    with pytest.raises(assembly.ProgramError):
        assembly.parse_program(params["program"])
    for call in (assembly.RULES["runs_cleanly"], assembly.location.answer, assembly.printed.answer):
        with pytest.raises(assembly.ProgramError):
            call({}, params)


# --- independence -------------------------------------------------------------------------------------------------------


def test_the_second_method_imports_only_the_standard_library():
    code = ast.parse(Path(second.__file__).read_text(encoding="utf-8"))
    names = {alias.name for node in ast.walk(code) if isinstance(node, ast.Import)
             for alias in node.names}
    names |= {"." * node.level + (node.module or "") for node in ast.walk(code)
              if isinstance(node, ast.ImportFrom)}
    assert names and {name.split(".")[0] for name in names} <= sys.stdlib_module_names


def test_the_independence_scan_covers_the_interpreter_and_the_units_verifier(tmp_path):
    """The real files pass, and each one is named once it reaches for the other side."""
    assert generator_findings(ROOT, "acsl") == verifier_findings(ROOT, "acsl") == []
    shutil.copy(ROOT / "books.yaml", tmp_path)
    for folder in ("variants", f"units/{UNIT.name}"):
        shutil.copytree(ROOT / "acsl" / folder, tmp_path / "acsl" / folder)
    generator, verifier = "acsl/variants/assembly.py", f"acsl/units/{UNIT.name}/assets/verify/asm_eval.py"
    assert generator_findings(tmp_path, "acsl") == verifier_findings(tmp_path, "acsl") == []
    for path, line in ((generator, "import asm_eval"), (verifier, "from variants import assembly")):
        with (tmp_path / path).open("a", encoding="utf-8") as file:
            file.write(f"\n{line}\n")
    found, = generator_findings(tmp_path, "acsl")
    assert found.startswith(f"FAIL: {generator}: imports asm_eval")
    found, = verifier_findings(tmp_path, "acsl")
    assert found.startswith(f"FAIL: {verifier}: imports the generators: variants.assembly")
