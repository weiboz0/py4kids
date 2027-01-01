# Plan sep-020 — The Python and contest books' tests, sorted

**v0** (2027-01-01), a draft that has not been through its gate: the measurements stand, the lists per test are still being made.

**Design:** design 020 of weiboz0/py4aio, step 2 and section 5 (Tests).
**Who:** this session sorts the tests of `python-projects`, `python-concepts`, `usaco-bronze` and `acsl`. The py4aio session makes the demo books, the contract suite and the fixtures from old sources, and sorts the AI books' tests.
**Autopilot** per AGENTS.md.

## Goal

Each test has one place: with the shared code (later `py4base`) or with the books (later `py4kids`).
The shared code's tests pass in a shallow clone that has no book folder. No test is lost.

## What was measured

At 3089254d, `pytest -q` in a shallow clone without the six book folders, compared with the cases that the full tree collects:

| Files | Number | Cases | Pass without books |
|---|---|---|---|
| all cases pass | 39 | 1,415 | 1,415 |
| some pass | 36 | 1,776 | 1,450 |
| none pass | 26 | 4,544 | 0 |
| **together** | **101** | **7,735** | **2,865** |

- A book's name in a test does not show that it needs the book: `test_borrowed_tools_scan.py` names two books 270 times and passes without them.
- **Most of the loss is silent.** The run reports 329 failures and 27 errors. The other 4,514 cases are never collected, or stand behind a file that is skipped. A count of failures would not find them, so this plan compares lists of cases.
- One case of `test_runner_programs.py` is skipped only because the clone had no `sklearn`; it does not need a book.

## Three kinds

- **Shared:** passes without books. Stays in `tests/`.
- **Book:** says something about a real book (its text, generators, solvers, counts). Moves to `tests/books/`.
- **Shared, with a borrowed input:** tests the shared code, but reads a file of a real book as its example. Gets an input of its own and stays. Example: 44 functions of `test_acsl_tooling.py` need only `acsl/curriculum/season.yaml`.

A file that holds more than one kind is split by function.

## No test lost

`pytest --collect-only` before and after, as lists of `function[case]` with the file left out, have to be equal as multisets, and so do the outcomes of the full run. Each test that gets another input is named with its old and new input.

## Out of scope

Units, projects and checkpoints: none ships or changes, so there is no content verification phase. No exporter, site or runner code changes.
