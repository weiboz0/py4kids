"""The program fence of an item (design 018 D2, v16; plan sav-004 Part 1.1).

An entry with `program_fence: <language>` may vary the numbers inside its statement's one `text`
fence, which holds a program in that language. Each language has a line grammar here, and a language
without one cannot be declared. `assembly` is Unit 15's notation, in columns:

    N     DC    20
    LOOP  PRINT N
          LOAD  N
          SUB   =6
          STORE N
          BG    LOOP
          END

A slot is one whole literal, its sign included: the number of a `DC` line, or the number after `=`.
Labels, opcodes, names, the `=`, the order of the lines and the spacing never vary. The parser
(`markdown.py`) places any `text` fence; the builder asks here whether an item may use it.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import NamedTuple

NAMES = "a name that the program defines"  # what `assigned_names` holds, for a finding


# --- assembly -----------------------------------------------------------------------------------------

READERS = frozenset({"LOAD", "ADD", "SUB", "MULT", "DIV"})  # of a location or immediate data
WRITERS = frozenset({"STORE", "READ"})
BRANCHES = frozenset({"BE", "BG", "BL", "BU"})
OPCODES = READERS | WRITERS | BRANCHES | {"DC", "PRINT", "END"}
NAME = re.compile(r"[A-Z]{1,5}")
NUMBER = re.compile(r"0|-?[1-9][0-9]{0,2}")
OPCODE_AT, OPERAND_AT = 6, 12  # offsets in a line: columns 7 and 13


class _Line(NamedTuple):
    label: str
    opcode: str
    operand: str


def _fields(line: str) -> _Line:
    """The three columns of a line; `_line_problem` says whether they are well formed."""
    return _Line(line[:OPCODE_AT].rstrip(" "), line[OPCODE_AT:OPERAND_AT].rstrip(" "),
                 line[OPERAND_AT:])


def _name_problem(text: str, what: str) -> str | None:
    if not NAME.fullmatch(text):
        return f"{text!r} is not a {what} of 1 to 5 capital letters"
    return f"the opcode {text!r} is not a {what}" if text in OPCODES else None


def _operand_problem(opcode: str, operand: str) -> str | None:
    if opcode == "DC":
        return None if NUMBER.fullmatch(operand) else f"DC takes a number, not {operand!r}"
    if operand.startswith("=") and opcode in READERS:
        number = operand[1:]
        return None if NUMBER.fullmatch(number) else f"`=` takes a number, not {number!r}"
    return _name_problem(operand, "name")


def _line_problem(line: str) -> str | None:
    """Why a line has another form, or None."""
    label, opcode, operand = _fields(line)
    if opcode not in OPCODES:
        return f"{opcode!r} at column {OPCODE_AT + 1} is not an opcode"
    problem = _name_problem(label, "label") if label else None
    if problem:
        return problem
    if opcode == "END":
        return None if line[OPCODE_AT:] == "END" else "END ends its line"
    if opcode == "DC" and not label:
        return "DC needs a label"
    return _operand_problem(opcode, operand)


def _program_problems(lines: list[_Line]) -> list[str]:
    """The faults between well-formed lines: the end, the labels, the branches and the names."""
    problems = [] if lines[-1].opcode == "END" else ["the last line is not END"]
    problems += ["an END stands before the last line"
                 for line in lines[:-1] if line.opcode == "END"]
    labels = [line.label for line in lines if line.label]
    problems += [f"the label {label!r} is defined twice"
                 for label in dict.fromkeys(labels) if labels.count(label) > 1]
    instructions = {line.label for line in lines if line.label and line.opcode != "DC"}
    locations = _names(lines) - instructions
    for _label, opcode, operand in lines:
        if opcode in BRANCHES and operand not in instructions:
            problems.append(f"'{opcode} {operand}' does not go to the label of an instruction")
        elif opcode in WRITERS and operand in instructions:
            problems.append(f"'{opcode} {operand}' writes to the label of an instruction")
        elif (opcode in READERS | {"PRINT"} and not operand.startswith("=")
              and operand not in locations):
            problems.append(f"'{opcode} {operand}' reads a name without a DC, STORE or READ")
    return list(dict.fromkeys(problems))


def _names(lines: list[_Line]) -> set[str]:
    """The labels, and the locations that a STORE or a READ makes."""
    return ({line.label for line in lines if line.label}
            | {line.operand for line in lines if line.opcode in WRITERS})


def _assembly_problems(text: str) -> list[str]:
    lines = text.split("\n")
    problems = [f"{line!r}: {problem}" for line in lines if (problem := _line_problem(line))]
    return problems or _program_problems(list(map(_fields, lines)))


def _assembly_names(text: str) -> set[str]:
    return _names(list(map(_fields, text.split("\n"))))


def _assembly_literals(text: str) -> set[tuple[int, int]]:
    spans, at = set(), 0
    for line in text.split("\n"):
        _label, opcode, operand = _fields(line)
        if opcode == "DC" or operand.startswith("="):
            spans.add((at + OPERAND_AT + operand.startswith("="), at + len(line)))
        at += len(line) + 1
    return spans


# --- every language -----------------------------------------------------------------------------------


class _Grammar(NamedTuple):
    problems: Callable[[str], list[str]]  # why a text is no program
    names: Callable[[str], set[str]]  # of a program: the names it defines
    literals: Callable[[str], set[tuple[int, int]]]  # of a program: the spans of its literals


GRAMMARS = {"assembly": _Grammar(_assembly_problems, _assembly_names, _assembly_literals)}
LANGUAGES = tuple(GRAMMARS)  # what `program_fence` may name


def grammar_problems(text: str, language: str) -> list[str]:
    """Why a fence is no program: its lines of another form, else each fault between the lines."""
    return [f"program_fence: {problem}" for problem in GRAMMARS[language].problems(text)]


def assigned_names(text: str, language: str) -> set[str]:
    """The names that never vary, in the prose either."""
    return GRAMMARS[language].names(text)


def slot_problems(text: str, slots: list[tuple[str, int, int]], language: str) -> list[str]:
    """The `(name, start, end)` slots of a fence's text that cover anything but one literal."""
    allowed = GRAMMARS[language].literals(text)
    return [f"program_fence: slot {name!r} ({text[start:end]!r}) is not one whole number of the "
            "program" for name, start, end in slots if (start, end) not in allowed]


def skeleton(text: str, language: str) -> str:
    """The program with every literal taken out."""
    out, at = "", 0
    for start, end in sorted(GRAMMARS[language].literals(text)):
        out, at = out + text[at:start], end
    return out + text[at:]


def changed_problems(authored: str, text: str, language: str) -> list[str]:
    """The second check, on a fence with values in its slots: still a program, and the same one but
    for its literals."""
    problems = grammar_problems(text, language)
    if not problems and skeleton(text, language) != skeleton(authored, language):
        problems.append("program_fence: the values change more than the program's numbers")
    return problems
