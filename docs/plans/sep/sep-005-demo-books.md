# sep-005 — Demo books for the shared code's tests

**Status:** plan gate closed on v3, 2027-01-02; its last notes are folded in.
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

1. **Made by code** in `tests/fixtures/site/`, into a temporary folder, as the present builders do. No notebook or PDF is added to the repository.
2. **The old builders stay byte for byte:** `demo_book.py`, `cases_book.py`, `stdin_cases_book.py`, `variants_book.py`. New content comes from new files that import their helpers. One thing moves: the made-up package of `tests/test_content_models.py` and its clean-up go into `demo_registry.py` and are imported from there.
3. **Adders append.** `add_…(base)` takes the book folder of a root, adds its entries, **appends** its own lines to the syllabus, adds to the timing cache what its solvers need, keeps the old entry, and stages everything. So adders can be combined in any order; one test builds all of A3, B and C into one root, which starts from `build_answer_model_root`.
4. **Three kinds of root.** *Export roots* (phases A3, B and C) export without FAIL and without WARN. The *lesson root* (A1) never does: two of its cells fail on purpose. The *registry root* (A2) has registry and folders only and is never exported.
5. **Original texts.** Nothing is copied from a real book, a contest or an olympiad. The hidden answers in them are made up for the test. The new files are in the scan for secrets, student data and past-paper text that design 020 has before publication.
6. **The consumer's own assertion** is repeated at the builder, in `tests/test_demo_books.py`, by calling the same function in the same way. So a later edit that loses the property fails there, with a name.
7. **No import of `aio_tools`,** and no id of a real book. The header text of A2 names both; it is a text only.
8. Nothing needs the `aio` dependency group, a network or a browser.

## Phase A — what sep-021 needs to begin

**A1. Lesson root** (input 2; seven functions of `test_site_lesson.py` and `test_site_cards.py`).
`lesson_root.py` with `build_lesson_root(root)`, which returns the unit's folder.
It is a root of its own, with a one-book registry, the concepts of `demo_book.CONCEPTS`, and a copy of `tests/fixtures/site/units/unit-01-demo`, staged.
No new concept registry is needed: the seven functions pass with `demo_book.CONCEPTS` in place of the one of `python-projects` (tried in the review).
Asserted: `cell_concepts` finds `for-loop`, `range-function` and `print` in `for i in range(3): print(i)`.

**A2. Registry root** (input 1; the four functions of `test_books.py`, step 1 of `ci-local.sh`, `test_the_repositorys_own_row`).
`demo_registry.py` with `build_registry_root(root)`: a `books.yaml` with four books, and their folders.

| Id | Model | Keys |
|---|---|---|
| `demo-first` | py4kids | `publication`, `site`, `patterns`; the owner of concepts that others qualify |
| `demo-contest` | py4kids | `judge`, `acsl`, `site`, `test_cases`; depends on `demo-first` |
| `demo-aio-one` | aio | `aio_round: 1`, `dependency_group: aio`, `publication`, `site`, `runs_code`, `test_cases` |
| `demo-aio-two` | aio | the same with `aio_round: 2`; depends on `demo-aio-one` |

The row `content_models: aio` names the made-up package, which the builder writes into the root.
Asserted, each by itself: the registry script of step 1 accepts the file; the check after it, that an AI book has the group `aio`, accepts it too, and refuses it without that key; qualified ids know `demo-first` and refuse an AI book; `publication_config_errors` names the two AI books; the row's two names load, with the root on `sys.path`, and are callable (they are not called: the made-up exporter makes nothing). What comes later in step 1, the mirror check, is not covered.
`build-book.sh` works in the folder above its own and starts `.venv/bin/python` there. So its test runs in a registry root that also has a copy of the script and a link to this repository's `.venv`; asserted are exit 2 and the sentence that an AI book is not published here, not just any refusal. Two helpers of two lines; sep-021 uses them.

**The header text.** The comment in `books.yaml` explains every flag, and two tests read it there.
It goes into `tests/fixtures/site/books-header.txt`: all comment lines between `books_version:` and the first key after it. `build_registry_root` writes them at the same place.
Until the move, a test in `tests/books/` says that the real header equals this file. Until then a new flag is documented in two places.
What the file becomes in the base is decided there.

**A3. Single items** (inputs 9, 8 and 6 without the quick reference).
`demo_items.py` with `add_items(base)`, on `build_site_root`. It adds `unit-08-items` and `checkpoint-08-items`.

| Item | Property |
|---|---|
| free design; dice | each prints the same on two runs (the dice program calls `random.seed`), the output stands neither in statement nor starter, no asserts: self-check, and the reason ends in "output not fixed by the statement" |
| fix the bug | expected output; its text stands in the starter and not in the statement |
| worked sample | `**Expected output:**` with a fence: stays expected output |
| comment-only starter | predict; all snippets stand in **one** fence, because only the first is run; the canonical text has several lines |
| bare values | the words of a predict question, but the fenced program prints nothing: expected output, "the solution prints the same output on two runs"; the statement's sample fixes that output |
| prints 18 | an **even** exercise, so `18` is a hidden canonical; it stands in the statement, and `check_notes` says so; the item's own title is not `18` |
| sample after prose | the sample input's fence follows a sentence; a solver with **11** different pairs in canonical form, the first of them the sample; no findings on their shape, none over budget |
| broken code | several sentences, no list: 2 to 6 requirements, with the note that there is no list |
| specification | a `**Specification:**` paragraph whose sentences are the whole list of requirements |
| code span | the first sentence has a code span that holds a quoted string with two spaces inside each end. The quotes matter: a span loses one space at each end otherwise |
| inline code, twice | code in mid-sentence, with a full stop inside the span both times |
| *checkpoint question 1* | "Which one message prints?": predict. Its solution has code that runs by itself and prints words, and `check_notes(…, "expected-output")` has no note on a single token |
| *checkpoint question 2* | inline code in mid-sentence, with a question mark inside the span |

## Phase B — lessons and turtle

Both on `build_site_root`. Every new unit has a small valid `exercises.ipynb`, because the answer model reads the statements of each entry in the syllabus.

**B1. Lessons** (input 3). `add_lessons(base)`: `unit-09-heading-hook`, whose hook opens with a heading, and `unit-10-plain-hook`, whose hook has none. The second writes and reads a file and has a block with `"probe": "prelude"`.
**B2. Turtle code in files** (input 4). `add_turtle(base)`, with starters and solutions in `assets/*.py` only:
- `unit-11-turtle`, where every item uses the turtle. One has the import only in the starter and one only in the solution, so that each way of finding it can break by itself.
- `unit-12-plans`, with one turtle item and two plans without.
- One odd turtle exercise of unit 11 is released. It has its numbered group in `solutions.ipynb` and its `solutions_exN.py`, and its `answer_md` holds `{=latex}`, `tikzpicture`, `::: {.program}` and `import turtle`.

## Phase C — leaks

`demo_leaks.py`, on `build_answer_model_root`.

**C1. Contest book** (inputs 5 and 6). `add_contest(root)` gives `demo` the flag `acsl` and a made-up `season.yaml`: source and date made up, contest 0 "Foundations", contests 1 to 4 each with units, and a `ladder` of two **names**, `junior` and `senior`. (The numbers 3 and 5 in sep-020's list are numbers of inputs, not divisions.)
Asserted first: `load_season` has no findings, and the exported book has `acsl_divisions` and items with a division from their `_Division: …_` lines. The export of a season with a fault loses the list without a word; only `site-check` then complains, about the items and not about the season.
Two hidden canonicals of **even** exercises: `5E`, with the paragraph "So the answer is 5E." in `solutions.ipynb`, and an answer that also stands in the exported quick reference.
A lesson cell with a tag, and one marked `no-exec` with a turtle figure, for the tests that write a canonical into the tag and into the figure's colour.

**C2. Hidden code** (input 7). `add_hidden_code(root)`: a checkpoint function of **at least 30 tokens** after `_strip_shipped`; a shorter one is not looked for inside other text. It stands exactly three times in the exported sources: once in a lesson's code block, twice in one released odd answer. It belongs to a question other than Question 1, which has the starter that one test writes into. One `.py` file ships.
Asserted: the clean bundle passes with three; then each of the four changes that the consumers make is found with the exact sentence "4 occurrence(s), 3 in exported sources": a second copy in the block; one in another field; the block's copy taken out and two put into a starter; the same with the shipped file.

## What this plan settles among the rows left to it

- **`test_ci_aio.py::test_a_failing_mirror_check_ends_the_gate_before_step_2`:** it tests the mirror of the AI books, which ends with step 9. It stays a test of py4kids. sep-021 moves its whole file to `tests/aio/`, the new folder for tests that need `aio_tools/` or the copy of the AI books.
- **`test_aio_cases_fixture.py`:** it compares a fixture with the real AI books. It goes with these books to py4aio; the fixture stays with the site. Until step 9 it stays where it is.
- **`test_site_schema.py::test_entry_ids_accept_aio_and_py4kids`:** the 27 folder names stay as literals. They are names, no books, and the pattern must go on accepting them.
- **`test_content_models.py::test_the_repositorys_own_row`:** it names the real package, so it goes to `tests/aio/`; the demo registry of A2 gives the base its own.
- **A demo AI book with scored items** (input 11) is not made here: `site/test/fixtures/aio-cases` needs real items of `aio_tools`, and who makes it is decided with the contract suite.

- **The rule "Python books' bundles have no AI fields"** (`test_py4kids_bundles_emit_no_aio_fields`) has its only test in `tests/books/` now. The root of `build_site_root` is enough for a shared one; sep-021 writes it.
- **The rule "card and block keys are unique across all kinds":** its second half, with glossary cards, items, intro, outro and interludes, is only in `tests/books/` now. The root of `build_site_root` serves it too; sep-021 writes it.
- **Registry tests that are newer than sep-020's list:** `test_ci_aio.py` (the package's tests behind the website) and `test_cli_aio_delegate.py` (the real row) read `aio_tools` and its row by sep-004. So do two functions of `test_content_models.py` (`test_a_fixture_repository_takes_the_code_from_here_or_from_itself`, `test_the_ai_books_error_keeps_its_lines`), and `test_ci_scope.py` and `test_wheel.py` import the package. They are tests of the repository that has it. sep-021 searches for `aio_tools` and gives each its place.

## Verification (named)

- **`tests/test_demo_books.py`:** the assertions above, each with the consumer's own call. Where a property is a rule that can be lost in silence, a twin takes just this property away and expects the exact other result (another kind, reason, note or count), never just "some failure". Models are made anew and the exporter's caches cleared between the two.
  Silent are: the seed, the single fence, the quotes in the code span, 30 tokens, the ladder's names, the import in only one place, the group of an AI book.
- **Exports:** each export root by itself, and all adders of A3, B and C together on `build_answer_model_root`: no FAIL, no WARN, and every entry and item key, inherited ones too, is in the bundle, compared with a written list. Two exports of one root are equal, also under two hash seeds.
- **The real calls, at the end of each phase** and before sep-021 uses it: a script in the scratch folder runs each function of `for-sep-021.md` whose demo input exists by then, with every parameter, with that input in place of the book. Functions that this plan gives no input (the section above, and those that need the `aio` group) are listed apart, with their place. The table of cases and outcomes goes into the report. Among the assigned cases a skipped one counts as a failure.
- **Without books and history:** `tests/test_demo_books.py` passes in a shallow clone, set up with `uv sync`, without the six book folders and with a `books.yaml` that has none of the real ids. Both changes are committed there first, so that code that reads the committed tree sees no book either.
- **Nothing old changed:** the four old builders are the same bytes, and no test id is lost or newly skipped.
- `scripts/ci-local.sh --all-books` once, after phase C. sep-021 may start from the branch after phase A.

## Way back

Revert the pull request. Nothing but tests uses the fixtures.

## Out of scope

A content verification phase: this plan is tooling only, no unit, checkpoint or mock test of a book ships.
Changing the tests that read real books (sep-021); browser tests and demo bundles for the site; input 10, which the tests get as literals in sep-021; the contract suite; old sources as fixtures; py4base itself.

## Plan Review

### Before the gate (v1)
The py4kids session read the code of every function on its list and agreed to names, split and header file.
It found one wrong row (bare values are no predict item), and gaps in A1, A3, B and C: a checkpoint question, several self-check items in place of one, the even exercise, the entry inside the root, and where tag and figure must stand. All `[FIXED]` in v2.
It needs nothing for `test_labs.py`, `test_usaco_bronze_tooling.py` and `test_real_acsl_verify_cell_in_starter_fails`.

### Round 1 (c0c6afc7, v2)
- **[codex] gpt-6.3-astra: REJECT,** seven must-fix, four should-fix, two nits.
- **[opus] Opus 5.6: REJECT,** six must-fix, nine should-fix, three nits, with trial roots built from the plan.

All `[FIXED]` in v3. Found by both: registry books cannot be exported; the group `aio` was missing; the divisions were a misread list; the dice program must be seeded; only the first fence runs; the lesson root cannot export cleanly; a new solver needs its timing; hidden code needs 30 tokens; `build-book.sh` works in its own folder; each consumer's own assertion belongs into the builder's test, in each phase.
Changed on Opus's trial: no new concept registry. On Codex's reading: a unit in which every item uses the turtle, `exercises.ipynb` for the new units, the sep-004 tests that are newer than the list.

### Round 2 (055a4813, v3): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE WITH NITS.** All must-fix closed.
- **[opus] Opus 5.6: APPROVE WITH NITS.** All 18 closed, most by trial: C1, C2, both lesson and turtle units and the `build-book.sh` helper were built and behave as the plan says.

The remaining notes are in the text: the second shared rule, more tests that need `aio_tools`, which calls are run by hand, the clone's registry, and one root for all adders.

## Content Review

## Post-Execution Report

### Phase A

Shipped: `lesson_root.py`, `demo_registry.py` with `books-header.txt`, `demo_items.py`, `tests/test_demo_books.py` (26 cases) and `tests/books/test_demo_books_books.py` (1 case).
The made-up package is in `demo_registry.py` as `write_model_row`, `write_package` and `forget_package`; `test_content_models.py` takes it from there.
The two helpers for `build-book.sh` are `copy_build_script` and `link_venv`.
`demo_items.py` has a constant for each item's key, and two helpers for the other adders, `add_entries` (syllabus) and `add_timing` (timing cache).

**The real calls.** A script outside the repository copied each test file and ran the functions below by pytest.
Within a function it replaced only ids, paths, item numbers and the texts that the function quotes from a real book; it set the module's root to the demo root.
No assertion was changed, and no case was skipped.

| Consumer | Function | Input | Cases | Outcome |
|---|---|---|---|---|
| `test_site_lesson.py` | `test_blocks_types_and_keys` | A1 | 1 | 1 passed |
| `test_site_lesson.py` | `test_fixture_blocks_validate` | A1 | 1 | 1 passed |
| `test_site_lesson.py` | `test_unknown_route_fails` | A1 | 1 | 1 passed |
| `test_site_lesson.py` | `test_concept_override_unregistered_fails` | A1 | 1 | 1 passed |
| `test_site_lesson.py` | `test_cell_concepts` | A1 | 1 | 1 passed |
| `test_site_cards.py` | `test_predict_cards` | A1 | 1 | 1 passed |
| `test_site_cards.py` | `test_keys_unique_across_kinds` | A1 | 1 | 1 passed |
| `test_books.py` | `test_aio_books_are_not_py4kids_concept_owners_or_publications` | A2 | 1 | 1 passed |
| `test_books.py` | `test_py4kids_build_book_refuses_an_aio_publication_book_before_rendering` | A2 | 1 | 1 passed |
| `test_books.py` | `test_registry_documents_every_flag` | A2 | 1 | 1 passed |
| `test_books.py` | `test_dependency_group_is_a_string_not_a_flag` | A2 | 1 | 1 passed |
| `test_content_models.py` | `test_the_repositorys_own_row` | A2 | 1 | 1 passed |
| `test_site_classify.py` | `test_expected_output_real_free_design_items_are_self_check` | A3 | 1 | 1 passed |
| `test_site_classify.py` | `test_expected_output_real_fix_the_bug_item_stays` | A3 | 1 | 1 passed |
| `test_site_classify.py` | `test_expected_output_real_worked_sample_item_stays` | A3 | 1 | 1 passed |
| `test_site_classify.py` | `test_real_predict_with_comment_only_starter` | A3 | 1 | 1 passed |
| `test_site_classify.py` | `test_real_predict_the_values_statement` | A3 | 1 | 1 passed |
| `test_site_classify.py` | `test_predict_which_message_prints_real` | A3 | 1 | 1 passed |
| `test_site_answers.py` | `test_self_check_requirements_real_broken_code` | A3 | 1 | 1 passed |
| `test_site_answers.py` | `test_self_check_requirements_real_specification` | A3 | 1 | 1 passed |
| `test_site_answers.py` | `test_plain_keeps_inline_code_verbatim` | A3 | 1 | 1 passed |
| `test_site_answers.py` | `test_derived_checklists_keep_whole_sentences` | A3 | 3 | 3 passed |
| `test_site_answers.py` | `test_single_token_numeric_expected_output_is_flagged` | A3 | 1 | 1 passed |
| `test_site_answers.py` | `test_real_sample_after_prose` | A3 | 1 | 1 passed |
| `test_site_answer_model.py` | `test_real_item_title_must_equal_exported_heading` | A3 | 1 | 1 passed |
| `ci-local.sh`, step 1 | the registry script, and the check of an AI book's group | A2 | 1 | 1 passed |

28 cases, 28 passed. Every input satisfies its consumer.

Not among them, because their input comes in a later phase:
- B: `test_lesson_opener_real`, `test_lesson_deterministic_across_hashseed`, `test_turtle_flag_from_assets_real`, `test_odd_turtle_answer_md_renders`.
- C: the other functions of `test_site_answer_model.py` that read a real bundle, apart from `test_real_acsl_verify_cell_in_starter_fails`.

Without an input from this plan:
- `test_real_acsl_verify_cell_in_starter_fails`, `test_labs.py` and `test_usaco_bronze_tooling.py` need nothing new (see "Before the gate").
- `test_ci_aio.py`, `test_aio_cases_fixture.py`, `test_site_schema.py` and the newer registry tests: see "What this plan settles".
- `test_runner_programs.py` needs the group `aio`, and no book.

**Checks.**
- `ruff`: clean. `test_demo_books.py`: 26 passed in 11 s, also in a shallow clone after `uv sync`, without the six book folders and with a `books.yaml` of one other id.
- No test id of 8,269 is lost, and 27 are new. The four old builders are the same bytes.
- The items root exports without FAIL and WARN. So does `add_items` on `build_answer_model_root`, tried by hand; the test of all adders together comes with phase C.
- Not run: `ci-local.sh`, which comes once after phase C, and the full test suite.

### Phases B and C

Shipped: `demo_lessons.py` (`add_lessons`), `demo_turtle.py` (`add_turtle`), `demo_leaks.py` (`add_contest`, `add_hidden_code`).
`add_lessons` and `add_turtle` take the book folder, as `add_items` does; the two of `demo_leaks.py` take the root.
`test_demo_books.py` has 61 cases now. Its export tests run over seven roots: each adder by itself, and all five in two orders.
So phase A's two export tests of the items root are cases of these.

**The real calls,** made as in phase A, each on the root of its own adder and again on the root with all adders:

| Consumer | Function | Input | Cases | Own root | Root of all |
|---|---|---|---|---|---|
| `test_site_lesson.py` | `test_lesson_opener_real` | B1 | 2 | 2 passed | 2 passed |
| `test_site_lesson.py` | `test_lesson_deterministic_across_hashseed` | B1 | 1 | 1 passed | 1 passed |
| `test_site_answers.py` | `test_turtle_flag_from_assets_real` | B2 | 1 | 1 passed | 1 passed |
| `test_site_consumer.py` | `test_odd_turtle_answer_md_renders` | B2 | 1 | 1 passed | 1 passed |
| `test_site_answer_model.py` | `test_real_hidden_canonical_in_uncounted_field_fails` | C1 | 4 | 4 passed | 4 passed |
| `test_site_answer_model.py` | `test_real_acsl_injected_quick_reference_answer_fails` | C1 | 1 | 1 passed | 1 passed |
| `test_site_answer_model.py` | `test_real_acsl_injected_5e_fails` | C1 | 2 | 2 passed | 2 passed |
| `test_site_answer_model.py` | `test_real_visible_hidden_code_is_counted_not_dropped` | C2 | 1 | 1 passed | 1 passed |
| `test_site_answer_model.py` | `test_real_hidden_code_counts_occurrences_in_one_field` | C2 | 1 | 1 passed | 1 passed |
| `test_site_answer_model.py` | `test_real_hidden_code_extra_copy_in_the_same_field_fails` | C2 | 1 | 1 passed | 1 passed |
| `test_site_answer_model.py` | `test_real_hidden_code_extra_copy_in_one_copied_file_fails` | C2 | 1 | 1 passed | 1 passed |

16 cases on two roots, 32 passed, none skipped. Every input satisfies its consumer.

**The silent loss of C1** is smaller than the plan says.
With the ladder `[3, 5]` the export gives no error and has no `acsl_divisions`, but the items keep their divisions.
`site-check` then names each of these items ("is not on the season ladder"), and does not name the season as the cause.

**Checks.**
- `test_demo_books.py`: 61 passed in 49 s; most of it is the fourteen exports, each in a process of its own.
- The same 61 pass in a shallow clone after `uv sync`, in which the removal of the six book folders and a `books.yaml` of one other id are committed.
- No test id is lost: 8,269 before this plan, 8,331 now. The four old builders are the same bytes.
- Not run: `ci-local.sh --all-books`, which is still to come, and the full test suite.
