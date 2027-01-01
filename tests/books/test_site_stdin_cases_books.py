"""The real books' half of `tests/test_site_stdin_cases.py` (plan sep-020)."""

from __future__ import annotations

import json
from pathlib import Path

import nbformat
import pytest

from tools.cases import cases_findings
from tools.export import answers
from tools.export.classify import item_kind
from tools.export.items import entry_items, tryit_items

ROOT = Path(__file__).resolve().parents[2]


def test_python_concepts_has_no_short_answer_for_the_default_to_touch():
    paths = sorted((ROOT / "python-concepts" / "units").glob("*/exercises.ipynb"))
    assert paths
    for path in paths:
        for cell in nbformat.read(path, as_version=4).cells:
            tags = cell.metadata.get("tags", [])
            assert "short-answer" not in tags and "check-answer" not in tags, path


@pytest.mark.slow
def test_python_concepts_case_hashes_and_cases_check_are_unchanged():
    """Every python-concepts case hash, of an exercise or a Try-it, re-derives to its value under
    the tools on `main` before this plan (schema 3.0.0; stdin semantics and the lines mode change
    none of them), and cases-check still finds nothing."""
    pinned = json.loads((ROOT / "tests" / "books" / "data" / "python-concepts-case-hashes.json").read_text())
    derived: dict[str, list[str]] = {}
    for unit in sorted((ROOT / "python-concepts" / "units").glob("unit-*")):
        if not (unit / "cases.yaml").is_file():
            continue
        for item in [*entry_items(ROOT, "python-concepts", unit, "unit"),
                     *tryit_items(ROOT, "python-concepts", unit)]:
            entry = answers.case_entry(ROOT, "python-concepts", item)
            if entry is None:
                continue
            kind = item_kind(ROOT, "python-concepts", item)[0]
            check = {}
            if kind in ("answer", "predict", "expected-output"):
                fmt, _ = answers.answer_format(item, answers.canonical_text(item, kind))
                check = {"answer_format": fmt}
            derived[item.key] = [c["hash"] for c in answers.case_export(item, entry, check).cases]
    assert derived == pinned["cases"]
    assert cases_findings(ROOT, "python-concepts") == []
