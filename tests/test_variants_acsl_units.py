"""The variants of ACSL Units 04, 09 and 12 against a second method (plan sav-002 Part 3).

`acsl_second_method.solve` works each question out from its statement alone. Here it judges every
shipped row and at least 200 more draws of each generator family, and the rules of
`variants.yaml` are judged by definitions written for these tests.
"""

import importlib
import random
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Callable
from itertools import combinations, permutations, product
from pathlib import Path

import acsl_second_method as second
import nbformat
import pytest

from tools.variants.build import book_variants, short_answers
from tools.variants.draw import Draw
from tools.variants.markdown import bind_slots
from tools.variants.spec import load_spec

ROOT = Path(__file__).resolve().parents[1]
UNITS = {path.name[:7]: path for path in sorted((ROOT / "acsl/units").iterdir())
         if path.name[:7] in ("unit-04", "unit-09", "unit-12")}
ENTRIES = {(unit, name): entry for unit, path in UNITS.items()
           for name, entry in load_spec(path / "variants.yaml")[0].entries.items()
           if entry.exempt is None}
FAMILY_SIZES = Counter(entry.generator for entry in ENTRIES.values())
DRAWS = 200  # of each family


@pytest.fixture(scope="module")
def made():
    """`(unit, item id)` -> the item's variants and boundary fixtures."""
    variants, findings = book_variants(ROOT, "acsl")
    assert findings == []
    items = {(key.split("/")[1][:7], key.rsplit("/", 1)[-1]): item
             for key, item in variants.items()}
    return {key: item for key, item in items.items() if key[0] in UNITS}


@pytest.fixture(scope="module")
def families():
    """Each registered generator family, imported as the confined child does."""
    path = str(ROOT / "acsl/variants")
    sys.path.insert(0, path)
    try:
        yield {name: getattr(importlib.import_module(name.split(".")[0]), name.split(".")[1])
               for name in FAMILY_SIZES}
    finally:
        sys.path.remove(path)
        for name in ("expressions", "structures", "graphs"):
            sys.modules.pop(name, None)


STATEMENTS = {(unit, name): item.statement_md for unit, path in UNITS.items()
              for name, item in short_answers(ROOT, "acsl", path)[0].items()}
SLOTS = {key: bind_slots(STATEMENTS[key], entry.bind)[0] for key, entry in ENTRIES.items()}


def statement_with(key: tuple[str, str], values: dict[str, str]) -> str:
    """The item's statement with `values` in its slots."""
    out, at = "", 0
    for slot in SLOTS[key]:
        out += STATEMENTS[key][at:slot.start] + values[slot.name]
        at = slot.end
    return out + STATEMENTS[key][at:]


def by_item(keys=ENTRIES):
    return pytest.mark.parametrize("key", keys, ids=" ".join)


# --- the answers -------------------------------------------------------------------------------------


def test_all_60_items_are_registered(made):
    assert Counter(unit for unit, _name in ENTRIES) == {"unit-04": 20, "unit-09": 17, "unit-12": 23}
    assert set(made) == set(ENTRIES)


@by_item()
def test_the_second_method_gives_every_shipped_answer(made, key):
    item = made[key]
    assert len(item.variants) == ENTRIES[key].count - 1 and 1 <= len(item.boundaries) <= 3
    for row in [*item.variants, *item.boundaries]:
        assert second.solve(row.statement_md) == row.answer, row.statement_md


@by_item()
def test_the_second_method_agrees_on_more_draws(families, key):
    """The draws of a family's items add up to at least 200, each one that keeps the item's rules."""
    entry = ENTRIES[key]
    family = families[entry.generator]
    wanted = -(-DRAWS // FAMILY_SIZES[entry.generator])
    judged = 0
    for seed in range(20 * wanted):
        values = family.sample(Draw(seed), entry.params)
        if not all(family.INVARIANTS[name](values, entry.params) for name in entry.invariants):
            continue
        statement = statement_with(key, values)
        assert family.answer(values, entry.params) == second.solve(statement), statement
        judged += 1
        if judged == wanted:
            return
    pytest.fail(f"only {judged} of {20 * wanted} draws keep the rules")


@by_item([key for key, entry in ENTRIES.items() if "words" in entry.params])
def test_the_second_method_agrees_on_random_words(families, key):
    """A list holds only some 15 words, so a tree and a heap are also built from random letters."""
    entry = ENTRIES[key]
    family = families[entry.generator]
    rng = random.Random(" ".join(key))
    judged = 0
    for _ in range(20000):
        word = "".join(rng.choices("ACEHLNRSTU", k=rng.randint(5, 12)))
        values = {"word": word, "letter": rng.choice(word)}
        values = {name: values[name] for name in entry.example}
        if all(family.INVARIANTS[name](values, entry.params)
               for name in entry.invariants if name != "word_in_list"):
            statement = statement_with(key, values)
            assert family.answer(values, entry.params) == second.solve(statement), statement
            judged += 1
            if judged == 60:
                return
    pytest.fail(f"only {judged} words keep the rules")


# --- the rules ---------------------------------------------------------------------------------------
#
# RULES holds a second definition of every registered invariant: `rule(statement, values, params)`.

RULES: dict[str, Callable] = {}
# Rules that say a graph can be read at all, in order. A rule is compared only when the ones of this
# list before it hold, and the rules about an expression's steps only when it has a value.
READABLE = ["well_formed", "distinct_edges", "options_formed", "cells_are_bits"]
STEP_RULES: set[str] = set()


def rule(function):
    RULES[function.__name__] = function
    return function


@rule
def in_range(_statement, values, params):
    return all(low <= int(values[name]) <= high for name, (low, high) in params["ranges"].items())


def steps(statement: str) -> list[tuple]:
    return second.expression_steps(*second.shown_expression(statement))


def step_values(statement: str) -> list:
    return [step[3] for step in steps(statement)]


def step_rule(function):
    STEP_RULES.add(function.__name__)
    return rule(function)


@rule
def defined(statement, _values, _params):
    """No division by 0, and no letter with two values. The generator also takes no power of a
    negative number, no `0 ↑ 0` and no exponent above 20, so a draw never asks for one."""
    given = re.findall(r"\b([A-Z]) = -?\d", statement)
    if len(set(given)) < len(given):
        return False
    try:
        found = steps(statement)
    except ZeroDivisionError:
        return False
    return all(left >= 0 and 0 <= right <= 20 and right.denominator == 1 and (left, right) != (0, 0)
               for operator, left, right, _value in found if operator == "↑")


@step_rule
def elementary_limits(statement, _values, _params):
    numbers = [int(token) for token in second.shown_expression(statement)[1] if token.isdigit()]
    return all(1 <= number <= 9 for number in numbers) and all(
        right in (1, 2) for operator, _left, right, _value in steps(statement) if operator in "/↑")


@step_rule
def small_values(statement, _values, _params):
    numbers = [int(token) for token in second.shown_expression(statement)[1] if token.isdigit()]
    return all(abs(value) <= 1000 for value in [*numbers, *step_values(statement)])


@step_rule
def no_negative(statement, _values, _params):
    return all(value >= 0 for value in step_values(statement))


@step_rule
def exact_divisions(statement, _values, _params):
    return all(value.denominator == 1 for value in step_values(statement))


@step_rule
def divisions_terminate(statement, _values, _params):
    return all(second.decimal_places(value) is not None for value in step_values(statement))


@step_rule
def short_decimals(statement, _values, _params):
    return all(second.decimal_places(value) in range(4) for value in step_values(statement))


@step_rule
def whole_answer(statement, _values, _params):
    return step_values(statement)[-1].denominator == 1


@step_rule
def answer_not_whole(statement, _values, _params):
    return step_values(statement)[-1].denominator != 1


@rule
def two_digit_operand(statement, _values, _params):
    return any(len(token) > 1 for token in second.shown_expression(statement)[1])


@rule
def order_matters(statement, _values, _params):
    """`a - b - c + d` against `a - (b - (c + d))`."""
    a, minus, b, minus_too, c, plus, d = second.shown_expression(statement)[1]
    assert (minus, minus_too, plus) == ("-", "-", "+")
    a, b, c, d = map(int, (a, b, c, d))
    return a - b - c + d != a - (b - (c + d))


@rule
def distinct_letters(statement, values, params):
    """Nor `I` or `O`, which read as 1 and 0."""
    shown = re.search("`([^`]+)`", statement)[1]
    drawn = [values[name] for name in params["letters"]]
    fixed = set(re.findall("[A-Z]", params["expression"]))
    assert set(drawn) <= set(shown)
    return len(set(drawn)) == len(drawn) and not set(drawn) & (fixed | {"I", "O"})


def pushed(statement: str) -> list:
    return second.run_commands(statement)[1]


@rule
def distinct_pushed(_statement, values, _params):
    return len(set(values.values())) == len(values)


@rule
def letters_are_not_names(statement, values, _params):
    return not set(values.values()) & set(re.findall(r"([A-Z]) = POP", statement))


@rule
def no_negative_pushed(statement, _values, _params):
    return min(pushed(statement)) >= 0


@rule
def below_100(statement, _values, _params):
    return max(pushed(statement)) < 100


@rule
def word_in_list(_statement, values, params):
    entries = [entry if isinstance(entry, list) else [entry] for entry in params["words"]]
    return [values[name] for name in ("word", "letter") if name in values] in entries


@rule
def letter_three_times(_statement, values, _params):
    return len(re.findall(values["letter"], values["word"])) == 3


def deleted(statement: str) -> str:
    return re.search(r"delete `([A-Z])`", statement)[1]


@rule
def deleted_once(statement, values, _params):
    return len(values["word"].split(deleted(statement))) == 2


@rule
def deleted_has_two_children(statement, values, _params):
    nodes = [node for _depth, node in second.places(second.word_tree(values["word"])) if node]
    return any(key[0] == deleted(statement) and left and right for key, left, right in nodes)


@rule
def answer_not_the_word(statement, values, _params):
    return second.solve(statement) != values["word"]


@rule
def some_swap(_statement, values, _params):
    return second.Heap(values["word"]).swaps > 0


@rule
def bottom_row_of_two(statement, _values, _params):
    return len(second.letter_heap(statement).bottom_row()) >= 2


@rule
def no_equal_children(statement, _values, _params):
    return not second.letter_heap(statement).tied


@rule
def distinct_numbers(statement, _values, _params):
    numbers = [int(n) for n in re.findall(r"`(\d+)`", statement.split(" are inserted")[0])]
    return len(set(numbers)) == len(numbers) and all(1 <= number <= 60 for number in numbers)


@rule
def well_formed(statement, values, params):
    """The drawn edges join two different vertices, and an undirected one is in order. The one
    fixed loop, `AA` of e-044, is no new one: drawing it again only repeats an edge."""
    graph = second.shown_graph(statement)
    drawn = [value[:2] for name, value in values.items() if name.startswith("e")]
    if "distinct_edges" not in params["rules"] and not distinct_edges(statement, values, params):
        return False  # the weighted item has the two rules in one
    return all(a in graph.vertices and b in graph.vertices and (graph.directed or a < b)
               and (a != b or a + b in params["edges"]) for a, b in drawn)


@rule
def distinct_edges(statement, _values, _params):
    graph = second.shown_graph(statement)
    ends = [(a, b) if graph.directed else frozenset((a, b)) for a, b, _weight in graph.edges]
    return len(set(ends)) == len(ends)


@rule
def list_of_1_to_8(statement, _values, _params):
    return second.solve(statement).count(",") < 8 and second.solve(statement) != ""


@rule
def sole_highest(statement, _values, _params):
    graph = second.shown_graph(statement)
    asked = re.search(r"degree of vertex `([A-Z])`", statement)[1]
    return all(graph.degree(vertex) < graph.degree(asked)
               for vertex in graph.vertices if vertex != asked)


@rule
def two_triangles(statement, _values, _params):
    """Two cycles, each written from 3 vertices in 2 directions, and both of them triangles."""
    cycles = second.shown_graph(statement).cycles()
    return len(cycles) == 12 and all(len(cycle) == 4 for cycle in cycles)


@rule
def cited_pair(statement, values, _params):
    first, other = values["c1"], values["c2"]
    listed = [cycle for cycle in second.shown_graph(statement).cycles() if cycle[0] == "C"]
    return first in listed and other == first[::-1] and first < other and len(first) == 4


@rule
def cells_are_bits(_statement, values, _params):
    return set(values.values()) <= {"0", "1"}


@rule
def no_loops(statement, _values, _params):
    return all(a != b for a, b, _weight in second.shown_graph(statement).edges)


@rule
def edge_count(statement, _values, params):
    low, high = params["edge_count"]
    return low <= len(second.shown_graph(statement).edges) <= high


@rule
def added_not_drawn(_statement, values, _params):
    return not {"AD", "DA"} & set(values.values())


@rule
def weights_in_range(statement, _values, params):
    low, high = params["edge_weights"]
    return all(low <= weight <= high for _a, _b, weight in second.shown_graph(statement).edges)


def routes(statement: str) -> list[tuple[int, int]]:
    return second.shown_graph(statement).routes("A", "F")


@rule
def end_reached(statement, _values, _params):
    return bool(routes(statement))


@rule
def cheapest_is_longer(statement, _values, _params):
    found = routes(statement)
    return bool(found) and min(found)[1] > min(edges for _weight, edges in found)


@rule
def options_formed(statement, _values, _params):
    return all(len(set(edges)) == len(edges) and all(a != b for a, b in edges)
               for edges in second.shown_options(statement).values())


@rule
def options_differ(statement, _values, _params):
    options = second.shown_options(statement).values()
    return len({frozenset(edges) for edges in options}) == len(options)


@rule
def two_correct(statement, _values, _params):
    return "," in second.solve(statement)


@rule
def connected(statement, _values, _params):
    return second.shown_graph(statement).pieces() == 1


@rule
def not_taught(_statement, values, params):
    return values["vertices"] not in map(str, params["taught"])


@rule
def fewer_edges(_statement, values, _params):
    return int(values["edges"]) < int(values["vertices"])


@rule
def two_trees(_statement, values, _params):
    return int(values["vertices"]) - int(values["edges"]) >= 2


@rule
def half_as_many_edges(_statement, values, _params):
    return 2 * int(values["edges"]) >= int(values["vertices"])


# What the fixed structure of an item makes impossible: these rules can refuse nothing there.
CANNOT_REFUSE = {
    # `3 4 + 2 *` and `- ↑ + 1 2 3 * 4 - 10 6` hold no division.
    ("unit-04", "e-002"): {"defined", "exact_divisions", "whole_answer"},
    ("unit-04", "e-022"): {"exact_divisions", "whole_answer"},
    # The divisor and the exponent are a fixed 2.
    ("unit-04", "e-004"): {"defined"},
    ("unit-04", "e-010"): {"defined"},
    ("unit-04", "u04t01"): {"defined"},
    # `+ ↑ 4 2 * 3 / 6 2` and `8 2 / 3 1 + *` hold no subtraction either.
    ("unit-04", "e-016"): {"defined", "no_negative"},
    ("unit-04", "e-014"): {"no_negative"},
    ("unit-12", "e-026"): {"no_loops"},  # the diagonal is fixed at 0
}


def pool(key: tuple[str, str], name: str) -> list[str]:
    """Values to try in a slot: right ones, and wrong ones of the same kind."""
    entry = ENTRIES[key]
    text = entry.example[name]
    unit, _item = key
    if name == "word":
        lists = [other.params["words"] for (at, _), other in ENTRIES.items()
                 if at == unit and "words" in other.params]
        words = [entry if isinstance(entry, str) else entry[0] for part in lists for entry in part]
        # Short words too: one that is its own preorder, and rows of one letter.
        return [*words, "DBAC", "CABD", "ABCDEFGH", "ABCABCAB", "ABBCCDDE", "AABBCCDD"]
    if text.isdigit() and unit == "unit-12" and len(entry.bind) == 12:
        return ["0", "1", "2"]
    if text.isdigit():
        return [str(number) for number in [*range(13), 15, 20, 37, 60, 61, 99]]
    if len(text) == 1:
        return list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    vertices = entry.params["vertices"]
    pairs = [a + b for a, b in product(vertices, repeat=2)]
    if text[2:].isdigit():
        return [pair + weight for pair in pairs for weight in ("1", "2", "3", "5", "9", "10", "11")]
    if len(text) == 4:
        return ["C" + "".join(two) + "C" for two in permutations("ABD", 2)]
    return pairs


def candidates(key: tuple[str, str], family, rng: random.Random):
    """Values that keep the rules, the same with a few slots changed, and mixed ones."""
    entry = ENTRIES[key]
    choices = {name: pool(key, name) for name in entry.example}
    graph = "edges" in entry.params  # an edge list
    drawn = [family.sample(Draw(seed), entry.params) for seed in range(12)]
    yield from [entry.example, *drawn]
    for base in drawn * 12:
        changed = rng.sample(sorted(base), min(len(base), rng.randint(1, 3)))
        yield {**base, **{name: rng.choice(choices[name]) for name in changed}}
    if "options" in entry.params:  # two options with the same edges
        yield from ({**base, **{f"c{n}": base[f"b{n}"] for n in range(1, 5)}} for base in drawn)
    for _ in range(150):
        values = {name: rng.choice(options) for name, options in choices.items()}
        edges = [name for name in values if name.startswith("e") and graph]
        if edges:  # readable graphs of every shape, not only those near a draw
            directed = entry.params["directed"]
            good = [value for value in choices[edges[0]]
                    if (value[0] != value[1] if directed else value[0] < value[1])]
            alone = rng.choice(entry.params["vertices"])  # a vertex with no edge, where that fits
            apart = [value for value in good if alone not in value]
            if len({value[:2] for value in apart}) >= len(edges):
                good = rng.choice([good, apart])
            by_pair = {value[:2]: value for value in rng.sample(good, len(good))}
            values |= dict(zip(edges, rng.sample(sorted(by_pair.values()), len(edges)), strict=True))
        yield values


def test_every_registered_rule_has_a_second_definition(families):
    assert {name for entry in ENTRIES.values() for name in entry.invariants} == set(RULES)
    assert importlib.import_module("expressions").LARGEST == 1000  # `small_values`


@by_item()
def test_every_rule_refuses_and_means_what_it_says(families, key):
    """Each rule agrees with its second definition on some 300 sets of values, and refuses some of
    them, but for the rules in CANNOT_REFUSE."""
    entry = ENTRIES[key]
    family = families[entry.generator]
    refused = set()
    compared = Counter()
    for values in candidates(key, family, random.Random(" ".join(key))):
        statement = statement_with(key, values)
        readable = True
        for name in sorted(entry.invariants, key=lambda name: name not in READABLE):
            if not readable or (name in STEP_RULES and not defined(statement, values, entry.params)):
                continue
            expected = RULES[name](statement, values, entry.params)
            assert family.INVARIANTS[name](values, entry.params) == expected, (name, values)
            compared[name] += 1
            readable &= expected or name not in READABLE
            if not expected:
                refused.add(name)
    assert min(compared.values()) >= 20, compared
    assert set(entry.invariants) - refused == CANNOT_REFUSE.get(key, set())


@by_item()
def test_the_sampler_aims_at_the_rules_the_build_checks(key):
    entry = ENTRIES[key]
    assert entry.params["rules"] == list(entry.invariants)


FIXED_TWOS = {"e-004": "/", "e-010": "/↑", "e-014": "/", "e-016": "/↑", "u04t01": "/", "e-044": "↑"}


@pytest.mark.parametrize(("item", "operators"), FIXED_TWOS.items())
def test_an_authored_divisor_or_exponent_of_2_is_fixed_text(item, operators):
    """With a 7 in every number slot, the 2 is still there."""
    key = ("unit-04", item)
    sevens = {name: "7" if text.isdigit() else text for name, text in ENTRIES[key].example.items()}
    rights = [right for operator, _left, right, _value in steps(statement_with(key, sevens))
              if operator in operators]
    assert rights == [2] * len(operators)


def test_the_handshake_counts_of_the_lesson_are_not_drawn(made, families):
    """`taught` is the vertex row of the lesson's table of complete graphs."""
    key = ("unit-12", "e-010")
    entry = ENTRIES[key]
    lesson = nbformat.read(UNITS["unit-12"] / "lesson.ipynb", as_version=4)
    rows = [line for cell in lesson.cells for line in cell.source.split("\n")
            if line.startswith("| Vertices |")]
    assert len(rows) == 1
    taught = [int(count) for count in re.findall(r"\d+", rows[0])]
    assert taught == [3, 4, 5, 6, 7, 8, 10]
    assert "not_taught" in entry.invariants and entry.params["taught"] == taught
    check = families[entry.generator].INVARIANTS["not_taught"]
    assert not check({"vertices": "8"}, entry.params) and check({"vertices": "9"}, entry.params)
    drawn = {int(variant.values["vertices"]) for variant in made[key].variants}
    assert not drawn & set(taught)


@pytest.mark.parametrize(("name", "items"), [
    ("no_negative", [("unit-04", item) for item in ("e-006", "e-008", "e-012", "e-014", "e-018")]),
    ("distinct_pushed", [("unit-09", "e-020")]),
])
def test_the_rules_the_content_gate_asked_for(name, items):
    assert [key for key in items if name not in ENTRIES[key].invariants] == []


# --- the spread of the answers ------------------------------------------------------------------------

# Items accepted with two answers only (plan sav-002 Part 2): the counting is the exercise, and it is
# practice only.
TWO_ANSWERS = {
    ("unit-12", "e-004"): "seven edges on five vertices, three of them fixed, make 12 or 14 cycles",
    ("unit-12", "e-006"): "`C` is the only busiest corner of eight edges with degree 4 or 5 alone",
    ("unit-12", "e-008"): "the answer is YES or NO",
    ("unit-12", "e-018"): "the answer is YES or NO",
    ("unit-12", "e-022"): "seven edges on five vertices, three of them fixed, make 6 or 7 cycles",
}


@by_item()
def test_no_answer_is_a_safe_guess(made, key):
    """Over all of an item's versions, the authored one included."""
    answers = Counter([second.solve(STATEMENTS[key]),
                       *(variant.answer for variant in made[key].variants)])
    most, versions = max(answers.values()), answers.total()
    if key in TWO_ANSWERS:
        assert len(answers) == 2 and 3 * most <= 2 * versions, answers
    else:
        assert len(answers) >= 3 and 10 * most <= 6 * versions, answers


LETTERED = {key: entry for key, entry in ENTRIES.items()
            if entry.generator == "expressions.evaluate"}


@by_item(LETTERED)
def test_no_evaluation_repeats_its_numbers(made, key):
    """The build compares displayed texts, so the same sum under other letters would pass it."""
    numbers = [tuple(values[name] for name in LETTERED[key].params["ranges"])
               for values in (LETTERED[key].example, *(v.values for v in made[key].variants))]
    assert len(set(numbers)) == len(numbers), numbers


def test_a_letter_with_two_values_has_no_answer(families):
    """A drawn letter may meet a fixed assigned name; the build redraws a None answer."""
    params = {"notation": "postfix", "expression": "{x} 4 +", "ranges": {}, "letters": ["x"],
              "assign": [["{x}", "2"], ["B", "3"]], "rules": []}
    evaluate = families["expressions.evaluate"]
    assert evaluate.answer({"x": "C"}, params) == "6"
    assert evaluate.answer({"x": "B"}, params) is None


WEIGHTED = {key: entry for key, entry in ENTRIES.items() if "weights" in entry.params}


@by_item(WEIGHTED)
def test_every_weighted_answer_is_shipped(made, key):
    shipped = {variant.answer for variant in made[key].variants}
    assert shipped == set(WEIGHTED[key].params["weights"])


@pytest.mark.parametrize(("item", "reachable"), [
    ("e-004", {"12", "14"}), ("e-006", {"4", "5"}), ("e-008", {"YES", "NO"}),
    ("e-014", {"10", "12", "14", "16"}), ("e-018", {"YES", "NO"}), ("e-022", {"6", "7"}),
    ("e-024", {"0", "1", "2"}), ("e-026", {"0", "1", "2", "3", "4"}),
    ("e-042", {"8", "9", "11", "12"}), ("u12t01", {"0", "2", "4", "6"}),
])
def test_the_reachable_answers_by_exhaustive_search(item, reachable):
    """Every graph that keeps the item's rules. Two items leave a rare answer out of their weights,
    and e-020 and e-030 have too many graphs to try."""
    key = ("unit-12", item)
    entry = ENTRIES[key]
    names = [slot.name for slot in SLOTS[key]]
    if item == "e-026":
        filled = product("01", repeat=len(names))
    else:
        vertices, directed = entry.params["vertices"], entry.params["directed"]
        pairs = (permutations if directed else combinations)(vertices, 2)
        fixed = [edge for edge in entry.params["edges"] if "{" not in edge]
        filled = combinations([a + b for a, b in pairs if a + b not in fixed], len(names))
    graphs = defaultdict(int)
    for chosen in filled:
        values = dict(zip(names, chosen, strict=True))
        statement = statement_with(key, values)
        if all(RULES[name](statement, values, entry.params) for name in entry.invariants):
            graphs[second.solve(statement)] += 1
    assert set(graphs) == reachable
    unused = {answer: graphs[answer] for answer in reachable - set(entry.params["weights"])}
    assert unused == {"e-014": {"10": 2}, "e-026": {"4": 6}}.get(item, {})
    assert set(entry.params["weights"]) <= reachable


def test_the_weights_of_one_way_loops():
    """Unit 12 e-020: every weighted answer ships, by the test above."""
    assert set(ENTRIES["unit-12", "e-020"].params["weights"]) == {"2", "3", "4", "5"}


def test_the_weights_of_around_the_loop_are_reachable():
    """Unit 12 e-044 has many possible answers, and its weights name some of them."""
    key = ("unit-12", "e-044")
    entry = ENTRIES[key]
    pairs = [a + b for a, b in permutations(entry.params["vertices"], 2)]
    names = [slot.name for slot in SLOTS[key]]
    reachable = {second.solve(statement_with(key, dict(zip(names, chosen, strict=True))))
                 for chosen in combinations(pairs, len(names))}
    assert set(entry.params["weights"]) <= reachable


def test_no_label_of_no_way_back_is_always_correct(made):
    answers = [set(variant.answer.split(", ")) for variant in made["unit-12", "e-040"].variants]
    assert set.intersection(*answers) == set()


# --- the word lists of Unit 09 --------------------------------------------------------------------------

WORDS = {name: [entry if isinstance(entry, str) else entry[0] for entry in item.params["words"]]
         for (unit, name), item in ENTRIES.items() if unit == "unit-09" and "words" in item.params}


def test_word_lists_are_long_and_share_no_word():
    assert len(WORDS) == 11
    assert {name: words for name, words in WORDS.items() if len(set(words)) < 12} == {}
    owners = defaultdict(list)
    for name, words in WORDS.items():
        assert words[0] == ENTRIES["unit-09", name].example["word"]
        for word in words:
            owners[word].append(name)
    assert {word: names for word, names in owners.items() if len(names) > 1} == {
        "ALGORITHM": ["e-022", "e-040"]}  # two authored examples


def test_no_drawn_word_is_in_the_unit_already():
    """Neither in an authored statement nor in the lesson nor in a text file of `assets/`, where a
    tree's or a heap's word is in capitals; but for a list's own authored word. The lesson's prose has "shelves", "possible" and
    "parallel" in their everyday sense, which gives no tree away."""
    shown = set()
    for name in ("lesson.ipynb", "exercises.ipynb"):
        for cell in nbformat.read(UNITS["unit-09"] / name, as_version=4).cells:
            shown |= set(re.findall(r"\b[A-Z]+\b", cell.source))
    for path in (UNITS["unit-09"] / "assets").rglob("*"):
        if path.is_file() and path.suffix in (".in", ".out", ".py", ".txt", ".md", ".yaml"):
            shown |= set(re.findall(r"\b[A-Z]+\b", path.read_text(encoding="utf-8")))
    assert {"SHELF", "ALGORITHM", "CASTLES", "BOOKSHELF"} <= shown
    assert {name: found for name, words in WORDS.items() if (found := set(words[1:]) & shown)} == {}


@pytest.mark.parametrize("name", ["e-010", "e-012"])
def test_half_of_a_list_has_another_answer(name):
    key = ("unit-09", name)
    entry = ENTRIES[key]
    entries = [[word] if isinstance(word, str) else word for word in entry.params["words"]]
    answers = [second.solve(statement_with(key, dict(zip(("word", "letter"), values, strict=False))))
               for values in entries]
    others = [answer for answer in answers[1:] if answer != answers[0]]
    assert 2 * len(others) >= len(entries)
