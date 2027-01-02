"""The real books' half of `tests/test_site_entry_concepts.py` (plan sep-020)."""

from pathlib import Path

import pytest

from tools.export.concepts import entry_concepts

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("book, count", [("usaco-bronze", 29), ("acsl", 32)])
def test_real_contest_books_qualify_their_python_ids(book, count):
    """Plan site-ux-001 C.3: usaco-bronze's manifests name 29 python-projects concepts, acsl's 32;
    every one qualifies uniquely through `depends_on`."""
    from tools.books import book_path
    from tools.publish import entries

    foreign = set()
    for entry_id, entry_dir in entries(book_path(ROOT, book), "student"):
        lists = entry_concepts(ROOT, book, entry_dir, entry_id.split("-", 1)[0])
        foreign |= {c for ids in lists.values() for c in ids if ":" in c}
    assert {c.split(":", 1)[0] for c in foreign} == {"python-projects"}
    assert len(foreign) == count
