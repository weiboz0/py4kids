"""The real books' half of `tests/test_concept_scan.py` (plan sep-020)."""

from pathlib import Path

from tools.concept_scan import concept_scan_findings

REPO = Path(__file__).resolve().parents[2]


def test_real_book_has_no_used_but_unlisted_concepts():
    assert concept_scan_findings(REPO, "python-projects") == []
