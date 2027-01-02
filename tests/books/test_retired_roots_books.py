"""The real books' half of `tests/test_retired_roots.py` (plan sep-020)."""

from pathlib import Path

from test_retired_roots import ROOTS

from tools import retired_roots

REPO = Path(__file__).resolve().parents[2]


def test_repository_list_names_the_moved_books():
    assert set(ROOTS) <= set(retired_roots.load(REPO))
