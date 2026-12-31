"""The variants of ACSL Units 06 and 10, and the Python item of Unit 02, against a second method
(plan sav-007 Part 3).

`acsl_second_method_wdtpd.solve_all` lets Python run the programs that the statements show. Here it
judges every shipped row and 200 more draws of each item. The ranges, the rules and the statements
of the three `variants.yaml` are defined a second time, from the plan's table and the statement's
own text. Both methods, case by case, and the interpreter's faults are at the end.
"""

import ast
import random
import re
import shutil
import sys
from collections import Counter
from collections.abc import Callable, Iterator
from fractions import Fraction
from functools import cache
from importlib import import_module
from itertools import product
from math import floor, prod, trunc
from pathlib import Path
from types import SimpleNamespace

import acsl_second_method_wdtpd as second
import pytest

from tools.export.answers import canonical_text
from tools.variants.build import book_variants, short_answers
from tools.variants.check import generator_findings
from tools.variants.draw import Draw
from tools.variants.markdown import bind_slots
from tools.variants.spec import load_spec

ROOT = Path(__file__).resolve().parents[1]
UNITS = [ROOT / "acsl/units" / unit for unit in (
    "unit-02-recursive-functions", "unit-06-wdtpd-looping", "unit-10-wdtpd-arrays")]
SPECS = {unit.name[:7]: load_spec(unit / "variants.yaml")[0] for unit in UNITS}
ENTRIES = {name: entry for spec in SPECS.values() for name, entry in spec.entries.items()
           if entry.generator == "wdtpd.output"}
AUTHORED = {name: item for unit in UNITS for name, item in short_answers(ROOT, "acsl", unit)[0].items()
            if name in ENTRIES}
STATEMENTS = {name: item.statement_md for name, item in AUTHORED.items()}
SLOTS = {name: bind_slots(STATEMENTS[name], entry.bind)[0] for name, entry in ENTRIES.items()}
DRAWS = 200  # of each item
EVERY = 2500  # a space up to this size is tried whole


@pytest.fixture(scope="module")
def made():
    """Item id -> the item's variants and boundary fixtures."""
    found = {}
    for unit in UNITS:
        variants, findings = book_variants(ROOT, "acsl", unit.name)
        assert findings == []
        found |= {key.rsplit("/", 1)[-1]: item for key, item in variants.items()}
    return {name: found[name] for name in ENTRIES}


@pytest.fixture(scope="module")
def wdtpd():
    """The generator module, imported as the confined child does."""
    path = str(ROOT / "acsl/variants")
    sys.path.insert(0, path)
    try:
        yield import_module("wdtpd")
    finally:
        sys.path.remove(path)
        for name in ("expressions", "wdtpd"):
            sys.modules.pop(name, None)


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


def digits(count: int, high: int = 9) -> dict[str, list[int]]:
    """The slots `a1`, `a2`, ... of an array or an input."""
    return {f"a{at}": span(1, high) for at in span(1, count)}


RANGES: dict[str, dict[str, list[int]]] = {
    "e07cc1a2": {"n": span(1000, 9999)},
    "c9aeac8c": {"a": span(1, 9), "b": span(15, 30)},
    "d8eacfd1": {"a": span(1, 9), "b": span(20, 40), "s": [2, 4, 5]},
    "fa934184": {"p": span(1, 3), "a": span(9, 20), "b": span(1, 4), "s": span(3, 6)},
    "afe7eb96": {"x": span(20, 40), "a": span(6, 12), "b": span(1, 5), "m": span(8, 20),
                 "s": span(2, 5)},
    "9b7f57ab": {"n": span(10000, 99999)},
    "5435da91": {"n": [n for n in span(2, 50) if n % 11]},
    "d3796d53": {"a": span(2, 9), "b": span(5, 7)},
    "1c8d4cef": {"x": span(2, 12), "s": span(3, 7)},
    "044994d3": {"x": span(25, 70), "s": span(10, 15)},
    "cce0ac2b": {"n": span(3, 7)},
    "7d665dc6": {"n": span(4, 9)},
    "b65b7a35": {"n": span(27, 300)},
    "e7c1fdf0": {"a": span(1, 22), "f": span(3, 9)},
    "a6114ad2": {"a": span(1, 4), "b": span(50, 150)},
    "5290304a": {"n": span(6, 14)},
    "63d63e74": {"a": span(85, 120), "b": span(50, 65), "s": span(6, 9)},
    "d58a828d": {"n": span(5, 8), "p": span(1, 5)},
    "c91c1886": digits(7),
    "b7d59c39": digits(5),
    "7c9c0e85": digits(6),
    "b59b6dc0": digits(6),
    "9d9b8421": {**digits(5), "t": span(2, 4)},
    "c50d8794": digits(5),
    "8825c521": digits(10, 6),
    "dd73c17e": digits(5),
    "8e33229f": digits(7),
    "1e554a86": {"f": span(2, 4), "m": span(4, 9)},
    "59fd0235": {"n": span(3, 6)},
    "ed29c57f": digits(9),
    "1ee5e3e7": {"m": span(2, 5)},
    "c64b4187": {"n": span(20, 36)},
    "d8a8467a": {"k": span(1, 9), "r": span(2, 4), "c": span(2, 4)},
}


def with_one_more(name: str, values: dict[str, str]) -> dict[str, str]:
    """The values, with the 5 of "Both Diagonals", which is its size and 1."""
    return {**values, "m": str(int(values["n"]) + 1)} if name == "59fd0235" else values


def whole(name: str) -> bool:
    return prod(map(len, RANGES[name].values())) <= EVERY


def settings(name: str) -> Iterator[dict[str, str]]:
    """Every setting inside the ranges, or 1500 random ones when there are more than EVERY."""
    pools = RANGES[name]
    if whole(name):
        picks = product(*pools.values())
    else:
        rng = random.Random(name)
        picks = ([rng.choice(pool) for pool in pools.values()] for _ in range(1500))
    for picked in picks:
        yield with_one_more(name, dict(zip(pools, map(str, picked), strict=True)))


# --- the second method's run, watched ----------------------------------------------------------------------


class Open(Exception):
    """The numbers of the draw make the program leave the rules, or work too long."""


class Watch(ast.NodeTransformer):
    """Python that reports every number, operation, position, pass and call to a `Watcher`."""

    loops = 0

    def report(self, name: str, *arguments: ast.expr) -> ast.Call:
        return ast.Call(ast.Name(name, ast.Load()), list(arguments), [])

    def visit_Constant(self, node):
        return self.report("_number", node)

    def visit_BinOp(self, node):
        self.generic_visit(node)
        return self.report("_work_out", ast.Constant(type(node.op).__name__), node.left, node.right)

    def visit_Subscript(self, node):
        self.generic_visit(node)
        items = ast.parse(ast.unparse(node.value), mode="eval").body
        node.slice = self.report("_position", items, node.slice)
        return node

    def loop(self, node):
        number, self.loops = self.loops, self.loops + 1
        self.generic_visit(node)
        node.body.insert(0, ast.Expr(self.report("_one_pass", ast.Constant(number))))
        return node

    visit_For = visit_While = loop

    def visit_FunctionDef(self, node):
        self.generic_visit(node)
        node.decorator_list = [ast.Name("_counted", ast.Load())]
        return node


class Watcher:
    """The names that a watched program uses. `reading` is a misreading: "end" (`TO` stops before
    its end, `range` includes it) or "chop" (toward zero in place of the floor)."""

    def __init__(self, given: list[str], reading: str):
        self.given, self.round = given, trunc if reading == "chop" else floor
        self.passes, self.calls, self.depth, self.answer = Counter(), 0, 0, None
        upto, before = lambda a, b, s=1: range(a, b + (1 if s > 0 else -1), s), range
        if reading == "end":
            upto, before = before, upto
        self.names = {
            "_number": self.number, "_work_out": self.work_out, "_position": self.position,
            "_one_pass": self.one_pass, "_counted": self.counted, "range": before,
            "including": upto, "floor": self.round, "print": self.show,
            "input": lambda: self.given.pop(0), "int": lambda text: self.number(int(text))}

    def number(self, value):
        if abs(value) > 99_999:
            raise Open("a big value")
        return value

    def work_out(self, sign, a, b):
        if sign == "Mod" and min(a, b) < 0:
            raise Open("% with a number below 0")
        return self.number({
            "Add": lambda: a + b, "Sub": lambda: a - b, "Mult": lambda: a * b, "Mod": lambda: a % b,
            "Div": lambda: Fraction(a) / b, "FloorDiv": lambda: self.round(Fraction(a) / b)}[sign]())

    def position(self, items, at):
        if isinstance(items, list) and at < 0:
            raise Open("a position below 0")
        return at

    def one_pass(self, number):
        self.passes[number] += 1
        if self.passes.total() > 400:
            raise Open("too many passes")

    def counted(self, function):
        def call(*arguments):
            self.calls, self.depth = self.calls + 1, self.depth + 1
            if self.calls > 50 or self.depth > 20:
                raise Open("too many calls")
            value = function(*arguments)
            self.depth -= 1
            return value
        return call

    def show(self, *values):
        self.answer = " ".join(map(str, values))


@cache
def run_of(statement: str, reading: str = "") -> SimpleNamespace | None:
    """The answer and the passes of each loop, or None when the run is not clean."""
    program, given = second.program_and_input(statement)
    tree = Watch().visit(ast.parse(program.removeprefix(second.PRELUDE)))
    watcher = Watcher(given.splitlines(), reading)
    try:
        exec(compile(ast.fix_missing_locations(tree), "<statement>", "exec"), watcher.names)  # noqa: S102
    except (Open, NameError, LookupError, ZeroDivisionError, ValueError):
        return None
    return SimpleNamespace(answer=watcher.answer, passes=watcher.passes)


# --- the answers ------------------------------------------------------------------------------------------


def test_33_items_are_registered_and_every_unit_is_complete(made):
    assert set(made) == set(RANGES) == set(STATEMENTS) and len(ENTRIES) == 33
    for unit, spec in SPECS.items():
        registered = [name for name in spec.entries if name in ENTRIES]
        assert spec.complete and len(registered) == {"unit-02": 1}.get(unit, 16)
        assert unit == "unit-02" or registered == list(spec.entries)
    assert Counter(entry.params["language"] for entry in ENTRIES.values()) == {
        "wdtpd": 22, "python": 11}
    assert {name: entry.count for name, entry in ENTRIES.items() if entry.count != 10} == {
        "cce0ac2b": 5, "7d665dc6": 6, "5290304a": 7, "c50d8794": 8, "59fd0235": 4, "1ee5e3e7": 4}


def test_the_second_method_gives_every_shipped_answer(made):
    asked = {STATEMENTS[name]: canonical_text(item, "answer") for name, item in AUTHORED.items()}
    for name, item in made.items():
        assert len(item.variants) == ENTRIES[name].count - 1 and 1 <= len(item.boundaries) <= 3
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
    assert len(judged) == DRAWS or (whole(name) and len(judged) == len(versions(name)))
    statements = [statement_with(name, values) for values in judged.values()]
    answers = [wdtpd.output.answer(values, entry.params) for values in judged.values()]
    assert answers == second.solve_all(statements)


# --- the statements -------------------------------------------------------------------------------------------

BY_HAND = "Work it out by hand first"
EXACTLY = "write the output exactly as it appears."
INTROS = {"044994d3": "Remember: ACSL's `int(x)` is the greatest integer less than or equal to `x`.\n\n",
          "7c9c0e85": "This array starts at position `0`.\n\n"}
GIVEN = {"9b7f57ab": "{n}", "7d665dc6": "{n}", "5435da91": "n = {n}", "b65b7a35": "n = {n}",
         "5290304a": "n = {n}", "d58a828d": "n = {n}",
         "8825c521": " ".join(f"{{a{at}}}" for at in span(1, 10))}


def filled(name: str, values: dict[str, str]) -> str:
    """The whole statement, from the program in `params` and the question as this file knows it."""
    params, given = ENTRIES[name].params, GIVEN.get(name)
    program = params["program"].rstrip("\n")
    if params["language"] == "python":
        text = f"```python\n{program}\n```\n\n"
        shown = f"**Input**\n\n```text\n{given}\n```"
        question = f"What **exactly** does the program print? {BY_HAND}; {EXACTLY}"
    else:
        text = f"{INTROS.get(name, '')}```text\n{program}\n```\n\n"
        shown = f"**Input.** `{given}`"
        question = ("What **exactly** is output? Trace it by hand, using ACSL's rules; " + EXACTLY)
    if name == "e07cc1a2":
        text += f"What **exactly** does the program print? {BY_HAND}."
    else:
        text += f"{shown if given else '**Input.** None: the program reads no input.'}\n\n{question}"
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
])
def test_one_corrupted_place_is_not_the_template(wdtpd, name, old, new):
    source, entry = STATEMENTS[name], ENTRIES[name]
    assert source.count(old) == 1
    assert wdtpd.output.check_params(entry.example, entry.params, source) == []
    assert wdtpd.output.check_params(entry.example, entry.params, source.replace(old, new)) != []


@by_item()
def test_a_pattern_allows_the_range_and_nothing_else(name):
    """5435da91's allows multiples of 11 too: `in_range` refuses them."""
    pools = {slot: set(map(str, pool)) for slot, pool in RANGES[name].items()}
    if name == "59fd0235":
        pools["m"] = set("4567")
    if name == "5435da91":
        pools["n"] |= {"11", "22", "33", "44"}
    texts = [*map(str, range(-99, 1000 if name not in ("9b7f57ab", "e07cc1a2") else 100_100)),
             "", "05", "-0", "1.5", "x", "1 "]
    for binding in ENTRIES[name].bind:
        allowed = {text for text in texts if re.fullmatch(binding.pattern, text)}
        assert allowed == pools[binding.name], binding.name


# --- the rules --------------------------------------------------------------------------------------------
#
# RULES holds a second definition of every registered invariant, `rule(slot, run, statement, name)`,
# where `slot` has the numbers of the draw. `in_range` and `runs_cleanly` are in `refusals`; the
# others judge a clean run only.

RULES: dict[str, Callable] = {}


def rule(function):
    RULES[function.__name__] = function
    return function


def reads_otherwise(statement: str, run, misread: str, reading: str = "") -> bool:
    """Does the statement read as `misread`, or with a `reading` of `Watcher`, print something else,
    or never come to an end?"""
    assert misread != statement or reading
    other = run_of(misread, reading)
    return other is None or other.answer != run.answer


def array(slot: dict[str, int]) -> list[int]:
    """The numbers of an array or an input."""
    return [number for name, number in slot.items() if name.startswith("a")]


def inner(slot: dict[str, int]) -> range:
    """The counter's values in "Odd Digit Sums"."""
    return range(slot["a"], slot["b"] - 1, -slot["s"])


@rule
def end_is_hit(slot, _run, _statement, _name):
    return slot["b"] in range(slot["a"], slot["b"] + 1, 3)


@rule
def end_matters(_slot, run, statement, _name):
    return reads_otherwise(statement, run, statement, "end")


@rule
def floor_matters(_slot, run, statement, _name):
    return reads_otherwise(statement, run, statement, "chop")


@rule
def ties_matter(_slot, run, statement, _name):
    """`>=` read as `>`, and `<=` as `<`."""
    return reads_otherwise(statement, run, re.sub(" ([<>])= ", r" \1 ", statement))


@rule
def equals_matter(_slot, run, statement, _name):
    """`>` read as `>=`, and `<` as `<=`."""
    return reads_otherwise(statement, run, re.sub(" ([<>]) ", r" \1= ", statement))


@rule
def direction_matters(slot, run, statement, _name):
    """The first loop, from a number down to a smaller one, as if it had `STEP -1`."""
    line = f"FOR k = {slot['a']} TO {slot['b']}"
    downward = statement.replace(line, f"{line} STEP -1")
    return slot["a"] > slot["b"] and reads_otherwise(statement, run, downward)


@rule
def counts_some_passes(slot, _run, _statement, name):
    """Both branches run; in "Odd Digit Sums" some sums are odd and some are even."""
    if name == "d8eacfd1":
        kinds = {k % 3 == 0 for k in range(slot["a"], slot["b"], slot["s"])}
    else:
        kinds = {sum(map(int, str(k))) % 2 for k in inner(slot)}
    return len(kinds) == 2


@rule
def passes_within(_slot, run, _statement, name):
    limits = {"fa934184": [(3, 5)], "afe7eb96": [(0, 0), (2, 6)], "044994d3": [(3, 6)],
              "a6114ad2": [(4, 6)], "63d63e74": [(4, 7)]}[name]
    return all(low <= run.passes[loop] <= high for loop, (low, high) in enumerate(limits))


@rule
def one_inner_zero(slot, _run, _statement, _name):
    return re.fullmatch("[1-9]+0[1-9]+", str(slot["n"])) is not None


@rule
def odd_and_even(slot, _run, _statement, _name):
    """An even digit besides the 0."""
    return {int(digit) % 2 for digit in str(slot["n"]) if digit != "0"} == {0, 1}


@rule
def digits_differ(slot, _run, _statement, _name):
    return re.search(r"(.).*\1", str(slot["n"])) is None


@rule
def best_not_last(slot, _run, _statement, _name):
    remainders = [slot["n"] * k % 11 for k in span(1, 8)]
    return max(remainders) in remainders[:-1]


@rule
def negative_before_abs(slot, _run, _statement, _name):
    """In pass `k` the number is a + (k - 1) - 2k."""
    return any(slot["a"] - k - 1 < 0 for k in span(1, slot["b"]))


@rule
def equals_position(slot, _run, _statement, _name):
    return any(map(int.__eq__, array(slot), range(7)))


@rule
def different(slot, _run, _statement, name):
    """In "The Snake Grid" the row and the column."""
    numbers = [slot["r"], slot["c"]] if name == "d8a8467a" else array(slot)
    return len(set(numbers)) == len(numbers)


@rule
def swaps_within(_slot, run, _statement, _name):
    """The number of swaps is printed last."""
    return 2 <= int(run.answer.split()[-1]) <= 4


@rule
def sorting_matters(slot, run, _statement, _name):
    in_order = sorted(array(slot))
    return [in_order[0], in_order[2], in_order[5]] != list(map(int, run.answer.split()[:3]))


@rule
def old_values_matter(slot, run, _statement, name):
    """The answer when every new box is worked out from the boxes as they were."""
    a = array(slot)
    if name == "c50d8794":
        return run.answer != str(sum([a[0], *a[:-1]]))
    b = [a[0], *map(int.__add__, a[1:], a[:-1])]
    return run.answer != f"{b[2]} {b[4]} {b[4] - b[1]}"


@rule
def enough_values(slot, _run, _statement, _name):
    return len(set(array(slot))) >= 4


@rule
def last_two_differ(slot, _run, _statement, _name):
    """Another number stands more often than the 4."""
    counts = Counter(array(slot))
    return max(counts.values()) > counts[4]


@rule
def one_heaviest_row(slot, _run, _statement, _name):
    first, *others = [sum((r + slot["f"] * c) % slot["m"] for c in range(4)) for r in range(4)]
    return first < max(others) and others.count(max(others)) == 1


@rule
def one_more(slot, _run, _statement, _name):
    return slot["m"] - slot["n"] == 1


PLANNED = dict.fromkeys(ENTRIES, frozenset()) | {  # besides the two rules that every item has
    "e07cc1a2": {"digits_differ"},
    "c9aeac8c": {"end_is_hit", "end_matters"},
    "d8eacfd1": {"counts_some_passes"},
    "fa934184": {"passes_within"},
    "afe7eb96": {"passes_within", "direction_matters"},
    "9b7f57ab": {"one_inner_zero", "odd_and_even"},
    "5435da91": {"best_not_last"},
    "d3796d53": {"negative_before_abs", "end_matters"},
    "1c8d4cef": {"floor_matters"},
    "044994d3": {"floor_matters", "passes_within"},
    "e7c1fdf0": {"ties_matter"},
    "a6114ad2": {"passes_within"},
    "63d63e74": {"passes_within", "counts_some_passes"},
    "c91c1886": {"equals_position"},
    "b7d59c39": {"different"},
    "7c9c0e85": {"ties_matter"},
    "b59b6dc0": {"swaps_within", "sorting_matters"},
    "9d9b8421": {"different"},
    "c50d8794": {"different", "old_values_matter"},
    "8825c521": {"enough_values", "last_two_differ"},
    "dd73c17e": {"old_values_matter"},
    "8e33229f": {"different"},
    "1e554a86": {"one_heaviest_row"},
    "59fd0235": {"one_more"},
    "ed29c57f": {"different"},
    "d8a8467a": {"different"},
}
OFTEN = {  # what two draws of three aim for, and the authored question need not pass
    **dict.fromkeys(("d8eacfd1", "fa934184"), "end_matters"),
    **dict.fromkeys(("afe7eb96", "044994d3", "a6114ad2", "7c9c0e85", "b59b6dc0"), "equals_matter"),
    "b65b7a35": "ties_matter",
}


def refusals(name: str, values: dict[str, str]) -> set[str]:
    """The item's rules that refuse the values; `runs_cleanly` alone when the run is not clean."""
    statement = statement_with(name, values)
    run = run_of(statement)
    if run is None:
        return {"runs_cleanly"}
    slot = {key: int(value) for key, value in values.items()}
    found = {rule for rule in PLANNED[name] if not RULES[rule](slot, run, statement, name)}
    inside = all(slot[key] in pool for key, pool in RANGES[name].items())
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
    assert set(entry.invariants) == {"runs_cleanly", "in_range"} | PLANNED[name]
    assert entry.params["rules"] == list(entry.invariants)
    assert entry.params.get("often") == ([OFTEN[name]] if name in OFTEN else None)


def test_every_rule_has_a_second_definition(wdtpd):
    assert set().union(*PLANNED.values(), OFTEN.values()) == set(RULES)
    assert set(RULES) == set(wdtpd.RULES) - {"runs_cleanly", "in_range"}


def outside(name: str) -> Iterator[dict[str, str]]:
    """Settings with some numbers just out of range, tiny or huge. `STEP 0` as written is a defect,
    so no step is 0."""
    if name == "dd73c17e":  # the only way to the same three sums
        yield {"a1": "0", "a2": "0", "a3": "0", "a4": "4", "a5": "3"}
    rng = random.Random(name)
    pools = RANGES[name]
    odd = [0, 1, 2, 3, 7, 11, 16, 25, 52, 130, 401, 9999]
    for _ in range(300):
        values = {slot: rng.choice(pool) for slot, pool in pools.items()}
        for slot in rng.sample(sorted(pools), rng.randint(1, len(pools))):
            values[slot] = rng.choice(odd[slot == "s":] if rng.random() < 0.5 else pools[slot])
        values = with_one_more(name, {slot: str(number) for slot, number in values.items()})
        if name == "59fd0235" and rng.random() < 0.5:
            values["m"] = str(rng.randint(3, 9))
        yield values


@by_item()
def test_every_rule_refuses_and_means_what_it_says(wdtpd, name):
    """Each rule agrees with its second definition on values inside and outside the ranges, and
    refuses some of them. All are false on a run that is not clean, and on a text that is no number."""
    entry = ENTRIES[name]
    inside = [values for values, _refused in judged_settings(name)]
    tried = random.Random(name).sample(inside, min(300, len(inside)))
    refused = {"runs_cleanly"}  # by the texts below, and by FAULTS
    for values in [entry.example, *tried, *outside(name)]:
        expected = refusals(name, values)
        found = {rule for rule in entry.invariants if not wdtpd.RULES[rule](values, entry.params)}
        assert found == (set(entry.invariants) if "runs_cleanly" in expected else expected), values
        refused |= expected
    assert refused == set(entry.invariants)
    for text in ("", "-3", "03", "2.5", "x", "3 4"):
        values = {**entry.example, min(entry.example): text}
        assert not any(wdtpd.RULES[rule](values, entry.params) for rule in entry.invariants), text


CANNOT_REFUSE = {  # inside an item's ranges, besides `in_range` and `runs_cleanly`
    "d8eacfd1": {"counts_some_passes"},  # the step is no multiple of 3
    "afe7eb96": {"direction_matters"},  # the first loop always starts above its end
    "dd73c17e": {"old_values_matter"},  # the first sum has `A(1)` in it, at least 1
    "59fd0235": {"one_more"},  # the slot follows from the size
}


def is_telling(name: str, values: dict[str, str]) -> bool:
    """The item's "often" rule, by its second definition."""
    statement = statement_with(name, values)
    run = run_of(statement)
    slot = {key: int(value) for key, value in values.items()}
    return run is not None and RULES[OFTEN[name]](slot, run, statement, name)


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
        {"in_range", "runs_cleanly"} | CANNOT_REFUSE.get(name, set()))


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


def statement_of(program: str, given: str = "") -> str:
    if "print(" in program:
        shown = f"\n\n**Input**\n\n```text\n{given}\n```" if given else ""
        return f"```python\n{program}\n```{shown}"
    return f"```text\n{program}\n```" + (f"\n\n**Input.** `{given}`" if given else "")


JUDGED = {"ranges": {}, "passes": [[0, 9999]], "one_more": {}, "all_different": [],
          "swaps": [0, 9999], "least_values": 0}  # what the rules may read


def params_of(program: str, given: str = "") -> dict:
    language = "python" if "print(" in program else "wdtpd"
    return {**JUDGED, "program": program, "language": language, "input": given}


def both(wdtpd, program: str, given: str = "") -> str:
    """The answer of the interpreter and of the second method, which must be one."""
    answer = wdtpd.output.answer({}, params_of(program, given))
    statement = statement_of(program, given)
    assert second.solve(statement) == run_of(statement).answer == answer
    return answer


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
    clean, broken = (case if isinstance(case, tuple) else (case, "") for case in FAULTS[fault])
    assert both(wdtpd, *clean) and wdtpd.RULES["runs_cleanly"]({}, params_of(*clean)) is True
    params = params_of(*broken)
    assert [name for name, holds in wdtpd.RULES.items() if holds({}, params)] == []
    assert wdtpd.output.answer({}, params) is None
    assert run_of(statement_of(*broken)) is None  # this file's `run_of` agrees


def acsl(*lines: str) -> str:
    return "\n".join(["x = 5", *lines, "OUTPUT x"])


def python(*lines: str) -> str:
    return "\n".join(["x = 5", "A = [1, 2]", *lines, "print(x)"])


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
    "", "x = 5", acsl("OUTPUT x"), acsl("x = 2 ^ 3"), acsl("x = !x"), acsl("x = -3"), acsl("x = 1.5"),
    acsl("x = 05"), acsl("x = 1+2"), acsl("x = x / 2"), acsl("x = int(x / 2 % 2)"), acsl("x = sqrt(x)"),
    acsl("x = (x"), acsl("x = x)"), acsl("x = y z"), acsl("X = 3"), acsl("nA = 3"), acsl("A(1, 2, 3) = 1"),
    acsl("A(1) = 1", "A(1, 2) = 1"), acsl("int = 3"), acsl("  x = 3"), acsl(""), acsl("PRINT x"),
    acsl("IF x != 3 THEN", "   x = 1", "END IF"), acsl("IF x THEN", "   x = 1", "END IF"),
    acsl("IF x > 1 && x < 9 THEN", "   x = 1", "END IF"), acsl("IF 1 < x < 9 THEN", "   x = 1", "END IF"),
    acsl("IF x > 1 THEN", "   x = 1", "ELSE IF x > 0 THEN", "   x = 2", "END IF"),
    acsl("IF x > 1 THEN", "END IF"), acsl("IF x > 1 THEN", "   x = 1"),
    acsl("IF x > 1 THEN", "  x = 1", "END IF"),
    acsl("WHILE x > 1", "   x = 1", "END IF"), acsl("END WHILE"), acsl("NEXT k"),
    acsl("FOR k = 1 TO 3", "   x = k", "NEXT j"), acsl("FOR k = 3 DOWNTO 1", "   x = k", "NEXT k"),
    "A(1) = 4, A(3) = 5\nOUTPUT A(1)", "A(2) = 4, A(3) = 5\nOUTPUT A(2)", "A(1) = 4, B(2) = 5\nOUTPUT A(1)",
    'OUTPUT "x"', "OUTPUT",
    # Python outside the allow-list.
    "print()", python("x = 1.5"), python("x = 1e3"), python("x = 3j"),
    python("x = 0x10"), python("x = 1_000"),
    python("x = True"), python("x = None"), python("x = 'a'"), python("x = -3"), python("x = 6 / 2"),
    python("x = 2 ** 3"), python("x = 1  # one"), python("x = 1; y = 2"),
    python("x += 1"), python("x = y = 1"),
    python("x, y = 1, 2"), python("x = A[0:1]"), python("x = A[-1]"), python("x = sum(A)"),
    python("x = max(1, 2)"), python("x = 1 if x > 2 else 3"),
    python("x = [k for k in A]"), python("A.sort()"),
    python("A.append(1, 2)"), python("if x:", "    x = 1"), python("if 1 < x < 9:", "    x = 1"),
    python("if x != 3:", "    x = 1"), python("if x > 1 and x < 9:", "    x = 1"),
    python("if x > 1:", "    x = 1", "elif x > 0:", "    x = 2"), python("if x > 1:", "    pass"),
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
    generator, checker = ROOT / "acsl/variants/wdtpd.py", Path(second.__file__)
    assert imported(checker) and imported(checker) <= sys.stdlib_module_names
    assert imported(generator) <= sys.stdlib_module_names - {"random", "secrets"} | {"expressions"}
    for path in (generator, checker):
        assert not re.search(r"trace\d|assets|second_method", path.read_text(encoding="utf-8")), path
    traces = [path for unit in UNITS for path in unit.glob("assets/trace*.py")]
    assert len(traces) == 33 and set().union(*map(imported, traces)) <= {"math"}


def test_the_independence_scan_covers_the_interpreter(tmp_path):
    shutil.copy(ROOT / "books.yaml", tmp_path)
    shutil.copytree(ROOT / "acsl/variants", tmp_path / "acsl/variants")
    assert generator_findings(tmp_path, "acsl") == []
    with (tmp_path / "acsl/variants/wdtpd.py").open("a", encoding="utf-8") as file:
        file.write("\nimport trace1\n")
    found, = generator_findings(tmp_path, "acsl")
    assert found.startswith("FAIL: acsl/variants/wdtpd.py: imports trace1")
