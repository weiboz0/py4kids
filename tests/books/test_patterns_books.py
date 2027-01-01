"""The real books' half of `tests/test_patterns.py` (plan sep-020)."""

from pathlib import Path

from tools.patterns import pattern_marker_findings, technique_spiral_findings
from tools.patterns_doc import patterns_doc_findings

REPO = Path(__file__).resolve().parents[2]


def test_real_book_pattern_checks_pass_on_real_book():
    assert pattern_marker_findings(REPO, "python-projects") == []
    assert technique_spiral_findings(REPO, "python-projects") == []
    assert patterns_doc_findings(REPO, "python-projects") == []
