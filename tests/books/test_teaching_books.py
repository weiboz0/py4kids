"""The real books' half of `tests/test_teaching.py` (plan sep-020)."""

from __future__ import annotations

from pathlib import Path

import yaml
from test_teaching import fails

from tools.teaching import teaching_findings

REPO = Path(__file__).resolve().parents[2]


def test_python_concepts_markers_pass():
    assert fails(teaching_findings(REPO, "python-concepts")) == []


def test_python_concepts_has_the_teaching_markers_flag():
    books = {b["id"]: b for b in yaml.safe_load((REPO / "books.yaml").read_text())["books"]}
    assert books["python-concepts"].get("teaching_markers") is True
