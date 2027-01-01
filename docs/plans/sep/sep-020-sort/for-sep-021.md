# For sep-021: what stays in `tests/` and still needs something real

Made from three things: the table of sep-020, a run of `pytest tests --ignore tests/books` without the six book folders, and a run that also has a small `books.yaml` with other ids.
In the two runs, only functions of this list fail or skip for want of a book.
"Demo" is the demo books of the py4aio session; the numbers are those of section 7 of `python.md`.

| Run (dev dependencies only) | Cases | Passed | Failed | Errors | Skipped |
|---|---|---|---|---|---|
| without the six folders, real `books.yaml` | 4,299 | 4,253 | 38 | 7 | 1 |
| the same, a `books.yaml` with two py4kids books `first-py` and `second-py`, whose folders are empty | 4,299 | 4,251 | 40 | 7 | 1 |

All 4,299 cases of `tests/` without `tests/books/` are collected in both runs, as in the full tree.
The second run fails the four functions of `test_books.py` below as well; `test_a_failing_mirror_check_ends_the_gate_before_step_2` passes in it, because both registered folders exist.

## Needs a real book folder

| File | Function | Needs today | For sep-021 |
|---|---|---|---|
| test_site_answer_model.py | `test_real_hidden_canonical_in_uncounted_field_fails` | bundles of python-projects and acsl (fixtures `real`, `real_site_bundle`) | demo with a turtle figure, a tagged lesson cell, item divisions, `settings.acsl_divisions` (3, 5) |
| | `test_real_acsl_injected_quick_reference_answer_fails` | acsl bundle | a hidden answer that the quick reference shows too (6) |
| | `test_real_acsl_injected_5e_fails` | acsl bundle | an even `5E` with its sentence (6) |
| | `test_real_visible_hidden_code_is_counted_not_dropped`, `test_real_hidden_code_counts_occurrences_in_one_field`, `test_real_hidden_code_extra_copy_in_the_same_field_fails`, `test_real_hidden_code_extra_copy_in_one_copied_file_fails` | python-concepts bundle | a checkpoint function repeated in a lesson and twice in an odd answer, one shipped .py file (7) |
| | `test_real_acsl_verify_cell_in_starter_fails` | acsl bundle | a verify cell; may repeat a demo test, not dropped |
| | `test_real_item_title_must_equal_exported_heading` | python-concepts bundle | a one-token expected output in its own statement (6) |
| test_site_answers.py | `test_self_check_requirements_real_broken_code`, `test_self_check_requirements_real_specification`, `test_plain_keeps_inline_code_verbatim`, `test_derived_checklists_keep_whole_sentences` | items of python-projects and python-concepts | self-check statements (8) |
| | `test_turtle_flag_from_assets_real` | python-concepts unit 06, python-projects unit 03 | turtle code only in assets (4) |
| | `test_single_token_numeric_expected_output_is_flagged` | u02e043, checkpoint-01 question 4 | an item that prints 18, a question that prints words (6) |
| | `test_real_sample_after_prose` | acsl unit 15, exercise 17 | a sample after prose, or a book test |
| test_site_cards.py | `test_predict_cards`, `test_keys_unique_across_kinds` | python-projects/curriculum/concepts.yaml | a concept registry for the fixture lesson (2) |
| test_site_classify.py | `test_expected_output_real_free_design_items_are_self_check`, `test_expected_output_real_fix_the_bug_item_stays`, `test_expected_output_real_worked_sample_item_stays`, `test_real_predict_with_comment_only_starter`, `test_real_predict_the_values_statement`, `test_predict_which_message_prints_real` | statements of python-projects and python-concepts | demo items (9) |
| test_site_consumer.py | `test_odd_turtle_answer_md_renders` | python-concepts bundle | an odd exercise with a turtle solution (4) |
| test_site_lesson.py | `test_blocks_types_and_keys`, `test_fixture_blocks_validate`, `test_unknown_route_fails`, `test_concept_override_unregistered_fails`, `test_cell_concepts` | python-projects/curriculum/concepts.yaml | a concept registry for the fixture lesson (2) |
| | `test_lesson_opener_real` | lessons of python-concepts unit 01 and acsl unit 12 | two demo lessons, a hook with a heading and one without (3) |
| | `test_lesson_deterministic_across_hashseed` | python-concepts unit-12-files | a demo lesson that writes a file |
| test_labs.py | `test_a_book_without_labs_passes` | python-projects | any demo book |
| test_usaco_bronze_tooling.py | `test_dependent_checks_do_not_change_python_projects_output_in_process` | python-projects | any second root |
| test_ci_aio.py | `test_a_failing_mirror_check_ends_the_gate_before_step_2` | books.yaml and the six folders, for step 1 of ci-local | not touched: the py4aio session decides (sep-003 or step 9) |
| test_aio_cases_fixture.py | `test_the_fixture_of_cased_items_is_current` | aio-ml and aio-dl; also needs the aio group (numpy), and fails without it in a full tree too | not touched: the py4aio session decides |

## Needs the aio dependency group, no book

| File | Function | Without it |
|---|---|---|
| test_runner_programs.py | `test_a_worker_keeps_what_a_late_import_adds_and_nothing_else` | skips (no sklearn), in a full tree too |

## Needs the real `books.yaml`

| File | Function | Needs today | For sep-021 |
|---|---|---|---|
| test_books.py | `test_aio_books_are_not_py4kids_concept_owners_or_publications`, `test_py4kids_build_book_refuses_an_aio_publication_book_before_rendering` | the ids python-projects, aio-ml, aio-dl | a demo registry with two py4kids and two aio books (1) |
| | `test_registry_documents_every_flag`, `test_dependency_group_is_a_string_not_a_flag` (its last line) | the header of `books.yaml` | a place for the header in the base |
| test_site_schema.py | `test_entry_ids_accept_aio_and_py4kids` | 27 folder names of the AI books | not touched: the py4aio session decides |

## A rule whose only tests are in `tests/books/` now

| Function | Would be shared with |
|---|---|
| `test_py4kids_bundles_emit_no_aio_fields` | a demo bundle (3); else the base loses the rule |
| the first half of `test_keys_unique_across_kinds` is shared, the loop over items and glossary is not | a demo book |

The fixtures `real` in `test_site_answer_model.py` and `real_site_bundle` in `tests/conftest.py` move to `tests/books/` when no test here uses them.
