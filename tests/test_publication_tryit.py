"""Plan tryit-001 Phase D: in-class Try-its in the editions (design 015 D4).

A fixture unit holds a given-values, a stdin (`no-exec`, `input()`) and a turtle Try-it. Each prints
boxed where it sits in the lesson in the Student, Student-print and Teacher's Editions; only the
Teacher's Edition adds its solution; cases never print; the old `tryit` routes never catch a starter;
and no `lesson-solutions.ipynb` text reaches a student-family edition.
"""
from __future__ import annotations

import json
import re

import nbformat
import pytest
from test_publication_every_book import contest  # noqa: F401  (the judge-style fixture book)

from tools import publish_audit
from tools.publish import EDITIONS, build, render_chapter, route_code, tryit_solutions
from tools.publish_audit import leak_findings, tryit_findings

md = nbformat.v4.new_markdown_cell
code = nbformat.v4.new_code_cell

GIVEN_STARTER = '# n is given. Print n doubled.\nprint(n)\n'
STDIN_STARTER = 'name = input()\n# print the greeting line, then the name\n'
TURTLE_STARTER = 'import turtle\nt = turtle.Turtle()\n# move gap with the pen up, then draw the square\n'
GIVEN_SOLUTION = 'n = 4\ndoubled = n * 2  # GIVEN_SOLUTION_SENTINEL\nprint(doubled)\nassert doubled == 8\n'
STDIN_SOLUTION = 'name = input()\nprint("Hello there!")  # STDIN_SOLUTION_SENTINEL\nprint(name)\n'
TURTLE_HARNESS = ('import runpy\nfrom tools.fake_turtle import install_fake_turtle  # HARNESS_SENTINEL\n'
                  'install_fake_turtle()\nrunpy.run_path("assets/solutions_tryit_tryit_square.py")\n')
TURTLE_ASSET = ('import turtle  # TURTLE_ASSET_SENTINEL\nside = 50\ngap = 20\nt = turtle.Turtle()\n'
                't.penup()\nt.forward(gap)\nt.pendown()\nfor _ in range(4):\n    t.forward(side)\n'
                '    t.left(90)\n')
SENTINELS = ('GIVEN_SOLUTION_SENTINEL', 'STDIN_SOLUTION_SENTINEL', 'HARNESS_SENTINEL',
             'TURTLE_ASSET_SENTINEL', 'CASE_SENTINEL')


def _unit(root):
    return root / 'contest' / 'units' / 'unit-01-fixture'


def add_tryits(root) -> None:
    """Put three Try-its in the contest fixture's lesson, with their solutions, asset and cases."""
    unit = _unit(root)
    lesson = nbformat.read(unit / 'lesson.ipynb', as_version=4)
    recap = lesson.cells.pop()
    lesson.cells += [
        md('#### Try it: Double it\n\nGiven `n`, print `n` doubled.\n\nFor `n = 4` it prints `8`.',
           id='tryit_double', metadata={'tags': ['try-it']}),
        code(GIVEN_STARTER, id='start_double'),
        md('Some prose between Try-its.', id='between'),
        md('#### Try it: Greet a name\n\nRead a name, print `Hello there!`, then the name.',
           id='tryit_greet', metadata={'tags': ['try-it']}),
        code(STDIN_STARTER, id='start_greet', metadata={'tags': ['no-exec']}),
        md('#### Try it: Gap then square\n\nGiven `side` and `gap`, move `gap` with the pen up, '
           'then draw a square of side `side`.', id='tryit_square', metadata={'tags': ['try-it']}),
        code(TURTLE_STARTER, id='start_square', metadata={'tags': ['no-exec']}),
        recap,
    ]
    nbformat.write(lesson, unit / 'lesson.ipynb')
    nbformat.write(nbformat.v4.new_notebook(cells=[
        md('# Lesson solutions'),
        md('#### Try it: Double it', metadata={'tryit': 'tryit_double'}), code(GIVEN_SOLUTION),
        md('#### Try it: Greet a name', metadata={'tryit': 'tryit_greet'}),
        code(STDIN_SOLUTION, metadata={'tags': ['stdin-case']}),
        md('#### Try it: Gap then square', metadata={'tryit': 'tryit_square'}), code(TURTLE_HARNESS),
    ]), unit / 'lesson-solutions.ipynb')
    (unit / 'assets' / 'solutions_tryit_tryit_square.py').write_text(TURTLE_ASSET, encoding='utf-8')
    (unit / 'cases.yaml').write_text(
        'try-its:\n  tryit_double:\n    concept: variable\n    form: given-values\n'
        '    cases:\n    - {given: {n: 4}}  # CASE_SENTINEL\n', encoding='utf-8')


@pytest.fixture
def tryit_book(contest):  # noqa: F811
    add_tryits(contest)
    return contest


def _boxes(text: str) -> list[str]:
    """Each `tryitbox` panel's text (to its own closing fence: nested panels close first)."""
    out = []
    for match in re.finditer(r'(?m)^::: \{\.tryitbox\}\n', text):
        depth, position = 1, match.end()
        for line in re.finditer(r'(?m)^:::(.*)$', text[position:]):
            depth += 1 if line[1].strip() else -1
            if depth == 0:
                out.append(text[match.start():position + line.end()])
                break
    return out


@pytest.mark.parametrize('edition', ['student', 'student-print', 'teacher'])
def test_each_try_it_prints_boxed_in_lesson_order(tryit_book, edition):
    body, inventory, _, _ = render_chapter(_unit(tryit_book), 'unit', edition,
                                           publish_audit.publication_config(tryit_book, 'contest'))
    lesson = body.split('## Exercises', 1)[0]
    boxes = _boxes(lesson)
    assert len(boxes) == 3 and len(_boxes(body)) == 3
    assert [re.search(r'\*\*Try it: ([^*]+)\*\*', box)[1] for box in boxes] == [
        'Double it', 'Greet a name', 'Gap then square']
    # Statement and starter, inside the box; the statement's heading line becomes the bold title.
    assert 'Given `n`, print `n` doubled.' in boxes[0] and '```python\n' + GIVEN_STARTER in boxes[0]
    assert '```python\n' + STDIN_STARTER in boxes[1]
    assert '```python\n' + TURTLE_STARTER in boxes[2]
    assert '#### Try it' not in body
    # Cases never print.
    assert 'CASE_SENTINEL' not in body and 'given: {n: 4}' not in body
    # The box sits where the Try-it sits: after the lesson heading, before the recap.
    assert lesson.index('## L1: Read the whole input') < lesson.index(boxes[0]) < lesson.index(
        'Some prose between Try-its.') < lesson.index(boxes[1]) < lesson.index(boxes[2]) < lesson.index(
        '::: {.recap}')
    records = [(r['id'], r['kind']) for r in inventory if 'tryit' in r['id'] or r['id'].startswith('start_')]
    expected = []
    for tryit_id, starter in (('tryit_double', 'start_double'), ('tryit_greet', 'start_greet'),
                              ('tryit_square', 'start_square')):
        expected += [('tryit:' + tryit_id, 'try-it'), (starter, 'try-it starter')]
        if edition == 'teacher':
            expected.append(('tryit-solution:' + tryit_id, 'try-it solution'))
    assert records == expected
    assert publish_audit.tryit_findings('unit-01-fixture', body, inventory, _unit(tryit_book), edition) == []


def test_old_tryit_routes_never_catch_a_try_it_starter(tryit_book):
    unit = _unit(tryit_book)
    lesson = nbformat.read(unit / 'lesson.ipynb', as_version=4)
    starters = {cell.id: cell for cell in lesson.cells if cell.id.startswith('start_')}
    # On their own, the stdin starter would route to the old `tryit` panel and the turtle one to a figure.
    assert route_code(starters['start_greet'])[0] == 'tryit'
    assert route_code(starters['start_square'])[0] == 'figure'
    for edition in ('student', 'teacher'):
        body, inventory, _, _ = render_chapter(unit, 'unit', edition,
                                               publish_audit.publication_config(tryit_book, 'contest'))
        kinds = {r['id']: r['kind'] for r in inventory}
        assert {kinds[cell_id] for cell_id in starters} == {'try-it starter'}
        # The lesson's own stdin program keeps its old route.
        assert kinds['stdin01'] == 'tryit-stdin'
        old_panels = re.findall(r'(?ms)^::: \{\.tryit\}\n.*?^:::$', body)
        assert len(old_panels) == 1 and 'sys.stdin.read()' in old_panels[0]
        assert 'name = input()' not in ''.join(old_panels)
        assert body.count('t = turtle.Turtle()') == (2 if edition == 'teacher' else 1)
        assert 'pubfigure' not in body  # no turtle drawing for a Try-it starter


def test_teacher_edition_adds_each_solution_inside_its_box(tryit_book):
    body, _, _, _ = render_chapter(_unit(tryit_book), 'unit', 'teacher',
                                   publish_audit.publication_config(tryit_book, 'contest'))
    boxes = _boxes(body.split('## Exercises', 1)[0])
    assert [box.count('::: {.tryitsolution}') for box in boxes] == [1, 1, 1]
    # render_solution_code: top-level asserts become checks.
    assert 'doubled = n * 2  # GIVEN_SOLUTION_SENTINEL' in boxes[0]
    assert 'Check: `doubled` → `8`' in boxes[0] and 'assert doubled' not in boxes[0]
    assert 'STDIN_SOLUTION_SENTINEL' in boxes[1]
    # A turtle Try-it shows its asset's source, not the stub harness that runs it.
    assert '**assets/solutions_tryit_tryit_square.py**' in boxes[2]
    assert 'TURTLE_ASSET_SENTINEL' in boxes[2] and 'HARNESS_SENTINEL' not in body
    assert '```{.python .answer-code}' in boxes[2]


def test_student_editions_never_read_lesson_solutions(tryit_book):
    for edition in ('student', 'student-print', 'answer-key'):
        with pytest.raises(ValueError, match='source boundary'):
            tryit_solutions(_unit(tryit_book), edition)


def test_built_editions_box_try_its_and_keep_lesson_solutions_out_of_student_editions(tryit_book):
    texts = {}
    for edition in ('student', 'student-print', 'answer-key', 'teacher'):
        project = build(tryit_book, 'contest', edition)
        texts[edition] = '\n'.join(p.read_text(encoding='utf-8') for p in sorted(project.glob('*.qmd')))
        chapters = json.loads((project / 'inventory.json').read_text())['chapters']
        unit = next(c for c in chapters if c['id'] == 'unit-01-fixture') if edition != 'answer-key' else None
        if unit is not None:
            qmd = (project / unit['file']).read_text(encoding='utf-8')
            assert tryit_findings(unit['id'], qmd, unit['inventory'], _unit(tryit_book), edition) == []
        if EDITIONS[edition]['student_family']:
            body = frozenset({'unit', 'checkpoint', 'project', 'setup', 'front'})
            assert leak_findings(tryit_book, 'contest', chapters, project, edition) == []
            assert leak_findings(tryit_book, 'contest', chapters, project, edition, hide_odd=True,
                                 kinds=body) == []
    for edition in ('student', 'student-print', 'answer-key'):
        assert not any(sentinel in texts[edition] for sentinel in SENTINELS), edition
        assert '{.tryitsolution}' not in texts[edition]
    assert texts['student'].count('::: {.tryitbox}') == texts['student-print'].count('::: {.tryitbox}') == 3
    assert texts['answer-key'].count('::: {.tryitbox}') == 0
    assert texts['teacher'].count('::: {.tryitbox}') == texts['teacher'].count('::: {.tryitsolution}') == 3
    assert 'CASE_SENTINEL' not in texts['teacher']


def _audit_failures(root) -> set[str]:
    """The publish audit's FAIL findings that do not need a rendered PDF (none is rendered here)."""
    manifest = _unit(root) / 'manifest.yaml'
    if not manifest.exists():
        manifest.write_text('concepts:\n  introduces: []\n', encoding='utf-8')
    for edition in ('student', 'student-print', 'answer-key', 'teacher'):
        build(root, 'contest', edition)
    pdf_only = ('PDF missing', 'generated TeX missing', 'render log missing')
    return {finding for finding in publish_audit.audit(root, 'contest')
            if finding.startswith('FAIL:') and not finding.endswith(pdf_only)}


def test_publish_audit_passes_with_try_its(contest, tmp_path):  # noqa: F811
    before = _audit_failures(contest)
    add_tryits(contest)
    # The Try-its add no audit failure: inventory, typed code kinds, notices, print equivalence,
    # error-demo candidates, turtle Try-it figures and the leak guard all account for them.
    assert _audit_failures(contest) == before


def test_audit_flags_a_missing_box_a_student_solution_and_a_printed_solution(tryit_book):
    project = build(tryit_book, 'contest', 'student')
    chapters = json.loads((project / 'inventory.json').read_text())['chapters']
    unit = next(c for c in chapters if c['id'] == 'unit-01-fixture')
    path = project / unit['file']
    qmd = path.read_text(encoding='utf-8')
    entry = _unit(tryit_book)
    dropped = qmd.replace(_boxes(qmd)[1], '', 1)
    assert any('Try-it boxes' in f for f in tryit_findings(unit['id'], dropped, unit['inventory'], entry,
                                                            'student'))
    assert any('Try-it inventory' in f for f in tryit_findings(
        unit['id'], qmd, [r for r in unit['inventory'] if r['id'] != 'tryit:tryit_greet'], entry, 'student'))
    solved = qmd.replace(':::\n', '::: {.tryitsolution}\nx\n:::\n:::\n', 1)
    assert any('solution boxes' in f for f in tryit_findings(unit['id'], solved, unit['inventory'], entry,
                                                             'student'))
    # Only the `## Exercises` line ends the lesson: a teacher-notes `#### Exercises` heading does not.
    noted = qmd.replace('::: {.goals}', '#### Exercises — core vs. challenge\n\n::: {.goals}', 1)
    assert tryit_findings(unit['id'], noted, unit['inventory'], entry, 'student') == []
    # The leak guard covers Try-it solutions: a solution cell and a turtle asset printed in the body.
    path.write_text(qmd + '\n```python\n' + GIVEN_SOLUTION + '```\n\n```python\n' + TURTLE_ASSET + '```\n',
                    encoding='utf-8')
    body = frozenset({'unit', 'checkpoint', 'project', 'setup', 'front'})
    findings = leak_findings(tryit_book, 'contest', chapters, project, 'student', hide_odd=True, kinds=body)
    assert findings == [
        'FAIL: student: unit unit-01-fixture: solution leak from unit-01-fixture Try-it tryit_double',
        'FAIL: student: unit unit-01-fixture: solution leak from unit-01-fixture Try-it tryit_square']


BODY = frozenset({'unit', 'checkpoint', 'project', 'setup', 'front'})
DOUBLE_LEAK = 'FAIL: student: unit unit-01-fixture: solution leak from unit-01-fixture Try-it tryit_double'


def _set_cell(path, cell_id_or_tryit: str, source: str) -> None:
    """Replace a lesson starter (by cell id) or a Try-it's solution cell (by its `tryit` id)."""
    nb = nbformat.read(path, as_version=4)
    for index, cell in enumerate(nb.cells):
        if cell.get('id') == cell_id_or_tryit:
            cell.source = source
            break
        if cell.metadata.get('tryit') == cell_id_or_tryit:
            nb.cells[index + 1].source = source
            break
    else:
        raise AssertionError(cell_id_or_tryit)
    nbformat.write(nb, path)


def _comment_leaks(root, solution: str, starter: str | None = None, extra: str = '',
                   raw: str = '') -> list[str]:
    """Build the Student Edition, then give `tryit_double` this solution (and starter), print `extra`
    as a Python block (and `raw` as is) in the unit body, and run the body leak scan
    (plan tryit-002 Phase 0.3)."""
    project = build(root, 'contest', 'student')
    chapters = json.loads((project / 'inventory.json').read_text())['chapters']
    unit = next(c for c in chapters if c['id'] == 'unit-01-fixture')
    entry = _unit(root)
    _set_cell(entry / 'lesson-solutions.ipynb', 'tryit_double', solution)
    if starter is not None:
        _set_cell(entry / 'lesson.ipynb', 'start_double', starter)
    path = project / unit['file']
    if extra:
        path.write_text(path.read_text(encoding='utf-8') + '\n```python\n' + extra + '```\n', encoding='utf-8')
    if raw:
        path.write_text(path.read_text(encoding='utf-8') + '\n' + raw + '\n', encoding='utf-8')
    return leak_findings(root, 'contest', chapters, project, 'student', hide_odd=True, kinds=BODY)


def test_a_solution_that_is_its_starter_plus_comments_passes(tryit_book):
    # The starter prints in its box; the solution adds only comments, so nothing hidden is shown.
    solution = '# n is given. Print n doubled.\n# HIDDEN_COMMENT_SENTINEL\nprint(n)  # why it prints\n'
    assert _comment_leaks(tryit_book, solution) == []


def test_one_more_real_token_printed_in_the_body_still_fails(tryit_book):
    solution = '# n is given. Print n doubled.\nprint(-n)  # negated\n'
    assert _comment_leaks(tryit_book, solution, extra='print(-n)\n') == [DOUBLE_LEAK]


def test_a_solution_equal_to_another_try_its_starter_still_fails(tryit_book):
    # tryit_greet's starter prints in its box; tryit_double's solution equals it, not its own starter.
    solution = 'name = input()  # OWNERSHIP_SENTINEL\n'
    assert _comment_leaks(tryit_book, solution) == [DOUBLE_LEAK]


@pytest.mark.parametrize('starter', ['', '# only a comment\n', 'print(n\n'])
def test_an_empty_or_untokenizable_starter_never_skips(tryit_book, starter):
    from tools.publish_audit import tryit_skipped_comments, tryit_starter_streams
    entry = _unit(tryit_book)
    # A real solution printed in the body still FAILs, whatever the starter.
    assert _comment_leaks(tryit_book, GIVEN_SOLUTION, starter=starter, extra=GIVEN_SOLUTION) == [DOUBLE_LEAK]
    assert tryit_starter_streams(entry)['tryit_double'] == ()
    # A solution as empty as the starter is not skipped, so no comment guard runs for it.
    _set_cell(entry / 'lesson-solutions.ipynb', 'tryit_double', '# EMPTY_SENTINEL\n')
    assert tryit_skipped_comments(entry, 'tryit_double', ()) == []


def test_a_skipped_solutions_comment_printed_in_the_body_fails(tryit_book):
    solution = '# n is given. Print n doubled.\nprint(n)  # HIDDEN_COMMENT_SENTINEL\n'
    assert _comment_leaks(tryit_book, solution, extra='x = 1  # HIDDEN_COMMENT_SENTINEL\n') == [DOUBLE_LEAK]
    # The starter's own comment prints in its box by design and is not a leak.
    assert _comment_leaks(tryit_book, solution, extra='# n is given. Print n doubled.\n') == []


def test_a_skipped_solutions_comment_printed_in_a_markdown_paragraph_fails(tryit_book):
    solution = '# n is given. Print n doubled.\nprint(n)  # HIDDEN_COMMENT_SENTINEL\n'
    # Copied into a student-facing Markdown paragraph.
    assert _comment_leaks(tryit_book, solution, raw='Note: HIDDEN_COMMENT_SENTINEL here.') == [DOUBLE_LEAK]


def test_a_skipped_solutions_comment_in_a_non_python_fence_fails(tryit_book):
    solution = '# n is given. Print n doubled.\nprint(n)  # HIDDEN_COMMENT_SENTINEL\n'
    assert _comment_leaks(tryit_book, solution, raw='```text\nHIDDEN_COMMENT_SENTINEL\n```') == [DOUBLE_LEAK]


def test_the_starters_own_box_is_the_only_text_left_out_of_the_comment_guard(tryit_book):
    # A hidden comment that is part of the starter's own comment prints only in its box: no leak.
    solution = '# n is given. Print n doubled.\nprint(n)  # Print n doubled\n'
    assert _comment_leaks(tryit_book, solution) == []
    # The same text printed anywhere else (here in prose) is a leak.
    assert _comment_leaks(tryit_book, solution, raw='Print n doubled, said the teacher.') == [DOUBLE_LEAK]


def test_a_statement_fence_equal_to_the_starter_is_still_scanned(tryit_book):
    # The statement (inside the same box) prints a fence token-equal to the starter, carrying the
    # hidden solution comment: only the real rendered starter block is exempt, so this FAILs.
    entry = _unit(tryit_book)
    solution = '# n is given. Print n doubled.\nprint(n)  # HIDDEN_COMMENT_SENTINEL\n'
    _set_cell(entry / 'lesson.ipynb', 'tryit_double',
              '#### Try it: Double it\n\nGiven `n`, print `n` doubled.\n\n'
              '```python\nprint(n)  # HIDDEN_COMMENT_SENTINEL\n```')
    assert _comment_leaks(tryit_book, solution) == [DOUBLE_LEAK]
    # The real starter's own comment still prints only in its block: no leak.
    _set_cell(entry / 'lesson.ipynb', 'tryit_double',
              '#### Try it: Double it\n\nGiven `n`, print `n` doubled.\n\n```python\nprint(n)\n```')
    assert _comment_leaks(tryit_book, '# n is given. Print n doubled.\nprint(n)  # Print n doubled\n') == []


def test_a_turtle_asset_equal_to_its_starter_is_still_compared(tryit_book):
    # The asset's tokens equal tryit_square's starter (only a hidden comment added): the asset stream
    # is never skipped, so a printed copy of it is a leak even though the starter prints in its box.
    entry = _unit(tryit_book)
    (entry / 'assets' / 'solutions_tryit_tryit_square.py').write_text(
        TURTLE_STARTER + '# ASSET_HIDDEN_SENTINEL\n', encoding='utf-8')
    project = build(tryit_book, 'contest', 'student')
    chapters = json.loads((project / 'inventory.json').read_text())['chapters']
    assert leak_findings(tryit_book, 'contest', chapters, project, 'student', hide_odd=True, kinds=BODY) == [
        'FAIL: student: unit unit-01-fixture: solution leak from unit-01-fixture Try-it tryit_square']


def test_theme_styles_the_try_it_box_and_its_solution():
    from tools.publish import THEME
    lua = (THEME / 'panels.lua').read_text(encoding='utf-8')
    tex = (THEME / 'theme.tex').read_text(encoding='utf-8')
    assert 'tryitbox=true' in lua and 'tryitsolution=true' in lua
    assert r'\newtcolorbox{pubtryitbox}' in tex and r'\newtcolorbox{pubtryitsolution}' in tex
    # Distinct from the old "Try it yourself" panel: its own frame and a thick left rule.
    box = re.search(r'\\newtcolorbox\{pubtryitbox\}\{[^\n]*\n[^\n]*', tex)[0]
    assert 'borderline west' in box and 'green' not in box


# --- an `answer` Try-it (plan acsl-tryit-001 Part 1.4) -----------------------------------------

ANSWER_LINE = '**Your answer:** _(write your answer here)_'
ANSWER_REASONING = 'Five is four plus one. ANSWER_REASONING_SENTINEL'
ANSWER_VERIFY = 'value = 4 + 1  # VERIFY_SENTINEL\nassert str(bin(value)[2:]) == "101"\n'


def add_answer_tryit(root) -> None:
    """After the three Try-its, a short-answer Try-it: the question, the short-answer line as its
    starter; its solution heading holds the reasoning and the answer, then its verify cell."""
    unit = _unit(root)
    lesson = nbformat.read(unit / 'lesson.ipynb', as_version=4)
    recap = lesson.cells.pop()
    lesson.cells += [
        md('#### Try it: Base five\n\nWrite the number 5 in base two.', id='tryit_base',
           metadata={'tags': ['try-it'], 'answer_format': {'case': 'sensitive', 'hint': 'a number'}}),
        md(ANSWER_LINE, id='start_base'),
        recap,
    ]
    nbformat.write(lesson, unit / 'lesson.ipynb')
    solutions = nbformat.read(unit / 'lesson-solutions.ipynb', as_version=4)
    solutions.cells += [
        md(f'#### Try it: Base five\n\n{ANSWER_REASONING}\n\n**Answer:** `101`',
           metadata={'tryit': 'tryit_base'}),
        code(ANSWER_VERIFY, metadata={'tags': ['verify']}),
    ]
    nbformat.write(solutions, unit / 'lesson-solutions.ipynb')


@pytest.mark.parametrize('edition', ['student', 'student-print', 'teacher'])
def test_an_answer_try_it_prints_its_line_as_prose_and_its_reasoning_only_for_teachers(tryit_book,
                                                                                       edition):
    add_answer_tryit(tryit_book)
    body, inventory, _, _ = render_chapter(_unit(tryit_book), 'unit', edition,
                                           publish_audit.publication_config(tryit_book, 'contest'))
    boxes = _boxes(body.split('## Exercises', 1)[0])
    assert len(boxes) == 4
    box = boxes[3]
    assert '**Try it: Base five**' in box and 'Write the number 5 in base two.' in box
    # The short-answer line prints as prose, never as a code block.
    assert ANSWER_LINE in box and '```' not in box
    # The verify cell never prints; the reasoning and the answer only in the Teacher's Edition.
    assert 'VERIFY_SENTINEL' not in body and 'assert str(bin' not in body
    if edition == 'teacher':
        assert box.count('::: {.tryitsolution}') == 1
        assert 'ANSWER_REASONING_SENTINEL' in box and '**Answer:** `101`' in box
        assert '#### Try it' not in box
    else:
        assert 'ANSWER_REASONING_SENTINEL' not in body and '`101`' not in body
    records = [(r['id'], r['kind']) for r in inventory if 'base' in r['id']]
    expected = [('tryit:tryit_base', 'try-it'), ('start_base', 'try-it starter')]
    if edition == 'teacher':
        expected.append(('tryit-solution:tryit_base', 'try-it solution'))
    assert records == expected
    assert publish_audit.tryit_findings('unit-01-fixture', body, inventory, _unit(tryit_book),
                                        edition) == []


def test_publish_audit_passes_with_an_answer_try_it(contest, tmp_path):  # noqa: F811
    add_tryits(contest)
    before = _audit_failures(contest)
    add_answer_tryit(contest)
    # The audit's `try-it starter` inventory kind accepts the short-answer line; the leak guard and
    # the solution boxes account for it.
    assert _audit_failures(contest) == before
