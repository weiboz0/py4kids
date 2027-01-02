"""The real books' half of `tests/test_site_cards.py` (plan sep-020)."""

from pathlib import Path

import pytest
from test_site_cards import card_validator

from tools.books import book_path, books_with_flag, py4kids_books
from tools.export.cards import concept_cards, glossary_records, predict_cards
from tools.export.concepts import book_registry
from tools.export.ids import duplicate_key_findings
from tools.export.items import entry_content
from tools.export.lesson import lesson_dirs, lesson_export
from tools.publish import entries, glossary_entries

ROOT = Path(__file__).resolve().parents[2]


def glossary(book: str) -> str:
    return (book_path(ROOT, book) / "back-matter" / "glossary.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("book", ["python-projects", "python-concepts", "usaco-bronze", "acsl"])
def test_glossary_records_real_books(book):
    source = glossary(book)
    records = glossary_records(source)
    assert len(records) == len(glossary_entries(source))
    assert [r["term"] for r in records] == [term for term, _c, _k in glossary_entries(source)]
    for record in records:
        assert record["definition_md"] and record["units"]
        assert " *(Unit" not in record["definition_md"]


@pytest.mark.parametrize("book", ["python-projects", "python-concepts", "usaco-bronze", "acsl"])
def test_concept_cards_real_books(book):
    registry = book_registry(ROOT, book)
    records = glossary_records(glossary(book))
    cards = concept_cards(list(registry.concepts), records, book=book)
    assert len(cards) == len(records)
    category_of_term = {r["term"]: registry.category(r["concept"]) for r in records}
    validator = card_validator()
    for card in cards:
        own = registry.category(card["concept"])
        assert all(category_of_term[term] == own for term in card["distractors"])
        assert not list(validator.iter_errors(card)), card["key"]


def test_keys_unique_across_kinds():
    """Block, item and card keys never collide in a real book.

    The union holds lesson blocks, statement intro/outro/`before` blocks, items and cards (the bundle
    writer runs the same check, `tests/test_site_bundle.py::test_duplicate_key_across_kinds_fails`).
    """
    for book in [b for b in books_with_flag(ROOT, "site") if b in py4kids_books(ROOT)]:
        registry = book_registry(ROOT, book)
        keys = []
        for entry_dir in lesson_dirs(ROOT, book):
            blocks = lesson_export(ROOT, book, entry_dir, probe=False, registry=registry).blocks
            for block in blocks:
                block["probe"] = "standalone"  # every code block card-eligible: the widest key set
            keys += [b["key"] for b in blocks] + [c["key"] for c in predict_cards(blocks)]
        keys += [c["key"] for c in concept_cards(list(registry.concepts),
                                                 glossary_records(glossary(book)), book=book)]
        items = 0
        for entry_id, entry_dir in entries(book_path(ROOT, book), "student"):
            kind = entry_id.split("-", 1)[0]
            content = entry_content(ROOT, book, entry_dir, kind)
            keys += [b["key"] for b in [*content.intro, *content.outro]]
            for item in content.items:
                keys += [item.key, *(b["key"] for b in item.before)]
            items += len(content.items)
        assert items, book
        assert duplicate_key_findings(keys) == [], book
