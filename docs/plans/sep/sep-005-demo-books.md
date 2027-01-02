# sep-005 — Demo books for the shared code's tests

**Status:** draft v1, 2027-01-02. Plan gate open.
**Design:** 020 (weiboz0/py4aio), section 5 and step 2.
**Repository:** py4kids, before the shared code moves to py4base.
**Kind:** test fixtures only. No book, no exported file and no tool changes.
**Needs first:** sep-003 B and sep-004 merged, because the demo registry has a row for the AI model. sep-020 is merged.
**Goes with:** sep-021 (the py4kids session), which moves the tests of `tests/` from real books to these fixtures.

## Why

The shared code will live in a repository without books.
Today 45 test cases of `tests/` fail or stop with an error when the six book folders are gone, and four more when `books.yaml` has other ids (`sep-020-sort/for-sep-021.md`).
Each of them needs something that a real book happens to have.
This plan makes those things on a small scale, by code, with texts of our own.

**Who does what:** this plan makes the inputs, and proves that each has the property for which it is wanted.
sep-021 changes the tests that use them. No existing test is changed or removed here.

## Rules for the fixtures

1. **Made by code** in `tests/fixtures/site/`, into a temporary folder, as the present builders do. No notebook or PDF in the repository.
2. **What exists stays byte for byte.** `demo_book.py`, `cases_book.py`, `stdin_cases_book.py` and `variants_book.py` are pinned by many tests. New content comes from new functions in new files; each adds entries to a root that an old builder made, or makes a root of its own. Shared helpers (`md`, `code`, `write_nb`, `write`, `git_add`) are imported.
3. **Original texts.** Nothing is copied from a real book, and no olympiad or contest problem is used.
4. **The wanted property is tested at the builder:** `tests/test_demo_books.py` names, for each input, the property and the consumer. So a later edit that loses it fails there, with a name, and not in some distant test.
5. **No import of `aio_tools`,** and no id of a real book.
6. Nothing here needs the `aio` dependency group, a network or a browser.

## Phase A — what sep-021 needs to begin

**A1. Concept registry for the fixture lesson** (input 2; seven functions of `test_site_lesson.py` and `test_site_cards.py`).
`tests/fixtures/site/units/unit-01-demo/lesson.ipynb` is a lesson file that stays as it is. Its tests take the registry of `python-projects` today.
New: `lesson_registry.py` with the concepts that the lesson's markers and the overrides in those tests name, and the function `write_lesson_registry(root)`.
Property: the seven functions' calls of `lesson_export` and `predict_cards` give the same blocks and cards with it as with the real registry.

**A2. Demo registry** (input 1; the four functions of `test_books.py`, step 1 of `ci-local.sh`, and `test_the_repositorys_own_row` of sep-004).
`demo_registry.py` with `build_registry_root(root)`: a `books.yaml` with four books and their folders.

| Id | Model | Flags | For |
|---|---|---|---|
| `demo-first` | py4kids | `publication`, `site`, `patterns` | owner of concepts that others qualify |
| `demo-contest` | py4kids | `judge`, `acsl`, `site`, `test_cases`; depends on `demo-first` | qualified ids, contest flags |
| `demo-aio-one` | aio, round 1 | `publication`, `site`, `runs_code`, `test_cases` | an AI book is no owner of py4kids concepts |
| `demo-aio-two` | aio, round 2, depends on `demo-aio-one` | the same | two AI books, one on the other |

The row `content_models: aio` names a made-up package that the builder writes into the root, as `tests/test_content_models.py` does. That test file's helper moves into the builder's file and is imported from there.
Folders hold what step 1 and `book_roots` ask for, and no more.

**The header text.** The comment at the top of `books.yaml` explains every flag, and two tests read it there.
It goes into `tests/fixtures/site/books-header.txt`, and `build_registry_root` writes it above the demo books.
Until the move, one test in `tests/books/` says that the header of the real `books.yaml` equals this file, so that the two cannot drift apart.
In step 3 of the design the file becomes the base's documentation of the registry; that is not decided here.

**A3. Single items** (inputs 9, 8 and 6 without the quick reference).
`demo_items.py` with `add_items_unit(base)`: one unit, `unit-08-items`, whose exercises each have one property.

| Exercise | Property |
|---|---|
| free design | a task with many right outputs: self-check |
| random | the program rolls dice: self-check |
| fix the bug | a starter with an error, one right output |
| worked sample | `**Expected output:**` with a fence: expected output |
| comment-only starter | the starter is only comments: predict |
| bare expressions | "What is the value of each line?": predict |
| which message | "Which one message prints?": predict |
| prints 18 | the solution prints the one token `18`, which stands in the statement too: the sentence is flagged |
| prints words | a checkpoint question with a printed line of words: not flagged |
| long self-check | several sentences of prose, a `**Specification:**` paragraph, a code span with two spaces inside, sentences around inline code |
| sample after prose | the sample input's fence follows a sentence |

## Phase B — lessons and turtle

**B1. Lessons** (input 3). `demo_lessons.py`: `unit-09-heading-hook`, whose hook opens with a heading; `unit-10-plain-hook`, whose hook has none; the second writes and reads a file, so that the export is tried under several hash seeds. One of them has a tagged code cell and a cell with a turtle figure.
**B2. Turtle code in files** (input 4). `unit-11-turtle`: starters and solutions stand in `assets/*.py` only; one odd exercise has a turtle solution that is released; two exercises are plans without a turtle.

## Phase C — leaks

`demo_leaks.py`, on the root of `build_answer_model_root`.

**C1. Contest book** (inputs 5 and 6). A book with the `acsl` flag: items with divisions, `settings.acsl_divisions` with 3 and 5, a made-up season of four contests, the even short answer `5E` with "So the answer is 5E.", and an even answer that the quick reference shows too.
**C2. Hidden code** (input 7). A checkpoint function that a lesson repeats once and an odd released answer twice, and one `.py` file that ships.

Each property here is a leak check that must find something. So for each, the builder's test first exports the book clean, then puts the hidden text into one field, and sees the finding.

## What this plan settles among the rows left to it

- **`test_ci_aio.py::test_a_failing_mirror_check_ends_the_gate_before_step_2`:** it tests the mirror of the AI books, which ends with step 9. It stays a test of py4kids and moves to `tests/books/` in sep-021.
- **`test_aio_cases_fixture.py`:** it compares a fixture with the real AI books. It goes with these books to py4aio; the fixture stays with the site. Until step 9 it stays where it is.
- **`test_site_schema.py::test_entry_ids_accept_aio_and_py4kids`:** the 27 folder names stay as literals. They are names, no books, and the pattern must go on accepting them.
- **`test_content_models.py::test_the_repositorys_own_row`:** it reads the real registry, so it goes to `tests/books/`; the demo registry of A2 gives the base its own.
- **A demo AI book with scored items** (input 11) is not made here: `site/test/fixtures/aio-cases` needs real items of `aio_tools`, and who makes it is decided with the contract suite.

## Verification (named)

- `tests/test_demo_books.py`: each property of the tables above. For each, a twin takes the property away in the built folder, and the check of the property fails.
- **Exports:** every demo root with `site: true` passes `site-check`'s rules, except where a finding is the purpose. Two exports of one root are equal, also under two hash seeds.
- **Without books:** `tests/test_demo_books.py` passes in a clone without the six book folders and with the demo registry as `books.yaml`.
- **The real calls:** for each function of `for-sep-021.md` with a demo input, its code is run once by hand with the demo input in place of the book. The list of results stands in the report. This shows that the input is enough before sep-021 begins.
- **Nothing old changed:** the files of the present builders are the same bytes, apart from the helper that moves out of `test_content_models.py`; no test id disappears.
- `scripts/ci-local.sh --all-books` once, after phase C. Phases A and B may be used by sep-021 from the branch before that.

No unit or mock test of a book ships, so there is no content verification phase.

## Way back

Revert the pull request. Nothing but tests uses the fixtures.

## Out of scope

Changing the tests that read real books (sep-021); browser tests and demo bundles for the site; input 10, which the tests get as literals in sep-021; the contract suite; old sources as fixtures; py4base itself.

## Plan Review

## Content Review

## Post-Execution Report
