# Plan sep-020 — The Python tests, sorted into shared code and books

**v3** (2027-01-01) folds round 2 ([codex] REJECT, [opus] APPROVE WITH NITS): replaced inputs in the comparison of book files, the registry's order stays guarded in the shared tests.
**v2** (2027-01-01) folded round 1 (both REJECT): the export fixture stays, rules of the registry stay shared, real sweeps are kept, every statement and the book files read are compared, the list for sep-021 comes from the code as well as from the run.
**v1** (2027-01-01) was the first draft.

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

The table for each function is [`sep-020-sort/python.md`](sep-020-sort/python.md). It was made by reading; phase A checks it by running. **Where this plan says something else, the plan counts.** It decides every row that is marked UNSURE and corrects some others:

| Tests | Decision |
|---|---|
| `test_aio_cases_fixture.py`, `test_entry_ids_accept_aio_and_py4kids` in `test_site_schema.py`, the mirror test in `test_ci_aio.py` | not touched; the py4aio session decides, sep-003 or step 9 changes them. Named as its rows in the list for sep-021 |
| `test_case_norm` debug starters | shared on literals, and again in `tests/books/` on the real starters (code gate) |
| `test_real_usaco_bronze_profile_remove_never_emits_list_append` | shared on a short concept list, and again in `tests/books/` on the real one (code gate: a change of the real list would not be noticed) |
| the six real statements of `test_site_classify.py`; `test_real_sample_after_prose`; the tests of `test_site_answer_model` that may repeat a demo test | sep-021; none is dropped as a duplicate |
| "operators of the unit" in `test_variants_netlists`, `_operators`, `_programs` | shared on the copied lexicon, and again in `tests/books/` on the real one |
| `test_books.py`: `test_registry_ids_order_and_dependencies`, `test_registry_ids_are_roots_and_unique`, `test_registry_titles_and_subtitles`, `test_registry_feature_flags_are_booleans`, `test_site_flag_books`, `test_registry_content_model_and_aio_round` | book: lists of real ids, titles and flags. `books_with_flag` and `books_with_content_model` promise the registry's order, and only these tests would notice another one; so the made-up registry of `test_content_model_helpers_default_and_malformed` gets two matching books in reverse alphabetical order, and a shared test asserts the order of both functions |
| `test_dependency_group_is_a_string_not_a_flag`, `test_qualified_concept_ids_use_registry_owners` | split: the made-up registry stays, the real one is book |
| `test_aio_books_are_not_py4kids_concept_owners_or_publications`, `test_py4kids_build_book_refuses_an_aio_publication_book_before_rendering` | shared rules. They stay and go on the list for sep-021, which gives them a demo registry |
| `test_registry_documents_every_flag` | shared; stays and goes on the list, because the header of `books.yaml` needs a place in the base |
| `test_ci_local_reads_books_from_registry`, `test_ci_local_runs_teaching_check_for_flagged_books` | split: what `ci-local.sh` does stays; the real ids and the flag of `python-concepts` are book |
| `test_acsl_check_is_a_noop_for_other_books` | borrowed: a registry with the same three books, `python-concepts` included, which the one that the file writes does not have |
| `test_repository_list_names_the_moved_books` | book |
| `test_py4kids_bundles_emit_no_aio_fields` | book for the four real bundles; on the list for sep-021 for a demo bundle, or the base would lose the rule |
| `test_site_confirmed::test_missing_file_finding_from_a_real_sandbox_run` | shared; it writes its own folder. The rest of the file is book |
| `test_keys_unique_across_kinds`, `test_python_concepts_config_holds_the_moved_constants` | split as the table says; the first half of the first is on the list for sep-021 |
| `test_book_ids.py` | `findings_for` and its tests stay. The scan runs in both places: in `tests/` over the shared folders, in `tests/books/` over the book folders with the check that every registered book has live files. Together they scan what is scanned today |

## Scope: what needs no demo book

Borrowed inputs are of two sorts. Some are a literal or a small file; they are in this plan. The 88 cases of `test_acsl_tooling.py` are among these: the file builds its own tree and copies only `season.yaml`. The others need a demo book (a turtle figure, hidden answers that stand elsewhere too, a concept registry). Those wait for the py4aio session's demo books and are plan **sep-021**, together with the browser and site tests ([`sep-020-sort/browser.md`](sep-020-sort/browser.md), a draft that sep-021 checks).
The Python tests of the site's exporter (`test_site_*.py`) are sorted here; only the browser and TypeScript tests wait.

**The list for sep-021** names each function that stays in `tests/` and still needs something real, with what it needs. It is made from three things: this table, a run without the book folders, and a run that also has a small `books.yaml` with other ids. Nothing outside the list may fail in the two runs.

## Phase A — Book tests move

- 22 files move whole, 33 are split (the table counts 24 and 33: the two AI cases are left alone, and `test_site_confirmed.py` is split). The book half of a split file is named `test_<name>_books.py`, because two test files may not have the same name.
- **`tests/conftest.py` stays as it is.** Its fixture `real_site_bundle` is used by tests that stay until sep-021, `tests/books/` inherits it, and each real book is still exported once per run. sep-021 moves it.
- The other helper modules move or split as section 5 of the table says. What both halves of a split file need is imported, not copied. A helper that reads a module's own constant (`circuit()` reads `LEXICON`) gets it as an argument, so that the half about the real book cannot work on the copy unnoticed.
- `test_ci_mode_skips_only_real_book_execution` goes where `_skip_exec_in_ci` and its real user go.
- `tests/books/conftest.py` is the one place that says where the shared helpers are, so that step 4 changes one line.
- The publish baselines, their lists of allowed differences and `python-concepts-case-hashes.json` move to `tests/books/data/`.
- Shared files stop reading books at import: they read a byte copy of `acsl/variants/lexicon.yaml` and the unit names in `tests/fixtures/variants/`.
- In `tests/books/`, a missing book folder is a failure. The ten files that skip without a word today (567 cases) no longer do, and the loops that pass on an empty glob (`test_acsl_short_answer_concepts.py:83`, `test_acsl_tooling.py:714`, `test_site_stdin_cases.py:894`) first assert that they found files.
- Places that name test paths follow: `scripts/build-release.sh` line 85 (its `tests/test_site_*.py` would silently lose the moved ones), `test_book_ids.py` lines 125 and 131, and the two that build `tests/data` from parts (`test_publication_regression.py:18`, `test_site_stdin_cases.py:992`). `tools/ci_scope.py` and Ruff need nothing. Six ACSL verifiers name their test in a docstring; book files do not change here, so this waits for step 4.

## Phase B — Small inputs

The literals and small files of section 7, item 10 of the table, and `season.yaml`. Each is the book's own text, compared with its source by the script below on the day it is taken, so the test is as strong as before.

**`lines` mode is different.** Today one test compares the judge with the site's hashes on all 919 real ACSL outputs (649 distinct) and on mutations of each. That sweep stays as it is, in `tests/books/`. The shared tests get a smaller set of outputs from a seeded script and the same comparison. Both are recorded with their number of texts and comparisons.

## No test lost

A script in `docs/plans/sep/sep-020-sort/` compares the tree before and after. It works from a map of full test ids, old to new (13 names stand in more than one file, so a name alone says nothing).

1. **Cases:** every old `file::function[case]` has its new id, and every new id an old one or a reason (split, runs twice, new).
2. **Statements:** every top-level statement of each moved or split file and helper module, decorators, constants, marks and plain helpers included, stands unchanged in at least one new file. Each difference is listed with its reason.
3. **Book files read:** each test file runs alone in a process of its own, before and after, and the book files that it opens are recorded, with the number of asserts reached. The halves together open at least what the old file opened, and no assert count falls. This finds a sweep that became empty or works on the copy.
   - **Replaced inputs are the one exception.** Each is listed: test, old file, new input, and the proof that the new one is the old one's text. Only these files may be missing from the new record, and only if no book test read them too (the starters of units 01 and 04 in `test_case_norm`, for example).
   - **The lexicon** is checked for each test and not for each file, because another test of the same file may have read the real one: the record says which lexicon object, from which path, each test got.
   - `build/site-check/` is deleted before each recording, in both trees; else a cached result hides the reads.
   - Asserts are counted in the test files and, registered for it in the recording run, in the helper modules.
   - Where a test starts another process, whose reads are not seen, the record says so.
4. **Outcomes** of each way in which the tests are started: the full run with and without `PY4KIDS_CI=1` (which `ci-local.sh` sets and which skips the real book's notebooks), `tests/books/` alone in a fresh process, and the line in `build-release.sh`. No case that passed is skipped.
5. **Without books:** `pytest tests --ignore tests/books` in a shallow clone, once without the book folders and once also with the small `books.yaml`: only functions of the list fail, and all cases of these files are collected.
6. **With one book missing**, each of the four in turn: every file in `tests/books/` that reads this book fails, nothing new is skipped, and the cases that still pass are listed with a reason.

**Faults put in on purpose**, each of which has to be found: a function left out; a function renamed; a parameter list cut short; an assert taken out of a test, and one out of a helper; an expected value changed under an explicit case name; a file that skips at import; an emptied glob; a book test on the copied lexicon beside one on the real one; a fixture of the same name that returns something else; `books_with_flag` sorted by the alphabet (the shared tests have to fail).

## Order and way back

Starts after the gate; it does not wait for step 1. `sep-002` A changes `test_retired_roots.py`, which this plan splits: whichever merges second takes the other's text and runs its checks again. `sep-003` B renames the AI tools' folder in `test_book_ids.py` and perhaps in other files that are split here; git does not carry such an edit into a new file. So the second to merge searches `tests/books/` for `tools/aio` and `tools.aio`, and for the two words built from parts. Other branches that touch moved files are asked about before the merge.
One PR, two commits that can be read apart: the moves (phase A), then the inputs (phase B). Way back: revert the PR.

## Verification

`bash scripts/ci-local.sh --all-books`, the six checks above, and the code gate. Nothing that is exported or built changes, so there is no deployment.

## Out of scope

- No unit, project or checkpoint ships or changes, so this tooling-only plan has no content verification phase.
- No exporter, site or runner code. No governance file: if `AGENTS.md` or the workflow document must name `tests/books/`, its wording goes to the author with step 4.
- Demo books, browser and site tests (sep-021), the AI books' tests, old sources as fixtures.

## Plan Review

### Round 1 (c858c357, v1): both REJECT, all findings folded in v2

- `[codex]` gpt-6.3-astra, REJECT: `[FIXED]` 1 the export fixture; 2 the `lines` corpus; 3 shared rules given to the books; 4 test ids, helper bindings and empty sweeps; 5 the list for sep-021 and the ACSL tooling cases. Nit `[FIXED]` 6 overlap with sep-003.
- `[opus]` Opus 5.6, REJECT: `[FIXED]` 1 the export fixture; 2 registry rules; 3 the `lines` corpus; 4 statements outside test functions; 5 the missing-book check; 6 what the real `books.yaml` hides. Nits `[FIXED]` 7 UNSURE rows, 8 `test_book_ids`, 9 sep-003, 10 paths, 11 names in several files.
- Both found independently: the fixture, the corpus, the registry rules, the weak comparison and the incomplete list.

### Round 2 (be40fd2e, v2)

- `[codex]` gpt-6.3-astra, REJECT: `[FIXED]` 1 replaced inputs would fail check 3, and the lexicon has to be checked for each test; 2 the registry's order lost its guard. Nit `[FIXED]` 3 the third book of the ACSL registry.
- `[opus]` Opus 5.6, APPROVE WITH NITS, all 11 findings of round 1 closed. Nits `[FIXED]`: the `site-check` cache, what counts as an assert, `PY4KIDS_CI`, the third book.
- The py4aio session on v2: no conflict, agrees with its rows; its nit on names built from parts `[FIXED]`.

### Round 3 (984b2e58, v3): CONSENSUS

- `[codex]` gpt-6.3-astra, APPROVE, no findings.
- `[opus]` Opus 5.6, APPROVE, no findings.

## Content Review

### Round 1 (72707d87)

- `[codex]` gpt-6.1-terra. A first run stopped before the end and is not counted. Repeated in two parts, REJECT:
  - `[FIXED]` 1 the test on the concept list of `usaco-bronze` no longer saw a change of the real list. It runs in `tests/books/` on the real one again, and so does the one of the five debug starters.
  - `[FIXED]` 2 check 4 did not miss a half of a split test that a run left out.
- `[opus]` Opus 5.6, APPROVE WITH NITS, 72707d87 and the fixes in fce6a40c:
  - `[FIXED]` 1 two entries of the map would have been reported as unused; 2 a fixture from a new `conftest.py` was not noticed, and new files were not shown; 3 the numbers in `for-sep-021.md` were of another run.
  - `[WONTFIX]` 4 some tests pass when a book's `units/` exists and is empty. They did before, git keeps no empty folder, and a missing folder fails.

### Round 2 (10f1bc36): CONSENSUS

- `[codex]` gpt-6.1-terra, APPROVE, both findings closed, no new ones.
- `[opus]` Opus 5.6: the approval of round 1 stands. Its three fixed nits are changes of the comparison, the map and the list only.

### After the last checks (16a9cbc7)

- `[codex]` gpt-6.1-terra on the change of the comparison, the map and the report, APPROVE WITH NITS: `[FIXED]` the report said that the shared tests need no book, while 41 functions still do.

## Post-Execution Report

**Done (2027-01-01).** The Python tests that are about the four books stand in `tests/books/`, the shared ones in `tests/`. Of the shared ones, 41 functions still borrow something from a real book or from the real registry; they wait for the demo books (sep-021). One line outside `tests/` and `docs/` changed: `scripts/build-release.sh` also names the site tests in `tests/books/`.

| | before | now |
|---|---|---|
| cases | 7,735 | 7,780 |
| test functions | 2,229 | 2,245 |
| asserts reached | 570,305 | 573,494 |
| full run | 7,735 passed | 7,780 passed |
| with `PY4KIDS_CI=1` | 7,733 passed, 2 skipped | 7,778 passed, 2 skipped |
| `tests/books/` alone | | 3,481 passed |
| the line of `build-release.sh` | 789 passed | 791 passed |

**The six checks** (`sep-020-sort/README.md`) all say "the same". 63 statements differ and are listed with a reason.

- **Without the six book folders,** 4,253 of the 4,299 shared cases pass; with a registry of other ids, 4,249. The rest, 37 and 41 functions, is the list for sep-021 (`for-sep-021.md`).
- **With one book missing,** 87 (`python-projects`), 48 (`python-concepts`), 41 (`usaco-bronze`) and 106 (`acsl`, 7 of them errors) cases of `tests/books/` fail; 1, 2, 0 and 20 files do not import. Nothing is skipped.

**Found by check 6, after the code gate.** Nine findings, none of them a test that hides a missing book: the search for old book names has fewer files then, and two tests of `python-projects` read the concept names of the contest books beside it. They have their reasons in the map. The check had no way to accept a whole file whose every reader has a reason; now it has. What a file opens while it is imported still cannot be excused.

**The faults put in on purpose** are all found. For two of them the program expected one more sign than there can be: a statement that the map lists is printed for reading and is no finding (the emptied glob), and the new `tests/books/conftest.py` has no old file to be compared with (the other fixture). The reads found both. The program now expects the printed text for the first and only the reads for the second.

**A limit to remember:** a later change of a listed statement is no finding of check 2. People have to read what it prints.

**As planned,** the comparison stays in `docs/plans/sep/sep-020-sort/`, outside `tools/`, and is not part of `ci-local.sh`: it compares with the tree of 3089254d only.

### The full CI, on the tree with sep-002 B and sep-003 A

`main` at 7ed7c61d was merged in without a conflict (72d3eb07).
The six checks above ran on the branch before that merge; they compare with the tree of 3089254d, so they were not repeated on the merged tree.
`bash scripts/ci-local.sh --all-books` on 72d3eb07, 2027-01-01 21:46 to 2027-01-02 00:31: ALL GREEN.

- Python: 8,017 passed and 2 skipped (the real books' notebooks, which `PY4KIDS_CI=1` leaves to step 3), then 1,694 and 31 passed.
- Site: 1,017 and 144 unit tests, 528, 40, 10 and 5 browser tests, and solver parity with 1,682 cases and 0 mismatches.

Of the tests that came with the merge, one borrows from the real books: `test_ci_aio.py::test_a_failing_mirror_check_ends_the_gate_before_step_2`, already in `for-sep-021.md`.
