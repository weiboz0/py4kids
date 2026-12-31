"""Boolean expressions: `table`, `count`, `tuples` and `simplify`.

The question's structure is a template in `params["expression"]`, such as "~{x1} {o1} {x2}". A slot
whose name starts with `o` holds a two-input operator from `params["operators"]`; every other slot
holds a letter from `params["letters"]`, which are also the letters of the tuples, in order. The
truth-table, simplest-form and key code at the top is shared with `circuits.py`.
"""

import itertools
from functools import lru_cache

from expressions import check_shape, fill, holds, retry, slots_of, valid_fixtures

SIGNS = ("*", "+", "⊕", "⊙")
LEVELS = (("+",), ("⊕", "⊙"), ("*",))
ROW_NAMES = {2: "pairs", 3: "triples", 4: "quadruples"}
SMALL = 1024
TRIES = 2000


# ---- trees: a leaf is a letter, a node is ("~", part) or (operator, left, right)

class Unreadable(Exception):
    """The text is not an expression."""


@lru_cache(maxsize=4096)
def parse(text):
    """The tree of an expression: brackets, `~`, `*`, then `⊕` and `⊙`, then `+`; left to right."""
    tokens = [character for character in text if character != " "]
    position = 0

    def peek():
        return tokens[position] if position < len(tokens) else ""

    def take():
        nonlocal position
        position += 1
        return tokens[position - 1]

    def operand():
        token = peek()
        if token == "~":
            take()
            return ("~", operand())
        if token == "(":
            take()
            tree = level(0)
            if peek() != ")":
                raise Unreadable("a bracket is not closed")
            take()
            return tree
        if not "A" <= token <= "Z":
            raise Unreadable(f"a letter is missing before {token!r}")
        return take()

    def level(number):
        if number == len(LEVELS):
            return operand()
        tree = level(number + 1)
        while peek() in LEVELS[number]:
            operator = take()
            tree = (operator, tree, level(number + 1))
        return tree

    tree = level(0)
    if position != len(tokens):
        raise Unreadable(f"{tokens[position]!r} follows the expression")
    return tree


def leaves(tree):
    """The letters of a tree, from left to right, with repeats."""
    if isinstance(tree, str):
        return [tree]
    return [letter for part in tree[1:] for letter in leaves(part)]


def opposite(tree):
    """The tree with one more `~`, where two in a row cancel."""
    return tree[1] if tree[0] == "~" else ("~", tree)


def cancel(tree):
    """The tree without any `~~`."""
    if isinstance(tree, str):
        return tree
    if tree[0] == "~":
        return opposite(cancel(tree[1]))
    return (tree[0], cancel(tree[1]), cancel(tree[2]))


def run_of(tree, operator):
    """The operands of a run of one operator, brackets around part of the run ignored."""
    if tree[0] == operator:
        return run_of(tree[1], operator) + run_of(tree[2], operator)
    return [tree]


@lru_cache(maxsize=16384)
def key_of(tree):
    """A tree without `~~`, written with each run of one operator flattened and sorted."""
    if isinstance(tree, str):
        return tree
    if tree[0] == "~":
        return "~" + key_of(tree[1])
    return "(" + f" {tree[0]} ".join(sorted(key_of(part) for part in run_of(tree, tree[0]))) + ")"


def tree_key(tree):
    """The key of any tree."""
    return key_of(cancel(tree))


def joined(tree):
    """For every two-input operator of a tree without `~~`: (operator, the operands to compare).

    That is the whole run for `*` and `+`, and the two sides for the other operators.
    """
    if isinstance(tree, str):
        return []
    found = [pair for part in tree[1:] for pair in joined(part)]
    if tree[0] == "~":
        return found
    operands = run_of(tree, tree[0]) if tree[0] in "*+" else [tree[1], tree[2]]
    return [*found, (tree[0], operands)]


def has_repeat(tree):
    """True when an operator joins an operand to itself."""
    runs = [[key_of(part) for part in operands] for _, operands in joined(cancel(tree))]
    return any(len(dict.fromkeys(keys)) < len(keys) for keys in runs)


def has_opposites(tree):
    """True when an operator joins an operand to its `~` form."""
    for _, operands in joined(cancel(tree)):
        keys = [key_of(part) for part in operands]
        if any(key_of(opposite(part)) in keys for part in operands):
            return True
    return False


# ---- truth tables: a column is a whole number of 2**n bits, the top row the highest bit

@lru_cache(maxsize=64)
def letter_columns(count):
    """The columns of the letters themselves, the first letter changing slowest."""
    columns = []
    for place in range(count):
        column = 0
        for row in range(2 ** count):
            column = column * 2 + (row >> (count - 1 - place) & 1)
        columns.append(column)
    return tuple(columns)


@lru_cache(maxsize=16384)
def column_of(tree, letters):
    """The result column of a tree over a tuple of letters."""
    if isinstance(tree, str):
        return letter_columns(len(letters))[letters.index(tree)]
    full = 2 ** 2 ** len(letters) - 1
    first = column_of(tree[1], letters)
    if tree[0] == "~":
        return full ^ first
    second = column_of(tree[2], letters)
    if tree[0] == "*":
        return first & second
    if tree[0] == "+":
        return first | second
    return first ^ second if tree[0] == "⊕" else full ^ first ^ second


def bits_of(column, count):
    """A column as text, one digit a row, top to bottom."""
    return format(column, f"0{2 ** count}b")


def rows_with(column, count, wanted):
    """The rows, as text like "010", whose value is the wanted digit, in counting-up order."""
    bits = bits_of(column, count)
    return [format(row, f"0{count}b") for row in range(2 ** count) if bits[row] == wanted]


def letters_that_matter(column, count):
    """How many letters change the value in some row."""
    bits = bits_of(column, count)
    steps = [2 ** (count - 1 - place) for place in range(count)]
    return sum(any(bits[row] != bits[row ^ step] for row in range(2 ** count)) for step in steps)


# ---- simplest forms: a product has one entry a letter, 1 plain, 0 with `~`, None left out

@lru_cache(maxsize=64)
def all_products(count):
    """Every product over `count` letters, as (entries, column)."""
    full, columns = 2 ** 2 ** count - 1, letter_columns(count)
    found = []
    for entries in itertools.product((1, 0, None), repeat=count):
        column = full
        for entry, letter in zip(entries, columns):
            if entry is not None:
                column &= letter if entry else full ^ letter
        found.append((entries, column))
    return tuple(found)


def shortest_products(column, count):
    """The products that imply the column and stop doing so when any letter is dropped."""
    fits = {entries: covered for entries, covered in all_products(count) if covered & ~column == 0}
    return [(entries, covered) for entries, covered in fits.items()
            if not any(entries[place] is not None
                       and entries[:place] + (None,) + entries[place + 1:] in fits
                       for place in range(count))]


@lru_cache(maxsize=4096)
def simplest_forms(column, count):
    """All sums of products with the fewest products, then the fewest letters."""
    products = shortest_products(column, count)
    needed, covered = [], 0
    for row in range(2 ** count):
        holders = [product for product in products if product[1] >> row & 1]
        if len(holders) == 1 and holders[0] not in needed:
            needed.append(holders[0])
            covered |= holders[0][1]
    others = [product for product in products if product not in needed]
    for size in range(len(others) + 1):
        covers = []
        for extra in itertools.combinations(others, size):
            total = covered
            for _, more in extra:
                total |= more
            if total == column:
                covers.append([entries for entries, _ in (*needed, *extra)])
        if covers:
            lengths = [sum(entry is not None for entries in cover for entry in entries)
                       for cover in covers]
            return tuple(tuple(cover) for cover, length in zip(covers, lengths)
                         if length == min(lengths))
    return ()


def form_text(cover, letters):
    """A sum of products in the order of the answer format."""
    products = sorted([(letter, 1 - entry) for letter, entry in zip(letters, entries)
                       if entry is not None] for entries in cover)
    if not products:
        return "0"
    return " + ".join(" * ".join("~" * barred + letter for letter, barred in product) or "1"
                      for product in products)


def simplest_text(column, letters):
    """The simplest form, or None when there is more than one."""
    forms = simplest_forms(column, len(letters))
    return form_text(forms[0], letters) if len(forms) == 1 else None


def tuples_text(column, count, wanted):
    """The rows with the wanted digit as tuples, or NONE."""
    rows = rows_with(column, count, wanted)
    return ", ".join("(" + ",".join(row) + ")" for row in rows) or "NONE"


# ---- rules, shared with the circuits

def tree_rules(tree_of):
    """The rules on a question's tree; `tree_of(values, params)` is None when there is no tree."""

    def rule(test):
        def checked(values, params):
            tree = tree_of(values, params)
            return tree is not None and test(tree, column_of(tree, tuple(params["letters"])), params)
        return checked

    def matter(column, params):
        return letters_that_matter(column, len(params["letters"]))

    def simple_enough(tree, column, params):
        forms = simplest_forms(column, len(params["letters"]))
        return len(forms) == 1 and len(forms[0]) <= params["max_products"]

    def few_tuples(tree, column, params):
        rows = rows_with(column, len(params["letters"]), digit_of(params))
        return params["tuples"][0] <= len(rows) <= params["tuples"][1]

    return {
        "not_constant": rule(lambda tree, column, params:
                             0 < column < 2 ** 2 ** len(params["letters"]) - 1),
        "all_letters_used": rule(lambda tree, column, params:
                                 sorted(dict.fromkeys(leaves(tree))) == sorted(params["letters"])),
        "enough_letters_matter": rule(lambda tree, column, params:
                                      matter(column, params) >= params["letters_that_matter"]),
        "exact_letters_matter": rule(lambda tree, column, params:
                                     matter(column, params) == params["letters_that_matter"]),
        "no_repeats": rule(lambda tree, column, params: not has_repeat(tree)),
        "no_opposites": rule(lambda tree, column, params: not has_opposites(tree)),
        "few_tuples": rule(few_tuples),
        "one_simplest_form": rule(simple_enough),
    }


def digit_of(params):
    """The digit asked for: 1 for TRUE, 0 for FALSE."""
    return "1" if params["wanted"] == "TRUE" else "0"


# ---- drawing, shared with the other modules

class Walk:
    """A fixed sequence of choices with the sampler's `below` and `pick`, for fixtures and checks."""

    def __init__(self, seed):
        self.state = seed

    def below(self, n):
        self.state = (self.state * 1103515245 + 12345) % 2 ** 31
        return (self.state >> 8) % n

    def pick(self, sequence):
        return sequence[self.below(len(sequence))]


class LongWalk(Walk):
    """A walk that uses the high part of its state, so that it does not come round again early."""

    def below(self, n):
        self.state = (self.state * 1103515245 + 12345) % 2 ** 31
        return self.state * n >> 31


def target_of(draw, params):
    """An answer picked by weight, or None when the item has no weights."""
    weights = {str(name): weight for name, weight in params.get("weights", {}).items()}
    if not weights:
        return None
    left = draw.below(sum(weights.values()))
    for name in sorted(weights):
        left -= weights[name]
        if left < 0:
            return name


def valid_versions(family, params, choices):
    """Every valid version in a fixed order, or None when there are too many to look through."""
    size = 1
    for options in choices.values():
        size *= len(options)
    if size > SMALL:
        return None
    versions = (dict(zip(choices, picked)) for picked in itertools.product(*choices.values()))
    return [values for values in versions if holds(family, values, params)]


def draw_version(family, draw, params, choices, make):
    """A valid version, with the target answer when the item has weights."""
    target = target_of(draw, params)

    def on_target(values):
        return target is None or family.answer(values, params) == target

    listed = valid_versions(family, params, choices)
    if listed is not None:
        listed = [values for values in listed if on_target(values)]
        return draw.pick(listed) if listed else make()
    values = retry(make, lambda values: holds(family, values, params) and on_target(values), TRIES)
    if target is None or (holds(family, values, params) and on_target(values)):
        return values
    return retry(make, lambda values: holds(family, values, params), TRIES)


def extremes(family, params, choices, measure):
    """The valid versions with the lowest and the highest measure among many."""
    plain = {name: value for name, value in params.items() if name != "weights"}
    found = valid_versions(family, plain, choices)
    if found is None:
        walk = Walk(1)
        found = [family.sample(walk, plain) for _ in range(60)]
        found = [values for values in found if holds(family, values, plain)]
    if not found:
        return []
    return valid_fixtures(family, params, list(choices),
                          [min(found, key=measure), max(found, key=measure)])


def check_weights(family, params):
    """Problems with the weights: each is a positive whole number, for an answer that can be drawn."""
    if "weights" not in params:
        return []
    weights = params["weights"]
    if not isinstance(weights, dict) or not weights:
        return ["weights must name at least one answer"]
    problems = []
    for name, weight in weights.items():
        if type(weight) is not int or weight < 1:
            problems.append(f"the weight of {name} is not a positive whole number")
            continue
        one, walk = {**params, "weights": {name: 1}}, LongWalk(1)
        tries = [family.sample(walk, one) for _ in range(3)]
        if not any(holds(family, values, one) and family.answer(values, one) == str(name)
                   for values in tries):
            problems.append(f"the family cannot reach the answer {name}")
    return problems


# ---- the expression in an item

def expression_tree(values, params):
    """The tree of the filled template, or None when a slot holds something it may not."""
    choices = slot_choices(params)
    if any(values.get(name) not in options for name, options in choices.items()):
        return None
    try:
        return parse(fill(params["expression"], values))
    except Unreadable:
        return None


def slot_choices(params):
    """What each slot may hold, in the order of the template."""
    return {name: params["operators"] if name.startswith("o") else params["letters"]
            for name in slots_of(params["expression"])}


def column(values, params):
    """The result column of the filled expression."""
    return column_of(expression_tree(values, params), tuple(params["letters"]))


RULES = tree_rules(expression_tree)


def draw_expression(family, draw, params):
    """A letter or an operator for every slot."""
    choices = slot_choices(params)
    return draw_version(family, draw, params, choices, lambda: {
        name: draw.pick(options) for name, options in choices.items()})


def true_rows(params):
    """A measure for `extremes`: the number of TRUE rows."""
    return lambda values: column(values, params).bit_count()


def expression_key(values, params):
    """The expression with its runs flattened and sorted."""
    return tree_key(expression_tree(values, params))


def rows_sentence(count):
    """How a table question gives the order of its rows."""
    if count == 2:
        return "with the rows in the order `(0,0)`, `(0,1)`, `(1,0)`, `(1,1)`"
    return "with the eight rows in counting-up order, from `(0,0,0)` to `(1,1,1)`"


def tuple_of_letters(params):
    """The letters as the statement lists them, such as (A,B,C)."""
    return "(" + ",".join(params["letters"]) + ")"


def check_question(params):
    """Problems with the values of the params that the expressions and the circuits share."""
    letters, problems = params["letters"], []
    if letters != sorted(dict.fromkeys(letters)) or not 2 <= len(letters) <= 4:
        problems.append("letters must be two to four different letters in alphabetical order")
    if not 1 <= params["letters_that_matter"] <= len(letters):
        problems.append("letters_that_matter is out of range")
    if params.get("wanted", "TRUE") not in ("TRUE", "FALSE"):
        problems.append("wanted must be TRUE or FALSE")
    if "tuples" in params and not 1 <= params["tuples"][0] <= params["tuples"][1] < 2 ** len(letters) + 1:
        problems.append("tuples must be a lowest and a highest number of rows")
    if params.get("max_products", 1) < 1:
        problems.append("max_products must be at least 1")
    return problems


def check_expression(family, example, params, statement_md, extra, sentence, optional=()):
    """Problems between the params and the statement of an expression item."""
    required = ("expression", "letters", "operators", "letters_that_matter", *extra)
    problems = check_shape(family, example, params, slots_of(params.get("expression", "")),
                           required, optional)
    if problems:
        return problems
    problems = check_question(params)
    offered = params["operators"]
    if len(offered) < 2 or offered != [sign for sign in SIGNS if sign in offered]:
        problems.append("operators must be two or more of the four signs, in their usual order")
    tree = expression_tree(example, params)
    if tree is None:
        return [*problems, "the example does not give an expression"]
    if sorted(dict.fromkeys(leaves(tree))) != params["letters"]:
        problems.append("letters are not the letters of the expression")
    expected = sentence(fill(params["expression"], example))
    if statement_md.strip() != expected:
        problems.append(f"the statement is not: {expected}")
    return problems or check_weights(family, params)


class table:
    """The result column of an expression."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Letters and operators that pass the item's rules."""
        return draw_expression(table, draw, params)

    def answer(values, params):
        """One digit a row, from top to bottom."""
        return bits_of(column(values, params), len(params["letters"]))

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        rows = rows_sentence(len(params.get("letters", [])))
        problems = check_expression(
            table, example, params, statement_md, (),
            lambda shown: f"Build the truth table of `{shown}`.\nGive its result column, {rows}.")
        if len(params.get("letters", [])) not in (2, 3):
            problems.append("a table needs two or three letters")
        return problems

    def boundaries(params):
        """The fewest and the most TRUE rows."""
        return extremes(table, params, slot_choices(params), true_rows(params))

    key = expression_key


class count:
    """The number of rows that make an expression TRUE, or FALSE."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Letters and operators that pass the item's rules."""
        return draw_expression(count, draw, params)

    def answer(values, params):
        """The number of rows with the wanted value."""
        return str(len(rows_with(column(values, params), len(params["letters"]), digit_of(params))))

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        return check_expression(
            count, example, params, statement_md, ("wanted",),
            lambda shown: f"How many ordered {ROW_NAMES[len(params['letters'])]} "
                          f"`{tuple_of_letters(params)}` make `{shown}` {params['wanted']}?",
            ("weights",))

    def boundaries(params):
        """The fewest and the most TRUE rows."""
        return extremes(count, params, slot_choices(params), true_rows(params))

    key = expression_key


class tuples:
    """The rows that make an expression TRUE, or FALSE."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Letters and operators that pass the item's rules."""
        return draw_expression(tuples, draw, params)

    def answer(values, params):
        """The tuples in counting-up order."""
        return tuples_text(column(values, params), len(params["letters"]), digit_of(params))

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        return check_expression(
            tuples, example, params, statement_md, ("wanted", "tuples"),
            lambda shown: f"Find all ordered {ROW_NAMES[len(params['letters'])]} "
                          f"`{tuple_of_letters(params)}` that make `{shown}` {params['wanted']}.")

    def boundaries(params):
        """The fewest and the most TRUE rows."""
        return extremes(tuples, params, slot_choices(params), true_rows(params))

    key = expression_key


class simplify:
    """The simplest sum of products."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Letters and operators that pass the item's rules."""
        return draw_expression(simplify, draw, params)

    def answer(values, params):
        """The simplest form, or None when there are two."""
        return simplest_text(column(values, params), params["letters"])

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        return check_expression(simplify, example, params, statement_md, ("max_products",),
                                lambda shown: f"Simplify `{shown}` as a sum of products.",
                                ("weights",))

    def boundaries(params):
        """The shortest and the longest answer."""
        return extremes(simplify, params, slot_choices(params),
                        lambda values: len(simplify.answer(values, params)))

    key = expression_key
