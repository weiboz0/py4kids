"""Two units whose lessons open in different ways (plan sep-005, B1).

`add_lessons(base)` adds them to the book folder `base` of a root of `demo_book.build_site_root`:

- `HEADING_HOOK`: the hook of its lesson, the text below the title in the first cell, opens with a heading.
- `PLAIN_HOOK`: the hook has no heading. The lesson writes a file and reads it in the next cell, so that
  cell is a block with `"probe": "prelude"`.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

from nbformat.v4 import new_output

_spec = importlib.util.spec_from_file_location("site_demo_items_for_lessons", Path(__file__).parent / "demo_items.py")
demo_items = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo_items)
demo_book = demo_items.demo_book
md, code, write, write_nb = demo_book.md, demo_book.code, demo_book.write, demo_book.write_nb

HEADING_HOOK, PLAIN_HOOK = "unit-09-heading-hook", "unit-10-plain-hook"


def _stdout(text: str) -> list:
    return [new_output("stream", name="stdout", text=text)]


def _heading_hook(base: Path) -> None:
    entry = base / "units" / HEADING_HOOK
    demo_items.write_manifest(entry, "print, variable")
    write_nb(entry / "lesson.ipynb", [
        md("l9m0", "# Unit 9 — Two Queues\n\n### Which Queue Is Shorter?\n\n"
           "Two queues stand at the ice cream van. A program can tell you which one to join."),
        code("l9c1", "left = 4\nright = 7\nprint(right - left)", outputs=_stdout("3\n")),
        md("l9m1", "### Recap\n\n- A variable keeps the length of a queue."),
    ])
    write_nb(entry / "exercises.ipynb", [
        md("u9e00", "# Two Queues: Exercises"),
        md("u9e01", "## Exercise 1\n\n### Both Queues\n\nStore the number of people in both queues in `people`."),
        code("u9c01", "left = 4\nright = 7"),
    ])
    write_nb(entry / "solutions.ipynb", [
        md("u9s00", "# Two Queues: Solutions"),
        md("u9s01", "## Exercise 1"),
        code("u9d01", "left = 4\nright = 7\npeople = left + right\nassert people == 11"),
    ])


def _plain_hook(base: Path) -> None:
    entry = base / "units" / PLAIN_HOOK
    demo_items.write_manifest(entry, "print, variable")
    write_nb(entry / "lesson.ipynb", [
        md("l10m0", "# Unit 10 — A Shopping List\n\nYou forget things, and a file does not. "
           "In this lesson a program writes a shopping list and reads it again."),
        code("l10c1", "with open('shopping.txt', 'w') as file:\n    file.write('pears')"),
        code("l10c2", "with open('shopping.txt') as file:\n    print(file.read())", outputs=_stdout("pears\n")),
        md("l10m1", "### Recap\n\n- Write a file before you read it."),
    ])
    write_nb(entry / "exercises.ipynb", [
        md("u10e00", "# A Shopping List: Exercises"),
        md("u10e01", "## Exercise 1\n\n### Your List\n\nWrite a list of your own to a file and print it from there."),
        code("u10c01", ""),
    ])
    write_nb(entry / "solutions.ipynb", [
        md("u10s00", "# A Shopping List: Solutions"),
        md("u10s01", "## Exercise 1"),
        code("u10d01", "with open('mine.txt', 'w') as file:\n    file.write('string and glue')\n"
             "with open('mine.txt') as file:\n    print(file.read())"),
    ])


def add_lessons(base: Path) -> Path:
    """Add both units to the book folder `base`, and return it."""
    base = Path(base)
    _heading_hook(base)
    _plain_hook(base)
    demo_items.add_entries(base, (HEADING_HOOK, "Two Queues"), (PLAIN_HOOK, "A Shopping List"))
    demo_book.git_add(base.parent)
    return base
