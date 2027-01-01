"""The real books' half of `tests/test_site_bundle.py` (plan sep-020)."""

from pathlib import Path

import pytest

from tools.books import books_with_flag
from tools.export.check import site_check_findings

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.slow
@pytest.mark.parametrize("book", ["python-projects", "python-concepts", "usaco-bronze", "acsl"])
def test_site_check_real_books(book):
    assert book in books_with_flag(ROOT, "site")
    findings = site_check_findings(ROOT, book)
    assert not [f for f in findings if f.startswith("FAIL:")], findings
