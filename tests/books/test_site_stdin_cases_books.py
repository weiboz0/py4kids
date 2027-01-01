"""The real books' half of `tests/test_site_stdin_cases.py` (plan sep-020)."""

from __future__ import annotations

import json
from pathlib import Path

import nbformat
import pytest
from test_site_stdin_cases import _mutations, case_norm, stdin_book

from tools.cases import cases_findings
from tools.export import answers
from tools.export.classify import item_kind
from tools.export.items import entry_items, tryit_items
from tools.export.normalise import case_hash, normalise
from tools.judge import outputs_match

ROOT = Path(__file__).resolve().parents[2]


def test_python_concepts_has_no_short_answer_for_the_default_to_touch():
    paths = sorted((ROOT / "python-concepts" / "units").glob("*/exercises.ipynb"))
    assert paths
    for path in paths:
        for cell in nbformat.read(path, as_version=4).cells:
            tags = cell.metadata.get("tags", [])
            assert "short-answer" not in tags and "check-answer" not in tags, path


def _equivalence_corpus() -> list[str]:
    texts = [p.read_text(encoding="utf-8") for p in sorted(ROOT.glob("acsl/*/*/assets/*/*.out"))]
    texts += [stdin_book.sum_output(t) for t in stdin_book.SUM_INPUTS]
    texts += [stdin_book.echo_output(t) for t in stdin_book.ECHO_INPUTS]
    return texts


def test_lines_mode_agrees_with_the_judge_on_every_fixture_and_its_near_misses():
    corpus = _equivalence_corpus()
    assert len(corpus) > 100
    key = "acsl/unit-00-acsl-foundations/exercises/equivalence"
    checked = 0
    for expected in corpus:
        reference = case_hash(key, 1, case_norm.frame_observation(
            normalise(expected, case="sensitive", whitespace="lines"), False, None))
        for actual in [expected, *_mutations(expected)]:
            judged = outputs_match(actual, expected, line_exact=True)
            hashed = case_hash(key, 1, case_norm.frame_observation(
                normalise(actual, case="sensitive", whitespace="lines"), False, None)) == reference
            assert judged == hashed, (expected, actual)
            assert case_norm.lines_text(actual) == normalise(actual, case="sensitive",
                                                             whitespace="lines")
            checked += 1
    assert checked > 1000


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
