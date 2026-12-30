"""Functions defined by cases: the interpreter, and the families `value` and `calls`.

The definitions are a template in `params["definition"]`, with a slot such as "{a}" where a one-digit
number stands. The first call is a template in `params["call"]`, such as "f({n})". What a slot may
hold is in `params["ranges"]` (lowest and highest number) or `params["sizes"]` (lowest and highest
size of a number with either sign).

`value` asks for the value of the first call. With `params["table_hint"]` the question has a hint
about a table; with `params["weights"]` (answer -> whole number) `sample` picks its answer first.
`calls` asks for the number of calls. `params["children"]` lists the slots that hold the arguments of
the two calls that the first call makes; they follow from the first call and have no range.
"""

import re
from functools import lru_cache

from assembly import check_domains, draw_values, is_number, pools, scan, within
from expressions import SLOT, check_shape, fill, first_valid, holds, retry, slots_of, unique

BIGGEST = 9999
MOST_CALLS = 3000
DEEPEST = 60
COMPARISONS = ("<", "<=", ">", ">=", "=", "!=")
KEYS = ("reached_rows", "unordered_arguments", "size_of_arguments")
TOKEN = re.compile(r" *(?:([0-9]+)|([a-z]+)|(<=|>=|!=|[-<>=*+/(),]))")
FIRST_ROW = re.compile(r"(([a-z])\(([a-z](?:, [a-z])*)\) = )\{ (.*?) +if (.*)")
NEXT_ROW = re.compile(r"( +)\{ (.*?) +if (.*)")
CALL = re.compile(r"([a-z])\(([^()]*)\)")
FORMAT = "Give your answer as a plain whole number"


class DefinitionError(ValueError):
    """The text is not a definition in the cases notation."""


class Undefined(Exception):
    """The call has no value under the rules, or needs too much work."""


# ---- reading a definition

def split_rows(text):
    """The functions of a text, or of a template, as (name, variables, [(value, condition)])."""
    functions = []
    for block in text.rstrip("\n").split("\n\n"):
        lines = block.split("\n")
        first = FIRST_ROW.fullmatch(lines[0])
        if not first:
            raise DefinitionError(f"not the first row of a definition: {lines[0]!r}")
        head, name, variables, *row = first.groups()
        rows = [tuple(row)]
        for line in lines[1:]:
            found = NEXT_ROW.fullmatch(line)
            if not found or len(found.group(1)) != len(head):
                raise DefinitionError(f"not a row of the definition of {name}: {line!r}")
            rows.append(found.groups()[1:])
        functions.append((name, variables.split(", "), rows))
    return functions


def tokens_of(text):
    """The tokens of a value or a condition."""
    tokens, at = [], 0
    while at < len(text):
        found = TOKEN.match(text, at)
        if not found:
            raise DefinitionError(f"unknown sign in {text!r}")
        number, word, sign = found.groups()
        if number and number != str(int(number)):
            raise DefinitionError(f"a number with a leading zero in {text!r}")
        tokens.append(number or word or sign)
        at = found.end()
    return tokens


class Reader:
    """Reads one value or one condition into a tree.

    A tree is ("number", n), ("name", x), ("abs", tree), ("call", f, trees), or (sign, left, right)
    where the sign is an operator, `floor`, `mod`, a comparison, `and` or `or`.
    """

    def __init__(self, text, variables, sizes):
        self.text, self.variables, self.sizes = text, variables, sizes
        self.tokens, self.at = tokens_of(text), 0
        self.calls_allowed = True

    def peek(self):
        return self.tokens[self.at] if self.at < len(self.tokens) else ""

    def take(self, wanted=None):
        token = self.peek()
        if token == "" or wanted not in (None, token):
            raise DefinitionError(f"{wanted or 'more'} is missing in {self.text!r}")
        self.at += 1
        return token

    def finish(self, tree):
        """The tree, when nothing is left over."""
        if self.peek():
            raise DefinitionError(f"{self.peek()!r} is not expected in {self.text!r}")
        return tree

    def value(self):
        """A whole value."""
        return self.finish(self.sum())

    def condition(self):
        """One comparison, or two joined by `and` or `or`. It holds no call."""
        self.calls_allowed = False
        tree = self.comparison()
        if self.peek() in ("and", "or"):
            tree = (self.take(), tree, self.comparison())
        return self.finish(tree)

    def comparison(self):
        left = self.sum_or_mod()
        sign = self.take()
        if sign not in COMPARISONS:
            raise DefinitionError(f"{sign!r} is not a comparison in {self.text!r}")
        return sign, left, self.sum_or_mod()

    def sum_or_mod(self):
        """A sum, or one `mod` that stands alone."""
        start = self.at
        left = self.single()
        if self.peek() == "mod":
            return self.take(), left, self.single()
        self.at = start
        return self.sum()

    def sum(self):
        tree = self.product()
        while self.peek() in ("+", "-"):
            tree = (self.take(), tree, self.product())
        return tree

    def product(self):
        tree = self.single()
        while self.peek() == "*":
            tree = (self.take(), tree, self.single())
        return tree

    def single(self):
        """A number, a variable, a bracket, `abs`, `floor` or a call."""
        token = self.take()
        if token.isdigit():
            return "number", int(token)
        if token in self.variables:
            return "name", token
        if token == "(":
            tree = self.sum_or_mod()
        elif token == "abs":
            self.take("(")
            tree = ("abs", self.sum())
        elif token == "floor":
            self.take("(")
            left = self.single()
            self.take("/")
            tree = ("floor", left, self.single())
        elif token in self.sizes and self.calls_allowed:
            tree = self.arguments(token)
        else:
            raise DefinitionError(f"{token!r} is not expected in {self.text!r}")
        self.take(")")
        return tree

    def arguments(self, name):
        """A call up to its closing bracket; no other call stands inside it."""
        self.calls_allowed = False
        self.take("(")
        trees = [self.sum()]
        while self.peek() == ",":
            self.take()
            trees.append(self.sum())
        self.calls_allowed = True
        if len(trees) != self.sizes[name]:
            raise DefinitionError(f"{name} has {self.sizes[name]} arguments, not as in {self.text!r}")
        return "call", name, tuple(trees)


@lru_cache(maxsize=256)
def parse_definition(text):
    """Function name -> (variables, [(value tree, condition tree)])."""
    functions = split_rows(text)
    sizes = {name: len(variables) for name, variables, _ in functions}
    if len(sizes) < len(functions):
        raise DefinitionError("a function is defined twice")
    parsed = {}
    for name, variables, rows in functions:
        if len(dict.fromkeys(variables)) < len(variables) or any(one in sizes for one in variables):
            raise DefinitionError(f"a name stands for two things in the definition of {name}")
        parsed[name] = (variables, [(Reader(value, variables, sizes).value(),
                                     Reader(condition, variables, sizes).condition())
                                    for value, condition in rows])
    return parsed


def parse_call(text, functions):
    """The first call as (name, arguments); its arguments are whole numbers."""
    found = CALL.fullmatch(text)
    arguments = found.group(2).split(", ") if found else []
    if not found or not all(is_number(argument) for argument in arguments):
        raise DefinitionError(f"not a call with whole numbers: {text!r}")
    name = found.group(1)
    if name not in functions or len(functions[name][0]) != len(arguments):
        raise DefinitionError(f"no function fits the call {text!r}")
    return name, tuple(map(int, arguments))


# ---- working out a call

def checked(number):
    """The number, unless it is too big."""
    if abs(number) > BIGGEST:
        raise Undefined("a value is too big")
    return number


def combine(sign, left, right):
    """The number or the truth value that an operator makes of its two sides."""
    if sign in ("mod", "floor"):
        if right == 0:
            raise Undefined("division by 0")
        if sign == "mod" and (left < 0 or right < 0):
            raise Undefined("mod of a negative number")
        return left % right if sign == "mod" else left // right
    if sign in ("+", "-", "*"):
        return {"+": left + right, "-": left - right, "*": left * right}[sign]
    return {"<": left < right, "<=": left <= right, ">": left > right, ">=": left >= right,
            "=": left == right, "!=": left != right, "and": left and right, "or": left or right}[sign]


def work_out(tree, names, call=None):
    """The value of a tree; `call(name, arguments)` works out the calls in it."""
    kind = tree[0]
    if kind == "number":
        return checked(tree[1])
    if kind == "name":
        return names[tree[1]]
    if kind == "abs":
        return abs(work_out(tree[1], names, call))
    if kind == "call":
        return call(tree[1], tuple(work_out(argument, names) for argument in tree[2]))
    left, right = work_out(tree[1], names, call), work_out(tree[2], names, call)
    return checked(combine(kind, left, right))


def fitting_rows(function, arguments):
    """The numbers, counted from 1, of the rows whose condition the arguments meet."""
    variables, rows = function
    names = dict(zip(variables, arguments))
    return [number for number, (_, condition) in enumerate(rows, 1) if work_out(condition, names)]


def execute(functions, name, arguments):
    """Work out a call exactly as defined. The result is a dict:

    `value`, and `calls`: every call in the order it is made, the first one included, each as a dict
    with its `name`, `arguments`, `row` (counted from 1) and `children` (the arguments of the calls
    it makes itself).
    """
    made = []

    def call(name, arguments, depth):
        if len(made) >= MOST_CALLS or depth > DEEPEST:
            raise Undefined("too many calls")
        for argument in arguments:
            checked(argument)
        fitting = fitting_rows(functions[name], arguments)
        if len(fitting) != 1:
            raise Undefined(f"{len(fitting)} rows fit {name}{arguments}")
        this = {"name": name, "arguments": arguments, "row": fitting[0], "children": []}
        made.append(this)

        def call_from_here(other, numbers):
            this["children"].append(numbers)
            return call(other, numbers, depth + 1)

        variables, rows = functions[name]
        return work_out(rows[fitting[0] - 1][0], dict(zip(variables, arguments)), call_from_here)

    return {"value": call(name, arguments, 1), "calls": made}


# ---- reading an item

def functions_of(values, params):
    """The parsed definitions with their slots filled."""
    return parse_definition(fill(params["definition"], values))


@lru_cache(maxsize=64)
def run_text(definition, call):
    """The run of a call, or None when it is not clean. It is kept, so that each rule can read it."""
    functions = parse_definition(definition)
    name, arguments = parse_call(call, functions)
    try:
        return execute(functions, name, arguments)
    except Undefined:
        return None


def run_of(values, params):
    """The run of the first call, or None when it is not clean."""
    if not (all(re.fullmatch(r"[0-9]", str(values[name])) for name in slots_of(params["definition"]))
            and all(is_number(values[name]) for name in slots_of(params["call"]))):
        return None
    return run_text(fill(params["definition"], values), fill(params["call"], values))


def with_children(values, params):
    """The values, with the slots in `children` filled from the first call."""
    names = params.get("children", [])
    run = run_of(values, params)
    numbers = [child[0] for child in run["calls"][0]["children"]] if run else []
    return {**values, **dict(zip(names, map(str, numbers + [0] * len(names))))}


# ---- the rules

def rule(test):
    """A rule from `test(run, values, params)`; it is False on a run that is not clean."""
    def passes(values, params):
        run = run_of(values, params)
        return run is not None and test(run, values, params)
    return passes


def one_row_fits(run, values, params):
    """Exactly one row of each function fits every argument, or pair, in `fits_over`."""
    low, high = params["fits_over"]
    numbers = range(low, high + 1)
    try:
        for function in functions_of(values, params).values():
            arguments = [()]
            for _ in function[0]:
                arguments = [(*some, number) for some in arguments for number in numbers]
            if any(len(fitting_rows(function, one)) != 1 for one in arguments):
                return False
    except Undefined:
        return False
    return True


def answer_in_limits(run, values, params):
    """The value is between the limits; a limit that is null does not count."""
    low, high = params["answer_limits"]
    return (low is None or low <= run["value"]) and (high is None or run["value"] <= high)


def rows_used(run, values, params):
    """The run uses every listed row, such as {"f": [2, 3]}."""
    used = [(call["name"], call["row"]) for call in run["calls"]]
    return all((name, row) in used for name, rows in params["must_use"].items() for row in rows)


def children_named(run, values, params):
    """The other calls named in the prose are the ones the first call makes, in order."""
    named = [values[name] for name in params["children"]]
    return named == [", ".join(map(str, child)) for child in run["calls"][0]["children"]]


RULES = {
    "runs_cleanly": rule(lambda run, values, params: True),
    "in_range": rule(lambda run, values, params:
                     all(is_number(values[name]) and int(values[name]) in pool
                         for name, pool in pools(params).items())),
    "one_row_fits": rule(one_row_fits),
    "call_count": rule(lambda run, values, params: within(len(run["calls"]), params["call_limits"])),
    "answer_in_limits": rule(answer_in_limits),
    "answer_not_zero": rule(lambda run, values, params: run["value"] != 0),
    "rows_used": rule(rows_used),
    "base_is_negative": rule(lambda run, values, params:
                             all(call["arguments"][0] < 0 for call in run["calls"]
                                 if not call["children"])),
    "children_named": rule(children_named),
}

# The parameter that a rule reads, for the rules that have one.
RULE_PARAMS = {"one_row_fits": "fits_over", "call_count": "call_limits",
               "answer_in_limits": "answer_limits", "rows_used": "must_use",
               "children_named": "children"}


# ---- shared by the two families

def edge_fixtures(family, params):
    """The first valid choice from the low end and from the high end."""
    found = []
    for step in (1, -1):
        found += first_valid((with_children(values, params) for values in scan(params, step)),
                             lambda values: holds(family, values, params))
    return unique(found)


def reached_slots(values, params):
    """The slots of the first call and of the rows that the run uses."""
    run = run_of(values, params)
    used = [(call["name"], call["row"]) for call in run["calls"]] if run else []
    parts = [params["call"]]
    for name, _, rows in split_rows(params["definition"]):
        parts += [part for number, row in enumerate(rows, 1) if (name, number) in used for part in row]
    return slots_of(parts)


def without_signs(values, params):
    """The values, with each argument of the first call as its size."""
    sizes = {name: values[name].removeprefix("-") for name in slots_of(params["call"])}
    return {**values, **sizes}


def sign_matters(values, params):
    """True when the first call without its signs has another value, or makes other calls after it."""
    run, other = run_of(values, params), run_of(without_signs(values, params), params)
    return (run is None or other is None or run["value"] != other["value"]
            or run["calls"][1:] != other["calls"][1:])


def key_of(values, params):
    """What makes two draws the same question: see `key` in `check_rules`."""
    if params.get("key") == "unordered_arguments":
        numbers = sorted(int(values[name]) for name in slots_of(params["call"]))
        others = [name for name in values if name not in slots_of(params["call"])]
        return " ".join([*map(str, numbers), *(f"{name}={values[name]}" for name in sorted(others))])
    if params.get("key") == "size_of_arguments":
        values = without_signs(values, params)
    names = reached_slots(values, params) if params.get("key") == "reached_rows" else values
    return " ".join(f"{name}={values[name]}" for name in sorted(names))


def statement_template(params, question):
    """The whole statement, with its slots still open."""
    definition = params["definition"].rstrip("\n")
    return f"```text\n{definition}\n```\n\n{question}"


def check_slot_places(params):
    """Problems with where the slots stand and with what they may hold there."""
    problems, found = [], pools(params)
    for name in slots_of(params["definition"]):
        if found[name][0] < 0 or found[name][-1] > 9:
            problems.append(f"the slot {name} in a definition must be one digit")
    if re.search(r"[a-z0-9]\{[a-z][a-z0-9_]*\}|\{[a-z][a-z0-9_]*\}[a-z0-9{]", params["definition"]):
        problems.append("a slot in a definition must be a whole number")
    call = CALL.fullmatch(params["call"])
    if not call or not all(SLOT.fullmatch(one) or is_number(one) for one in call.group(2).split(", ")):
        problems.append("each argument of the first call must be a number or one slot")
    return problems


def check_rules(params, functions):
    """Problems between the rules, their parameters and the definitions."""
    problems = [f"the rule {name} is missing" for name in ("runs_cleanly", "in_range", "one_row_fits")
                if name not in params["rules"]]
    for name, key in RULE_PARAMS.items():
        if (name in params["rules"]) != (key in params):
            problems.append(f"the rule {name} and the parameter {key} go together")
    most = max(len(variables) for variables, _ in functions.values())
    low, high = params.get("fits_over", [0, 0])
    if low > 0 or high < (50 if most == 1 else 10):
        problems.append("fits_over must reach from 0 to 50, or to 10 with two variables")
    for name, rows in params.get("must_use", {}).items():
        if name not in functions or not all(1 <= row <= len(functions[name][1]) for row in rows):
            problems.append(f"{name} has no such rows: {rows}")
    if "key" in params and params["key"] not in KEYS:
        problems.append(f"the key must be one of {', '.join(KEYS)}")
    return problems


def check_item(family, example, params, statement_md, question, optional):
    """The problems both families can have; `question(params)` is the text after the definitions."""
    children = params.get("children", [])
    slots = slots_of([params.get("definition", ""), params.get("call", "")])
    known = ("ranges", "sizes", "key", *(key for key in RULE_PARAMS.values() if key != "children"))
    problems = check_shape(family, example, params, [*slots, *children], ("definition", "call"),
                           (*known, *optional))
    problems = problems or check_domains(params, slots) or check_slot_places(params)
    if problems:
        return problems
    if not all(is_number(value) for value in example.values()):
        return ["a slot of the example is not a whole number"]
    try:
        functions = functions_of(example, params)
        parse_call(fill(params["call"], example), functions)
    except DefinitionError as error:
        return [f"the definition cannot be read: {error}"]
    problems = check_rules(params, functions)
    expected = fill(statement_template(params, question(params)), example)
    if statement_md.removesuffix("\n") != expected:
        shown, wanted = statement_md.partition("\n```\n"), expected.partition("\n```\n")
        if shown[0] != wanted[0]:
            problems.append(f"the definition in the statement is not: {wanted[0]}")
        if shown[1:] != wanted[1:]:
            problems.append(f"the question in the statement is not: {wanted[2]}")
    if params.get("key") == "size_of_arguments" and sign_matters(example, params):
        problems.append("the sign of the argument matters, so the key cannot leave it out")
    if family.answer(example, params) is None:
        problems.append("the example has no answer")
    return problems


# ---- the families

def value_question(params):
    """The question of `value`, with its slots open."""
    parts = [f"Find `{params['call']}`."]
    if params.get("table_hint"):
        name, arguments = CALL.fullmatch(params["call"]).groups()
        variables = next(names for one, names, _ in split_rows(params["definition"]) if one == name)
        (row, last_row), (column, last_column) = zip(variables, arguments.split(", "))
        parts.append(f"Hint: build a table with one row for each `{row}` from 0 to {last_row} and one "
                     f"column for each `{column}` from 0 to {last_column}, "
                     "and fill it in from the base cases.")
    return "\n\n".join([*parts, f"{FORMAT}, like `42` or `-7`."])


def pick_weighted(draw, weights):
    """One answer, each as often as its weight says; the order of the dict does not matter."""
    names = sorted(weights)
    left = draw.below(sum(weights.values()))
    for name in names:
        if left < weights[name]:
            break
        left -= weights[name]
    return name


def check_weights(params):
    """Problems with `weights`: bad numbers, and answers that no valid draw has."""
    weights = params["weights"]
    if not isinstance(weights, dict) or not weights or not all(
            is_number(name) and type(weight) is int and weight > 0 for name, weight in weights.items()):
        return ["weights must give each answer a positive whole number"]
    return [f"no valid draw has the answer {name}" for name in sorted(weights)
            if not first_valid(scan(params), lambda values: value.answer(values, params) == name
                               and holds(value, values, params))]


class value:
    """The value of the first call."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Numbers for every slot that pass the item's rules, with a weighted answer if asked."""
        if "weights" not in params:
            return retry(lambda: draw_values(draw, params),
                         lambda values: holds(value, values, params), 500)
        target = pick_weighted(draw, params["weights"])
        return retry(lambda: draw_values(draw, params),
                     lambda values: value.answer(values, params) == target
                     and holds(value, values, params), 5000)

    def answer(values, params):
        """The value, with `-` when it is negative."""
        run = run_of(values, params)
        return None if run is None else str(run["value"])

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        call = CALL.fullmatch(params.get("call", ""))
        if params.get("table_hint") and not (call and call.group(2).count(", ") == 1):
            return ["the hint about a table needs a call with two arguments"]
        problems = check_item(value, example, params, statement_md, value_question,
                              ("table_hint", "weights"))
        if not problems and "weights" in params:
            problems = check_weights(params)
        return problems

    def boundaries(params):
        """The first valid numbers from the low end and from the high end."""
        return edge_fixtures(value, params)

    def key(values, params):
        """The numbers that matter to the question, as the params say."""
        return key_of(values, params)


def calls_question(params):
    """The question of `calls`, with its slots open."""
    call, name = params["call"], params["call"][0]
    first, second = (f"`{name}({{{child}}})`" for child in params["children"])
    return (f"When `{call}` is worked out by following the definition exactly, `{name}` is called many "
            f"times: `{call}` itself, then {first} and {second}, and so on, with the same argument often "
            f"called more than once.\n\nHow many calls to `{name}` are made in total, counting the first "
            f"call `{call}`?\n\n{FORMAT}.")


class calls:
    """How many calls are made, the first one and every repeated one included."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Numbers for every slot that pass the item's rules."""
        return retry(lambda: with_children(draw_values(draw, params), params),
                     lambda values: holds(calls, values, params), 500)

    def answer(values, params):
        """The number of calls."""
        run = run_of(values, params)
        return None if run is None else str(len(run["calls"]))

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        if len(params.get("children", [])) != 2:
            return ["children must list the slots of the two calls that the first call makes"]
        problems = check_item(calls, example, params, statement_md, calls_question, ("children",))
        if not problems and [len(names) for _, names, _ in split_rows(params["definition"])] != [1]:
            problems.append("calls are counted for one function of one variable")
        return problems

    def boundaries(params):
        """The first valid numbers from the low end and from the high end."""
        return edge_fixtures(calls, params)

    def key(values, params):
        """The numbers that matter to the question, as the params say."""
        return key_of(values, params)
