"""The real books' half of `tests/test_tools.py` (plan sep-020)."""

import os
from pathlib import Path

import pytest
import yaml
from test_tools import CHECK_NAMES, _run

REPO = Path(__file__).resolve().parents[2]
REAL_BOOK_EXEC_CHECKS = {"exec-solutions", "exec-lessons"}


@pytest.mark.parametrize("check", CHECK_NAMES)
def test_real_book_passes_each_check(check, capsys):
    if _skip_exec_in_ci("real-book", check):
        pytest.skip("real-book notebook execution is authoritative in CI step 3")
    code, output = _run(REPO, check, capsys)
    assert code == 0, output


def _skip_exec_in_ci(scope, check):
    return (
        os.environ.get("PY4KIDS_CI") == "1"
        and scope == "real-book"
        and check in REAL_BOOK_EXEC_CHECKS
    )


def test_ci_mode_skips_only_real_book_execution(monkeypatch):
    monkeypatch.setenv("PY4KIDS_CI", "1")
    skipped = {
        (scope, check)
        for scope in ("real-book", "generated", "negative")
        for check in CHECK_NAMES
        if _skip_exec_in_ci(scope, check)
    }
    assert skipped == {("real-book", check) for check in REAL_BOOK_EXEC_CHECKS}


def test_ci_local_names_no_registered_book():
    """ci-local pins no book id: the book list and feature flags come from books.yaml (design 008)."""
    text = (REPO / "scripts/ci-local.sh").read_text(encoding="utf-8")
    registry = yaml.safe_load((REPO / "books.yaml").read_text(encoding="utf-8"))
    # The `acsl` flag (design 009) shares its name with the `acsl` book: drop the flag's own
    # tokens (flag list entry, flag guard, acsl-check) before looking for pinned book ids. The
    # `recsys` book directories are in the static `ruff check` scope (design 011 §7 / plan
    # recsys-001 Phase F) — a path argument, not id-branching — so drop those static paths too.
    # The same holds for the `roar` book's paths (design 013 §7.1, plan roar-001 Phase B).
    # The step-1 aio-book forbidden-flag tuple (design 014 D1; aio-006 and aio-007 made test_cases,
    # teaching_markers and try_its_complete legal there) names flags, not books.
    unflagged = (
        text.replace('("judge", "patterns", "acsl", "labs", "answer_variants")', "")
        .replace('"acsl", "site", "runs_code", "labs", "teaching_markers", "test_cases", "try_its_complete", '
                 '"answer_variants")', ")").replace("has_flag acsl", "").replace("acsl-check", "")
        .replace("recsys/projects/bookrec", "").replace("recsys/data", "")
        .replace("roar/projects/racekit", "").replace("roar/data", "").replace("roar/tests", "")
    )
    for book in registry["books"]:
        assert book["id"] not in unflagged
