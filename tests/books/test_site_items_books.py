"""The real books' half of `tests/test_site_items.py` (plan sep-020)."""

from pathlib import Path

import pytest
from test_site_items import _fence, assert_every_cell_placed, kind_of, validator

from tools.books import book_path, books_with_flag
from tools.export.items import Item, entry_content, export_item
from tools.publish import entries

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("book", ["python-projects", "python-concepts", "usaco-bronze", "acsl"])
def test_every_statement_cell_exported(book):
    assert book in books_with_flag(ROOT, "site")
    for entry_id, entry_dir in entries(book_path(ROOT, book), "teacher"):
        result = entry_content(ROOT, book, entry_dir, kind_of(entry_id))
        assert result.items, entry_id
        assert_every_cell_placed(book, entry_id, entry_dir, result)


def test_project_partition_real():
    concepts = entry_content(ROOT, "python-concepts",
                             ROOT / "python-concepts/projects/project-01-algorithm-challenge", "project")
    by_number = {item.number: item for item in concepts.items}
    prefix = "python-concepts/project-01-algorithm-challenge/brief/"
    assert prefix + "p01b002" in [b["key"] for b in by_number[1].before]
    assert prefix + "p01b007" in [b["key"] for b in by_number[3].before]
    assert [b["key"] for b in concepts.outro] == [prefix + "p01b028", prefix + "p01b029"]
    usaco = entry_content(ROOT, "usaco-bronze",
                          ROOT / "usaco-bronze/projects/project-03-mock-contest", "project")
    prefix = "usaco-bronze/project-03-mock-contest/brief/"
    assert prefix + "27a38ec3" in [b["key"] for b in usaco.items[0].before]
    assert usaco.items[0].number == 1
    assert [b["key"] for b in usaco.outro] == [prefix + "219d2b81", prefix + "ff8f4935"]
    for item in [*concepts.items, *usaco.items]:
        assert "Make it yours" not in item.statement_md


@pytest.mark.parametrize("book", ["python-projects", "python-concepts", "usaco-bronze", "acsl"])
def test_real_items_validate(book):
    """Every real-book item, with its check data and answer fields, is a schema `item`."""
    item_schema = validator("item")
    side = validator("side_block")
    for entry_id, entry_dir in entries(book_path(ROOT, book), "teacher"):
        result = entry_content(ROOT, book, entry_dir, kind_of(entry_id))
        for block in result.intro + result.outro:
            assert not list(side.iter_errors(block)), block["key"]
        for item in result.items:
            assert isinstance(item, Item)
            data = export_item(ROOT, book, item).data
            errors = [e.message for e in item_schema.iter_errors(data)]
            assert not errors, (item.key, errors[:3])


def test_real_statement_keeps_method_indentation():
    """python-concepts u13e066: the `increment` method stays indented inside its class (plan 102)."""
    entry_dir = next((book_path(ROOT, "python-concepts") / "units").glob("unit-13-*"))
    items = {i.key.rsplit("/", 1)[1]: i for i in entry_content(
        ROOT, "python-concepts", entry_dir, "unit").items}
    md = items["u13e066"].statement_md
    assert "\n    def increment(self, amount):\n" in _fence(md)
    assert "\ndef increment" not in md
