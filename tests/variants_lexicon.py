"""The lexicon of the shared variant tests: a byte copy of `acsl/variants/lexicon.yaml`, and the names of
the units that it may name (plan sep-020). The tests in `tests/books/` read the book's own."""

from __future__ import annotations

from pathlib import Path

from tools.variants.spec import Lexicon, load_lexicon

COPIED_LEXICON = Path(__file__).resolve().parent / "fixtures" / "variants"


def copied_lexicon() -> Lexicon:
    units = (COPIED_LEXICON / "units.txt").read_text(encoding="utf-8").split()
    lexicon, findings = load_lexicon(COPIED_LEXICON, units)
    assert findings == [], findings
    return lexicon
