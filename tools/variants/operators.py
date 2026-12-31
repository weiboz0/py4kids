"""The operator slots of a Boolean expression (design 018 D2, v15; plan sav-003 Part 1.1).

A binding with `operators: [...]` may vary one two-input operator. Its slot lies in a code span that
is a Boolean expression, before and after the values go in: capital letters, `~`, round brackets and
the four operators below. A NOT sign or a bracket never varies, so every variant is well formed. The
builder asks here whether a code span qualifies.
"""

from __future__ import annotations

import re

OPERATORS = ("*", "+", "⊕", "⊙")
LETTER = re.compile(r"[A-Z]", re.ASCII)


def is_expression(text: str) -> bool:
    """Whether `text` is a Boolean expression. Spaces do not count; `AB` is no product."""
    depth, operand = 0, True  # `operand`: a letter, `~` or `(` comes next, not an operator or `)`
    for sign in text.replace(" ", ""):
        if operand and sign == "(":
            depth += 1
        elif operand and LETTER.fullmatch(sign):
            operand = False
        elif not operand and sign in OPERATORS:
            operand = True
        elif not operand and sign == ")" and depth:
            depth -= 1
        elif not (operand and sign == "~"):
            return False
    return not operand and depth == 0


def skeleton(text: str) -> str:
    """The expression with every letter and every operator alike: what is left are the NOT signs, the
    brackets and the spaces."""
    return "".join("*" if sign in OPERATORS else LETTER.sub("A", sign) for sign in text)


def grammar_problems(text: str) -> list[str]:
    return [] if is_expression(text) else [f"operators: {text!r} is not a Boolean expression"]


def changed_problems(authored: str, text: str) -> list[str]:
    """The second check, on a code span with values in its slots."""
    problems = grammar_problems(text)
    if not problems and skeleton(text) != skeleton(authored):
        problems.append(f"operators: the values change a NOT sign or a bracket of {authored!r}")
    return problems
