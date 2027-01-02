"""The 71 pseudocode and Python items of ACSL Units 00, 02, 03, 06, 10 and 14, for the tests
`test_variants_acsl_wdtpd.py` and `test_variants_acsl_wdtpd_texts.py` (plans sav-007 to sav-009
Part 3).

Here are the items' ranges and rules, defined a second time from the plans' tables, and `run_of`: the
second method's run of a statement, watched for what the interpreter calls a fault.
"""

import ast
import random
import re
import sys
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from fractions import Fraction
from functools import cache
from importlib import import_module
from itertools import product
from math import floor, isqrt, prod, trunc
from pathlib import Path
from types import SimpleNamespace

import acsl_second_method_wdtpd as second

from tools.variants.build import book_variants, short_answers
from tools.variants.markdown import bind_slots
from tools.variants.spec import load_spec

ROOT = Path(__file__).resolve().parents[2]
UNITS = [ROOT / "acsl/units" / unit for unit in (
    "unit-00-acsl-foundations", "unit-02-recursive-functions", "unit-06-wdtpd-looping",
    "unit-10-wdtpd-arrays", "unit-03-wdtpd-branching", "unit-14-wdtpd-strings")]
SPECS = {unit.name[:7]: load_spec(unit / "variants.yaml")[0] for unit in UNITS}
ENTRIES = {name: entry for spec in SPECS.values() for name, entry in spec.entries.items()
           if entry.generator == "wdtpd.output"}
AUTHORED = {name: item for unit in UNITS for name, item in short_answers(ROOT, "acsl", unit)[0].items()
            if name in ENTRIES}
STATEMENTS = {name: item.statement_md for name, item in AUTHORED.items()}
SLOTS = {name: bind_slots(STATEMENTS[name], entry.bind)[0] for name, entry in ENTRIES.items()}
DRAWS = 200  # of each item
EVERY = 2500  # a space up to this size is tried whole


@cache
def made_items() -> dict:
    """Item id -> the item's variants and boundary fixtures."""
    found = {}
    for unit in UNITS:
        variants, findings = book_variants(ROOT, "acsl", unit.name)
        assert findings == []
        found |= {key.rsplit("/", 1)[-1]: item for key, item in variants.items()}
    return {name: found[name] for name in ENTRIES}


@contextmanager
def generator():
    """The generator module, imported as the confined child does."""
    path = str(ROOT / "acsl/variants")
    sys.path.insert(0, path)
    try:
        yield import_module("wdtpd")
    finally:
        sys.path.remove(path)
        for name in ("expressions", "wdtpd", "wdtpd_reading", "wdtpd_running"):
            sys.modules.pop(name, None)


def statement_with(name: str, values: dict[str, str]) -> str:
    """The item's statement with `values` in its slots."""
    out, at = "", 0
    for slot in SLOTS[name]:
        out += STATEMENTS[name][at:slot.start] + values[slot.name]
        at = slot.end
    return out + STATEMENTS[name][at:]


def signed(name: str, slot: str) -> bool:
    """May the slot hold a number below 0? It is the whole right side of an assignment to a name, or
    a number of a pseudocode input."""
    text = STATEMENTS[name]
    return all(re.search(r"(?:^ *|`)[a-z]\w* = $", text[:place.start], re.MULTILINE)
               and text[place.end] in "`\n" for place in SLOTS[name] if place.name == slot)


# --- the ranges of the plans' tables --------------------------------------------------------------------


def span(low: int, high: int) -> list[int]:
    return list(range(low, high + 1))


def digits(count: int, high: int = 9) -> dict[str, list[int]]:
    """The slots `a1`, `a2`, ... of an array or an input."""
    return {f"a{at}": span(1, high) for at in span(1, count)}


class Strings:
    """The strings that are put together by rule: a size, capital letters without `Q`, `X` and `Z`,
    and no piece that reads badly. As a sequence, for a random choice, it has a million of them."""

    def __init__(self, sizes: list[int], letters: str = "ABCDEFGHIJKLMNOPRSTUVWY",
                 distinct: bool = False):
        self.sizes, self.letters, self.distinct = sizes, letters, distinct

    def __contains__(self, word: str) -> bool:
        return (len(word) in self.sizes and set(word) <= set(self.letters)
                and not re.search("ACAB|CACA|DMN", word)
                and not (self.distinct and re.search(r"(.).*\1", word)))

    def __len__(self) -> int:
        return 10 ** 6

    def __getitem__(self, number: int) -> str:
        """Letters without order, a mirrored word, or a block again and again."""
        rng = random.Random(number)
        size = rng.choice(self.sizes)
        letters = rng.sample(self.letters, size if self.distinct else rng.randint(2, 3))
        half = [rng.choice(letters) for _ in range(size)]
        word = "".join(letters if self.distinct else rng.choice([
            half, half[:size - size // 2] + half[:size // 2][::-1],
            (half[:rng.randint(2, size - 1)] * size)[:size]]))
        return word if word in self else self[number + 1]


def words(name: str, slot: str) -> list[str]:
    """The item's own list: `test_the_lists_of_words_keep_their_needs` judges it."""
    return ENTRIES[name].params["choices"][slot]


RANGES: dict[str, dict] = {
    # Unit 00
    "a19d52eb": {"a": span(10, 60), "b": span(3, 9)},
    "19293a7c": {"a": span(10, 99), "b": span(1, 20)},
    "cb202366": dict.fromkeys("abcd", span(1, 12)),
    "7919fee6": dict.fromkeys("abc", span(1, 12)),
    "97e2a653": dict.fromkeys("abcdef", span(1, 9)),
    # Units 02, 06 and 10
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
    # Unit 03
    "52d47c0a": {"s": span(60, 99)},
    "0c40ee09": {"x": [*span(-9, -1), *span(1, 12)], "y": [*span(-9, -1), *span(1, 12)]},
    "30181550": {"n": span(101, 999)},
    "b396abfe": {"a": span(20, 99), "b": span(4, 12)},
    "f16600e9": {"a": span(-3, 9), "b": span(-6, 9), "c": span(0, 9)},
    "27f14698": {"x": span(8, 24), "d": span(3, 9), "m": span(2, 5)},
    "a74edd6f": {"a": span(14, 30), "b": span(1, 4), "s": [3, 5]},
    "35c9216d": {"n": span(10000, 99999)},
    "0a2a8241": {"a": span(-60, -5), "b": [2, 4, 5, 8]},
    "56c02bd7": digits(6),
    "ccbad0f3": {f"a{at}": span(0, 9) for at in span(1, 12)},
    "db28ebbe": {"m": span(2, 9)},
    "d0ccc2d3": {"w": words("d0ccc2d3", "w")},
    "e640753c": {"u": words("e640753c", "u"), "v": words("e640753c", "v"), "a": span(3, 7)},
    "d6b8b0c8": {"a": span(1, 4), "b": span(20, 40), "s": span(2, 5), "c": span(1, 60)},
    "4bb2c8a5": {"s": words("4bb2c8a5", "s"), "p": span(1, 5), "q": span(1, 5)},
    "u03t01": {"m": span(10, 99), "n": [2, 4, 5, 8]},
    "u03t02": {"p": span(5, 30), "q": span(5, 30)},
    # Unit 14
    **{name: {"s": words(name, "s"), "m": span(2, 5), "n": span(2, 5), "a": span(1, 4)}
       for name in ("a54da589", "024cedca")},
    **{name: {"s": words(name, "s")} for name in (
        "a7c48e1b", "494f6d6e", "892676fa", "8724e18e", "6200941c")},
    "ac3b3788": {"u": words("ac3b3788", "u"), "v": words("ac3b3788", "v")},
    "80d8b772": {"s": words("80d8b772", "s"), "m": span(2, 4), "n": span(2, 4)},
    "c604a077": {"s": Strings(span(6, 11))},
    "b7462ec6": {"u": words("b7462ec6", "u"), "v": words("b7462ec6", "v")},
    "c8e717c9": {"s": Strings(span(6, 9), "ABC")},
    "a960a37a": {"s": Strings(span(7, 15))},
    "e9797ad7": {"s": Strings(span(5, 8))},
    "73827ea2": {"s": Strings([6, 8, 10], distinct=True)},
}
GAPS = {  # a slot that is larger than another one -> by how much
    "59fd0235": ("m", "n", [1]),  # the 5 of "Both Diagonals", which is its size and 1
    "e640753c": ("b", "a", [2]),
    "a54da589": ("b", "a", [2, 3]),
    "024cedca": ("b", "a", [2, 3]),
}


def with_gap(name: str, values: dict[str, str]) -> dict[str, str]:
    """The values, with the gap that a draw picked for a slot of GAPS added to the other slot."""
    if name not in GAPS:
        return values
    slot, other, _gaps = GAPS[name]
    return {**values, slot: str(int(values[other]) + int(values[slot]))}


def pools_of(name: str) -> dict:
    """What a draw picks from, for each slot."""
    return RANGES[name] | ({GAPS[name][0]: GAPS[name][2]} if name in GAPS else {})


def squares_total(slot: dict[str, int]) -> int:
    """The total of "Perfect Squares Only"."""
    return sum(n if isqrt(n) ** 2 == n else -isqrt(n) for n in range(slot["a"], slot["b"], slot["s"]))


def whole(name: str) -> bool:
    """Do `settings` hold every version? Of "Perfect Squares Only" they do."""
    return name == "d6b8b0c8" or prod(map(len, pools_of(name).values())) <= EVERY


def settings(name: str) -> Iterator[dict[str, str]]:
    """Every setting inside the ranges, or 1500 random ones when there are more than EVERY."""
    pools = pools_of(name)
    if name == "d6b8b0c8":  # the constants that make the root whole
        slots = (dict(zip("absc", picked, strict=True)) for picked in product(*pools.values()))
        picks = (slot.values() for slot in slots
                 if (last := squares_total(slot) + slot["c"]) >= 0 and isqrt(last) ** 2 == last)
    elif whole(name):
        picks = product(*pools.values())
    else:
        rng = random.Random(name)
        picks = ([rng.choice(pool) for pool in pools.values()] for _ in range(1500))
    for picked in picks:
        yield with_gap(name, dict(zip(pools, map(str, picked), strict=True)))


# --- the second method's run, watched ----------------------------------------------------------------------


class Open(Exception):
    """The numbers of the draw make the program leave the rules, or work too long."""


class Watch(ast.NodeTransformer):
    """Python that reports every number, text, operation, position, piece, pass and call to a
    `Watcher`."""

    loops = 0

    def report(self, name: str, *arguments: ast.expr) -> ast.Call:
        return ast.Call(ast.Name(name, ast.Load()), list(arguments), [])

    def visit_Constant(self, node):
        return self.report("_number", node)

    def visit_BinOp(self, node, sign=""):
        self.generic_visit(node)
        name = ast.Constant(sign or type(node.op).__name__)
        return self.report("_work_out", name, node.left, node.right)

    def visit_Compare(self, node):
        """A remainder that is compared at once with 0 may be that of a number below 0."""
        match node:
            case ast.Compare(ast.BinOp(op=ast.Mod()), [ast.Eq() | ast.NotEq()], [ast.Constant(0)]):
                node.left = self.visit_BinOp(node.left, "Divides")
                return node
        return self.generic_visit(node)

    def visit_Subscript(self, node):
        self.generic_visit(node)
        if isinstance(node.slice, ast.Slice):
            ends = (end or ast.Constant(None) for end in (node.slice.lower, node.slice.upper))
            return self.report("_piece", node.value, *ends)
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
    """The names that a watched program uses: those of the second method's PRELUDE, and in their
    place some that look for faults. `reading` is a misreading: "end" (`TO` stops before its end,
    `range` includes it), "chop" (toward zero in place of the floor), "tail" or "middle" (`S[n:]` or
    `S[a:b]` by the rule of the other language)."""

    def __init__(self, given: list[str], reading: str):
        self.given, self.reading = given, reading
        self.round = trunc if reading == "chop" else floor
        self.passes, self.calls, self.depth, self.answer = Counter(), 0, 0, None
        upto, before = self.upto, self.before
        if reading == "end":
            upto, before = before, upto
        self.names = {}
        exec(second.PRELUDE, self.names)  # noqa: S102
        self.text = self.names["Text"]
        self.names |= {
            "_number": self.number, "_work_out": self.work_out, "_position": self.position,
            "_piece": self.piece, "_one_pass": self.one_pass, "_counted": self.counted,
            "range": before, "including": upto, "floor": self.round, "print": self.show,
            "written": lambda value: value, "input": lambda: self.given.pop(0),
            "int": lambda text: self.number(int(text))}

    def whole(self, *numbers):
        if not all(isinstance(number, int) for number in numbers):
            raise Open("a fraction for a whole number")

    def upto(self, start, end, step=1):
        self.whole(start, end, step)
        return range(start, end + (1 if step > 0 else -1), step)

    def before(self, *bounds):
        self.whole(*bounds)
        return range(*bounds)

    def number(self, value):
        """The value, a number or a text."""
        if len(value) > 30 if isinstance(value, str) else abs(value) > 99_999:
            raise Open("a big value or a long text")
        return value

    def work_out(self, sign, a, b):
        if sign == "Mod" and min(a, b) < 0:
            raise Open("% with a number below 0")
        if sign == "Divides" and b < 0:
            raise Open("a divisor below 0")
        if sign in ("Mod", "Pow", "Divides"):
            self.whole(a, b)
        return self.number({
            "Add": lambda: a + b, "Sub": lambda: a - b, "Mult": lambda: a * b, "Mod": lambda: a % b,
            "Divides": lambda: a % b, "Pow": lambda: a ** b,
            "Div": lambda: Fraction(a) / b, "FloorDiv": lambda: self.round(Fraction(a) / b)}[sign]())

    def position(self, items, at):
        self.whole(*(at if isinstance(at, tuple) else (at,)))
        if isinstance(items, (list, str)) and at < 0:
            raise Open("a position below 0")
        return at

    def piece(self, text, first, last):
        """The piece of a text; `Text` has the rules of the pseudocode."""
        self.whole(*(end for end in (first, last) if end is not None))
        kind = "tail" if last is None else "" if first is None else "middle"
        by_acsl = isinstance(text, self.text) != (kind == self.reading != "")
        if by_acsl and kind == "middle" and last < first:
            raise Open("a piece that ends before it starts")
        return type(text)((self.text if by_acsl else str)(text)[first:last])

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
        for value in values:
            if isinstance(value, Fraction) and (value.denominator == 1 or 1000 % value.denominator):
                raise Open("a quotient that is whole or has more than three decimals")
            if isinstance(value, float) and not value.is_integer():
                raise Open("a root that is not whole")
        line = " ".join(str(float(value) if isinstance(value, Fraction) else value) for value in values)
        if not line or line != " ".join(line.split()):
            raise Open("a line that is empty, or with spaces that cannot be seen")
        self.answer = line


@cache
def run_of(statement: str, reading: str = "") -> SimpleNamespace | None:
    """The answer and the passes of each loop, or None when the run is not clean."""
    program, given = second.program_and_input(statement)
    tree = Watch().visit(ast.parse(program.removeprefix(second.PRELUDE)))
    watcher = Watcher(given.splitlines(), reading)
    try:
        exec(compile(ast.fix_missing_locations(tree), "<statement>", "exec"), watcher.names)  # noqa: S102
    except (Open, AssertionError, NameError, LookupError, ZeroDivisionError, ValueError):
        return None
    if watcher.given:  # input is left over
        return None
    return SimpleNamespace(answer=watcher.answer, passes=watcher.passes)


# --- the rules --------------------------------------------------------------------------------------------
#
# RULES holds a second definition of every registered invariant, `rule(slot, run, statement, name)`,
# where `slot` has the numbers and words of the draw. `in_range` and `runs_cleanly` are in `refusals`; the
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


def without(statement: str, line: str, instead: str = "") -> str:
    assert statement.count(line) == 1
    return statement.replace(line, instead)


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
    """In "The Snake Grid" the row and the column, in "Tuple Trouble" all three."""
    numbers = ([slot["r"], slot["c"]] if name == "d8a8467a" else
               list(slot.values()) if name == "7919fee6" else array(slot))
    return len(set(numbers)) == len(numbers)


@rule
def swaps_within(_slot, run, _statement, _name):
    """The number of swaps is printed last."""
    return 2 <= int(run.answer.split()[-1]) <= 4


@rule
def sorting_matters(slot, run, _statement, name):
    """The three boxes that are printed, after a full sort."""
    in_order, printed = sorted(array(slot)), (1, 3, 5) if name == "56c02bd7" else (0, 2, 5)
    return [in_order[at] for at in printed] != list(map(int, run.answer.split()[:3]))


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


@rule
def apart(slot, _run, _statement, name):
    larger, other, gaps = GAPS[name]
    return slot[larger] - slot[other] in gaps


@rule
def stored_within(_slot, run, _statement, name):
    """Limits of numbers that are printed, by their place in the line."""
    limits = {"35c9216d": {1: (2, 3)}, "ac3b3788": {0: (3, 30)}, "c604a077": {0: (1, 4), 1: (1, 4)},
              "494f6d6e": {1: (1, 10)}, "c8e717c9": {0: (1, 4)}, "a960a37a": {0: (1, 7)},
              "97e2a653": {0: (1, 15)}}[name]
    return all(low <= int(run.answer.split()[at]) <= high for at, (low, high) in limits.items())


@rule
def truths_within(slot, _run, _statement, name):
    """The swaps of the one pass: each time a number is not the largest one so far. In "Trace the
    Sentinel Loop" the numbers that are added."""
    if name == "cb202366":
        return 1 <= sum(slot[letter] > at for at, letter in enumerate("abcd")) <= 3
    a = array(slot)
    return 2 <= sum(a[at] < max(a[:at]) for at in range(1, 6)) <= 4


@rule
def counts_odd_and_even(slot, _run, _statement, _name):
    return {k % 2 for k in range(slot["a"], slot["b"] - 1, -slot["s"])} == {0, 1}


@rule
def counts_two_squares(slot, _run, _statement, _name):
    return len({1, 4, 9, 16, 25, 36} & set(range(slot["a"], slot["b"], slot["s"]))) >= 2


@rule
def last_above_zero(slot, _run, _statement, _name):
    return squares_total(slot) + slot["c"] > 0


@rule
def no_zero_digit(slot, _run, _statement, _name):
    return "0" not in str(slot["n"])


@rule
def bonus_lifts(slot, _run, _statement, _name):
    """The bonus is 5 from 80 on; the 10 from 70 on is never enough."""
    return 85 <= slot["s"] <= 89


@rule
def quotient_not_whole(slot, _run, _statement, _name):
    first, other = slot.values()
    return first % other != 0


@rule
def big_on_odd_square(slot, _run, _statement, _name):
    return any(a > 5 and (at // 4 + at % 4) % 2 for at, a in enumerate(array(slot)))


@rule
def else_if_matters(_slot, run, statement, _name):
    chain = without(statement, "END IF\nIF x < 10 THEN", "ELSE IF x < 10 THEN")
    return reads_otherwise(statement, run, chain)


@rule
def later_test_matters(slot, _run, _statement, _name):
    """More than one of the three tests is true."""
    p, q = slot["p"], slot["q"]
    return [p > q, p % 2 == 0, p + q > 20].count(True) > 1


@rule
def tail_matters(_slot, run, statement, _name):
    return reads_otherwise(statement, run, statement, "tail")


@rule
def middle_matters(_slot, run, statement, _name):
    """The other reading has an answer too, so the piece ends inside the text."""
    other = run_of(statement, "middle")
    return other is not None and other.answer != run.answer


@rule
def box_change_matters(_slot, run, statement, _name):
    return reads_otherwise(statement, run, without(statement, "      A(r, c) = v - 1\n"))


@rule
def enough_letters(_slot, run, _statement, _name):
    return len(set(run.answer)) >= 4


@rule
def swap_shows(slot, _run, _statement, _name):
    """The code has the first three letters in small and the last three in capitals."""
    word = slot["w"]
    return "a" in word[2:6] and "a" in word[:3].lower()


@rule
def both_letters(slot, _run, _statement, _name):
    return {"S", "I"} <= set(slot["u"] + slot["v"])


@rule
def stops_before_middle(_slot, run, _statement, _name):
    _steps, i, j = map(int, run.answer.split())
    return i < j


@rule
def pair_turned(slot, _run, _statement, _name):
    return any(one > other for one, other in zip(slot["s"][::2], slot["s"][1::2], strict=True))


@rule
def pair_kept(slot, _run, _statement, _name):
    return any(one <= other for one, other in zip(slot["s"][::2], slot["s"][1::2], strict=True))


@rule
def remainder_not_zero(slot, _run, _statement, _name):
    return slot["a"] not in range(0, slot["a"] + 1, slot["b"])


@rule
def printed_differ(_slot, run, _statement, _name):
    return re.search(r"(?<!\S)(\S+) (.* )?\1(?!\S)", run.answer) is None


@rule
def counts_two(_slot, run, statement, _name):
    """Keeping the first pair, not the last one, would show."""
    last = "last = (i + 1, j + 1)"
    first = f"last = last if count > 1 else {last[7:]}"
    return reads_otherwise(statement, run, without(statement, last, first))


PLANNED = dict.fromkeys(ENTRIES, frozenset()) | {  # besides the two rules that every item has
    "a19d52eb": {"remainder_not_zero", "printed_differ"},
    "cb202366": {"truths_within"},
    "7919fee6": {"different"},
    "97e2a653": {"stored_within"},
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
    "30181550": {"no_zero_digit"},
    "a74edd6f": {"counts_odd_and_even"},
    **dict.fromkeys(("35c9216d", "c604a077", "494f6d6e", "c8e717c9"), frozenset({"stored_within"})),
    **dict.fromkeys(("0a2a8241", "u03t01"), frozenset({"quotient_not_whole"})),
    "56c02bd7": {"different", "truths_within", "sorting_matters"},
    "ccbad0f3": {"big_on_odd_square"},
    "e640753c": {"apart"},
    "80d8b772": {"tail_matters"},
    "d6b8b0c8": {"counts_two_squares", "last_above_zero"},
    "4bb2c8a5": {"enough_letters"},
    **dict.fromkeys(("a54da589", "024cedca"),
                    frozenset({"apart", "tail_matters", "middle_matters"})),
    "ac3b3788": {"stored_within", "both_letters"},
    "a960a37a": {"stored_within", "stops_before_middle"},
    "6200941c": {"pair_turned"},
}
OFTEN = {  # what two draws of three aim for, and the authored question need not pass
    **dict.fromkeys(("d8eacfd1", "fa934184"), "end_matters"),
    "97e2a653": "counts_two",
    **dict.fromkeys(("cb202366", "afe7eb96", "044994d3", "a6114ad2", "7c9c0e85", "b59b6dc0"), "equals_matter"),
    "b65b7a35": "ties_matter",
    "52d47c0a": "bonus_lifts",
    "27f14698": "else_if_matters",
    "a74edd6f": "end_matters",
    "d0ccc2d3": "swap_shows",
    "4bb2c8a5": "box_change_matters",
    "u03t02": "later_test_matters",
    "494f6d6e": "equals_matter",
    "6200941c": "pair_kept",
}


NAMES = {"u": "HANNAH", "v": "ANNA"}  # in range in "Two-Letter Pieces", and never drawn


def worth(values: dict[str, str]) -> dict:
    """The numbers and the words of the slots."""
    return {name: int(value) if re.fullmatch(r"-?\d+", value) else value
            for name, value in values.items()}


def refusals(name: str, values: dict[str, str]) -> set[str]:
    """The item's rules that refuse the values; `runs_cleanly` alone when the run is not clean."""
    statement = statement_with(name, values)
    run = run_of(statement)
    if run is None:
        return {"runs_cleanly"}
    slot = worth(values)
    found = {rule for rule in PLANNED[name] if not RULES[rule](slot, run, statement, name)}
    names = NAMES if name == "b7462ec6" else {}
    inside = all(slot[key] in pool or slot[key] == names.get(key) for key, pool in RANGES[name].items())
    return found if inside else found | {"in_range"}


@cache
def judged_settings(name: str) -> list[tuple[dict[str, str], set[str]]]:
    return [(values, refusals(name, values)) for values in settings(name)]


def versions(name: str) -> list[dict[str, str]]:
    """Those of `settings` that keep the item's rules."""
    return [values for values, refused in judged_settings(name) if not refused]


def is_telling(name: str, values: dict[str, str]) -> bool:
    """The item's "often" rule, by its second definition."""
    statement = statement_with(name, values)
    run = run_of(statement)
    slot = worth(values)
    return run is not None and RULES[OFTEN[name]](slot, run, statement, name)


# --- single programs ------------------------------------------------------------------------------------------


def statement_of(program: str, given: str = "", array: str = "") -> str:
    """A statement with this program, its input and the array above it, a list such as `n = 1, m = 2`."""
    if "print(" in program:
        shown = f"\n\n**Input**\n\n```text\n{given}\n```" if given else ""
        return f"```python\n{program}\n```{shown}"
    spans, filled = (", ".join(f"`{part}`" for part in text.split(", ")) for text in (given, array))
    return ((f"The array holds\n{filled}.\n\n" if array else "") + f"```text\n{program}\n```"
            + (f"\n\n**Input.** {spans}" if given else ""))


JUDGED = {"ranges": {}, "passes": [[0, 9999]], "one_more": {}, "all_different": [],
          "swaps": [0, 9999], "least_values": 0, "apart": {}, "stored": {}, "truths": [0, 9999],
          "least_letters": 0}  # what the rules may read


def params_of(program: str, given: str = "", array: str = "") -> dict:
    language = "python" if "print(" in program else "wdtpd"
    params = {**JUDGED, "program": program, "language": language, "input": given}
    return {**params, "given": array} if array else params


def both(wdtpd, program: str, given: str = "", array: str = "") -> str:
    """The answer of the interpreter and of the second method, which must be one."""
    answer = wdtpd.output.answer({}, params_of(program, given, array))
    statement = statement_of(program, given, array)
    assert second.solve(statement) == run_of(statement).answer == answer
    return answer


def is_a_fault(wdtpd, clean: tuple, broken: tuple) -> bool:
    """The second program makes every rule false, and it has no answer; the first is clean."""
    assert both(wdtpd, *clean) and wdtpd.RULES["runs_cleanly"]({}, params_of(*clean)) is True
    params = params_of(*broken)
    assert [name for name, holds in wdtpd.RULES.items() if holds({}, params)] == []
    assert run_of(statement_of(*broken)) is None  # the watched run agrees
    return wdtpd.output.answer({}, params) is None


def acsl(*lines: str) -> str:
    return "\n".join(["x = 5", *lines, "OUTPUT x"])


def python(*lines: str) -> str:
    return "\n".join(["x = 5", "A = [1, 2]", *lines, "print(x)"])
