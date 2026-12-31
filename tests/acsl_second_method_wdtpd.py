"""A second method for the "What does this program do?" questions of ACSL (plan sav-007 Part 3).

`solve(statement)` lets Python itself run the program that the statement shows, with the input that
it shows. ACSL pseudocode is first translated line by line with the lesson's table: `int` is
`floor`, `FOR` includes its end, and an array is a dictionary, so a box without a value stops the
run. The programs run in one other process, in an empty folder and with a time limit. Only the
standard library is imported, and nothing is taken from `acsl/variants/` or from `tools/`.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile

SECONDS = 60  # for one call of `solve_all`
FENCE = re.compile(r"```(\w+)\n(.*?)\n```", re.DOTALL)
SPAN = re.compile(r"\*\*Input\.\*\* `\w+ = (\d+)`")
FILLS = re.compile(r", (?=[A-Z]\(\d+\) = )")  # between two boxes that one line fills
FOR = re.compile(r"FOR (\w+) = (.+?) TO (.+?)(?: STEP (.+))?")

# Reads [[program, input], ...] and writes the text that each prints, each with its own names.
DRIVER = """
import contextlib, io, json, sys
shown = []
for program, given in json.load(sys.stdin):
    sys.stdin, out = io.StringIO(given), io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(program, "<statement>", "exec"), {"__name__": "__main__"})
    shown.append(out.getvalue())
json.dump(shown, sys.stdout)
"""
PRELUDE = """from math import floor
def including(start, end, step=1):
    return range(start, end + (1 if step > 0 else -1), step)
"""


def boxes(text: str) -> str:
    """`A(i + 1)` as `A[i + 1]`; the brackets of `int(...)` and `abs(...)` stay."""
    out, open_brackets = "", []
    for at, char in enumerate(text):
        if char == "(":
            open_brackets.append(at > 0 and text[at - 1].isupper())
            out += "[" if open_brackets[-1] else "("
        elif char == ")":
            out += "]" if open_brackets.pop() else ")"
        else:
            out += char
    return out


def python_lines(line: str) -> tuple[int, list[str], int]:
    """A line of pseudocode in Python, and how the indentation changes before and after it."""
    line = re.sub(r"\bint\(", "floor(", line)
    if match := FOR.fullmatch(line):
        name, *bounds = match.groups()
        return 0, [f"for {name} in including({boxes(', '.join(filter(None, bounds)))}):"], 1
    if line.startswith("WHILE "):
        return 0, [f"while {boxes(line[6:])}:"], 1
    if line.startswith("IF "):
        return 0, [f"if {boxes(line[3:].removesuffix(' THEN'))}:"], 1
    if line == "ELSE":
        return -1, ["else:"], 1
    if line in ("END IF", "END WHILE") or line.startswith("NEXT "):
        return -1, [], 0
    if line.startswith("INPUT "):
        return 0, [f"{line[6:]} = int(input())"], 0
    if line.startswith("OUTPUT "):
        return 0, [f"print({boxes(line[7:])})"], 0
    return 0, [boxes(part) for part in FILLS.split(line)], 0


def translated(program: str) -> str:
    """A program in ACSL pseudocode as one in Python."""
    out = [f"{array} = {{}}" for array in sorted(set(re.findall(r"\b([A-Z])\(", program)))]
    depth = 0
    for line in program.split("\n"):
        before, lines, after = python_lines(line.strip())
        depth += before
        out += ["    " * depth + text for text in lines]
        depth += after
    return PRELUDE + "\n".join(out) + "\n"


def program_and_input(statement: str) -> tuple[str, str]:
    """The statement's program in Python, and the text that it reads."""
    (language, program), *more = FENCE.findall(statement)
    if language == "python":
        return program + "\n", "".join(f"{text}\n" for _info, text in more)
    return translated(program), "".join(f"{given}\n" for given in SPAN.findall(statement))


def solve_all(statements: list[str]) -> list[str]:
    """What each statement's program prints, without the final newline."""
    with tempfile.TemporaryDirectory() as folder:
        done = subprocess.run([sys.executable, "-I", "-c", DRIVER], cwd=folder, timeout=SECONDS,
                              input=json.dumps([program_and_input(text) for text in statements]),
                              capture_output=True, text=True, check=True)
    return [text.removesuffix("\n") for text in json.loads(done.stdout)]


def solve(statement: str) -> str:
    return solve_all([statement])[0]
