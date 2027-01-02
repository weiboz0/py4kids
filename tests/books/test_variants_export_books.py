"""The real books' half of `tests/test_variants_export.py` (plan sep-020)."""

from pathlib import Path

import pytest
from test_variants_export import exported_twice

REPO = Path(__file__).resolve().parents[2]


@pytest.mark.slow
def test_two_acsl_exports_are_byte_identical(tmp_path):
    first, second = exported_twice(REPO, "acsl", tmp_path)
    assert len(first) > 1 and [name for name in {**first, **second}
                               if first.get(name) != second.get(name)] == []
