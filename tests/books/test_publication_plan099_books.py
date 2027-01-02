"""The real books' half of `tests/test_publication_plan099.py` (plan sep-020)."""

from __future__ import annotations

from publication_books import REPO, python_concepts_config

from tools.books import publication_config


def test_python_concepts_unit_08_pins_its_current_head():
    config = python_concepts_config()
    title = 'Randomness: Dice, Simulations, and a Wandering Turtle'
    old_truncation = title[:33].rsplit(' ', 1)[0]  # the silent rule this plan removes
    assert config.unit_headers == {'unit-08-randomness': old_truncation}
    assert old_truncation == 'Randomness: Dice, Simulations,'
    projects = publication_config(REPO, 'python-projects')
    assert projects.unit_headers == {}
