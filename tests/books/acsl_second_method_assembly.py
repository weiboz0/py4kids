"""A second method for the short answers of ACSL Unit 15 (plan sav-004 Part 3).

`solve(statement)` reads the program, its inputs and what is asked from the statement's own text.
Each line is turned into a Python function that changes a machine and says which line comes next;
the program is then a table of functions to step through. Nothing here is taken from
`acsl/variants/` or from the unit's own verifier, and only the standard library is imported.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from fractions import Fraction
from math import trunc

STEPS = 5000


class Machine:
    def __init__(self, inputs: list[int]):
        self.acc = 0
        self.places: dict[str, int] = {}
        self.inputs = iter(inputs)
        self.printed: list[int] = []

    def value(self, operand: str) -> int:
        return int(operand[1:]) if operand.startswith("=") else self.places[operand]


ARITHMETIC: dict[str, Callable[[int, int], int]] = {
    "LOAD": lambda _acc, value: value,
    "ADD": lambda acc, value: acc + value,
    "SUB": lambda acc, value: acc - value,
    "MULT": lambda acc, value: acc * value,
    "DIV": lambda acc, value: trunc(Fraction(acc, value)),
}
JUMPS: dict[str, Callable[[int], bool]] = {
    "BU": lambda _acc: True,
    "BE": lambda acc: acc == 0,
    "BG": lambda acc: acc > 0,
    "BL": lambda acc: acc < 0,
}


def step(opcode: str, operand: str, after: int, lines: dict[str, int]):
    """The function of one line: it changes the machine and returns the next line's number."""
    def calculate(machine):
        machine.acc = ARITHMETIC[opcode](machine.acc, machine.value(operand))
        return after

    def jump(machine):
        return lines[operand] if JUMPS[opcode](machine.acc) else after

    def store(machine):
        machine.places[operand] = machine.acc
        return after

    def read(machine):
        machine.places[operand] = next(machine.inputs)
        return after

    def show(machine):
        machine.printed.append(machine.places[operand])
        return after

    if opcode in ARITHMETIC:
        return calculate
    if opcode in JUMPS:
        return jump
    return {"STORE": store, "READ": read, "PRINT": show, "DC": lambda _machine: after,
            "END": lambda _machine: None}[opcode]


def run(source: str, inputs: list[int]) -> Machine:
    """The machine after the program's `END`."""
    rows = [(line[:6].strip(), *(line[6:].split() + [""])[:2]) for line in source.split("\n")]
    lines = {label: number for number, (label, _opcode, _operand) in enumerate(rows) if label}
    table = [step(opcode, operand, number + 1, lines)
             for number, (_label, opcode, operand) in enumerate(rows)]
    machine = Machine(inputs)
    machine.places = {label: int(operand) for label, opcode, operand in rows if opcode == "DC"}
    at = 0
    for _ in range(STEPS):
        at = table[at](machine)
        if at is None:
            return machine
    raise AssertionError(f"no END within {STEPS} steps")


def program(statement: str) -> str:
    return re.search(r"```text\n(.*?)\n```", statement, re.DOTALL)[1]


def listed_inputs(statement: str) -> list[int]:
    """The numbers of "The input number(s) is/are …", whose minus sign is U+2212."""
    shown = re.search(r"The input numbers? (?:is|are) ([^.]*?)(?:, in that order)?\.", statement)
    return [int(number.replace("\N{MINUS SIGN}", "-"))
            for number in re.findall("\N{MINUS SIGN}?\\d+", shown[1])] if shown else []


def solve(statement: str) -> str:
    machine = run(program(statement), listed_inputs(statement))
    asked = re.search(r"what number is in the location `(\w+)`\?", statement)
    if asked:
        return str(machine.places[asked[1]])
    assert "What does this program print?" in statement, statement
    return " ".join(map(str, machine.printed))
