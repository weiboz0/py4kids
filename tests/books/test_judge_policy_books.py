"""The real books' half of `tests/test_judge_policy.py` (plan sep-020)."""

from pathlib import Path

from tools.source_policy import source_policy_findings

REPO = Path(__file__).resolve().parents[2]


def test_source_policy_full_current_usaco_bronze_clean():
    # The mandated full-current-usaco-bronze clean regression (Sol MAJOR 2).
    assert source_policy_findings(REPO, "usaco-bronze") == []
