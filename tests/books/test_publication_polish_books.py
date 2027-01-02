"""The real books' half of `tests/test_publication_polish.py` (plan sep-020)."""

from pathlib import Path

from publication_books import python_concepts_config

from tools import publish

# The python-concepts index names (its publication.yaml `index_names`).
NAMES = python_concepts_config().index_names


def test_real_problem_11_check_precedes_output_file_read():
    entry = Path('python-concepts/projects/project-01-algorithm-challenge')
    key = publish.answer_key(entry, 'project', [{'number': 11, 'title': ''}])
    assert key.index('Check: `running_totals_to_file("p11_in.txt", "p11_out.txt")`') < key.index(
        'with open("p11_out.txt", "r") as f:')


def test_real_u06_exercise_one_asset_does_not_include_exercise_ten():
    entry = Path('python-concepts/units/unit-06-turtle-geometry')
    assert [path.name for path in publish.solution_assets(entry, 1)] == ['solutions_ex1.py']


def test_python_concepts_glossary_keys_are_precise_and_every_term_has_a_unit():
    source = (Path(__file__).resolve().parents[2] / 'python-concepts' / 'back-matter' / 'glossary.md').read_text(
        encoding='utf-8')
    terms = publish.glossary_entries(source)
    units = publish.glossary_units(source)
    assert set(units) == {term for term, _, _ in terms}
    assert units['Break and continue'] == 4
    generic = {'find', 'choice', 'remove', 'pop', 'counter', 'total', 'program', 'search', 'map',
               'list', 'class', 'range', 'method', 'name', 'string', 'insert', 'sort', 'self'}
    prose_keys = {key.casefold() for _, _, aliases in terms for key in aliases
                  if not key.startswith(('`', '-'))}
    assert not prose_keys & generic


def test_python_concepts_python_names_wait_for_their_teaching_unit():
    book = Path(__file__).resolve().parents[2] / 'python-concepts'
    source = (book / 'back-matter' / 'glossary.md').read_text(encoding='utf-8')
    glossary = publish.glossary_entries(source)
    units = publish.python_name_units(glossary, publish.glossary_units(source), publish.lesson_code(book), NAMES)
    names = NAMES - {term.casefold() for term, _, _ in glossary}
    assert names <= set(units)
    assert units['sorted'] > 3
