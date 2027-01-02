"""The real books' half of `tests/test_site_timing.py` (plan sep-020)."""

import json
import subprocess
from pathlib import Path

import pytest
from test_site_timing import entry_doc

from tools.books import book_path
from tools.export.timing import MAX_MS, MIN_MS, cache_path
from tools.publish import entries

ROOT = Path(__file__).resolve().parents[2]


def _git_tracked(path: Path) -> bool:
    result = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--error-unmatch",
                             str(path.relative_to(ROOT))], capture_output=True, check=False)
    return result.returncode == 0


@pytest.mark.slow
@pytest.mark.parametrize("book", ["usaco-bronze", "acsl"])
def test_real_timing_cache_matches_the_fixtures_items(real_site_bundle, book):
    """The committed cache holds exactly the book's fixtures items, each with a sane cpu_ms."""
    path = cache_path(ROOT, book)
    assert _git_tracked(path), path
    cache = json.loads(path.read_text())["items"]
    bundle = real_site_bundle(book)
    fixtures = {}
    for entry_id, _dir in entries(book_path(ROOT, book), "student"):
        for item in entry_doc(bundle, entry_id)["items"]:
            # A converted `stdin-cases` item keeps its entry (plan acsl-cases-001).
            if item["check"]["kind"] in ("fixtures", "stdin-cases"):
                fixtures[item["key"]] = item["check"]["cpu_ms"]
    assert fixtures and set(fixtures) == set(cache)
    assert all(fixtures[key] == cache[key]["cpu_ms"] for key in fixtures)
    assert all(MIN_MS <= value <= MAX_MS and value % 100 == 0 for value in fixtures.values())


@pytest.mark.slow
@pytest.mark.parametrize("book", ["python-projects", "python-concepts"])
def test_real_books_without_fixtures_need_no_cache(real_site_bundle, book):
    bundle = real_site_bundle(book)
    for entry_id, _dir in entries(book_path(ROOT, book), "student"):
        assert all(item["check"]["kind"] != "fixtures"
                   for item in entry_doc(bundle, entry_id)["items"])
    assert not cache_path(ROOT, book).exists()
