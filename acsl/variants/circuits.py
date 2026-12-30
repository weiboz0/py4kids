"""Circuits: `evaluate`, `table`, `count`, `tuples` and `simplify`.

`params["netlist"]` lists the gates, one line each, such as "p = NOR({p1}, {p2})"; the last one is
`out`. `params["letters"]` are the circuit inputs in the order of the `INPUTS` line. A slot is one
whole gate input: a circuit input, or the name of an earlier line. A circuit is worked out as one
expression, with the truth-table, simplest-form and key code of `boolean.py`.
"""

import re
from functools import lru_cache

from boolean import (bits_of, check_question, check_weights, column_of, digit_of,
                     draw_version, extremes, rows_sentence, rows_with, simplest_text, tree_key,
                     tree_rules, tuple_of_letters, tuples_text)
from expressions import check_shape, fill, slots_of

LINE = re.compile(r"([a-z]+) = ([A-Z]+)\(([^()]*)\)")
GATES = {
    "NOT": lambda a: ("~", a),
    "AND": lambda a, b: ("*", a, b),
    "OR": lambda a, b: ("+", a, b),
    "XOR": lambda a, b: ("⊕", a, b),
    "NAND": lambda a, b: ("~", ("*", a, b)),
    "NOR": lambda a, b: ("~", ("+", a, b)),
    "XNOR": lambda a, b: ("⊙", a, b),
}
VALUES = {
    "NOT": lambda a: 1 - a,
    "AND": lambda a, b: a & b,
    "OR": lambda a, b: a | b,
    "XOR": lambda a, b: a ^ b,
    "NAND": lambda a, b: 1 - (a & b),
    "NOR": lambda a, b: 1 - (a | b),
    "XNOR": lambda a, b: 1 - (a ^ b),
}
ROW_NAMES = {2: "pairs", 3: "triples", 4: "4-tuples"}
WORDINGS = {
    "write": "Write the expression of this circuit, and simplify it as a sum of products.",
    "expression": "Simplify the expression of this circuit as a sum of products.",
    "nor_only": "This circuit is built from NOR gates only.\n"
                "Simplify its expression as a sum of products.",
}


# ---- netlists: a gate is (name, gate name, inputs)

@lru_cache(maxsize=4096)
def read_line(line):
    """One gate, or None when the line is not one."""
    match = LINE.fullmatch(line)
    if not match or match.group(2) not in GATES:
        return None
    inputs = tuple(match.group(3).split(", "))
    if len(inputs) != (1 if match.group(2) == "NOT" else 2):
        return None
    return match.group(1), match.group(2), inputs


def gates_of(values, params):
    """The gates of the filled netlist."""
    return tuple(read_line(fill(line, values)) for line in params["netlist"])


@lru_cache(maxsize=4096)
def build(gates, letters):
    """The circuit as one tree, or None when an input is not a circuit input or an earlier name."""
    known = {letter: letter for letter in letters}
    for gate in gates:
        if gate is None or any(name not in known for name in gate[2]):
            return None
        known[gate[0]] = GATES[gate[1]](*(known[name] for name in gate[2]))
    return known[gates[-1][0]]


def circuit_tree(values, params):
    """The filled circuit as one tree, or None when it is not wired legally."""
    return build(gates_of(values, params), tuple(params["letters"]))


def legal_wiring(values, params):
    """Each input is a circuit input or an earlier name."""
    return circuit_tree(values, params) is not None


def names_used(values, params):
    """Every gate but the last feeds a later one."""
    gates = gates_of(values, params)
    if None in gates:
        return False
    return all(any(gate[0] in later[2] for later in gates[place + 1:])
               for place, gate in enumerate(gates[:-1]))


def inputs_used(values, params):
    """Every circuit input feeds some gate."""
    gates = gates_of(values, params)
    if None in gates:
        return False
    wired = [name for gate in gates for name in gate[2]]
    return all(letter in wired for letter in params["letters"])


def different_inputs(values, params):
    """No gate has the same input twice."""
    gates = gates_of(values, params)
    return None not in gates and all(len(dict.fromkeys(gate[2])) == len(gate[2]) for gate in gates)


def given_bits(values, params):
    """Each circuit input is given 0 or 1."""
    return all(fill(value, values) in ("0", "1") for _, value in params["given"])


def settled_output(gates, known):
    """The value of `out` when only the wires in `known` have one, or None when that is not enough."""
    values = dict(known)
    for name, gate, inputs in gates:
        found = [values.get(wire) for wire in inputs]
        stop = {"AND": 0, "NAND": 0, "OR": 1, "NOR": 1}.get(gate)
        if stop is not None and stop in found:
            values[name] = stop if gate in ("AND", "OR") else 1 - stop
        elif None not in found:
            values[name] = VALUES[gate](*found)
    return values.get(gates[-1][0])


def needs_two_inputs(values, params):
    """No single circuit input, at its given value, settles the output when the gates are followed
    one by one. (Algebra on the whole circuit may still show that one does.)"""
    gates = gates_of(values, params)
    if None in gates:
        return False
    return all(settled_output(gates, {name: int(fill(value, values))}) is None
               for name, value in params["given"])


TREE_RULES = tree_rules(circuit_tree)
RULES = {
    "legal_wiring": legal_wiring,
    "names_used": names_used,
    "inputs_used": inputs_used,
    "different_inputs": different_inputs,
    "given_bits": given_bits,
    **{name: rule for name, rule in TREE_RULES.items()
       if name != "all_letters_used"},
}


# ---- drawing

def slot_choices(params):
    """What each slot may hold: the circuit inputs and the earlier names, but no fixed partner."""
    choices, known = {}, list(params["letters"])
    for line in params["netlist"]:
        name, _, inputs = read_line(line)
        for slot in slots_of(list(inputs)):
            choices.setdefault(slot, [wire for wire in known if wire not in inputs])
        known.append(name)
    for _, value in params.get("given", []):
        for slot in slots_of(value):
            choices[slot] = ["0", "1"]
    return choices


def fixed_wires(params):
    """The gate inputs that are not slots."""
    return [wire for line in params["netlist"] for wire in read_line(line)[2] if not slots_of(wire)]


def draw_wiring(draw, params, choices):
    """A place for every name and every circuit input first, then anything that fits elsewhere."""
    values = {}
    names = [read_line(line)[0] for line in params["netlist"]][:-1]
    fixed = fixed_wires(params)
    for wire in [*reversed(names), *params["letters"]]:
        free = [slot for slot, options in choices.items() if slot not in values and wire in options]
        if free and wire not in fixed:
            values[draw.pick(free)] = wire
    return {slot: values[slot] if slot in values else draw.pick(options)
            for slot, options in choices.items()}


def draw_circuit(family, draw, params):
    """A wire for every slot, that passes the item's rules."""
    choices = slot_choices(params)
    return draw_version(family, draw, params, choices, lambda: draw_wiring(draw, params, choices))


# ---- answers and statements

def column(values, params):
    """The result column of the circuit."""
    return column_of(circuit_tree(values, params), tuple(params["letters"]))


def true_rows(params):
    """A measure for `extremes`: the number of TRUE rows."""
    return lambda values: column(values, params).bit_count()


def circuit_key(values, params):
    """The circuit as one expression with its runs sorted, and the given input values."""
    given = [f"{name}={fill(value, values)}" for name, value in params.get("given", [])]
    return " ".join([tree_key(circuit_tree(values, params)), *given])


def check_circuit(family, example, params, statement_md, extra, sentence, optional=()):
    """Problems between the params and the statement of a circuit item."""
    lines = params.get("netlist", [])
    slots = slots_of([lines, [value for _, value in params.get("given", [])]])
    problems = check_shape(family, example, params, slots,
                           ("netlist", "letters", "letters_that_matter", *extra), optional)
    if problems:
        return problems
    problems = check_question(params)
    gates = [read_line(line) for line in lines]
    if None in gates or not gates:
        return [*problems, "a line of the netlist is not a gate with the right number of inputs"]
    names = [gate[0] for gate in gates]
    if names[-1] != "out" or len(dict.fromkeys(names)) < len(names):
        problems.append("the gates must have different names, the last one out")
    for name, options in slot_choices(params).items():
        if example[name] not in options:
            problems.append(f"the slot {name} cannot hold {example[name]}")
    if circuit_tree(example, params) is None:
        problems.append("the example circuit is not wired legally")
    if problems:
        return problems
    shown = "\n".join([f"INPUTS {' '.join(params['letters'])}", *(fill(line, example) for line in lines)])
    expected = f"{sentence()}\n\n```text\n{shown}\n```"
    if statement_md.strip() != expected:
        problems.append(f"the statement is not: {expected}")
    return problems or check_weights(family, params)


class evaluate:
    """The output of a circuit for given input values."""

    INVARIANTS = {**RULES, "needs_two_inputs": needs_two_inputs}

    def sample(draw, params):
        """Wires and input values that pass the item's rules."""
        return draw_circuit(evaluate, draw, params)

    def answer(values, params):
        """The digit of the row that the input values name."""
        given = {name: fill(value, values) for name, value in params["given"]}
        row = int("".join(given[letter] for letter in params["letters"]), 2)
        return bits_of(column(values, params), len(params["letters"]))[row]

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        def sentence():
            shown = [f"`{name} = {fill(value, example)}`" for name, value in params["given"]]
            return (f"What is the output of this circuit when {', '.join(shown[:-1])} "
                    f"and {shown[-1]}?")

        problems = check_circuit(evaluate, example, params, statement_md, ("given",), sentence,
                                 ("weights",))
        if [name for name, _ in params.get("given", [])] != params.get("letters"):
            problems.append("each circuit input must be given once, in order")
        return problems

    def boundaries(params):
        """The fewest and the most TRUE rows."""
        return extremes(evaluate, params, slot_choices(params), true_rows(params))

    key = circuit_key


class table:
    """The result column of a circuit."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Wires that pass the item's rules."""
        return draw_circuit(table, draw, params)

    def answer(values, params):
        """One digit a row, from top to bottom."""
        return bits_of(column(values, params), len(params["letters"]))

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        problems = check_circuit(
            table, example, params, statement_md, (),
            lambda: "Build the truth table of this circuit.\n"
                    f"Give its result column, {rows_sentence(len(params['letters']))}.")
        if len(params.get("letters", [])) not in (2, 3):
            problems.append("a table needs two or three inputs")
        return problems

    def boundaries(params):
        """The fewest and the most TRUE rows."""
        return extremes(table, params, slot_choices(params), true_rows(params))

    key = circuit_key


class count:
    """The number of rows that make a circuit TRUE, or FALSE."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Wires that pass the item's rules."""
        return draw_circuit(count, draw, params)

    def answer(values, params):
        """The number of rows with the wanted value."""
        return str(len(rows_with(column(values, params), len(params["letters"]), digit_of(params))))

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        return check_circuit(
            count, example, params, statement_md, ("wanted",),
            lambda: f"How many ordered {ROW_NAMES[len(params['letters'])]} "
                    f"`{tuple_of_letters(params)}` make this circuit {params['wanted']}?",
            ("weights",))

    def boundaries(params):
        """The fewest and the most TRUE rows."""
        return extremes(count, params, slot_choices(params), true_rows(params))

    key = circuit_key


class tuples:
    """The rows that make a circuit TRUE, or FALSE."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Wires that pass the item's rules."""
        return draw_circuit(tuples, draw, params)

    def answer(values, params):
        """The tuples in counting-up order."""
        return tuples_text(column(values, params), len(params["letters"]), digit_of(params))

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        return check_circuit(
            tuples, example, params, statement_md, ("wanted", "tuples"),
            lambda: f"Find all ordered {ROW_NAMES[len(params['letters'])]} "
                    f"`{tuple_of_letters(params)}` that make this circuit {params['wanted']}.")

    def boundaries(params):
        """The fewest and the most TRUE rows."""
        return extremes(tuples, params, slot_choices(params), true_rows(params))

    key = circuit_key


class simplify:
    """The simplest sum of products of a circuit."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Wires that pass the item's rules."""
        return draw_circuit(simplify, draw, params)

    def answer(values, params):
        """The simplest form, or None when there are two."""
        return simplest_text(column(values, params), params["letters"])

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        if params.get("wording") not in WORDINGS:
            return [f"wording must be one of {list(WORDINGS)}"]
        problems = check_circuit(simplify, example, params, statement_md,
                                 ("max_products", "wording"), lambda: WORDINGS[params["wording"]],
                                 ("weights",))
        if params["wording"] == "nor_only" and any(" = NOR(" not in line
                                                   for line in params.get("netlist", [])):
            problems.append("the statement says NOR gates only")
        return problems

    def boundaries(params):
        """The shortest and the longest answer."""
        return extremes(simplify, params, slot_choices(params),
                        lambda values: len(simplify.answer(values, params)))

    key = circuit_key
