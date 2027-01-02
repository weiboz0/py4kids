"""A root for the fixture lesson `units/unit-01-demo` (plan sep-005, A1).

`build_lesson_root(path)` writes a registry with the one book `demo`, its concepts and a copy of that
unit, stages everything and returns the unit's folder. It is no export root: two cells of the lesson fail
on purpose (`c5` runs for ever, `c6` asks for input).
"""

from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

_spec = importlib.util.spec_from_file_location("site_demo_book_for_lesson_root",
                                               Path(__file__).parent / "demo_book.py")
demo_book = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo_book)

BOOK = demo_book.BOOK
UNIT = "unit-01-demo"


def build_lesson_root(root: Path) -> Path:
    root = Path(root)
    demo_book.write(root / "books.yaml", "books_version: 2\nbooks:\n- id: demo\n  number: 1\n"
                    "  root: demo\n  title: Demo Book\n  depends_on: []\n")
    demo_book.write(root / BOOK / "curriculum" / "concepts.yaml", demo_book.CONCEPTS)
    unit = root / BOOK / "units" / UNIT
    shutil.copytree(Path(__file__).parent / "units" / UNIT, unit)
    demo_book.git_add(root)
    return unit
