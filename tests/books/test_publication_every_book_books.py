"""The real books' half of `tests/test_publication_every_book.py` (plan sep-020)."""

from __future__ import annotations

from pathlib import Path

from tools.books import publication_config


def test_python_concepts_config_holds_the_moved_constants():
    config = publication_config(Path(__file__).resolve().parents[2], 'python-concepts')
    assert config.setup_id == 'unit-00-getting-set-up' and config.setup_numbered
    assert config.setup_title == 'Unit 0 — Getting Set Up'
    assert config.project_headers == {'project-01-algorithm-challenge': 'Algorithm Challenge'}
    assert config.error_demo_ids == {'9442d5582e1f', '25129fdd9963', 'dcec5192b293', 'u02l029',
                                     'u02l079', 'u03l010', 'u04l022', 'u07l009', 'u13l009'}
    assert config.hang_demo_ids == {'u04l012'}
    assert config.print_required_starters == {'057d796ebeff'}
    assert config.error_demo_routing_exceptions == {'u07l034a'}
    assert config.print_page_target == 400
    assert config.turtle_tryits == {'unit-06-turtle-geometry': 2} and config.teacher_turtle_drawings == 21
    assert config.index_names == {'print', 'input', 'range', 'len', 'str', 'int', 'float',
                                  'append', 'split', 'open', 'sorted', 'sum'}
    assert config.lesson_heading == r'^## Lesson\b' and config.phrase_exemptions == ()
