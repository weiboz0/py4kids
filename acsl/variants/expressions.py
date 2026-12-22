"""Infix, prefix and postfix expressions: `evaluate` and `convert`.

The question's structure is a template in `params["expression"]`, such as "{a} {b} + {c} *". A slot is
either a number (listed in `params["ranges"]` with its lowest and highest value) or a letter (listed in
`params["letters"]`). All arithmetic is exact. The small helpers at the top are shared with the
other modules.
"""

import itertools
import re
from fractions import Fraction

SLOT = re.compile(r"\{([a-z][a-z0-9_]*)\}")
LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
LEVEL = {"+": 1, "-": 1, "*": 2, "/": 2, "↑": 3}
NOTATIONS = ("infix", "prefix", "postfix")
LARGEST = 1000


# ---- helpers shared by the families

def slots_of(template):
    """The slot names in a template (or in nested lists of templates), each once, in order."""
    if isinstance(template, str):
        return list(dict.fromkeys(SLOT.findall(template)))
    if isinstance(template, (list, tuple)):
        return list(dict.fromkeys(name for part in template for name in slots_of(part)))
    return []


def fill(template, values):
    """The template with every slot replaced by its value."""
    return SLOT.sub(lambda match: values[match.group(1)], template)


def holds(family, values, params):
    """True when the values pass every rule in `params["rules"]` and have an answer."""
    return (all(family.INVARIANTS[name](values, params) for name in params["rules"])
            and family.answer(values, params) is not None)


def retry(make, accept, tries):
    """The first made value that is accepted; the last one made when none is."""
    values = make()
    for _ in range(tries):
        if accept(values):
            break
        values = make()
    return values


def first_valid(candidates, accept, limit=50000):
    """A list with the first accepted candidate, or an empty list."""
    for values in itertools.islice(candidates, limit):
        if accept(values):
            return [values]
    return []


def valid_fixtures(family, params, slots, fixtures):
    """The fixtures that fill every slot, keep the item's rules and have an answer."""
    return [values for values in unique(fixtures)
            if sorted(values) == sorted(slots) and holds(family, values, params)]


def unique(fixtures):
    """The fixtures without repeats, in order."""
    kept = []
    for values in fixtures:
        if values not in kept:
            kept.append(values)
    return kept


def draw_distinct(draw, pool, size):
    """`size` different elements of an ordered pool."""
    left = list(pool)
    return [left.pop(draw.below(len(left))) for _ in range(size)]


def check_shape(family, example, params, slots, required, optional=()):
    """Problems with the parameter names, the rule names and the slot names."""
    problems = [f"missing parameter {key}" for key in ("rules", *required) if key not in params]
    known = ("rules", *required, *optional)
    problems += [f"unknown parameter {key}" for key in params if key not in known]
    problems += [f"unknown rule {name}" for name in params.get("rules", [])
                 if name not in family.INVARIANTS]
    if sorted(example) != sorted(slots):
        problems.append(f"the example has slots {sorted(example)}, the structure has {sorted(slots)}")
    return problems


def whole_number(text):
    """The value of a plain numeral with no leading zero, or None."""
    return int(text) if re.fullmatch(r"0|[1-9][0-9]{0,5}", text) else None


# ---- trees: a leaf is a string, a node is (operator, left, right)

class Undefined(Exception):
    """The expression cannot be read, or has no value."""


def parse_postfix(tokens):
    """The tree of a postfix expression."""
    stack = []
    for token in tokens:
        if token in LEVEL:
            if len(stack) < 2:
                raise Undefined("an operator has too few operands")
            right, left = stack.pop(), stack.pop()
            stack.append((token, left, right))
        else:
            stack.append(token)
    if len(stack) != 1:
        raise Undefined("operands are left over")
    return stack[0]


def parse_prefix(tokens):
    """The tree of a prefix expression."""
    def read(at):
        if at >= len(tokens):
            raise Undefined("an operator has too few operands")
        if tokens[at] not in LEVEL:
            return tokens[at], at + 1
        left, after_left = read(at + 1)
        right, end = read(after_left)
        return (tokens[at], left, right), end

    tree, end = read(0)
    if end != len(tokens):
        raise Undefined("operands are left over")
    return tree


def parse_infix(tokens, rightmost_first=False):
    """The tree of an infix expression; one level is done left to right unless told otherwise."""
    position = 0

    def peek():
        return tokens[position] if position < len(tokens) else ""

    def take():
        nonlocal position
        position += 1
        return tokens[position - 1]

    def operand():
        token = peek()
        if token == "(":
            take()
            tree = level(1)
            if peek() != ")":
                raise Undefined("a bracket is not closed")
            take()
            return tree
        if not token or token in LEVEL or token == ")":
            raise Undefined("an operand is missing")
        return take()

    def level(number):
        if number > 3:
            return operand()
        parts, operators = [level(number + 1)], []
        while LEVEL.get(peek()) == number:
            operators.append(take())
            parts.append(level(number + 1))
        if number == 3 and len(operators) > 1:
            raise Undefined("powers are chained without brackets")
        if rightmost_first:
            tree = parts[-1]
            for operator, left in zip(reversed(operators), reversed(parts[:-1])):
                tree = (operator, left, tree)
            return tree
        tree = parts[0]
        for operator, right in zip(operators, parts[1:]):
            tree = (operator, tree, right)
        return tree

    tree = level(1)
    if position != len(tokens):
        raise Undefined("something follows the expression")
    return tree


def read_tokens(text, notation):
    """The tokens of an expression, with `^` read as `↑`."""
    text = text.replace("^", "↑")
    tokens = re.findall(r"[0-9]+|[^ ]", text) if notation == "infix" else text.split(" ")
    allowed = r"0|[1-9][0-9]*|[A-Z]|[↑*/+()-]" if notation == "infix" else r"0|[1-9][0-9]*|[A-Z]|[↑*/+-]"
    for token in tokens:
        if not re.fullmatch(allowed, token):
            raise Undefined(f"{token!r} is not a number, a letter or an operator")
    return tokens


def parse(text, notation):
    """The tree of an expression written in one of the three notations."""
    readers = {"infix": parse_infix, "prefix": parse_prefix, "postfix": parse_postfix}
    return readers[notation](read_tokens(text, notation))


def tokens_of(tree, notation):
    """The tokens of a tree, in the canonical spelling of a notation."""
    if isinstance(tree, str):
        return [tree]
    operator, left, right = tree
    first, second = tokens_of(left, notation), tokens_of(right, notation)
    if notation == "prefix":
        return [operator, *first, *second]
    if notation == "postfix":
        return [*first, *second, operator]
    return ["(", *first, operator, *second, ")"]


def apply(operator, left, right):
    """One exact step of arithmetic."""
    if operator == "+":
        return left + right
    if operator == "-":
        return left - right
    if operator == "*":
        return left * right
    if operator == "/":
        if right == 0:
            raise Undefined("division by 0")
        return left / right
    if left < 0 or right < 0 or right.denominator != 1 or right > 20 or left == right == 0:
        raise Undefined("a power outside the rules")
    return left ** int(right)


def steps(tree, letters):
    """Every step as (operator, left value, right value, value); a leaf's operator is ""."""
    if isinstance(tree, str):
        text = letters.get(tree, tree)
        if whole_number(text) is None:
            raise Undefined(f"{tree} has no value")
        return [("", None, None, Fraction(int(text)))]
    operator, left, right = tree
    before = steps(left, letters)
    after = steps(right, letters)
    a, b = before[-1][3], after[-1][3]
    return [*before, *after, (operator, a, b, apply(operator, a, b))]


def places(value):
    """How many decimal places an exact value needs, or None when it never terminates."""
    left, counts = value.denominator, []
    for factor in (2, 5):
        counts.append(0)
        while left % factor == 0:
            left //= factor
            counts[-1] += 1
    return max(counts) if left == 1 else None


def decimal_text(value):
    """A value as a decimal, with no `.0`; None when it never terminates."""
    count = places(value)
    if count is None:
        return None
    digits = str(abs(value.numerator) * 10 ** count // value.denominator).rjust(count + 1, "0")
    text = digits if count == 0 else f"{digits[:-count]}.{digits[-count:]}"
    return f"-{text}" if value < 0 else text


# ---- reading an item

def notation_of(params):
    """The notation the question is written in."""
    return params.get("notation") or params["source"]


def all_steps(values, params):
    """The steps of the filled expression, or None when it is undefined or a letter has two values."""
    given = [(fill(name, values), fill(value, values)) for name, value in params.get("assign", [])]
    letters = dict(given)
    if len(letters) < len(given):
        return None
    try:
        return steps(parse(fill(params["expression"], values), notation_of(params)), letters)
    except Undefined:
        return None


def every_step(test):
    """A rule: the expression is defined, and each of its steps passes the test."""
    def rule(values, params):
        found = all_steps(values, params)
        return found is not None and all(test(*step) for step in found)
    return rule


def answer_rule(test):
    """A rule: the expression is defined, and its value passes the test."""
    def rule(values, params):
        found = all_steps(values, params)
        return found is not None and test(found[-1][3])
    return rule


def in_range(values, params):
    """Each number is a plain numeral inside the range of its slot."""
    numbers = {name: whole_number(values[name]) for name in params["ranges"]}
    return all(number is not None and params["ranges"][name][0] <= number <= params["ranges"][name][1]
               for name, number in numbers.items())


def two_digit_operand(values, params):
    """At least one number, drawn or fixed, has two digits."""
    fixed = re.findall(r"[0-9]+", SLOT.sub(" ", params["expression"]))
    numbers = [values[name] for name in params["ranges"]] + fixed
    return any(re.fullmatch(r"[1-9][0-9]", number) for number in numbers)


def order_matters(values, params):
    """Working one level from right to left gives another value."""
    try:
        tokens = read_tokens(fill(params["expression"], values), "infix")
        usual = steps(parse_infix(tokens), {})[-1][3]
        reverse = steps(parse_infix(tokens, rightmost_first=True), {})[-1][3]
    except Undefined:
        return False
    return usual != reverse


def distinct_letters(values, params):
    """The letters, drawn and fixed, are different capitals, and none is I or O."""
    drawn = [values[name] for name in params["letters"]]
    fixed = re.findall(r"[A-Z]", SLOT.sub("", params["expression"]))
    letters = drawn + list(dict.fromkeys(fixed))
    return (all(len(letter) == 1 and letter in LETTERS for letter in letters)
            and len(dict.fromkeys(letters)) == len(letters))


RULES = {
    "in_range": in_range,
    "elementary_limits": every_step(
        lambda operator, left, right, value:
            1 <= value <= 9 if operator == "" else right in (1, 2) or operator not in "/↑"),
    "exact_divisions": every_step(lambda operator, left, right, value: value.denominator == 1),
    "divisions_terminate": every_step(lambda operator, left, right, value: places(value) is not None),
    "short_decimals": every_step(
        lambda operator, left, right, value: places(value) is not None and places(value) <= 3),
    "defined": every_step(lambda operator, left, right, value: True),
    "small_values": every_step(lambda operator, left, right, value: abs(value) <= LARGEST),
    "no_negative": every_step(lambda operator, left, right, value: value >= 0),
    "whole_answer": answer_rule(lambda value: value.denominator == 1),
    "answer_not_whole": answer_rule(lambda value: value.denominator != 1),
    "two_digit_operand": two_digit_operand,
    "order_matters": order_matters,
    "distinct_letters": distinct_letters,
}


def free_letters(params):
    """The letters a slot may hold: those that are not fixed in the template."""
    fixed = SLOT.sub("", params["expression"])
    return [letter for letter in LETTERS if letter not in fixed]


def draw_values(draw, params):
    """One value for every slot: numbers from their ranges, letters all different."""
    values = {name: str(low + draw.below(high - low + 1))
              for name, (low, high) in params["ranges"].items()}
    names = params.get("letters", [])
    letters = draw_distinct(draw, free_letters(params), len(names))
    if "assign" in params:
        letters.sort()
    return {**values, **dict(zip(names, letters))}


def scan_numbers(ranges, downward, extra):
    """Every choice of numbers, from the low end or from the high end, with the extra values added."""
    choices = [range(high, low - 1, -1) if downward else range(low, high + 1)
               for low, high in ranges.values()]
    for numbers in itertools.product(*choices):
        yield {**dict(zip(ranges, map(str, numbers))), **extra}


def edge_fixtures(family, params):
    """The first valid choice from the low end and from the high end."""
    names, letters = params.get("letters", []), free_letters(params)
    if len(names) > len(letters):
        return []
    last = letters[-len(names):] if "assign" in params else letters[::-1]
    found = []
    for downward, order in ((False, letters), (True, last)):
        extra = dict(zip(names, order))
        found += first_valid(scan_numbers(params["ranges"], downward, extra),
                             lambda values: holds(family, values, params))
    return unique(found)


def check_values(example, params):
    """Problems with what the slots can hold, and with rules that need values the letters lack."""
    problems = []
    if len(params.get("letters", [])) > len(free_letters(params)):
        problems.append("there are more letter slots than letters")
    named = [fill(name, example) for name, _ in params.get("assign", [])]
    if any(name not in LETTERS or len(name) != 1 for name in named) or len(dict.fromkeys(named)) < len(named):
        problems.append("each assigned name must be one letter, given a value once")
    needs_values = [name for name in params["rules"]
                    if name not in ("in_range", "distinct_letters", "two_digit_operand")]
    if needs_values and all_steps(example, params) is None:
        problems.append(f"the expression has no value, so these rules cannot hold: {needs_values}")
    return problems


def check_expression(family, example, params, statement_md, required, optional, sentence):
    """The problems both families can have: names, slot kinds, notation and wording."""
    slots = slots_of([params.get("expression", ""), params.get("assign", [])])
    problems = check_shape(family, example, params, slots, ("expression", "ranges", *required), optional)
    if problems:
        return problems
    kinds = [*params["ranges"], *params.get("letters", [])]
    if sorted(kinds) != sorted(slots):
        problems.append("each slot must be in exactly one of ranges and letters")
    if notation_of(params) not in NOTATIONS:
        return [*problems, f"unknown notation {notation_of(params)}"]
    try:
        parse(fill(params["expression"], example), notation_of(params))
    except Undefined as error:
        return [*problems, f"the expression cannot be read: {error}"]
    problems += check_values(example, params)
    expected = sentence(fill(params["expression"], example))
    if statement_md.strip() != expected:
        problems.append(f"the statement is not: {expected}")
    return problems


class evaluate:
    """The value of a prefix or postfix expression."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Numbers for every slot that pass the item's rules."""
        return retry(lambda: draw_values(draw, params),
                     lambda values: holds(evaluate, values, params), 500)

    def answer(values, params):
        """The exact value, as a whole number or a decimal."""
        found = all_steps(values, params)
        return None if found is None else decimal_text(found[-1][3])

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        def sentence(shown):
            given = [f"{fill(name, example)} = {fill(value, example)}"
                     for name, value in params.get("assign", [])]
            listed = " and ".join([", ".join(given[:-1]), given[-1]] if len(given) > 1 else given)
            when = f" when {listed}" if given else ""
            text = f"Evaluate the {params['notation']} expression `{shown}`{when}."
            if "also_written" in params:
                again = re.sub(r"[↑^]", lambda match: params["also_written"], shown)
                text += f"\n(On the Elementary test this is written `{again}`.)"
            return text

        problems = check_expression(evaluate, example, params, statement_md, ("notation",),
                                    ("letters", "assign", "also_written"), sentence)
        if params.get("notation") == "infix":
            problems.append("evaluate reads prefix and postfix only")
        return problems

    def boundaries(params):
        """The lowest and the highest valid numbers."""
        return edge_fixtures(evaluate, params)


class convert:
    """An expression written in another notation, with its operands in their original order."""

    INVARIANTS = RULES

    def sample(draw, params):
        """A value for every slot that passes the item's rules."""
        return retry(lambda: draw_values(draw, params),
                     lambda values: holds(convert, values, params), 500)

    def answer(values, params):
        """The canonical spelling: one space between tokens, and `↑` for a power."""
        try:
            tree = parse(fill(params["expression"], values), params["source"])
        except Undefined:
            return None
        return " ".join(tokens_of(tree, params["target"]))

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        problems = check_expression(
            convert, example, params, statement_md, ("source", "target"), ("letters",),
            lambda shown: f"Write the {params['source']} expression `{shown}` in {params['target']}.")
        if params.get("target") not in ("prefix", "postfix"):
            problems.append("the target must be prefix or postfix")
        if params.get("target") == params.get("source"):
            problems.append("the source and the target are the same")
        return problems

    def boundaries(params):
        """The lowest and the highest valid slots."""
        return edge_fixtures(convert, params)
