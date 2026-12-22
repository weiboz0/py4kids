"""Bit-string families (unit-05): `evaluate` an expression, `solve` an equation for x.

The expression is a template in params with the operators written out and one `{slot}` per operand or
shift amount, exactly as in the statement: `RSHIFT{s} {a}` with s = "-3" and a = "11010110".
`params["slots"]` gives each sampled slot: a number is a bit-string length, a pair [low, high] is the
range of a shift amount.

ACSL rules: NOT and the shift/circulate operators are prefix operators applied right to left and bind
tightest, then AND, then XOR, then OR. Strings of different lengths are padded with 0s on the left.
Shifts and circulates keep the length.
"""

import re
from itertools import product

SYMBOLS = {"~": "NOT", "&": "AND", "⊕": "XOR"}
MOVES = ("LSHIFT", "RSHIFT", "LCIRC", "RCIRC")
TOKEN = re.compile(r"(?:LSHIFT|RSHIFT|LCIRC|RCIRC)-[0-9]+|NOT|AND|XOR|OR|[01]+|[x()~&⊕]")
SLOT = re.compile(r"\{([a-z0-9_]+)\}")
MOVE_SLOT = re.compile(r"(LSHIFT|RSHIFT|LCIRC|RCIRC)\{([a-z0-9_]+)\}")

# Binary operators from loosest to tightest.
ACSL_ORDER = ("OR", "XOR", "AND")
REVERSED_ORDER = ("AND", "XOR", "OR")


# ---------------------------------------------------------------- the operators

def flip(bits):
    return "".join("1" if b == "0" else "0" for b in bits)


def move(name, amount, bits):
    """One shift or circulate; the length never changes."""
    size = len(bits)
    if name in ("LCIRC", "RCIRC"):
        cut = amount % size if name == "LCIRC" else -amount % size
        return bits[cut:] + bits[:cut]
    amount = min(amount, size)
    if name == "LSHIFT":
        return bits[amount:] + "0" * amount
    return "0" * amount + bits[:size - amount]


def combine(name, left, right, pad_left=True):
    """AND, OR or XOR, bit by bit, after padding the shorter string with 0s."""
    size = max(len(left), len(right))
    if pad_left:
        left, right = left.rjust(size, "0"), right.rjust(size, "0")
    else:
        left, right = left.ljust(size, "0"), right.ljust(size, "0")
    result = ""
    for p, q in zip(left, right):
        ones = (p + q).count("1")
        result += str(int({"AND": ones == 2, "OR": ones >= 1, "XOR": ones == 1}[name]))
    return result


# ---------------------------------------------------------------- the parser

class Reader:
    """Recursive-descent evaluator.

    The defaults follow the ACSL rules. The options are common WRONG readings; invariants use them to
    make sure that a variant still tells the right reading from the wrong one:
    order           another order of the binary operators
    loose_prefix    a prefix operator takes everything to its right
    prefix_forward  a row of prefix operators is applied left to right
    pad_left=False  the shorter string is padded on the right
    """

    def __init__(self, text, x=None, order=ACSL_ORDER, loose_prefix=False,
                 prefix_forward=False, pad_left=True):
        self.tokens = TOKEN.findall(text)
        if "".join(self.tokens) != text.replace(" ", ""):
            raise ValueError(f"cannot read {text!r}")
        self.at = 0
        self.x = x
        self.order = order
        self.loose_prefix = loose_prefix
        self.prefix_forward = prefix_forward
        self.pad_left = pad_left

    def peek(self):
        token = self.tokens[self.at] if self.at < len(self.tokens) else None
        return SYMBOLS.get(token, token)

    def take(self):
        token = self.peek()
        self.at += 1
        return token

    def value(self):
        result = self.binary(0)
        if self.peek() is not None:
            raise ValueError(f"unexpected {self.peek()!r}")
        return result

    def binary(self, level):
        """Left to right over the operator of this level; tighter levels first."""
        if level == len(self.order):
            return self.prefix()
        result = self.binary(level + 1)
        while self.peek() == self.order[level]:
            name = self.take()
            result = combine(name, result, self.binary(level + 1), self.pad_left)
        return result

    def prefix(self):
        """A row of prefix operators and the operand they act on."""
        row = []
        while self.peek() == "NOT" or (self.peek() or "").startswith(MOVES):
            row.append(self.take())
        result = self.binary(0) if row and self.loose_prefix else self.operand()
        for token in row if self.prefix_forward else reversed(row):
            if token == "NOT":
                result = flip(result)
            else:
                name, amount = token.split("-")
                result = move(name, int(amount), result)
        return result

    def operand(self):
        token = self.take()
        if token == "(":
            result = self.binary(0)
            if self.take() != ")":
                raise ValueError("missing )")
            return result
        if token == "x" and self.x is not None:
            return self.x
        if token is None or token[0] not in "01":
            raise ValueError(f"expected a bit string, found {token!r}")
        return token


def compute(text, x=None, **reading):
    """The value of an expression as a full-length bit string."""
    return Reader(text, x, **reading).value()


# ---------------------------------------------------------------- slots and templates

def fill(template, values):
    """Put the slot values into the template."""
    return SLOT.sub(lambda m: values[m.group(1)], template)


def all_strings(width):
    """Every bit string of this length, in increasing order."""
    return [format(number, f"0{width}b") for number in range(2 ** width)]


def solutions(values, params, template=None, **reading):
    """Every x that makes the equation true, in increasing order."""
    left, right = fill(template or params["equation"], values).split(" = ")
    return [x for x in all_strings(params["width"]) if compute(left, x, **reading) == right]


def outcome(values, params, change=None, **reading):
    """What a reading leads to: a value, or a list of solutions. `change` edits the template."""
    template = params.get("expression") or params["equation"]
    if change:
        template = change(template)
    if "equation" in params:
        return solutions(values, params, template, **reading)
    return compute(fill(template, values), **reading)


def sample_slots(draw, slots):
    values = {}
    for name, spec in slots.items():
        if isinstance(spec, int):
            values[name] = format(draw.bits(spec), f"0{spec}b")
        else:
            values[name] = f"-{spec[0] + draw.below(spec[1] - spec[0] + 1)}"
    return values


def operands(values, params):
    """The sampled bit strings, without shift amounts and without the right-hand side."""
    return [values[name] for name, spec in params["slots"].items() if isinstance(spec, int)]


def moves(values, params):
    """(operator, amount) for every shift and circulate."""
    template = params.get("expression") or params["equation"]
    return [(name, int(values[slot][1:])) for name, slot in MOVE_SLOT.findall(template)]


def size_of(values, params):
    """The length of the strings the item works with."""
    return params.get("width") or max(len(bits) for bits in operands(values, params))


def is_mixed(bits):
    """Has at least one 0 and at least one 1."""
    return "0" in bits and "1" in bits


def edge_slots(slots):
    """The smallest, the largest and an alternating filling of the slots."""
    cases = []
    for bits, end in (("0", 0), ("1", 1), ("10", 0), ("01", 1)):
        cases.append({name: (bits * spec)[:spec] if isinstance(spec, int) else f"-{spec[end]}"
                      for name, spec in slots.items()})
    return cases


def check_slots(example, params, template, extra):
    """Problems with the template, the slot specs and the example."""
    problems = []
    names = SLOT.findall(template)
    if sorted(names) != sorted(list(params["slots"]) + extra) or sorted(names) != sorted(example):
        problems.append("template slots, params.slots and example do not agree")
        return problems
    for name, spec in params["slots"].items():
        text = example[name]
        if isinstance(spec, int):
            if len(text) != spec or text.strip("01"):
                problems.append(f"{name}={text!r} is not a {spec}-bit string")
        elif not (text[0] == "-" and spec[0] <= int(text[1:]) <= spec[1]):
            problems.append(f"{name}={text!r} is not a shift amount in {spec}")
    return problems


# ---------------------------------------------------------------- invariants

def moves_do_something(values, params):
    """Shifts leave part of the string; circulates are not whole turns."""
    size = size_of(values, params)
    return all(amount % size != 0 if name.endswith("CIRC") else 1 <= amount < size
               for name, amount in moves(values, params))


def turns_longer(values, params):
    """Some circulate goes further than the string is long, and not by whole turns."""
    size = size_of(values, params)
    return any(name.endswith("CIRC") and amount > size and amount % size != 0
               for name, amount in moves(values, params))


def shift_loses_a_one(values, params):
    """A circulate in place of the shift would give something else."""
    return outcome(values, params) != outcome(
        values, params, change=lambda t: t.replace("SHIFT", "CIRC"))


def precedence_matters(values, params):
    """Both a reversed operator order and a prefix operator over everything give something else."""
    right = outcome(values, params)
    return (right != outcome(values, params, order=REVERSED_ORDER)
            and right != outcome(values, params, loose_prefix=True))


def order_matters(values, params):
    """Applying the prefix operators left to right gives something else."""
    return outcome(values, params) != outcome(values, params, prefix_forward=True)


def direction_matters(values, params):
    """Circulating the other way gives something else."""
    other = {"LCIRC": "RCIRC", "RCIRC": "LCIRC"}
    return outcome(values, params) != outcome(
        values, params, change=lambda t: re.sub("[LR]CIRC", lambda m: other[m[0]], t))


def parentheses_matter(values, params):
    """Leaving out the parentheses gives something else."""
    return outcome(values, params) != outcome(
        values, params, change=lambda t: t.replace("(", "").replace(")", ""))


def exclusive_matters(values, params):
    """OR in place of XOR gives something else."""
    return outcome(values, params) != outcome(
        values, params, change=lambda t: t.replace("⊕", "OR").replace("XOR", "OR"))


COMMON = {
    "operands_mixed": lambda v, p: all(is_mixed(bits) for bits in operands(v, p)),
    "moves_do_something": moves_do_something,
    "order_matters": order_matters,
    "direction_matters": direction_matters,
}


class evaluate:
    """The value of an expression. params: expression, slots."""

    INVARIANTS = {
        **COMMON,
        "operands_differ": lambda v, p: len(set(operands(v, p))) == len(operands(v, p)),
        "answer_mixed": lambda v, p: is_mixed(outcome(v, p)),
        "leading_one_answer": lambda v, p: outcome(v, p)[0] == "1",
        "different_lengths": lambda v, p: len({len(bits) for bits in operands(v, p)}) > 1,
        "padding_matters": lambda v, p: outcome(v, p) != outcome(v, p, pad_left=False),
        "turns_longer": turns_longer,
        "shift_loses_a_one": shift_loses_a_one,
        "precedence_matters": precedence_matters,
        "parentheses_matter": parentheses_matter,
        "exclusive_matters": exclusive_matters,
    }

    @staticmethod
    def sample(draw, params):
        return sample_slots(draw, params["slots"])

    @staticmethod
    def answer(values, params):
        return outcome(values, params)

    @staticmethod
    def check_params(example, params, statement_md):
        problems = check_slots(example, params, params["expression"], [])
        if not problems and f"Evaluate `{fill(params['expression'], example)}`" not in statement_md:
            problems.append("the filled expression is not in the statement")
        return problems

    @staticmethod
    def boundaries(params):
        return edge_slots(params["slots"]) + telling_edges(params)


def edge_strings(size):
    """Operands at an edge: several leading 0s, a single 1, a single 0, two half-and-half strings."""
    half = size // 2
    return ["0" * (size - 1) + "1", "1" + "0" * (size - 1), "0" + "1" * (size - 1),
            "1" * (size - 1) + "0", "0" * (size - half) + "1" * half, "1" * half + "0" * (size - half)]


def telling_edges(params):
    """Edge cases that still tell the right reading from the wrong ones.

    All fillings with edge strings and extreme shift amounts are tried. An invariant that none of them
    can meet (together with the earlier ones) is left out; the others all hold. Answers that start with 1 and
    with 0 are kept apart, so both kinds appear. Then each edge value of each slot is shown once.
    """
    slots = params["slots"]
    choices = [edge_strings(spec) if isinstance(spec, int) else [f"-{end}" for end in spec]
               for spec in slots.values()]
    cases = [dict(zip(slots, filling)) for filling in product(*choices)]
    for name, check in evaluate.INVARIANTS.items():
        if name != "leading_one_answer":
            cases = [v for v in cases if check(v, params)] or cases
    picked = []
    for first in "10":
        group = [v for v in cases if outcome(v, params)[0] == first]
        for slot, options in zip(slots, choices):
            for option in options:
                match = next((v for v in group if v[slot] == option), None)
                if match and match not in picked:
                    picked.append(match)
    return picked


def as_pattern(found):
    """One pattern that stands for exactly these strings, or None."""
    pattern = ""
    for column in zip(*found):
        pattern += column[0] if len(set(column)) == 1 else "*"
    return pattern if found and 2 ** pattern.count("*") == len(found) else None


def solution_count_kept(values, params):
    low, high = params["solutions"]
    return low <= len(solutions(values, params)) <= high


def one_pattern(values, params):
    """The solutions are one pattern with at least one free and at least one fixed bit."""
    pattern = as_pattern(solutions(values, params)) or ""
    return "*" in pattern and pattern.strip("*") != ""


def end_bit_unused(values, params):
    """Two solutions differ only in the first bit or only in the last bit."""
    found = solutions(values, params)
    return any(flip(x[0]) + x[1:] in found or x[:-1] + flip(x[-1]) in found for x in found)


class solve:
    """Every x that fits an equation, by trying them all.

    params: equation ("... = {t}"), width (of x), slots (all except the right-hand side), target (the
    right-hand side's slot), output ("list", "pattern" or "count"), solutions [fewest, most].
    """

    WORDING = {
        "list": ("Find all {width}-bit values of x for which `{equation}`.",),
        "pattern": ("Find all {width}-bit values of x for which `{equation}`.",
                    "as **one pattern**, using `*` for each bit that can be either 0 or 1."),
        "count": ("How many {width}-bit values of x satisfy `{equation}`?",),
    }

    INVARIANTS = {
        **COMMON,
        "target_mixed": lambda v, p: is_mixed(v[p["target"]]),
        "solution_count_kept": solution_count_kept,
        "one_pattern": one_pattern,
        "solutions_mixed": lambda v, p: all(is_mixed(x) for x in solutions(v, p)),
        "end_bit_unused": end_bit_unused,
    }

    @staticmethod
    def with_target(values, params, x):
        """Fill in the right-hand side so that x is a solution."""
        left = params["equation"].split(" = ")[0]
        return {**values, params["target"]: compute(fill(left, values), x)}

    @staticmethod
    def sample(draw, params):
        width = params["width"]
        values = sample_slots(draw, params["slots"])
        return solve.with_target(values, params, format(draw.bits(width), f"0{width}b"))

    @staticmethod
    def answer(values, params):
        found = solutions(values, params)
        if not found:
            return None
        if params["output"] == "count":
            return str(len(found))
        if params["output"] == "pattern":
            return as_pattern(found)
        return ", ".join(found)

    @staticmethod
    def check_params(example, params, statement_md):
        problems = check_slots(example, params, params["equation"], [params["target"]])
        if problems:
            return problems
        if not params["equation"].endswith(f" = {{{params['target']}}}"):
            problems.append("the equation must end with the target slot")
        equation = fill(params["equation"], example)
        for wording in solve.WORDING[params["output"]]:
            phrase = wording.format(width=params["width"], equation=equation)
            if phrase not in statement_md:
                problems.append(f"statement does not contain {phrase!r}")
        return problems

    @staticmethod
    def boundaries(params):
        width = params["width"]
        cases = [solve.with_target(values, params, x)
                 for values in edge_slots(params["slots"])
                 for x in ("0" * width, "1" * width, "1" + "0" * (width - 1))]
        return [case for i, case in enumerate(cases) if case not in cases[:i]]
