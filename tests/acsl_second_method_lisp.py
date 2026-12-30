"""A second method for the short answers of ACSL Unit 07 (plan sav-006 Part 3).

`solve(statement)` rewrites the program's own text, one call at a time, as the lesson does by hand.
The innermost call that stands outside every quote is replaced by its value; a list or a word is
written back with a quote, so it can never be taken for a call or a variable. Definitions are kept
as text, and a call puts all its arguments into the body at once. Only the standard library is
imported, and nothing is taken from `acsl/variants/` or from the unit's own evaluator.
"""

from __future__ import annotations

import re
from decimal import Decimal
from fractions import Fraction
from functools import reduce

STEPS = 1000
SIGNS = {"+": "ADD", "-": "SUB", "*": "MULT", "/": "DIV"}
SHORTCUT = re.compile(r"C([AD]{1,3})R")
ATOM = r"[^\s()']+"


def closing(text: str, start: int) -> int:
    """Just after the item that begins at `start`."""
    if text[start] == "'":
        return closing(text, start + 1)
    if text[start] != "(":
        return re.compile(ATOM).match(text, start).end()
    depth = 0
    for at in range(start, len(text)):
        depth += {"(": 1, ")": -1}.get(text[at], 0)
        if depth == 0:
            return at + 1
    raise ValueError(f"no closing bracket in {text!r}")


def items(text: str) -> list[str]:
    """The items of a list, each as text."""
    found, at = [], 1
    while text[at] != ")":
        if text[at] == " ":
            at += 1
        else:
            end = closing(text, at)
            found.append(text[at:end])
            at = end
    return found


def outside_quotes(text: str) -> list[tuple[int, int, bool]]:
    """The parts of `text`: (start, end, whether it is quoted), in order."""
    parts, at = [], 0
    while at < len(text):
        quote = text.find("'", at)
        if quote < 0:
            quote = len(text)
        if quote > at:
            parts.append((at, quote, False))
        if quote < len(text):
            end = closing(text, quote)
            parts.append((quote, end, True))
            quote = end
        at = quote
    return parts


def put_in(text: str, values: dict[str, str]) -> str:
    """`text` with every name of `values` replaced at once, outside quotes only."""
    return "".join(text[a:b] if quoted else re.sub(
        r"(?<![^\s()])[A-Z]+(?![^\s()])", lambda m: values.get(m[0], m[0]), text[a:b])
        for a, b, quoted in outside_quotes(text))


def number(text: str) -> Fraction:
    return Fraction(text)


def as_text(value: Fraction) -> str:
    return str(value)  # a fraction such as 3/2 while the work goes on


def data(value: str) -> str:
    """A value's own text, without the quote; the empty list is `NIL`."""
    return value[1:] if value.startswith("'") else value


def quoted(text: str) -> str:
    """A list or a word as a value."""
    if text in ("()", "NIL"):
        return "NIL"
    return text if re.fullmatch(r"-?\d+(/\d+)?", text) else "'" + text


def listed(value: str) -> list[str]:
    return [] if value == "NIL" else items(data(value))


def step_into(value: str, letter: str) -> str:
    """One CAR (A) or CDR (D)."""
    first, *rest = listed(value)
    return quoted(first) if letter == "A" else quoted("(" + " ".join(rest) + ")")


def call(function: str, arguments: list[str]) -> str:
    """The value of a call of one of the lesson's functions, `EVAL` apart."""
    if shortcut := SHORTCUT.fullmatch(function):
        return reduce(step_into, reversed(shortcut[1]), arguments[0])
    if function == "CONS":
        return quoted("(" + " ".join([data(arguments[0]), *listed(arguments[1])]) + ")")
    if function == "REVERSE":
        return quoted("(" + " ".join(reversed(listed(arguments[0]))) + ")")
    if function == "ATOM":
        return "NIL" if data(arguments[0]).startswith("(") else "true"
    numbers = list(map(number, arguments))
    tests = {"EQ": lambda: numbers[0] == numbers[1], "POS": lambda: numbers[0] > 0,
             "NEG": lambda: numbers[0] < 0}
    if function in tests:
        return "true" if tests[function]() else "NIL"
    return as_text({
        "ADD": lambda: sum(numbers),
        "MULT": lambda: reduce(lambda a, b: a * b, numbers),
        "SUB": lambda: numbers[0] - numbers[1],
        "DIV": lambda: numbers[0] / numbers[1],
        "SQUARE": lambda: numbers[0] * numbers[0],
        "EXP": lambda: numbers[0] ** int(numbers[1]),
    }[function]())


def innermost(text: str) -> tuple[int, int] | None:
    """The first call outside every quote that holds no other call outside a quote."""
    opened = None
    for a, b, inside in outside_quotes(text):
        for at in range(a, b) if not inside else ():
            if text[at] == "(":
                opened = at
            elif text[at] == ")":
                return opened, at + 1
    return None


def worked_out(text: str, variables: dict[str, str], functions: dict) -> str:
    """The value of a statement, by rewriting it until no call is left."""
    for _ in range(STEPS):
        text = put_in(text, variables)
        span = innermost(text)
        if span is None:
            return text
        function, *arguments = items(text[span[0]:span[1]])
        function = SIGNS.get(function, function)
        if function == "EVAL":
            value = data(arguments[0])
        elif function in functions:
            names, body = functions[function]
            value = put_in(body, dict(zip(names, arguments, strict=True)))
        else:
            value = call(function, arguments)
        text = text[:span[0]] + value + text[span[1]:]
    raise ValueError("the rewriting does not end")


def run(program: str) -> str:
    """The value of the last statement."""
    variables: dict[str, str] = {}
    functions: dict[str, tuple[list[str], str]] = {}
    value = ""
    for line in program.split("\n"):
        head, *rest = items(line) if line.startswith("(") else [""]
        if head in ("DEF", "DEFUN"):
            functions[rest[0]] = items(rest[1]), rest[2]
        elif head in ("SETQ", "SET"):
            value = variables[data(rest[0])] = worked_out(rest[1], variables, functions)
        else:
            value = worked_out(line, variables, functions)
    return value


def written(value: str) -> str:
    """A value as the book writes it."""
    if not re.fullmatch(r"-?\d+(/\d+)?", value):
        return data(value)
    exact = Fraction(value)
    if exact.denominator == 1:
        return str(exact.numerator)
    shown = Decimal(exact.numerator) / Decimal(exact.denominator)
    assert Fraction(shown) == exact, f"{value} has no end as a decimal"
    return format(shown, "f")


def solve(statement: str) -> str:
    return written(run(re.search(r"```lisp\n(.*?)\n```", statement, re.DOTALL)[1]))
