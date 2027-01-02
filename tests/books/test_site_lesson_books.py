"""The real books' half of `tests/test_site_lesson.py` (plan sep-020)."""

import subprocess
from pathlib import Path

from jsonschema import Draft202012Validator
from test_site_lesson import SCHEMA, block_validator

from tools.books import books_with_flag, py4kids_books
from tools.export.cards import predict_cards
from tools.export.concepts import book_registry
from tools.export.lesson import lesson_dirs, lesson_export

ROOT = Path(__file__).resolve().parents[2]


def py4kids_site_books() -> list[str]:
    """The py4kids-model site books; an aio book's lessons are exported by aio_tools (design 014 D7)."""
    return [book for book in books_with_flag(ROOT, "site") if book in py4kids_books(ROOT)]


def test_lesson_dirs_real():
    for book in py4kids_site_books():
        dirs = lesson_dirs(ROOT, book)
        assert dirs and all((d / "lesson.ipynb").is_file() for d in dirs)


def git_status() -> str:
    return subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--ignored"],
                          capture_output=True, text=True, check=True).stdout


def test_real_lessons_probed_validate():
    """Every real lesson, probed: every block and predict card validates against `$defs.block` /
    `$defs.card`, no probe errors or times out, and the repo tree gains no file (Review Focus 1)."""
    before = git_status()
    blocks_v = block_validator()
    cards_v = Draft202012Validator(SCHEMA).evolve(schema=SCHEMA["$defs"]["card"])
    broken = []
    for book in py4kids_site_books():
        registry = book_registry(ROOT, book)
        for entry_dir in lesson_dirs(ROOT, book):
            lesson = lesson_export(ROOT, book, entry_dir, registry=registry)
            assert lesson.findings == []
            broken += [(key, r.status, r.detail) for key, r in lesson.probes.items()
                       if r.status in ("error", "timeout")]
            for block in lesson.blocks:
                errors = [e.message for e in blocks_v.iter_errors(block)]
                assert not errors, (block["key"], errors)
            for card in predict_cards(lesson.blocks):
                assert not list(cards_v.iter_errors(card)), card["key"]
    assert broken == []
    assert git_status() == before
