"""The variants of ACSL Units 08, 11 and 13 against a second method (plan sav-003 Part 3).

`acsl_second_method_logic.solve` works each question out from its statement alone. Here it judges
every shipped row and at least 200 more draws of each generator family. The rules of
`variants.yaml`, and what makes two versions the same question, are defined a second time here, from
the plan's wording and the statement's text.
"""

import ast
import importlib
import random
import re
import string
import sys
from collections import Counter
from collections.abc import Callable, Iterator
from itertools import product
from pathlib import Path

import acsl_second_method_logic as second
import pytest

from tools.export.answers import canonical_text
from tools.variants.build import book_variants, short_answers
from tools.variants.draw import Draw
from tools.variants.markdown import bind_slots
from tools.variants.spec import load_spec

ROOT = Path(__file__).resolve().parents[2]
UNITS = {path.name[:7]: path for path in sorted((ROOT / "acsl/units").iterdir())
         if path.name[:7] in ("unit-08", "unit-11", "unit-13")}
ENTRIES = {(unit, name): entry for unit, path in UNITS.items()
           for name, entry in load_spec(path / "variants.yaml")[0].entries.items()
           if entry.exempt is None}
FAMILY_SIZES = Counter(entry.generator for entry in ENTRIES.values())
DRAWS = 200  # of each family
AUTHORED = {(unit, name): item for unit, path in UNITS.items()
            for name, item in short_answers(ROOT, "acsl", path)[0].items()
            if (unit, name) in ENTRIES}
STATEMENTS = {key: item.statement_md for key, item in AUTHORED.items()}
SLOTS = {key: bind_slots(STATEMENTS[key], entry.bind)[0] for key, entry in ENTRIES.items()}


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
        for name in ("expressions", "boolean", "automata", "circuits"):
            sys.modules.pop(name, None)


def statement_with(key: tuple[str, str], values: dict[str, str]) -> str:
    """The item's statement with `values` in its slots."""
    out, at = "", 0
    for slot in SLOTS[key]:
        out += STATEMENTS[key][at:slot.start] + values[slot.name]
        at = slot.end
    return out + STATEMENTS[key][at:]


def by_item(keys=ENTRIES):
    return pytest.mark.parametrize("key", keys, ids=" ".join)


def of_family(*names: str) -> list[tuple[str, str]]:
    """The items whose generator is one of `names`, such as `simplify`."""
    return [key for key, entry in ENTRIES.items() if entry.generator.split(".")[1] in names]


# --- the answers -------------------------------------------------------------------------------------


def test_all_42_items_are_registered(made):
    assert Counter(unit for unit, _name in ENTRIES) == {"unit-08": 19, "unit-11": 11, "unit-13": 12}
    assert set(made) == set(ENTRIES)


@by_item()
def test_the_second_method_gives_every_shipped_answer(made, key):
    item = made[key]
    assert second.solve(STATEMENTS[key]) == canonical_text(AUTHORED[key], "answer")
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


# --- expressions as trees ----------------------------------------------------------------------------
#
# A tree is a letter, `("~", tree)` or `(sign, left, right)`. Python's parser reads it, in the
# notation of the second method.

GATES = {"AND": "({} * {})", "NAND": "~({} * {})", "OR": "({} + {})", "NOR": "~({} + {})",
         "XOR": "({} ⊕ {})", "XNOR": "({} ⊙ {})", "NOT": "~{}"}
SIGNS = {ast.BitAnd: "*", ast.BitXor: "⊕", ast.BitOr: "+"}


def tree(node: ast.expr):
    match node:
        case ast.Name(id=letter):
            return letter
        case ast.UnaryOp(op=ast.Invert(), operand=part):
            return ("~", tree(part))
        case ast.BinOp(left=ast.BinOp(left=left, right=ast.UnaryOp(op=ast.USub())), right=right):
            return ("⊙", tree(left), tree(right))  # written `left ^-1^ right`
        case ast.BinOp(left=left, op=operator, right=right):
            return (SIGNS[type(operator)], tree(left), tree(right))


def cancelled(part):
    """The tree with every `~~` taken off."""
    if isinstance(part, str):
        return part
    sign, *parts = part[0], *map(cancelled, part[1:])
    return parts[0][1] if sign == "~" and parts[0][0] == "~" else (sign, *parts)


def shown_tree(statement: str):
    """The statement's expression, or its circuit written out as one, with every `~~` taken off."""
    if "INPUTS" not in statement:
        text = second.expression(statement)
    else:
        signals = {}
        for name, gate, inputs in second.netlist(statement)[1]:
            signals[name] = GATES[gate].format(*(signals.get(wire, wire) for wire in inputs))
        text = signals["out"]
    source = "".join(second.PYTHON.get(sign, sign) for sign in text)
    return cancelled(tree(ast.parse(source, mode="eval").body))


def run(part, sign: str) -> list:
    """The operands of a run of one operator."""
    return run(part[1], sign) + run(part[2], sign) if part[0] == sign else [part]


def same(part):
    """Equal for two trees that differ only in the order or grouping of a run's operands."""
    if isinstance(part, str):
        return part
    if part[0] == "~":
        return ("~", same(part[1]))
    return (part[0], frozenset(Counter(map(same, run(part, part[0]))).items()))


def joined(part) -> Iterator[list]:
    """What each operator joins: a whole run of `*` or of `+`, and the two sides of `⊕` and `⊙`."""
    if isinstance(part, str):
        return
    if part[0] != "~":
        yield run(part, part[0]) if part[0] in "*+" else list(part[1:])
    for inner in part[1:]:
        yield from joined(inner)


# --- the rules ---------------------------------------------------------------------------------------
#
# RULES holds a second definition of every registered invariant: `rule(statement, values, params)`.

RULES: dict[str, Callable] = {}
# Rules that say a statement can be read at all: the others are compared only when these hold.
READABLE = ["legal_wiring", "given_bits", "plain_strings", "plain_string", "length_in_range",
            "pattern_shape"]


def rule(function):
    RULES[function.__name__] = function
    return function


@rule
def not_constant(statement, _values, _params):
    return set(second.table(statement)[1]) == {0, 1}


@rule
def all_letters_used(statement, _values, params):
    return set(re.findall("[A-D]", second.expression(statement))) == set(params["letters"])


def mattering(statement: str) -> int:
    """How many letters change the value in some row."""
    letters, column = second.table(statement)
    value = dict(zip(product((0, 1), repeat=len(letters)), column, strict=True))
    return sum(any(value[row] != value[(*row[:at], 1 - row[at], *row[at + 1:])] for row in value)
               for at in range(len(letters)))


@rule
def enough_letters_matter(statement, _values, params):
    return mattering(statement) >= params["letters_that_matter"]


@rule
def exact_letters_matter(statement, _values, params):
    return mattering(statement) == params["letters_that_matter"]


@rule
def no_repeats(statement, _values, _params):
    return all(len(set(map(same, parts))) == len(parts) for parts in joined(shown_tree(statement)))


@rule
def no_opposites(statement, _values, _params):
    return not any(("~", same(part)) in map(same, parts)
                   for parts in joined(shown_tree(statement)) for part in parts)


@rule
def one_simplest_form(statement, _values, params):
    """A constant has one: `0` or `1`."""
    letters, column = second.table(statement)
    forms = second.simplest_forms(letters, column)
    return not any(column) or (len(forms) == 1 and len(forms[0]) <= params["max_products"])


@rule
def few_tuples(statement, _values, params):
    low, high = params["tuples"]
    return low <= second.solve(statement).count("(") <= high


@rule
def legal_wiring(statement, _values, _params):
    known, gates = second.netlist(statement)
    for name, _gate, inputs in gates:
        if not set(inputs) <= set(known):
            return False
        known = [*known, name]
    return True


def wires(statement: str) -> set[str]:
    """Everything that goes into a gate."""
    return {wire for _name, _gate, inputs in second.netlist(statement)[1] for wire in inputs}


@rule
def names_used(statement, _values, _params):
    names = [name for name, _gate, _inputs in second.netlist(statement)[1]]
    return set(names[:-1]) <= wires(statement)


@rule
def inputs_used(statement, _values, _params):
    return set(second.netlist(statement)[0]) <= wires(statement)


@rule
def different_inputs(statement, _values, _params):
    return all(len(set(inputs)) == len(inputs)
               for _name, _gate, inputs in second.netlist(statement)[1])


@rule
def given_bits(statement, _values, params):
    return len(re.findall(r"`[A-D] = [01]`", statement)) == len(params["letters"])


@rule
def needs_two_inputs(statement, _values, _params):
    """From the content review: one input as given, and the others 0 or 1, never settle `out` when
    each gate is worked out from what its own inputs can be."""
    letters, gates = second.netlist(statement)
    for wire, digit in re.findall(r"`([A-D]) = ([01])`", statement):
        can_be = {letter: {0, 1} for letter in letters} | {wire: {int(digit)}}
        for name, gate, inputs in gates:
            can_be[name] = {eval(second.GATES[gate].format(*picked)) & 1
                            for picked in product(*(can_be[source] for source in inputs))}
        if len(can_be["out"]) == 1:
            return False
    return True


@rule
def plain_strings(_statement, values, params):
    low, high = params["lengths"]
    symbols = params.get("characters") or "".join(params["alphabet"])
    return all(low <= len(text) <= high and set(text) <= set(symbols) for text in values.values())


@rule
def plain_string(statement, values, params):
    return plain_strings(statement, values, params)


@rule
def distinct_strings(statement, _values, params):
    return len(set(second.options(statement).values())) == len(params["options"])


def wrong(statement: str) -> list[str]:
    """The strings that do not qualify."""
    right = second.solve(statement).split(", ")
    return [text for label, text in second.options(statement).items() if label not in right]


@rule
def right_and_wrong(statement, _values, _params):
    return "," in second.solve(statement) and wrong(statement) != []


@rule
def fails_on_missing_move(statement, _values, _params):
    return any(second.last_state(statement, text) is None for text in wrong(statement))


@rule
def near_miss(statement, _values, _params):
    """One symbol added, changed or removed anywhere in a wrong string makes one that matches."""
    symbols = ["", ".", *string.ascii_letters, *string.digits]
    matches = second.pattern_of(statement).fullmatch
    return any(matches(text[:at] + symbol + text[end:]) for text in wrong(statement)
               for at in range(len(text) + 1) for end in (at, at + 1) for symbol in symbols)


MISREADINGS = {  # expression -> how a student may misread it; from the blind solve and the review
    "a|bc*": ["(a|b)c*"],
    "h.t[^aeiou]*": ["h.t.*"],
    "[A-C]+[a-z]?[0-9]*": ["[A-C]+[a-z]*[0-9]*"],
    "(ab)+c?[^abc]*": ["(ab)+c*[^abc]*", "(ab)+c?.*"],
}


@rule
def tells_readings_apart(statement, _values, _params):
    """The right reading and each wrong one differ on some option."""
    right = second.pattern_of(statement)
    return all(any(bool(right.fullmatch(text)) != bool(re.fullmatch(misreading, text))
                   for text in second.options(statement).values())
               for misreading in MISREADINGS[right.pattern])


@rule
def middle_is_a_letter(statement, _values, _params):
    """From the content review: the second symbol of a string that matches, where the `.` stands."""
    matches = second.pattern_of(statement).fullmatch
    return all(text[1] in string.ascii_letters
               for text in second.options(statement).values() if matches(text))


@rule
def one_dot(statement, _values, _params):
    """No plan rule: a `.` in a string looks like the `.` of the expression."""
    return "".join(second.options(statement).values()).count(".") < 2


RUDE = ("shit", "tit", "ass", "hoe", "sex")  # what the item's characters can spell


@rule
def no_rude_words(statement, _values, _params):
    """No plan rule: the letters around `h.t` can spell one."""
    return not re.search("|".join(RUDE), " ".join(second.options(statement).values()))


@rule
def leaves_start(statement, values, _params):
    """No plan rule: a string that never leaves the start state asks for nothing."""
    text, = values.values()
    start = second.machine(statement)[0]
    return any(second.last_state(statement, text[:end]) != start for end in range(len(text) + 1))


@rule
def length_in_range(statement, _values, params):
    low, high = params["lengths"]
    return low <= int(re.search(r"\*\*exactly (\d+)\*\*", statement)[1]) <= high


@rule
def pattern_shape(statement, _values, _params):
    return bool(re.search(r"\(a\|b\)\*[ab]{3}\(a\|b\)\*`", statement))


# --- the rules against the plan ----------------------------------------------------------------------

LEAST_LETTERS = {  # Part 2: how many letters must matter, where that is not "all of them"
    **{("unit-08", name): 1 for name in ("u08t01", "e-004", "e-006", "e-008", "e-014", "e-018")},
    ("unit-13", "e-002"): 2, ("unit-13", "e-030"): 3,
}
BOOLEAN = [key for key in ENTRIES if key[0] != "unit-11"]


@by_item(BOOLEAN)
def test_the_rules_of_a_boolean_item_are_the_plans(key):
    unit, name = key
    entry = ENTRIES[key]
    wanted = {"not_constant", "enough_letters_matter", "no_repeats", "no_opposites"}
    wanted |= {"all_letters_used"} if unit == "unit-08" else {
        "legal_wiring", "names_used", "inputs_used", "different_inputs"}
    wanted |= {"one_simplest_form"} if key in of_family("simplify") else set()
    wanted |= {"few_tuples"} if key in of_family("tuples") else set()
    wanted |= {"given_bits"} if key in of_family("evaluate") else set()
    if key == ("unit-13", "e-002"):
        wanted |= {"needs_two_inputs"}
    if key in [("unit-08", "e-004"), ("unit-08", "e-014")]:
        wanted -= {"no_opposites"}
    if key == ("unit-13", "e-030"):
        wanted = wanted - {"enough_letters_matter"} | {"exact_letters_matter"}
    if key == ("unit-13", "e-032"):  # `NOR(x, x)` is its inverter, and `x + x` a repeat
        wanted -= {"different_inputs", "no_repeats", "no_opposites"}
    assert set(entry.invariants) == wanted
    letters = second.table(STATEMENTS[key])[0]
    assert entry.params["letters"] == letters
    assert entry.params["letters_that_matter"] == LEAST_LETTERS.get(key, len(letters))
    if "few_tuples" in wanted:
        assert entry.params["tuples"] == ([1, 3] if name in ("e-014", "e-018") else [1, 8])
    if "one_simplest_form" in wanted:
        authored = canonical_text(AUTHORED[key], "answer")
        assert entry.params["max_products"] == authored.count("+") + 2  # one more than its products
    if unit == "unit-08":
        two = {"u08t01", "e-004", "e-006", "e-008", "e-012", "e-014", "e-018",  # before Lesson 2
               "e-024", "e-026", "e-040", "e-052"}  # and from the content review
        taught = ["*", "+"] if name in two else ["*", "+", "⊕", "⊙"]
        assert entry.params["operators"] == taught
        assert {tuple(b.operators) for b in entry.bind if b.operators} == {tuple(taught)}


@by_item([key for key in ENTRIES if key[0] == "unit-11"])
def test_the_rules_of_an_fsa_or_pattern_item_are_the_plans(key):
    entry = ENTRIES[key]
    lengths = {"f86170b6": [4, 7], "c9c144dc": [2, 6], "4e3d07ae": [4, 6]}
    if key in of_family("accepts", "matches"):
        assert {"plain_strings", "distinct_strings", "right_and_wrong"} <= set(entry.invariants)
        assert ("near_miss" in entry.invariants) == (key in of_family("matches"))
        assert ("fails_on_missing_move" in entry.invariants) == (key[1] == "41d2c433")
        assert ("middle_is_a_letter" in entry.invariants) == (key[1] == "5326950e")
        misread = MISREADINGS.get(entry.params.get("regex"), [])
        assert entry.params.get("misreading", []) in (misread, "".join(misread))
        assert ("tells_readings_apart" in entry.invariants) == (misread != [])
        assert key in of_family("matches") or entry.params["lengths"] == [2, 5]
    else:
        assert entry.params["lengths"] == lengths[key[1]]


@by_item()
def test_the_sampler_aims_at_the_rules_the_build_checks(key):
    entry = ENTRIES[key]
    assert entry.params["rules"] == list(entry.invariants)


# --- what each rule refuses --------------------------------------------------------------------------

# What the fixed structure of an item makes impossible: these rules can refuse nothing there.
CANNOT_REFUSE = {
    # Two letters never tie, and their simplest form has at most two products.
    ("unit-08", "e-006"): {"one_simplest_form"},
    # `~(~x ? x) ? x ? ~x`: nor can an operand here meet its equal.
    ("unit-08", "e-012"): {"one_simplest_form", "no_repeats"},
    # Nor do two brackets of two letters under `*` and `+`.
    ("unit-08", "e-026"): {"one_simplest_form"},
    # `x ⊕ x ? x ? x` holds no `~`.
    ("unit-08", "e-030"): {"one_simplest_form", "no_opposites"},
    # Among the gates before `out` none is another's opposite, as NOR is OR's, and none is a NOT.
    ("unit-13", "e-002"): {"no_opposites"},
    ("unit-13", "e-008"): {"no_opposites"},
    ("unit-13", "e-026"): {"no_opposites"},
    ("unit-13", "e-034"): {"no_opposites"},
    ("unit-13", "u13t01"): {"no_opposites"},
    # The same, and `out` is FALSE in one row at least and, of eight, in no more than eight.
    ("unit-13", "e-006"): {"no_opposites", "few_tuples"},
    # The same, and no wiring of these gates has two simplest forms or more than three products.
    ("unit-13", "e-014"): {"no_opposites", "one_simplest_form"},
    ("unit-13", "e-032"): {"one_simplest_form"},
    # The same, and the chain itself uses `p`, `q` and `r`.
    ("unit-13", "e-028"): {"no_opposites", "names_used"},
}


TIES = {  # two simplest forms, too rare to meet by chance: the values in the statement's order
    ("unit-08", "e-024"): "A*A*B+A*C+C*A",  # `A * A * B + ~A * C + ~C * A`
    ("unit-08", "e-040"): "A*B*A*C+A*B",  # `~(~(A * ~B) * ~(A * C)) + ~A * ~~B`
}


def pool(key: tuple[str, str], name: str) -> list[str]:
    """Values to try in a one-place slot: every letter, operator or wire, legal there or not."""
    params = ENTRIES[key].params
    if key[0] == "unit-08":
        return params["operators"] if name.startswith("o") else params["letters"]
    if name in ("va", "vb", "vc"):
        return ["0", "1", "2"]
    return [*params["letters"], *(line.split(" = ")[0] for line in params["netlist"])]


def strings_near(key: tuple[str, str], values: dict[str, str], rng: random.Random):
    """Values of a Unit 11 item, right and wrong ones."""
    params = ENTRIES[key].params
    if "length" in params:
        sizes = [str(size) for size in range(1, 9)]
        words = ["aba", "bbb", "abb", "ab", "abab", "aca", "bab"]
        return {name: rng.choice(sizes if name == "n" else words) for name in values}
    symbols = params.get("characters") or "".join(params["alphabet"])
    made = dict(values)
    for name in rng.sample(sorted(values), rng.randint(1, len(values))):
        made[name] = rng.choice([
            "".join(rng.choices(symbols, k=rng.randint(1, 8))), symbols[0] * rng.randint(2, 7),
            *values.values(), *(["hitass", "h.t", "h5t"] if "." in symbols else [])])
    return made


def candidates(key: tuple[str, str], family, rng: random.Random):
    """Values that keep the rules, the same with a few slots changed, and wholly mixed ones."""
    entry = ENTRIES[key]
    drawn = [family.sample(Draw(seed), entry.params) for seed in range(12)]
    yield from [entry.example, *drawn]
    if key in TIES:
        yield dict(zip(entry.example, TIES[key], strict=True))
    for base in drawn * 12:
        if key[0] == "unit-11":
            yield strings_near(key, base, rng)
        else:
            changed = rng.sample(sorted(base), min(len(base), rng.randint(1, 3)))
            yield {**base, **{name: rng.choice(pool(key, name)) for name in changed}}
    if key[0] == "unit-08":
        for _ in range(150):
            yield {name: rng.choice(pool(key, name)) for name in entry.example}
    if key[0] == "unit-13":
        yield from (mixed_wiring(key, rng) for _ in range(150))


def legal_wires(key: tuple[str, str]) -> dict[str, list[str]]:
    """What each slot of a circuit may hold: a circuit input, an earlier signal, or a digit."""
    params = ENTRIES[key].params
    known, found = list(params["letters"]), {}
    for line in params["netlist"]:
        found |= {name: list(known) for name in re.findall(r"\{(\w+)\}", line)}
        known.append(line.split(" = ")[0])
    return found | {name: ["0", "1"] for name in ENTRIES[key].example if name not in found}


def mixed_wiring(key: tuple[str, str], rng: random.Random) -> dict[str, str]:
    return {name: rng.choice(options) for name, options in legal_wires(key).items()}


def test_every_registered_rule_has_a_second_definition():
    assert {name for entry in ENTRIES.values() for name in entry.invariants} == set(RULES)


@by_item()
def test_every_rule_refuses_and_means_what_it_says(families, key):
    """Each rule agrees with its second definition on some 150 to 300 sets of values, and refuses some
    of them, but for the rules in CANNOT_REFUSE."""
    entry = ENTRIES[key]
    family = families[entry.generator]
    refused = set()
    compared = Counter()
    for values in candidates(key, family, random.Random(" ".join(key))):
        statement = statement_with(key, values)
        readable = True
        for name in sorted(entry.invariants, key=lambda name: name not in READABLE):
            if not readable:
                break
            expected = RULES[name](statement, values, entry.params)
            assert family.INVARIANTS[name](values, entry.params) == expected, (name, values)
            compared[name] += 1
            readable &= expected or name not in READABLE
            if not expected:
                refused.add(name)
    assert min(compared.values()) >= 20, compared
    assert set(entry.invariants) - refused == CANNOT_REFUSE.get(key, set())


def every_setting(key: tuple[str, str]) -> Iterator[dict[str, str]]:
    """Every legal setting of the slots, or 4000 random ones when there are more."""
    params = ENTRIES[key].params
    choices = legal_wires(key) if key[0] == "unit-13" else {
        name: pool(key, name) for name in ENTRIES[key].example}
    if "given" in params:  # the digits play no part in any rule about the circuit
        choices |= {name: ["0"] for _letter, slot in params["given"] for name in [slot[1:-1]]}
    size = 1
    for options in choices.values():
        size *= len(options)
    if size <= 4000:
        yield from (dict(zip(choices, picked, strict=True)) for picked in product(*choices.values()))
    else:
        rng = random.Random(" ".join(key))
        yield from ({name: rng.choice(options) for name, options in choices.items()}
                    for _ in range(4000))


@by_item(CANNOT_REFUSE)
def test_a_rule_that_cannot_refuse_holds_for_every_setting(key):
    params = ENTRIES[key].params
    for values in every_setting(key):
        statement = statement_with(key, values)
        assert [name for name in CANNOT_REFUSE[key]
                if not RULES[name](statement, values, params)] == [], statement


def test_the_plans_named_fixtures_are_refused(families):
    """Part 3, Titles and Rules: `(item, the slots changed, the rule that refuses it)`."""
    def refusing(key, **changes):
        entry = ENTRIES[key]
        values = {**entry.example, **changes}
        rules = families[entry.generator].INVARIANTS
        return statement_with(key, values), {
            name for name in entry.invariants if not rules[name](values, entry.params)}

    statement, refused = refusing(("unit-13", "e-030"), s2="B")
    assert "s = XNOR(A, B)" in statement and "exact_letters_matter" in refused
    statement, refused = refusing(("unit-08", "e-030"), x3="A", o2="+", x4="A")
    assert "`A ⊕ B + A + A`" in statement and refused == {"no_repeats"}
    statement, refused = refusing(("unit-08", "u08t01"), x4="A")
    assert "A * ~A`" in statement and refused == {"no_opposites"}
    statement, refused = refusing(("unit-08", "e-032"), x3="A")
    assert "`A ⊙ B + ~A`" in statement and {"all_letters_used", "enough_letters_matter"} <= refused


def fixed_text(key: tuple[str, str]) -> str:
    """The statement with a `?` in every slot."""
    return statement_with(key, dict.fromkeys(ENTRIES[key].example, "?"))


@pytest.mark.parametrize(("key", "text"), [
    (("unit-08", "e-030"), "`? ⊕ ? ? ? ? ?`"),
    (("unit-08", "e-044"), "`~(? ⊕ ?) ? ? ? ? ? ~(~? ? ?)`"),
    (("unit-08", "e-046"), "`(? ⊙ ?) ? ? ? ~?`"),
    (("unit-08", "e-048"), "`~(A ⊕ ~?) ? ~(~A ? ~?)`"),
    (("unit-13", "e-028"), "p = XNOR(?, ?)\nq = XNOR(p, ?)\nr = XNOR(q, ?)\nout = AND(r, ?)"),
    (("unit-13", "e-032"), "p = NOR(?, ?)\nq = NOR(?, ?)\nr = NOR(?, ?)\nout = NOR(r, r)"),
    (("unit-11", "4e3d07ae"), "`(a|b)*?(a|b)*`"),
], ids=str)
def test_what_a_title_names_is_fixed_text(key, text):
    assert text in fixed_text(key)


def test_only_nor_gates_keeps_its_inverter():
    """Unit 13 e-032: the two inputs of `p` are one slot."""
    key = ("unit-13", "e-032")
    names = [slot.name for slot in SLOTS[key]]
    assert names[0] == names[1] and len(set(names)) == len(names) - 1


# --- the same question twice -------------------------------------------------------------------------


def question_key(statement: str):
    """Equal for two statements that ask the same: operands or options in another order."""
    if "|---" in statement or "regular expression" in statement:
        return frozenset(second.options(statement).values()) or statement
    return same(shown_tree(statement)), *re.findall(r"`[A-D] = ([01])`", statement)


@by_item()
def test_no_two_versions_ask_the_same(made, key):
    keys = [question_key(text) for text in
            [STATEMENTS[key], *(variant.statement_md for variant in made[key].variants)]]
    assert len(set(keys)) == len(keys)


def test_what_the_normaliser_takes_for_one_question():
    def asked(text):
        return question_key(f"Simplify `{text}` as a sum of products.")

    def wired(*lines):
        return question_key("\n".join(["```text", "INPUTS A B C", *lines, "```"]))

    assert asked("A * B") == asked("B * A") != asked("A + B")
    assert asked("A + (B + ~~C)") == asked("C + B + A") != asked("A + B * C")
    assert asked("A ⊕ B * C") == asked("C * B ⊕ A") != asked("(A ⊕ B) * C")
    assert asked("A ⊙ B ⊕ C") != asked("A ⊕ B ⊙ C")
    assert wired("out = NOR(A, B)") == wired("out = NOR(B, A)") != wired("out = NAND(A, B)")
    assert wired("p = NOR(A, B)", "out = OR(p, C)") == wired("p = NOR(B, A)", "out = OR(C, p)")
    assert wired("p = AND(A, B)", "out = NOT(p)") == wired("out = NAND(A, B)")


# The plan's table, "Under the rules": every version, the authored one included. The plan has 13 for
# e-028, but its last gate can take 4 circuit inputs, `p` over 6 pairs or `q` over 4 triples.
VERSIONS = {
    ("unit-08", "u08t01"): 16, ("unit-08", "e-004"): 6, ("unit-08", "e-006"): 24,
    ("unit-08", "e-008"): 12, ("unit-08", "e-012"): 22, ("unit-08", "e-014"): 15,
    ("unit-08", "e-018"): 12, ("unit-08", "e-048"): 18,
    ("unit-13", "e-004"): 8, ("unit-13", "e-006"): 12, ("unit-13", "e-014"): 12,
    ("unit-13", "e-028"): 14, ("unit-13", "e-032"): 9,
}


@by_item(VERSIONS)
def test_the_versions_of_the_thin_items_by_exhaustive_search(key):
    entry = ENTRIES[key]
    found = set()
    for values in every_setting(key):
        statement = statement_with(key, values)
        if all(RULES[name](statement, values, entry.params) for name in entry.invariants):
            found.add(question_key(statement))
    assert question_key(STATEMENTS[key]) in found and len(found) == VERSIONS[key]


# --- the spread of the answers -----------------------------------------------------------------------

TWO_ANSWERS = {  # accepted with two answers only (plan sav-003 Part 2): it is practice only
    ("unit-13", "e-002"): "the output is 0 or 1",
    ("unit-13", "e-008"): "every wiring that keeps the rules has 5 or 6 TRUE rows",
    ("unit-13", "u13t01"): "the output is 0 or 1",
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


WEIGHTED = {key: entry for key, entry in ENTRIES.items() if "weights" in entry.params}


@by_item(WEIGHTED)
def test_every_weighted_answer_is_shipped(made, key):
    shipped = {variant.answer for variant in made[key].variants}
    assert shipped == set(WEIGHTED[key].params["weights"])


def test_count_the_lit_rows_has_two_reachable_answers():
    """Unit 13 e-008, over every wiring that keeps the rules: three in four share one count."""
    key = ("unit-13", "e-008")
    entry = ENTRIES[key]
    counts = {}
    for values in every_setting(key):
        statement = statement_with(key, values)
        if all(RULES[name](statement, values, entry.params) for name in entry.invariants):
            counts[question_key(statement)] = second.solve(statement)
    assert Counter(counts.values()) == {"5": 18, "6": 6}


def test_every_state_is_an_answer(made):
    """Unit 11 f86170b6."""
    assert {variant.answer for variant in made["unit-11", "f86170b6"].variants} == {"q0", "q1", "q2"}


@by_item(of_family("accepts", "matches"))
def test_no_label_of_a_drawn_string_is_always_right_or_always_wrong(made, key):
    """The option `λ` is fixed text, so its label is one or the other."""
    answers = [set(variant.answer.split(", ")) for variant in made[key].variants]
    drawn = {label for label, text in second.options(STATEMENTS[key]).items() if text}
    assert set.intersection(*answers) & drawn == set()
    assert drawn <= set.union(*answers)


# --- the second method itself ------------------------------------------------------------------------


@pytest.mark.parametrize(("text", "answer"), [
    ("A * ~B + B * ~C + C * ~A", None),  # a tie with ~A * B + ~B * C + ~C * A
    ("A * B + ~A * C + B * C", "A * B + ~A * C"),  # equivalent, but B * C is one product too many
    ("A + ~A * B", "A + B"),  # as many products, one letter too many
    ("~A * C + B * A", "A * B + ~A * C"),  # the products in the wrong order
    ("~A * B + A * ~B", "A * ~B + ~A * B"),  # a plain letter before its `~` form
    ("A + B ⊙ C * ~A", "A + B * C + ~B * ~C"),  # `*`, then `⊙`, then `+`
    ("A ⊕ B ⊙ C", "A * B * ~C + A * ~B * C + ~A * B * C + ~A * ~B * ~C"),
])
def test_the_second_methods_simplest_forms(text, answer):
    assert second.solve(f"Simplify `{text}` as a sum of products.") == answer


def test_the_second_method_tells_true_from_false():
    listed = "Find all ordered pairs `(A,B)` that make `A * ~B` {}."
    assert second.solve(listed.format("TRUE")) == "(1,0)"
    assert second.solve(listed.format("FALSE")) == "(0,0), (0,1), (1,1)"


@pytest.mark.parametrize(("gate", "column"), [
    ("AND", "0001"), ("NAND", "1110"), ("OR", "0111"), ("NOR", "1000"), ("XOR", "0110"),
    ("XNOR", "1001"),
])
def test_the_second_methods_gates(gate, column):
    fence = f"```text\nINPUTS A B\nout = {gate}(A, B)\n```"
    assert second.solve(f"Build the truth table of this circuit.\n\n{fence}") == column


def test_the_second_method_reads_the_union_sign_outside_brackets_only():
    asked = "Which of these strings match the regular expression `[TU]U1*`?\n\n"
    strings = ["U", "T", "11", "|", "TU1"]
    lines = [f"- **{label}.** `{text}`" for label, text in zip("ABCDE", strings, strict=True)]
    assert second.solve(asked + "\n".join(lines)) == "A, B, C"
