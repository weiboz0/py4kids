"""The real books' half of `tests/test_turtle_real_programs.py` (plan sep-020)."""

from pathlib import Path

from tools.turtle_real import turtle_real_findings


def test_python_concepts_21_rows():
    root = Path(__file__).resolve().parents[2]
    assert turtle_real_findings(root, 'python-concepts') == []
