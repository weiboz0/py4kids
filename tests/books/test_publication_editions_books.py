"""The real books' half of `tests/test_publication_editions.py` (plan sep-020)."""

from pathlib import Path

from publication_books import python_concepts_config

from tools.publish import EDITIONS, filter_edition_blocks, render_items

REPO = Path(__file__).resolve().parents[2]


def test_real_how_to_use_filters_for_every_edition():
    source = (REPO / 'python-concepts' / 'front-matter' / 'how-to-use.md').read_text(encoding='utf-8')
    texts = {edition: filter_edition_blocks(source, edition) for edition in EDITIONS}
    assert all('<!--' not in text for text in texts.values())
    full_starter = '- **Starter:** A beginning for your exercise program'
    assert full_starter not in texts['student-print'] and 'exercises notebook' in texts['student-print']
    assert full_starter in texts['student'] and full_starter in texts['teacher']
    assert 'Answers to Selected Exercises' not in texts['student-print']
    assert "Teacher's Edition" not in texts['student-print'] + texts['student']


def test_real_unit1_exercise20_broken_program_stays_in_print():
    entry = REPO / 'python-concepts' / 'units' / 'unit-01-output-and-variables'
    body, inventory, _ = render_items(entry / 'exercises.ipynb', 'unit', 'student-print', entry, entry.name)
    kinds = {record['id']: record['kind'] for record in inventory}
    assert kinds['057d796ebeff'] == 'starter'
    assert python_concepts_config().print_required_starters <= set(kinds)
    assert 'print("Room: + room_name)' in body
    assert list(kinds.values()).count('starter-omitted') > 20
