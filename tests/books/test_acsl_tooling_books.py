"""The real books' half of `tests/test_acsl_tooling.py` (plan sep-020)."""

from __future__ import annotations

from pathlib import Path

import nbformat
import yaml

from tools.curriculum import coverage_findings, global_concept_uniqueness_findings, prereq_findings

REPO = Path(__file__).resolve().parents[2]


def test_real_registry_peers_and_contest_books_close_separately():
    assert global_concept_uniqueness_findings(REPO) == []
    for book in ("acsl", "usaco-bronze"):
        assert prereq_findings(REPO, book) == [], book
        assert coverage_findings(REPO, book) == [], book
    acsl = yaml.safe_load((REPO / "acsl/curriculum/concepts.yaml").read_text(encoding="utf-8"))
    usaco = yaml.safe_load(
        (REPO / "usaco-bronze/curriculum/concepts.yaml").read_text(encoding="utf-8")
    )
    usaco_by_id = {c["id"]: c for c in usaco["concepts"]}
    shared = {c["id"] for c in acsl["concepts"]} & set(usaco_by_id)
    assert {"input-parse", "str-split", "tuple", "complete-search"} <= shared  # grows as contests ship
    for concept in acsl["concepts"]:
        if concept["id"] in shared:  # ACSL-only ids (e.g. acsl-pseudocode) have no peer entry
            assert concept == usaco_by_id[concept["id"]]


def test_real_usaco_bronze_solutions_have_no_live_cells():
    # Pins why exec-solutions may stop skipping stdin-model entries: nothing in usaco-bronze runs.
    paths = sorted((REPO / "usaco-bronze").glob("*/*/solutions.ipynb"))
    assert paths
    for path in paths:
        notebook = nbformat.read(path, as_version=4)
        live = [c for c in notebook.cells
                if c.cell_type == "code" and "no-exec" not in c.metadata.get("tags", [])]
        assert live == [], path


def test_usaco_bronze_registry_does_not_allow_math_floor_or_sqrt():
    import yaml

    from tools.concept_scan import scanner_profile

    usaco = yaml.safe_load((REPO / "usaco-bronze/curriculum/concepts.yaml").read_text(encoding="utf-8"))["concepts"]
    assert not ({"floor", "sqrt"} & scanner_profile(usaco).taught_methods)
