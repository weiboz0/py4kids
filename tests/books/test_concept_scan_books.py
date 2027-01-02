"""The real books' half of `tests/test_concept_scan.py` (plan sep-020)."""

from pathlib import Path

from tools.concept_scan import concept_scan_findings

REPO = Path(__file__).resolve().parents[2]


def test_real_book_has_no_used_but_unlisted_concepts():
    assert concept_scan_findings(REPO, "python-projects") == []


def test_real_usaco_bronze_profile_remove_never_emits_list_append():
    """usaco-bronze's own catalog does not register string-methods, so the Python-book list-mutation
    widening must not fire there — even though set-ops makes `remove` a taught method."""
    import ast as _ast
    from pathlib import Path as _Path

    import yaml as _yaml

    from tools import concept_scan as _cs
    root = _Path(__file__).resolve().parents[2]
    concepts = _yaml.safe_load((root / "usaco-bronze/curriculum/concepts.yaml").read_text())["concepts"]
    profile = _cs.scanner_profile(concepts)
    registered = {c["id"] for c in concepts}
    for source, want_set_ops in [
        ("factory().remove(1)\n", False),
        ("set().remove(1)\n", True),
        ("{1, 2}.remove(1)\n", True),
        ("seen = set()\nseen.remove(1)\n", True),
        # A non-set `remove` is intentionally UNATTRIBUTED in usaco-bronze (list mutation is python-projects
        # baseline there); do not "fix" this into a usaco-bronze list-append emission.
        ("xs.remove(1)\n", False),
    ]:
        used, _unknown = _cs.detect(_ast.parse(source), registered_concepts=registered, profile=profile)
        assert "list-append" not in used, source
        assert ("set-ops" in used) == (want_set_ops and "set-ops" in registered), source
