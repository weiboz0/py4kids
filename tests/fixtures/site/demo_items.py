"""Single items that the demo book lacks (plan sep-005, A3).

`add_items(base)` adds `unit-08-items` and `checkpoint-08-items` to the book folder `base` of a root of
`demo_book.build_site_root` (or one made from it). It appends to the syllabus and to the timing cache, so
other adders may run before or after it. `add_entries`, `add_timing` and `write_manifest` are there for
them too.

Each item has one property, and a constant with the last part of its key. In the unit:

- `FREE_DESIGN`, `DICE`: the output is the same on two runs, and nothing in the statement fixes it.
- `FIX_THE_BUG`: the starter, not the statement, holds the text to print.
- `WORKED_SAMPLE`: an `**Expected output:**` fence.
- `PREDICT_COMMENTS`: to predict, with a starter of comments only. All snippets stand in one fence,
  because only the first fence is run.
- `BARE_VALUES`: the words of a predict question, but its program prints nothing.
- `PRINTS_18`: even, so `18` is hidden; the statement shows it, and the title is another one.
- `SAMPLE_AFTER_PROSE`: the sample input's fence follows a sentence; eleven fixture pairs.
- `BROKEN_CODE`: several sentences and no list. `SPECIFICATION`: a `**Specification:**` paragraph.
- `CODE_SPAN`: a code span with a quoted string that has two spaces inside each end. The quotes matter:
  a span loses one space at each end otherwise.
- `FULL_STOP_ONE`, `FULL_STOP_TWO`: code in mid-sentence with a full stop inside the span.

In the checkpoint: `MESSAGE_QUESTION` ("Which one message prints?") and `QUESTION_MARK` (code in
mid-sentence with a question mark inside the span).
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

_spec = importlib.util.spec_from_file_location("site_demo_book_for_items",
                                               Path(__file__).parent / "demo_book.py")
demo_book = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo_book)
md, code, write, write_nb = demo_book.md, demo_book.code, demo_book.write, demo_book.write_nb
BOOK = demo_book.BOOK

UNIT, CHECKPOINT = "unit-08-items", "checkpoint-08-items"

FREE_DESIGN, PRINTS_18, DICE, FIX_THE_BUG = "u8e01", "u8e02", "u8e03", "u8e04"
WORKED_SAMPLE, PREDICT_COMMENTS, SAMPLE_AFTER_PROSE, BARE_VALUES = "u8e05", "u8e06", "u8e07", "u8e08"
BROKEN_CODE, SPECIFICATION, CODE_SPAN = "u8e09", "u8e10", "u8e11"
FULL_STOP_ONE, FULL_STOP_TWO = "u8e12", "u8e13"
MESSAGE_QUESTION, QUESTION_MARK = "c8c01", "c8c02"

BUG_TEXT = "The kite shop is open!"
SEED_LINE = "random.seed(8)\n"
SNIPPETS = ('print("red", "blue")', 'print(1, 2, 3, sep="/")', 'print("stop", end="; ")\nprint("go")')
PREDICTED = "red blue\n1/2/3\nstop; go\n"
QUOTED_SPAN = '`"  blue kite  "`'

# The sample is the first pair.
SAMPLE_LISTS = [[2, 5, 8], [1, 4], [3, 9, 9, 9], [2, 0, 7], [4, 1, 2, 3, 4], [1, 0], [2, 50, 50],
                [3, 12, 6, 30], [5, 8, 8, 1, 1, 2], [2, 99, 1], [3, 20, 30, 40]]
SAMPLE_SOLVER = ("count = int(input())\nbiggest = 0\nfor _ in range(count):\n    number = int(input())\n"
                 "    if number > biggest:\n        biggest = number\nprint(biggest)\n")

# number -> (title, statement, starter, solution)
EXERCISES = {
    1: ("Shop Sign",
        "Design a sign for a shop that you would like to have. Print its name and one sentence about it.",
        "",
        'print("Nina\'s Paper Boats")\nprint("Every boat floats, or you get a new one.")'),
    2: ("Chairs in the Hall",
        ("A hall has 3 rows with 6 chairs in each row. Work out the number of chairs and print it. "
        "Your program prints `18`."),
        "rows = 3\nchairs = 6",
        "rows = 3\nchairs = 6\nprint(rows * chairs)"),
    3: ("One Throw",
        "Import `random`. Throw a die with six sides once and tell the player the number in a sentence.",
        "",
        (f"import random\n{SEED_LINE}\nthrow = random.randint(1, 6)\n"
        'print(f"You threw a {throw}.")')),
    4: ("The Sign That Stops",
        "This program stops with an error before it prints. Read the message, find the line and mend it.",
        f'print("{BUG_TEXT})',
        f'print("{BUG_TEXT}")'),
    5: ("Next Stop",
        ("A bus shows the name of the next stop. Use the variable `stop` in the line that you print.\n\n"
        '**Given:**\n\n```python\nstop = "Mill Lane"\n```\n\n'
        "**Expected output:**\n\n```text\nNext stop: Mill Lane\n```"),
        'stop = "Mill Lane"',
        'stop = "Mill Lane"\nprint(f"Next stop: {stop}")'),
    6: ("Three Small Programs",
        "Predict the output of these three small programs, one after the other.\n\n"
        "```python\n" + "\n".join(SNIPPETS) + "\n```",
        "# Write what you expect here, before you run anything.",
        "\n".join(SNIPPETS)),
    7: ("The Biggest Number",
        ("Read how many numbers there are, then the numbers. Print the biggest one.\n\n"
        "### Sample Input\n\nThe first line says that two numbers follow:\n\n"
        "```text\n2\n5\n8\n```\n\n### Sample Output\n\n```text\n8\n```"),
        "", SAMPLE_SOLVER.rstrip()),
    8: ("What Comes First",
        ("Without running the two lines, write down their values. Then print both to see if you are right.\n\n"
        "```python\n3 + 4 * 2\n(3 + 4) * 2\n```\n\n**Expected output:**\n\n```text\n11\n14\n```"),
        "# First value:\n# Second value:",
        "print(3 + 4 * 2)\nprint((3 + 4) * 2)"),
    9: ("Tall Enough",
        ("There is a mistake in this program. Start it and type `130`. Look at the answer that it gives you.\n\n"
        "Now mend the program so that it lets tall people in."),
        'height = input("How tall are you? ")\nif height > 120:\n    print("Come in")',
        'height = int(input("How tall are you? "))\nif height > 120:\n    print("Come in")'),
    10: ("Parcel Label",
         ("A post office writes a label for every parcel.\n\n"
         "**Specification:** Ask for a name and a town. Print the name in capitals, then the town on the next "
         "line."),
         "",
         'name = input("Name? ")\ntown = input("Town? ")\nprint(name.upper())\nprint(town)'),
    11: ("Tidy the Name",
         f"Store {QUOTED_SPAN} in a variable. Take away the spaces at both ends and print the text in capitals.",
         "",
         'name = "  blue kite  "\nprint(name.strip().upper())'),
    12: ("Countdown",
         "Count down from 3 to 1 with a loop. Print `Lift off. Hold on.` when the count is over.",
         "",
         'for number in range(3, 0, -1):\n    print(number)\nprint("Lift off. Hold on.")'),
    13: ("Closing Time",
         "Store the closing hour in `hour`. Print `We close soon. Please pay.` before you print the hour.",
         "",
         'hour = 17\nprint("We close soon. Please pay.")\nprint(hour)'),
}


# --- for every adder ----------------------------------------------------------------------------


def add_entries(base: Path, *entries: tuple[str, str]) -> None:
    """Append `(id, title)` rows to the syllabus."""
    path = base / "syllabus.md"
    text = path.read_text(encoding="utf-8")
    number = len(re.findall(r"^\| \d+ \|", text, re.MULTILINE))
    rows = [f"| {n} | `{name}` | {title} |\n" for n, (name, title) in enumerate(entries, start=number + 1)]
    path.write_text(text + "".join(rows), encoding="utf-8")


def write_manifest(entry: Path, requires: str, introduces: str = "") -> None:
    """The manifest of a unit or checkpoint; the concepts are comma-separated ids."""
    write(entry / "manifest.yaml", f"id: {entry.name}\nkind: {entry.name.split('-')[0]}\nconcepts:\n"
          f"  introduces: [{introduces}]\n  requires: [{requires}]\n  practices: []\n")


def add_timing(base: Path, entry_dir: Path, number: int, cell_id: str, cpu_ms: int = 100) -> None:
    """Add the solver of a unit's exercise and its fixtures to the timing cache, which keeps the others."""
    from tools.export.answers import solver_fingerprint
    from tools.export.timing import cache_path

    solver = entry_dir / "assets" / f"ex{number}.py"
    pairs = sorted((int(inp.stem), inp, inp.with_suffix(".out")) for inp in solver.with_suffix("").glob("*.in"))
    path = cache_path(base.parent, base.name)
    data = json.loads(path.read_text(encoding="utf-8"))
    data["items"][f"{base.name}/{entry_dir.name}/exercises/{cell_id}"] = {
        "cpu_ms": cpu_ms, "measured_ms": 20, "cases": len(pairs), "fingerprint": solver_fingerprint(solver, pairs)}
    write(path, json.dumps(data, sort_keys=True, indent=1) + "\n")


# --- the two entries ------------------------------------------------------------------------------


def _unit(base: Path) -> None:
    entry = base / "units" / UNIT
    write_manifest(entry, "print, variable, for-loop, range-function", introduces="input")
    statements, solutions = [md("u8e00", "# Single Items")], [md("u8s00", "# Single Items: Solutions")]
    for number, (title, statement, starter, solution) in EXERCISES.items():
        statements += [md(f"u8e{number:02d}", f"## Exercise {number}\n\n### {title}\n\n{statement}"),
                       code(f"u8c{number:02d}", starter)]
        solutions += [md(f"u8s{number:02d}", f"## Exercise {number}"), code(f"u8d{number:02d}", solution)]
    write_nb(entry / "exercises.ipynb", statements)
    write_nb(entry / "solutions.ipynb", solutions)
    write(entry / "assets" / "ex7.py", SAMPLE_SOLVER)
    for n, numbers in enumerate(SAMPLE_LISTS, start=1):
        write(entry / "assets" / "ex7" / f"{n}.in", "".join(f"{number}\n" for number in numbers))
        write(entry / "assets" / "ex7" / f"{n}.out", f"{max(numbers[1:])}\n")
    add_timing(base, entry, 7, SAMPLE_AFTER_PROSE)


def _checkpoint(base: Path) -> None:
    entry = base / "checkpoints" / CHECKPOINT
    write_manifest(entry, "print, input, variable")
    program = ('water = 40\n\nif water > 80:\n    print("Very full")\nelif water > 20:\n    print("Half full")\n'
               'else:\n    print("Nearly empty")')
    write_nb(entry / "checkpoint.ipynb", [
        md("c8c00", "# Checkpoint 8 — Single Items"),
        md(MESSAGE_QUESTION, "## Question 1\n\nRead this program. Which one message prints? Say why.\n\n"
           f"```python\n{program}\n```"),
        md(QUESTION_MARK, "## Question 2\n\nWrite a line that asks `Which seat? ` and keeps the reply in `seat`."),
        code("c8c03", ""),
    ])
    write_nb(entry / "solutions.ipynb", [
        md("c8s00", "# Checkpoint 8: Solutions"),
        md("c8s01", "## Question 1"),
        code("c8s02", program),
        md("c8s03", "## Question 2"),
        code("c8s04", 'seat = input("Which seat? ")'),
    ])


def add_items(base: Path) -> Path:
    """Add both entries to the book folder `base`, and return it."""
    base = Path(base)
    _unit(base)
    _checkpoint(base)
    add_entries(base, (UNIT, "Single Items"), (CHECKPOINT, "Single Items"))
    demo_book.git_add(base.parent)
    return base
