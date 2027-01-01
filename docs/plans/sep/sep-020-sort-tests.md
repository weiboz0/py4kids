# Plan sep-020 — The Python tests, sorted into shared code and books

**v1** (2027-01-01), for the plan-review gate.

**Design:** design 020 of weiboz0/py4aio, step 2 and section 5 (Tests).
**Who:** this session sorts the tests of `python-projects`, `python-concepts`, `usaco-bronze` and `acsl`. The py4aio session makes the demo books, the contract suite and the fixtures from old sources, and sorts the AI books' tests.
**Autopilot** per AGENTS.md.

## Goal

Each Python test has one place: `tests/` for the shared code (later `py4base`), `tests/books/` for the real books (they stay in `py4kids`).
Then step 4 can take the shared tests away as a folder, and nothing is lost on the way.

## What was measured

At 3089254d, `pytest -q` in a shallow clone without the six book folders, against the cases that the full tree collects:

| Files | Number | Cases | Pass without books |
|---|---|---|---|
| all cases pass | 39 | 1,415 | 1,415 |
| some pass | 36 | 1,776 | 1,450 |
| none pass | 26 | 4,544 | 0 |
| **together** | **101** | **7,735** | **2,865** |

- A book's name in a test does not show that it needs the book: `test_borrowed_tools_scan.py` names two books 270 times and passes without them.
- **Most of the loss is silent.** The run reports 329 failures and 27 errors; 4,514 cases are not collected or are skipped with their file. Counting failures would not find them, so this plan compares lists of cases.
- Most shared cases that are lost (1,125) are lost because one line of their file reads a book at import (`LEXICON`, `NAMES`, `UNIT_03_NUMBERS`).

## The kinds

- **Shared:** tests the code, needs no book. Stays.
- **Book:** says something about a real book. Moves to `tests/books/`.
- **Borrowed input:** tests the code, with a real book's file as the example. Stays, with an input of its own.

The table for each function is [`sep-020-sort/python.md`](sep-020-sort/python.md). It was made by reading; phase A checks it by running. Where it says UNSURE, this plan decides:

| Tests | Decision |
|---|---|
| `test_aio_cases_fixture.py`, `_real_aio_ids` in `test_site_schema.py` | not touched; the py4aio session decides |
| `test_case_norm` debug starters, `test_site_answers::test_real_sample_after_prose`, the rules of `test_site_answer_model` that may repeat a demo test | borrowed input; none is dropped as a duplicate |
| "operators of the unit" in `test_variants_netlists`, `_operators`, `_programs` | borrowed input; the same function also runs on the real lexicon in `tests/books/` |
| registry tests of `test_books.py`; `test_retired_roots::test_repository_list_names_the_moved_books`; `test_site_consumer::test_py4kids_bundles_emit_no_aio_fields` | book |
| `test_ci_aio`, mirror check | not touched; plan sep-003 changes it and step 9 removes it |
| `test_book_ids` | the scan is needed in both repositories: the rule stays in `tests/`, and `tests/books/` has the part that wants each registered book's files |
| four functions that mix kinds | split in two, each half named in the record |

## Scope: what needs no demo book

Borrowed inputs are of two sorts. Some are a literal or a small file; they are in this plan. The others need a demo book (a turtle figure, an ACSL-flag book with a season, a judged book). Those wait for the py4aio session's demo books and are plan **sep-021**, together with the browser and site tests ([`sep-020-sort/browser.md`](sep-020-sort/browser.md), a draft that sep-021 checks).
At the end of this plan, the list of functions in `tests/` that still need a book is written down by name. It is the input of sep-021, and nothing outside it may fail without books.

## Phase A — Book tests move

- 23 files move whole, 32 are split (the table counts 24 and 33 with the two AI cases that are left alone). The book half of a split file is named `test_<name>_books.py`, because two test files may not have the same name.
- The helper modules move or split as section 5 of the table says. `tests/books/conftest.py` is the one place that says where the shared helpers are, so that step 4 changes one line.
- The publish baselines, their lists of allowed differences and `python-concepts-case-hashes.json` move to `tests/books/data/`.
- Shared files stop reading books at import: they read a byte copy of `acsl/variants/lexicon.yaml` and the unit names in `tests/fixtures/variants/`.
- In `tests/books/`, a missing book folder is a failure. The ten files that skip without a word today (567 cases) no longer do.
- Places that name test paths follow: `scripts/build-release.sh` line 85 (its `tests/test_site_*.py` would silently lose the moved ones), `test_book_ids.py` lines 125 and 131, and `tools/` if the change scope of `ci-local.sh` treats `tests/books/` differently from `tests/`.

## Phase B — Small inputs

The literals and small files of section 7, item 10 of the table: five starters that do not parse, two ACSL statements, a short concept list, a folder with one module, and the output texts for `lines` mode.
Each literal is the book's own text, compared with its source by a script on the day it is taken, so the test is as strong as before. The roughly 100 output texts are written by a seeded script with the properties that the table names, and the test states those properties.

## No test lost

A script in `docs/plans/sep/sep-020-sort/` compares the tree before and after:

1. **Cases:** the lists of `function[case]` from `pytest --collect-only`, without the file, are equal as multisets. Exceptions are only the split functions and the ones that now run twice, each listed with its old and new names.
2. **Bodies:** each test function and fixture has the same source as before, compared as syntax trees. Each that differs is listed with the reason: path, input, or split.
3. **Outcomes:** the full run has the same passes; no case that passed is skipped.
4. **Without books:** in a shallow clone without the book folders, `pytest tests --ignore tests/books` passes but for the listed functions of sep-021, and it collects all cases that the full tree collects from the same files.
5. **With one book folder missing**, `tests/books/` fails. Tried for each of the four books.

Faults put in on purpose, which the script must find: a function left out, a function renamed, a parameter list cut short, an `assert` removed, a file that skips at import.

## Order and way back

Starts after the gate; it does not wait for step 1. `sep-002` A changes `test_retired_roots.py`, which this plan splits: whichever merges second takes the other's text and runs its checks again. Other branches that touch moved files are asked about before the merge.
One PR, two commits that can be read apart: the moves (phase A), then the inputs (phase B). Way back: revert the PR.

## Verification

`bash scripts/ci-local.sh --all-books`, the five checks above, and the code gate. Nothing that is exported or built changes, so there is no deployment.

## Out of scope

- No unit, project or checkpoint ships or changes, so this tooling-only plan has no content verification phase.
- No exporter, site or runner code. No governance file: if `AGENTS.md` or the workflow document must name `tests/books/`, its wording goes to the author with step 4.
- Demo books, browser and site tests (sep-021), the AI books' tests, old sources as fixtures.

## Plan Review

