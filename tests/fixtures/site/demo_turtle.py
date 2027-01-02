"""Turtle exercises whose code stands in files only (plan sep-005, B2).

`add_turtle(base)` adds two units to the book folder `base` of a root of `demo_book.build_site_root`. No
cell of a notebook imports the turtle; the starters and solutions in `assets/` do.

- `TURTLE`: both exercises use the turtle, and each has its import in one place only. Exercise 1 has it in
  the solution `assets/solutions_ex1.py`; its starter lacks it, and to add it is the task. Exercise 2 has
  it in the starter `SPIRAL_START`. The answer of Exercise 1 is released, with its drawing.
- `PLANS`: Exercise 1 uses the turtle; Exercises 2 and 3 are plans without it.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("site_demo_items_for_turtle", Path(__file__).parent / "demo_items.py")
demo_items = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo_items)
demo_book = demo_items.demo_book
md, code, write, write_nb = demo_book.md, demo_book.code, demo_book.write, demo_book.write_nb

TURTLE, PLANS = "unit-11-turtle", "unit-12-plans"
SPIRAL_START = "spiral_start.py"

GATE = "for side in range(4):\n    turtle.forward(40)\n    turtle.right(90)\n\nturtle.done()\n"
SPIRAL = ("import turtle\n\nlength = 10\nfor step in range(6):\n    turtle.forward(length)\n    turtle.left(60)\n"
          "    length = length + 5\n\nturtle.done()\n")
TENT = "import turtle\n\nfor side in range(3):\n    turtle.forward(70)\n    turtle.left(120)\n\nturtle.done()\n"


def _turtle(base: Path) -> None:
    entry = base / "units" / TURTLE
    demo_items.write_manifest(entry, "print, variable, for-loop, range-function")
    write_nb(entry / "exercises.ipynb", [
        md("u11e00", "# Turtle Files"),
        md("u11e01", "## Exercise 1\n\n### The Gate\n\nThe program `assets/gate_start.py` stops at its first step, "
           "because nobody told Python about the turtle. Add the line that is missing."),
        md("u11e02", f"## Exercise 2\n\n### How Long Is the Spiral\n\nRun `assets/{SPIRAL_START}` and look at the "
           "drawing. Then write a program without a drawing that adds up the lengths of its lines."),
    ])
    write_nb(entry / "solutions.ipynb", [
        md("u11s00", "# Turtle Files: Solutions"),
        md("u11s01", "## Exercise 1\n\nThe import comes first, before any line that moves the turtle."),
        md("u11s02", "## Exercise 2\n\nEach line is five steps longer than the one before it, and there are six."),
    ])
    write(entry / "assets" / "gate_start.py", "# Draw a gate.\n" + GATE)
    write(entry / "assets" / "solutions_ex1.py", "import turtle\n\n" + GATE)
    write(entry / "assets" / SPIRAL_START, SPIRAL)
    write(entry / "assets" / "solutions_ex2.py",
          "total = 0\nlength = 10\nfor step in range(6):\n    total = total + length\n    length = length + 5\n"
          "print(total)\n")


def _plans(base: Path) -> None:
    entry = base / "units" / PLANS
    demo_items.write_manifest(entry, "print, variable")
    write_nb(entry / "exercises.ipynb", [
        md("u12e00", "# Plans for Drawings"),
        md("u12e01", "## Exercise 1\n\n### The Tent\n\nChange `assets/tent_start.py` so that it draws a tent: "
           "a shape with three sides of the same length."),
        md("u12e02", "## Exercise 2\n\n### Turns of a Hexagon\n\nStore the turn at each corner of a shape with six "
           "sides in `turn`."),
        code("u12c02", "sides = 6"),
        md("u12e03", "## Exercise 3\n\n### All the Way Round\n\nStore the length of the way round the tent in "
           "`way`."),
        code("u12c03", "side = 70"),
    ])
    write_nb(entry / "solutions.ipynb", [
        md("u12s00", "# Plans for Drawings: Solutions"),
        md("u12s01", "## Exercise 1\n\nThree turns of 120 degrees bring the turtle back."),
        md("u12s02", "## Exercise 2"),
        code("u12d02", "sides = 6\nturn = 360 / sides\nassert turn == 60"),
        md("u12s03", "## Exercise 3"),
        code("u12d03", "side = 70\nway = 3 * side\nassert way == 210"),
    ])
    write(entry / "assets" / "tent_start.py", "import turtle\n\nturtle.forward(70)\n\nturtle.done()\n")
    write(entry / "assets" / "solutions_ex1.py", TENT)


def add_turtle(base: Path) -> Path:
    """Add both units to the book folder `base`, and return it."""
    base = Path(base)
    _turtle(base)
    _plans(base)
    demo_items.add_entries(base, (TURTLE, "Turtle Files"), (PLANS, "Plans for Drawings"))
    demo_book.git_add(base.parent)
    return base
