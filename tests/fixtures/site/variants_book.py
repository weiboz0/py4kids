"""The stdin-cases demo book with short-answer variants (design 018; plan sav-001 Part 5).

`build_variants_root(path)` is `stdin_cases_book.build_stdin_cases_root` with the `answer_variants`
flag, a generator package (`demo/variants/`: `base.py`, `bits.py`, which imports it, and
`lexicon.yaml`) and `unit-07-variants`, whose `variants.yaml` is `complete: true`:

- `v7e01` *Flip* registers "Evaluate `NOT 1011`." (`bits.flip`);
- `v7e03` *Round* registers "Evaluate `LCIRC-5 1011001`.", an amount and an operand (`bits.circulate`);
- `v7e05` *Which One* is exempt;
- `v7e07` *Greeter* is a self-check exercise, not a short answer;
- the Try-it `v7t1` *A Card* registers a value that its statement shows twice (`base.to_decimal`).
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import nbformat
import yaml

_spec = importlib.util.spec_from_file_location("site_stdin_cases_book_for_variants",
                                               Path(__file__).parent / "stdin_cases_book.py")
stdin_book = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stdin_book)
demo_book = stdin_book.demo_book
md, code, write, write_nb = demo_book.md, demo_book.code, demo_book.write, demo_book.write_nb
BOOK, UNIT, TRYIT = demo_book.BOOK, "unit-07-variants", "v7t1"

BASE = '''"""Number bases."""


def binary(value, length):
    return format(value, f"0{length}b")


class to_decimal:
    INVARIANTS = {"no_leading_zero": lambda values, params: values["n"][0] == "1"}

    @staticmethod
    def sample(draw, params):
        return {"n": binary(draw.bits(params["digits"]), params["digits"])}

    @staticmethod
    def answer(values, params):
        return str(int(values["n"], params["base"]))

    @staticmethod
    def check_params(example, params, statement_md):
        shown = example["n"] + "₂" in statement_md and params["base"] == 2
        return [] if shown else ["the statement shows base 2"]

    @staticmethod
    def boundaries(params):
        return [{"n": "0" * params["digits"]}, {"n": "1" * params["digits"]}]
'''

BITS = '''"""Bit strings."""

from .base import binary


class flip:
    INVARIANTS = {"same_length": lambda values, params: len(values["x"]) == params["length"]}

    @staticmethod
    def sample(draw, params):
        return {"x": binary(draw.bits(params["length"]), params["length"])}

    @staticmethod
    def answer(values, params):
        return values["x"].translate(str.maketrans("01", "10"))

    @staticmethod
    def check_params(example, params, statement_md):
        return [] if len(example["x"]) == params["length"] else ["the length is the operand's"]

    @staticmethod
    def boundaries(params):
        return [{"x": "0" * params["length"]}]


class circulate(flip):
    @staticmethod
    def sample(draw, params):
        return {"k": str(1 + draw.below(params["most"])), **flip.sample(draw, params)}

    @staticmethod
    def answer(values, params):
        amount = int(values["k"]) % params["length"]
        return values["x"][amount:] + values["x"][:amount]

    @staticmethod
    def boundaries(params):
        return [{"k": str(params["most"]), "x": "1" + "0" * (params["length"] - 1)}]
'''

LEXICON = "keywords: [NOT, AND, OR, XOR, LCIRC]\nsymbols: ['⊕', '₂', '₈']\n"

VARIANTS = {"complete": True, "items": {
    "v7e01": {"generator": "bits.flip", "params": {"length": 4},
              "bind": [{"text": "1011", "as": "x", "at": [1], "pattern": "[01]{4}"}],
              "example": {"x": "1011"}, "invariants": ["same_length"],
              "answer_pattern": "^[01]{4}$"},
    "v7e03": {"generator": "bits.circulate", "params": {"length": 7, "most": 20},
              "bind": [{"text": "5", "as": "k", "at": [1], "pattern": "[0-9]{1,2}"},
                       {"text": "1011001", "as": "x", "at": [1], "pattern": "[01]{7}"}],
              "example": {"k": "5", "x": "1011001"}, "invariants": ["same_length"],
              "answer_pattern": "^[01]{7}$"},
    "v7e05": {"exempt": "asks which statement is true; no values to vary"},
    TRYIT: {"generator": "base.to_decimal", "params": {"base": 2, "digits": 6},
            "bind": [{"text": "101101", "as": "n", "at": [1, 2], "pattern": "[01]{6}"}],
            "example": {"n": "101101"}, "invariants": ["no_leading_zero"],
            "answer_pattern": "^[1-9][0-9]*$", "count": 6},
}}

STRING = {"case": "sensitive", "hint": "A bit string at its full length (`00110`, not `110`)."}
NUMBER = {"case": "sensitive", "hint": "A base-10 whole number."}


def unit_07(base: Path) -> None:
    entry = base / "units" / UNIT
    write(entry / "manifest.yaml", f"id: {UNIT}\nkind: unit\nconcepts:\n"
          "  introduces: [print]\n  requires: []\n  practices: [variable]\n")

    def short(number: int, cell_id: str, title: str, question: str, answer_format: dict) -> list:
        return [md(cell_id, f"## Exercise {number}\n\n### {title}\n\n{question}",
                   tags=["check-answer"], answer_format=dict(answer_format)),
                md(f"{cell_id}a", stdin_book.ANSWER_LINE)]

    write_nb(entry / "exercises.ipynb", [
        md("v7e00", "# Variants Exercises"),
        *short(1, "v7e01", "Flip", "Evaluate `NOT 1011`.", STRING),
        *short(2, "v7e03", "Round", "Evaluate `LCIRC-5 1011001`.", STRING),
        *short(3, "v7e05", "Which One", "Which is larger, one or two? Write one word.",
               {"case": "insensitive", "hint": "one word"}),
        md("v7e07", "## Exercise 4\n\n### Greeter\n\nAsk for a name and greet the person.\n\n"
           "- asks for a name\n- greets", tags=["check-self"]),
        code("v7e08", ""),
    ])
    write_nb(entry / "solutions.ipynb", [
        md("v7s00", "# Variants Solutions"),
        md("v7s01", "## Exercise 1\n\n**Answer:** `0100`"),
        code("v7s02", 'assert format(~0b1011 & 0b1111, "04b") == "0100"', tags=["verify"]),
        md("v7s03", "## Exercise 2\n\n**Answer:** `0110110`"),
        md("v7s04", "## Exercise 3\n\n**Answer:** `two`"),
        md("v7s05", "## Exercise 4"),
        code("v7s06", 'name = "Ana"\nprint("Hello", name)'),
    ])
    write_nb(entry / "lesson.ipynb", [
        md("v7l00", "# Unit 7 — Variants\n\nA card shows a number."),
        md("v7l01", "### You will learn\n\n- Read a card."),
        md("v7l02", "## Lesson 1: Cards"),
        md("v7l03", "### Printing\n\n`print` shows one line.", teaches=["print"]),
        md(TRYIT, "#### Try it: A Card\n\nA card says 101101₂.\nWhat is 101101₂ in base 10?",
           tags=["try-it"], answer_format=dict(NUMBER)),
        md("v7l04", stdin_book.ANSWER_LINE),
        md("v7l05", "### Recap\n\n- `print` shows a line."),
    ])
    write_nb(entry / "lesson-solutions.ipynb", [
        md("v7m00", "# Unit 7 Lesson Solutions"),
        md("v7m01", "#### Try it: A Card\n\nAdd the place values.\n\n**Answer:** `45`", tryit=TRYIT),
        code("v7m02", 'total = 0\nfor bit in "101101":\n    total = total * 2 + int(bit)\n'
             'assert str(total) == "45"\n', tags=["verify"]),
    ])
    write(entry / "cases.yaml", yaml.safe_dump(
        {"try-its": {TRYIT: {"concept": "print", "check": "answer"}}}))


def write_variants(root: Path, data: dict) -> None:
    write(Path(root) / BOOK / "units" / UNIT / "variants.yaml",
          yaml.safe_dump(data, sort_keys=False, allow_unicode=True))


def add_solution_code(root: Path, source: str) -> None:
    """Append a code cell (`v7s99`) to the unit's `solutions.ipynb`."""
    path = Path(root) / BOOK / "units" / UNIT / "solutions.ipynb"
    notebook = nbformat.read(path, as_version=4)
    notebook.cells.append(code("v7s99", source))
    nbformat.write(notebook, path)


def build_variants_root(root: Path) -> Path:
    root = stdin_book.build_stdin_cases_root(root)
    books = root / "books.yaml"
    books.write_text(books.read_text(encoding="utf-8") + "  answer_variants: true\n",
                     encoding="utf-8")
    base = root / BOOK
    unit_07(base)
    for name, text in (("base.py", BASE), ("bits.py", BITS), ("lexicon.yaml", LEXICON)):
        write(base / "variants" / name, text)
    write_variants(root, VARIANTS)
    syllabus = base / "syllabus.md"
    syllabus.write_text(syllabus.read_text(encoding="utf-8") + f"| 7 | `{UNIT}` | Variants |\n",
                        encoding="utf-8")
    demo_book.git_add(root)
    return root
