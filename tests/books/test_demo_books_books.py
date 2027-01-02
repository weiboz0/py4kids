"""The real books' half of `tests/test_demo_books.py` (plan sep-005)."""

from test_demo_books import demo_registry

REPO = demo_registry.REPO


def test_the_demo_registrys_header_is_the_real_one():
    """`tests/fixtures/site/books-header.txt` explains every key of `books.yaml`, in the same words."""
    assert demo_registry.header_of((REPO / "books.yaml").read_text(encoding="utf-8")) == demo_registry.HEADER
