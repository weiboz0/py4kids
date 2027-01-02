"""Hidden answers and hidden code that also stand in exported places (plan sep-005, C).

Both functions take a root of `demo_book.build_answer_model_root`.

`add_contest(root)` makes `demo` an ACSL book with a made-up season, and adds the unit `CONTEST`:
- `BASE_16` (Exercise 2) has the hidden answer `5E`, and its solution says `BASE_16_PROSE`.
- `LAST_DIGIT` (Exercise 4) has a hidden answer that the exported quick reference shows too.
- The exercises have `_Division: …_` lines; the lesson has a cell with a tag and a turtle figure.

`add_hidden_code(root)` adds the unit `CODE_UNIT` and the checkpoint `CODE_CHECKPOINT`. `FUNCTION` is the
hidden solution of Question 2, and stands three times in the exported sources: in the lesson's block
`CODE_BLOCK`, and twice in the released answer of Exercise 1. It has more than 30 tokens; a shorter one is
not looked for inside other text. Question 1 has a starter to write into.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("site_demo_items_for_leaks", Path(__file__).parent / "demo_items.py")
demo_items = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo_items)
demo_book = demo_items.demo_book
md, code, write, write_nb = demo_book.md, demo_book.code, demo_book.write, demo_book.write_nb

CONTEST = "unit-13-contest"
BASE_16, LAST_DIGIT = "u13e02", "u13e04"
BASE_16_PROSE = "So the answer is 5E."
REFERENCE_ANSWER = "n // 10"
LADDER_LINE = "ladder: [junior, senior]\n"
SEASON = f"""season_version: 1
source: made up for the demo book
retrieved: '2027-01-02'
divisions: [junior, senior]
{LADDER_LINE}contests:
- contest: 0
  name: Foundations
  units:
  - {{name: Foundations, divisions: [junior, senior]}}
- contest: 1
  name: Contest 1
  units:
  - {{name: Number Bases, divisions: [junior, senior]}}
- contest: 2
  name: Contest 2
  units:
  - {{name: Digits, divisions: [junior, senior]}}
- contest: 3
  name: Contest 3
  units:
  - {{name: Routes, divisions: [senior]}}
- contest: 4
  name: Contest 4
  units:
  - {{name: Machines, divisions: [senior]}}
"""

CODE_UNIT, CODE_CHECKPOINT = "unit-14-steps", "checkpoint-14-steps"
CODE_BLOCK, HIDDEN_CELL = "l14c1", "c14d02"
FUNCTION = '''def longest_word(words):
    longest = ""
    for word in words:
        if len(word) > len(longest):
            longest = word
    return longest'''


def add_contest(root: Path) -> Path:
    root = Path(root)
    base = root / demo_book.BOOK
    books = root / "books.yaml"
    books.write_text(books.read_text(encoding="utf-8") + "  acsl: true\n", encoding="utf-8")
    write(base / "curriculum" / "season.yaml", SEASON)
    reference = base / "back-matter" / "quick-reference.md"
    reference.write_text(reference.read_text(encoding="utf-8") + f"| `{REFERENCE_ANSWER}` | all digits but the last |\n",
                         encoding="utf-8")

    entry = base / "units" / CONTEST
    demo_items.write_manifest(entry, "print, variable, for-loop, range-function")
    write_nb(entry / "lesson.ipynb", [
        md("l13m0", "# Unit 13 — Contest Day\n\nA contest asks short questions. Here are two ideas that help."),
        code("l13c1", "price = 94\nprint(price % 16)", tags=["stretch"],
             outputs=[demo_book.nbformat.v4.new_output("stream", name="stdout", text="14\n")]),
        code("l13c2", "import turtle\n\nfor side in range(3):\n    turtle.forward(30)\n    turtle.left(120)",
             tags=["no-exec"]),
    ])
    questions = {
        1: ("Count the Bits", "Junior and above", "How many binary digits does the number 9 have?", "4", ""),
        2: ("A Shade of Grey", "Junior and above",
            "A screen stores a shade of grey as the number 94. Write that number in base 16.", "5E",
            f"Five sixteens are 80, and 14 more are needed.\n\n{BASE_16_PROSE}\n\n"),
        3: ("Two Roads", "Senior and above",
            ("Two roads lead from a farm to a mill, and five from the mill to a town. How many ways lead from the "
            "farm to the town?"), "10", ""),
        4: ("Without the Last Digit", "Senior and above",
            "`n` is a whole number above zero. Write a short expression for the number without its last digit.",
            REFERENCE_ANSWER, ""),
    }
    statements, solutions = [md("u13e00", "# Contest Questions")], [md("u13s00", "# Contest Questions: Solutions")]
    for number, (title, division, question, answer, why) in questions.items():
        statements.append(md(f"u13e{number:02d}", f"## Exercise {number}\n\n_Division: {division}._\n\n### {title}\n\n"
                             f"{question}", tags=["short-answer"]))
        solutions += [md(f"u13h{number:02d}", f"## Exercise {number}"),
                      md(f"u13s{number:02d}", f"{why}**Answer:** `{answer}`")]
    write_nb(entry / "exercises.ipynb", statements)
    write_nb(entry / "solutions.ipynb", solutions)
    demo_items.add_entries(base, (CONTEST, "Contest Day"))
    demo_book.git_add(root)
    return root


def add_hidden_code(root: Path) -> Path:
    root = Path(root)
    base = root / demo_book.BOOK
    entry = base / "units" / CODE_UNIT
    demo_items.write_manifest(entry, "print, variable, for-loop, def-function")
    write_nb(entry / "lesson.ipynb", [
        md("l14m0", "# Unit 14 — The Longest Word\n\nA sign maker needs to know how wide the sign must be."),
        code(CODE_BLOCK, FUNCTION),
        md("l14m1", "### Recap\n\n- Keep the best word so far, and compare each new word with it."),
    ])
    write_nb(entry / "exercises.ipynb", [
        md("u14e00", "# The Longest Word: Exercises"),
        md("u14e01", "## Exercise 1\n\n### Width of a Sign\n\nWrite `sign_width(words)`. It returns the number of "
           "letters of the longest word. Use the function of the lesson in it."),
        code("u14c01", "def sign_width(words):\n    pass"),
    ])
    use = "def sign_width(words):\n    return len(longest_word(words))"
    write_nb(entry / "solutions.ipynb", [
        md("u14s00", "# The Longest Word: Solutions"),
        md("u14s01", "## Exercise 1"),
        code("u14d01", f'{FUNCTION}\n\n\n{use}\n\n\nassert sign_width(["open", "late"]) == 4'),
        md("u14s02", "The same as a program that prints the width of one sign:\n\n"
           f'```python\n{FUNCTION}\n\n\nprint(len(longest_word(["fresh", "bread"])))\n```'),
    ])

    entry = base / "checkpoints" / CODE_CHECKPOINT
    demo_items.write_manifest(entry, "print, variable, for-loop, def-function")
    write_nb(entry / "checkpoint.ipynb", [
        md("c14c00", "# Checkpoint 14 — The Longest Word"),
        md("c14c01", "## Question 1\n\nWrite `first_word(words)`. It returns the first word of the list."),
        code("c14c02", "def first_word(words):\n    pass"),
        md("c14c03", "## Question 2\n\nWrite `longest_word(words)` once more, without looking at the lesson."),
        code("c14c04", "def longest_word(words):\n    pass"),
    ])
    write_nb(entry / "solutions.ipynb", [
        md("c14s00", "# Checkpoint 14: Solutions"),
        md("c14s01", "## Question 1"),
        code("c14d01", 'def first_word(words):\n    return words[0]\n\n\nassert first_word(["red", "sky"]) == "red"'),
        md("c14s02", "## Question 2"),
        code(HIDDEN_CELL, f'{FUNCTION}\n\n\nassert longest_word(["a", "tree", "is"]) == "tree"'),
    ])
    demo_items.add_entries(base, (CODE_UNIT, "The Longest Word"), (CODE_CHECKPOINT, "The Longest Word"))
    demo_book.git_add(root)
    return root
