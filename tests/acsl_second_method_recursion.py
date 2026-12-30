"""A second method for the short answers of ACSL Unit 02 (plan sav-005 Part 3).

`solve(statement)` reads the definitions and the question from the statement's own text. Nothing
recurses: every call that the asked one can reach is collected, and a table of values is filled
until nothing changes. The number of calls comes from a second table, in which a call counts 1 and
the counts of the calls that its row makes, repeats included. Only the standard library is
imported, and nothing is taken from `acsl/variants/`.
"""

from __future__ import annotations

import re
from collections import deque

CALL = re.compile(r"\b([fg])\(((?:[^()]|\([^()]*\))*)\)")  # an argument holds one pair of brackets
REACH = 5000  # calls that may be collected
BUILT_IN = {"__builtins__": {}, "abs": abs, "floor": lambda value: value}


class Undefined(Exception):
    """A call that has no value: no row or two rows fit, or its calls never end."""


def python(text: str) -> str:
    """The notation in Python: whole division keeps `floor` exact, and `=` compares."""
    text = re.sub(r"(?<![<>!=])=(?!=)", "==", text)
    return text.replace(" mod ", " % ").replace("/", "//")


def definitions(statement: str) -> dict[str, tuple[list[str], list[tuple[str, str]]]]:
    """Function name -> its variables and its (value, condition) rows."""
    fence = re.search(r"```text\n(.*?)\n```", statement, re.DOTALL)[1]
    found = {}
    for block in fence.split("\n\n"):
        name, variables, first = re.match(r"(\w)\(([\w, ]+)\) = (.*)", block, re.DOTALL).groups()
        rows = [re.fullmatch(r"\s*\{ (.*?)\s{2,}if (.*)", line).groups()
                for line in first.split("\n")]
        found[name] = (variables.split(", "), rows)
    return found


def fitting_rows(functions, name: str, arguments: tuple[int, ...]) -> list[str]:
    """The values of the rows whose condition holds."""
    variables, rows = functions[name]
    known = BUILT_IN | dict(zip(variables, arguments, strict=True))
    fitting = []
    for value, condition in rows:
        for left in re.findall(r"(\w+) mod", condition + " " + value):
            if left in known and known[left] < 0:
                raise Undefined(f"mod of {known[left]}")
        if eval(python(condition), known):
            fitting.append(value)
    return fitting


def expand(functions, name: str, arguments: tuple[int, ...]):
    """The one fitting row with each call replaced by a place in a list, and those calls."""
    fitting = fitting_rows(functions, name, arguments)
    if len(fitting) != 1:
        raise Undefined(f"{len(fitting)} rows fit {name}{arguments}")
    known = BUILT_IN | dict(zip(functions[name][0], arguments, strict=True))
    calls = []

    def note(match) -> str:
        inner = tuple(eval(python(part), known) for part in match[2].split(", "))
        calls.append((match[1], inner))
        return f"made[{len(calls) - 1}]"

    return CALL.sub(note, fitting[0]), known, calls


def tables(functions, asked: tuple[str, tuple[int, ...]]) -> tuple[dict, dict]:
    """The value and the number of calls of every call that `asked` reaches."""
    reached, waiting = {}, deque([asked])
    while waiting:
        call = waiting.popleft()
        if call not in reached:
            reached[call] = expand(functions, *call)
            waiting.extend(reached[call][2])
        if len(reached) > REACH:
            raise Undefined("the calls never end")
    values, counts = {}, {}
    while asked not in values:
        ready = [call for call, (_text, _known, calls) in reached.items()
                 if call not in values and all(inner in values for inner in calls)]
        if not ready:
            raise Undefined("the calls go round in a circle")
        for call in ready:
            text, known, calls = reached[call]
            values[call] = eval(python(text), known | {"made": [values[c] for c in calls]})
            counts[call] = 1 + sum(counts[c] for c in calls)
    return values, counts


def solve(statement: str) -> str:
    functions = definitions(statement)
    counting = re.search(r"How many calls to `f` are made in total, counting the first call "
                         r"`(\w)\((-?\d+)\)`\?", statement)
    asked = counting or re.search(r"Find `(\w)\((-?\d+(?:, -?\d+)*)\)`\.", statement)
    call = asked[1], tuple(map(int, asked[2].split(", ")))
    values, counts = tables(functions, call)
    return str((counts if counting else values)[call])
