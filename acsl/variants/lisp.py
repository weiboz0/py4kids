"""Programs in ACSL LISP: the interpreter, and the family `value`.

The program is a template in `params["program"]`, one statement on a line, with a slot such as "{a}"
for a whole number or for one word of quoted data. What a slot may hold is in one of four places:

- `params["ranges"]`: the lowest and the highest number;
- `params["sizes"]`: the lowest and the highest size of a number with either sign;
- `params["letters"]`: a string of the capital letters it may be;
- `params["word_slots"]`: the slots that hold a word of the list `params["words"]`.

`value` asks for the value of the last statement. With `params["weights"]` (answer -> whole number)
`sample` picks its answer first. With `params["zero_fixture"]` one fixture has a difference of 0.

Inside the interpreter a number is a Fraction, a word a string, a list a tuple, and `NIL` the empty
tuple. The answer yes is the word `true`, which no program can contain.
"""

import itertools
import re
from fractions import Fraction
from functools import lru_cache

from assembly import is_number, within
from assembly import pools as number_pools
from expressions import (SLOT, check_shape, decimal_text, fill, first_valid, holds, places, retry,
                         slots_of, unique)
from recursion import pick_weighted

BIGGEST = 9999
MOST_STEPS = 1000
DEEPEST = 100
NIL = ()
TRUE = "true"
SIGNS = {"+": "ADD", "*": "MULT", "-": "SUB", "/": "DIV"}
ARITHMETIC = ("ADD", "MULT", "SUB", "DIV", "SQUARE", "EXP")
TESTS = ("EQ", "POS", "NEG", "ATOM")
SHORTCUTS = ("CAR", "CDR", "CADR", "CDDR", "CADDR", "CAAR", "CDAR", "CDDAR")
DEFINERS = ("DEF", "DEFUN")
SETTERS = ("SETQ", "SET")
ONE, TWO, MANY = (1, 1), (2, 2), (2, 1000)
ARGUMENTS = {"ADD": MANY, "MULT": MANY, "SUB": TWO, "DIV": TWO, "SQUARE": ONE, "EXP": TWO, "EQ": TWO,
             "POS": ONE, "NEG": ONE, "ATOM": ONE, "CONS": TWO, "REVERSE": ONE, "EVAL": ONE,
             **{name: ONE for name in SHORTCUTS}}
KNOWN = (*ARGUMENTS, *DEFINERS, *SETTERS, *SIGNS, "NIL")
TOKEN = re.compile(r"([()'])|(?:(-?(?:0|[1-9][0-9]*)(?:\.[0-9]*[1-9])?)|([A-Z][A-Z0-9]*|[-+*/]))(?=[ )]|$)")
NAME = re.compile(r"[A-Z][A-Z0-9]*")


class LispError(ValueError):
    """The text is not a program of this language."""


class Undefined(Exception):
    """A case that the language leaves undefined, or too much work."""


class Quote:
    """A quote mark and its data."""

    def __init__(self, data):
        self.data = data


# ---- reading a program

def tokens_of(line):
    """The tokens of a line: brackets, quote marks, Fractions and words."""
    tokens, at = [], 0
    while at < len(line):
        if line[at] == " ":
            at += 1
            continue
        found = TOKEN.match(line, at)
        if not found or line[at:at + 2] in ("' ", "')", "'") or found.group() == "-0":
            raise LispError(f"this cannot be read: {line[at:]!r}")
        mark, number, word = found.groups()
        tokens.append(Fraction(number) if number else mark or word)
        at = found.end()
    return tokens


def parse_line(line):
    """The tree of a line: a number, a word, a tuple of trees, or a Quote."""
    tokens = tokens_of(line)
    at = 0

    def read(in_data):
        nonlocal at
        if at == len(tokens) or tokens[at] == ")":
            raise LispError(f"something is missing in {line!r}")
        token = tokens[at]
        at += 1
        if token == "'":
            if in_data:
                raise Undefined("a quote inside data")
            return Quote(read(True))
        if token == "NIL":
            return NIL
        if token != "(":
            return token
        items = []
        while at < len(tokens) and tokens[at] != ")":
            items.append(read(in_data))
        if at == len(tokens):
            raise LispError(f"a bracket is not closed in {line!r}")
        at += 1
        return tuple(items)

    tree = read(False)
    if at < len(tokens):
        raise LispError(f"something follows the statement in {line!r}")
    return tree


def is_new_name(tree):
    """True for a word that can name a variable, a parameter or a function."""
    return isinstance(tree, str) and NAME.fullmatch(tree) is not None and tree not in KNOWN


def check_statement(tree, sizes):
    """Raise LispError unless the tree is a statement; `sizes` has the parameters of each function."""
    if isinstance(tree, (Fraction, Quote)) or tree == NIL or is_new_name(tree):
        return
    if isinstance(tree, str) or not isinstance(tree[0], str):
        raise LispError(f"not a statement: {tree!r}")
    name, given = SIGNS.get(tree[0], tree[0]), tree[1:]
    if name in SETTERS:
        target = given[0] if given else NIL
        if name == "SET":
            target = target.data if isinstance(target, Quote) else NIL
        if len(given) != 2 or not is_new_name(target):
            raise LispError(f"{name} needs a name and a value")
        given = given[1:]
    elif name in ARGUMENTS or name in sizes:
        low, high = ARGUMENTS.get(name) or (sizes[name], sizes[name])
        if not low <= len(given) <= high:
            raise LispError(f"{name} has {len(given)} arguments")
    else:
        raise LispError(f"no function has the name {name}")
    for argument in given:
        check_statement(argument, sizes)


def is_definition(tree):
    """True for a line that defines a function."""
    return isinstance(tree, tuple) and tree[:1] in (("DEF",), ("DEFUN",))


def names_set(tree):
    """The names that `SETQ` and `SET` give a value in a tree, quoted data left out."""
    if not isinstance(tree, tuple) or tree == NIL:
        return []
    own = []
    if tree[0] in SETTERS:
        own = [tree[1].data if isinstance(tree[1], Quote) else tree[1]]
    return own + [name for part in tree for name in names_set(part)]


@lru_cache(maxsize=256)
def parse_program(text):
    """The trees of the lines, checked. Raises LispError, or Undefined for a clash of names."""
    trees = [parse_line(line) for line in text.split("\n")]
    sizes, parameters = {}, []
    for tree in trees:
        if is_definition(tree):
            if len(tree) != 4 or not is_new_name(tree[1]) or not isinstance(tree[2], tuple):
                raise LispError("a definition needs a name, its parameters and a body")
            own = tree[2]
            if own == NIL or not all(map(is_new_name, own)) or len(dict.fromkeys(own)) < len(own):
                raise LispError(f"the parameters of {tree[1]} are not different names")
            if tree[1] in sizes:
                raise LispError(f"{tree[1]} is defined twice")
            sizes[tree[1]] = len(own)
            parameters += own
    if any(name in sizes for name in parameters):
        raise LispError("a parameter has the name of a function")
    for tree in trees:
        check_statement(tree[3] if is_definition(tree) else tree, sizes)
    if any(name in sizes or name in parameters for tree in trees for name in names_set(tree)):
        raise Undefined("a parameter or a function has the name of a variable")
    return trees


# ---- working out values

def number(value):
    """The value, when it is a number."""
    if not isinstance(value, Fraction):
        raise Undefined("a number is needed")
    return value


def power(base, exponent):
    """`EXP`: whole exponents from 0 on, and not 0 to the power 0."""
    if exponent.denominator != 1 or exponent < 0 or base == exponent == 0:
        raise Undefined("a power outside the rules")
    return Fraction(base ** int(exponent))


def arithmetic(name, values):
    """The value of an arithmetic function."""
    values = [number(value) for value in values]
    if name == "ADD":
        return sum(values, Fraction(0))
    if name == "MULT":
        result = Fraction(1)
        for value in values:
            result *= value
        return result
    if name == "SQUARE":
        return values[0] ** 2
    if name == "SUB":
        return values[0] - values[1]
    if name == "EXP":
        return power(*values)
    if values[1] == 0:
        raise Undefined("division by 0")
    return values[0] / values[1]


def test(name, values):
    """`true` or `NIL` for `EQ`, `POS`, `NEG` and `ATOM`."""
    if name == "ATOM":
        if values[0] == NIL:
            raise Undefined("ATOM of NIL")
        good = not isinstance(values[0], tuple)
    else:
        numbers = [number(value) for value in values]
        good = {"EQ": numbers[0] == numbers[-1], "POS": numbers[0] > 0, "NEG": numbers[0] < 0}[name]
    return TRUE if good else NIL


def shortcut(name, value):
    """`CAR`, `CDR` and their shortcuts: the steps between C and R, from right to left."""
    for letter in reversed(name[1:-1]):
        if not isinstance(value, tuple) or value == NIL:
            raise Undefined(f"{name} meets an atom or NIL")
        value = value[0] if letter == "A" else value[1:]
    return value


def built_in(name, values):
    """The value of a function of the language, `EVAL` left out."""
    if name in ARITHMETIC:
        return arithmetic(name, values)
    if name in TESTS:
        return test(name, values)
    if name in SHORTCUTS:
        return shortcut(name, values[0])
    if not isinstance(values[-1], tuple):
        raise Undefined(f"{name} needs a list")
    return values[0][::-1] if name == "REVERSE" else (values[0], *values[1])


def checked(value):
    """The value, unless a number in it is too big."""
    if isinstance(value, tuple):
        for item in value:
            checked(item)
    elif isinstance(value, Fraction) and abs(value) > BIGGEST:
        raise Undefined("a number is too big")
    return value


def written(value):
    """The value as the language writes it."""
    if value == NIL:
        return "NIL"
    if isinstance(value, tuple):
        return f"({' '.join(map(written, value))})"
    if isinstance(value, str):
        return value
    text = decimal_text(value)
    if text is None:
        raise Undefined("the decimals never end")
    return text


def execute(trees):
    """Run a parsed program. The result is a dict:

    `value` and `text` (the last value, as it is and as it is written), `calls` (every call of a
    function of the language, `EVAL` left out, as name, argument values and value, in the order they
    are finished) and `variables` (name -> value at the end).
    """
    functions, variables, calls = {}, {}, []
    steps = 0

    def store(name, value):
        if name in functions or any(name in names for names, _ in functions.values()):
            raise Undefined("a variable has the name of a parameter or a function")
        variables[name] = value
        return value

    def evaluate(tree, given, depth):
        """The value of a statement; `given` holds the values of the parameters."""
        nonlocal steps
        steps += 1
        if steps > MOST_STEPS or depth > DEEPEST:
            raise Undefined("too much work")
        if isinstance(tree, Quote):
            return checked(tree.data)
        if isinstance(tree, Fraction) or tree == NIL:
            return checked(tree)
        if isinstance(tree, str):
            if tree not in given and tree not in variables:
                raise Undefined(f"{tree} has no value")
            return given[tree] if tree in given else variables[tree]
        name = SIGNS.get(tree[0], tree[0])
        if name in SETTERS:
            target = tree[1].data if name == "SET" else tree[1]
            return store(target, evaluate(tree[2], given, depth + 1))
        values = [evaluate(argument, given, depth + 1) for argument in tree[1:]]
        if name == "EVAL":
            return evaluate_again(values[0], depth)
        if name in ARGUMENTS:
            value = checked(built_in(name, values))
            calls.append((name, values, value))
            return value
        if name not in functions:
            raise Undefined(f"{name} is not defined yet")
        names, body = functions[name]
        return evaluate(body, dict(zip(names, values)), depth + 1)

    def evaluate_again(data, depth):
        """The value of data as a statement: it stands outside every function, without parameters."""
        try:
            check_statement(data, {name: len(names) for name, (names, _) in functions.items()})
        except LispError as error:
            raise Undefined(f"EVAL of what is no statement: {error}") from error
        return evaluate(data, {}, depth + 1)

    value = None
    for tree in trees:
        if is_definition(tree):
            value = None
            functions[tree[1]] = (tree[2], tree[3])
        else:
            value = evaluate(tree, {}, 1)
    if value is None:
        raise Undefined("the last line has no value")
    return {"value": value, "text": written(value), "calls": calls, "variables": variables}


# ---- reading an item

def pools(params):
    """Slot name -> what it may hold, as strings, in order."""
    found = {name: list(map(str, numbers)) for name, numbers in number_pools(params).items()}
    found.update({name: list(letters) for name, letters in params.get("letters", {}).items()})
    found.update({name: list(params["words"]) for name in params.get("word_slots", [])})
    return found


@lru_cache(maxsize=64)
def run_text(text):
    """The run of a program, or None when it is not clean. It is kept, so that each rule can read it."""
    try:
        return execute(parse_program(text))
    except Undefined:
        return None


def run_of(values, params):
    """The run of the filled program, or None when it is not clean."""
    words = [*params.get("letters", {}), *params.get("word_slots", [])]
    for name in slots_of(params["program"]):
        good = NAME.fullmatch(values[name]) if name in words else is_number(values[name])
        if not good:
            return None
    return run_text(fill(params["program"], values).rstrip("\n"))


# ---- the rules

def rule(test_run):
    """A rule from `test_run(run, values, params)`; it is False on a run that is not clean."""
    def passes(values, params):
        run = run_of(values, params)
        return run is not None and test_run(run, values, params)
    return passes


def results(run, *names):
    """The values of the calls of these functions."""
    return [value for name, _, value in run["calls"] if name in names]


def every_step(good):
    """A rule: the value of every arithmetic call passes `good(value, params)`."""
    return rule(lambda run, values, params:
                all(good(value, params) for value in results(run, *ARITHMETIC)))


def not_whole(run, values, params):
    """The answer is a number, and not a whole one."""
    return isinstance(run["value"], Fraction) and run["value"].denominator != 1


def short_decimals(run, values, params):
    """The answer is a number with at most `places` decimals."""
    return isinstance(run["value"], Fraction) and places(run["value"]) <= params["places"]


def stored_within(run, values, params):
    """Each listed variable ends as a number between its two limits."""
    kept = run["variables"]
    return all(isinstance(kept.get(name), Fraction) and within(kept[name], limits)
               for name, limits in params["stored"].items())


def different(run, values, params):
    """The listed slots hold different values."""
    held = [values[name] for name in params["all_different"]]
    return len(dict.fromkeys(held)) == len(held)


def picked_apart(run, values, params):
    """No number that the program picks is equal to one that it skips."""
    skipped = [values[name] for name in params["apart"]["skipped"]]
    return all(values[name] not in skipped for name in params["apart"]["picked"])


RULES = {
    "runs_cleanly": rule(lambda run, values, params: True),
    "in_range": rule(lambda run, values, params:
                     all(values[name] in pool for name, pool in pools(params).items())),
    "small_steps": every_step(lambda value, params: abs(value) <= params["step_limit"]),
    "whole_steps": every_step(lambda value, params: value.denominator == 1),
    "negative_step": rule(lambda run, values, params:
                          any(value < 0 for value in results(run, *ARITHMETIC))),
    "answer_not_zero": rule(lambda run, values, params: run["value"] != 0),
    "answer_not_whole": rule(not_whole),
    "short_decimals": rule(short_decimals),
    "divisor_above_one": rule(lambda run, values, params:
                              all(given[1] > 1 for name, given, _ in run["calls"] if name == "DIV")),
    "sides_close": rule(lambda run, values, params:
                        all(abs(given[0] - given[1]) <= params["side_gap"]
                            for name, given, _ in run["calls"] if name == "EQ")),
    "difference_not_zero": rule(lambda run, values, params: 0 not in results(run, "SUB")),
    "small_difference": rule(lambda run, values, params:
                             all(abs(value) <= params["difference_limit"]
                                 for value in results(run, "SUB"))),
    "stored_within": rule(stored_within),
    "different": rule(different),
    "picked_apart": rule(picked_apart),
}

# The parameter that a rule reads, for the rules that have one.
RULE_PARAMS = {"small_steps": "step_limit", "short_decimals": "places", "sides_close": "side_gap",
               "small_difference": "difference_limit", "stored_within": "stored",
               "different": "all_different", "picked_apart": "apart"}

# The functions of which a rule needs at least one in the program.
RULE_NEEDS = {"divisor_above_one": ("DIV",), "sides_close": ("EQ",), "difference_not_zero": ("SUB",),
              "small_difference": ("SUB",), "small_steps": ARITHMETIC, "whole_steps": ARITHMETIC,
              "negative_step": ARITHMETIC}


# ---- drawing

def draw_values(draw, params):
    """One value for every slot."""
    return {name: draw.pick(pool) for name, pool in pools(params).items()}


def scan(params, step=1):
    """Every choice of values, from the low end (step 1) or from the high end (step -1)."""
    names, choices = zip(*((name, pool[::step]) for name, pool in pools(params).items()))
    for held in itertools.product(*choices):
        yield dict(zip(names, held))


def has_zero_difference(values, params):
    """True when a `SUB` of the program gives 0."""
    run = run_of(values, params)
    return run is not None and 0 in results(run, "SUB")


# ---- checking the params

def check_domains(params, slots):
    """Problems with the kinds of the slots and with what they may hold."""
    kinds = [name for kind in ("ranges", "sizes", "letters", "word_slots") for name in params.get(kind, [])]
    if sorted(kinds) != sorted(slots):
        return ["each slot must be in exactly one of ranges, sizes, letters and word_slots"]
    if ("words" in params) != ("word_slots" in params):
        return ["words and word_slots go together"]
    problems = [f"nothing fits in the slot {name}, or something twice"
                for name, pool in pools(params).items() if not pool or len(dict.fromkeys(pool)) < len(pool)]
    problems += [f"not a word of three to five capital letters: {word}"
                 for word in params.get("words", []) if not re.fullmatch("[A-Z]{3,5}", word)]
    problems += [f"not a capital letter: {letter}"
                 for letters in params.get("letters", {}).values() for letter in letters
                 if not re.fullmatch("[A-Z]", letter)]
    return problems


def words_in_code(tree):
    """The words of a tree that stand outside quoted data, and the names that `SET` sets."""
    if isinstance(tree, str):
        return [tree]
    if isinstance(tree, tuple):
        return names_set(tree) + [word for part in tree for word in words_in_code(part)]
    return []


def check_slots(params, trees):
    """Problems with where the slots stand: whole tokens, and words only in quoted data."""
    problems = [f"a slot must be a whole number or a whole word: {match.group()}"
                for match in re.finditer(r"[^ ()'\n]*\{[a-z][a-z0-9_]*\}[^ ()'\n]*", params["program"])
                if not SLOT.fullmatch(match.group())]
    code = [*KNOWN, *(word for tree in trees for word in words_in_code(tree))]
    words = [*params.get("words", []), *(one for some in params.get("letters", {}).values() for one in some)]
    return problems + [f"{word} is a name of the program or the language, not free data"
                       for word in dict.fromkeys(words) if word in code]


def called(tree):
    """The functions of the language that a tree names, in its data too."""
    if isinstance(tree, Quote):
        return called(tree.data)
    if isinstance(tree, tuple):
        return [name for part in tree for name in called(part)]
    return [SIGNS.get(tree, tree)] if isinstance(tree, str) else []


def check_rules(example, params, trees):
    """Problems between the rules, their parameters and the program."""
    problems = [f"the rule {name} is missing" for name in ("runs_cleanly", "in_range")
                if name not in params["rules"]]
    for name, key in RULE_PARAMS.items():
        if (name in params["rules"]) != (key in params):
            problems.append(f"the rule {name} and the parameter {key} go together")
    used = [name for tree in trees for name in called(tree)]
    problems += [f"the rule {name} needs {' or '.join(needed)} in the program"
                 for name, needed in RULE_NEEDS.items()
                 if name in params["rules"] and not any(one in used for one in needed)]
    apart = params.get("apart", {"picked": [], "skipped": []})
    if sorted(apart) != ["picked", "skipped"]:
        return [*problems, "apart must have the lists picked and skipped"]
    listed = [*params.get("all_different", []), *apart["picked"], *apart["skipped"]]
    problems += [f"there is no slot {name}" for name in listed if name not in example]
    if params.get("key", "answer") != "answer":
        problems.append("the key can only be the answer")
    if not problems:
        problems += [f"{name} is not {kind}" for kind in ("picked", "skipped") for name in apart[kind]
                     if is_read(name, example, params) != (kind == "picked")]
    return problems


def is_read(name, example, params):
    """True when another value in a slot can change the answer."""
    answers = [value.answer({**example, name: held}, params) for held in pools(params)[name]]
    return len(dict.fromkeys(answers)) > 1


def check_statement_text(example, params, statement_md):
    """Problems between the filled template and the statement: its program and its question."""
    text = fill(params["program"], example).rstrip("\n")
    before, after = "Evaluate the following expression.", ""
    if "\n" in text:
        before = "Consider the following program."
        after = "\n\nWhat is the value of the final statement?"
    problems = []
    parts = re.fullmatch(r"([^`]*)\n\n```lisp\n([^`]*)\n```([^`]*)", statement_md.removesuffix("\n"))
    if not parts:
        return ["the statement is not a sentence, one lisp block and at most a question"]
    if parts.group(2) != text:
        problems.append(f"the program in the statement is not: {text}")
    if (parts.group(1), parts.group(3)) != (before, after):
        problems.append(f"the question in the statement is not: {before} ... {after.strip()}")
    return problems


def check_weights(params):
    """Problems with `weights`: bad numbers, and answers that no valid draw has."""
    weights = params["weights"]
    if not isinstance(weights, dict) or not weights or not all(
            isinstance(name, str) and type(weight) is int and weight > 0
            for name, weight in weights.items()):
        return ["weights must give each answer, as a string, a positive whole number"]
    return [f"no valid draw has the answer {name}" for name in sorted(weights)
            if not first_valid(scan(params), lambda values: value.answer(values, params) == name
                               and holds(value, values, params))]


class value:
    """The value of the last statement."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Values for every slot that pass the item's rules, with a weighted answer if asked."""
        if "weights" not in params:
            return retry(lambda: draw_values(draw, params),
                         lambda values: holds(value, values, params), 500)
        target = pick_weighted(draw, params["weights"])
        return retry(lambda: draw_values(draw, params),
                     lambda values: value.answer(values, params) == target
                     and holds(value, values, params), 5000)

    def answer(values, params):
        """The value as the language writes it."""
        run = run_of(values, params)
        return None if run is None else run["text"]

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        slots = slots_of(params.get("program", ""))
        problems = check_shape(value, example, params, slots, ("program",),
                               ("ranges", "sizes", "letters", "words", "word_slots", "key", "weights",
                                "zero_fixture", *RULE_PARAMS.values()))
        problems = problems or check_domains(params, slots)
        if problems:
            return problems
        try:
            trees = parse_program(fill(params["program"], example).rstrip("\n"))
        except (LispError, Undefined) as error:
            return [f"the program cannot be read: {error}"]
        problems = check_slots(params, trees) + check_rules(example, params, trees)
        problems += check_statement_text(example, params, statement_md)
        if value.answer(example, params) is None:
            problems.append("the example has no answer")
        if not problems and "weights" in params:
            problems = check_weights(params)
        if not problems and params.get("zero_fixture") and not any(
                has_zero_difference(values, params) for values in value.boundaries(params)):
            problems.append("no valid draw has a difference of 0")
        return problems

    def boundaries(params):
        """The first valid values from the low end and from the high end, and a difference of 0."""
        def valid(values):
            return holds(value, values, params)

        found = first_valid(scan(params), valid) + first_valid(scan(params, -1), valid)
        if params.get("zero_fixture"):
            found += first_valid(scan(params), lambda values:
                                 has_zero_difference(values, params) and valid(values))
        return unique(found)

    def key(values, params):
        """The answer when the params say so; otherwise the values themselves, in slot order."""
        if params.get("key") == "answer":
            return str(value.answer(values, params))
        return " ".join(f"{name}={values[name]}" for name in sorted(values))
