# sep-020: the sort of the Python tests

Read from the code at the branch of wt-sep20, from sep20-nobooks.xml and from withbooks-collect.txt. No test was run, so no proposed replacement has been tried.

- **Shared**: passes without books once the file no longer reads a book at import.
- **Book**: says something about a real book; moves to tests/books/.
- **Borrowed input**: tests shared code and stays, with the input named in the table ("old -> new").

Functions / cases (cases are counted in the full tree):

| | Shared | Book | Borrowed input |
|---|---|---|---|
| the 26 files where nothing passes | 110 / 1125 | 398 / 3219 | 43 / 200 |
| the 36 files where some pass: functions with a failure | 1 / 1 | 71 / 197 | 82 / 133 |
| **all functions that do not pass** | 111 / 1126 | 469 / 3416 | 125 / 333 |
| functions that pass today and still need a decision (table 3) | 2 / 2 | 18 / 26 | 7 / 7 |

Every passing function that is in no table is Shared. 32 functions are marked UNSURE.

Sweeps over the real books are sorted as Book. Where the table names a demo twin or the contract suite, the same check can also run on a demo book.

## 1. The 26 files where nothing passes

| File | Function | Cases | Kind | Reason | Input needed | Unsure |
|---|---|---|---|---|---|---|
| test_acsl_eval_asm.py | all (22) | 49 | Book | every test calls the ACSL verifier unit-15 asm_eval (assets/verify), which is book content; the file SKIPS silently without it | - |  |
| test_acsl_eval_bool.py | all (31) | 75 | Book | every test calls the ACSL verifier unit-08 bool_eval (assets/verify), which is book content; the file SKIPS silently without it | - |  |
| test_acsl_eval_bsf.py | all (6) | 36 | Book | every test calls the ACSL verifier unit-05 bsf_eval (assets/verify), which is book content; the file SKIPS silently without it | - |  |
| test_acsl_eval_circuit.py | all (18) | 41 | Book | every test calls the ACSL verifier unit-13 circuit_eval and unit-08 bool_eval (assets/verify), which is book content; the file SKIPS silently without it | - |  |
| test_acsl_eval_ds.py | all (28) | 29 | Book | every test calls the ACSL verifier unit-09 ds_eval (assets/verify), which is book content; the file SKIPS silently without it | - |  |
| test_acsl_eval_fsa.py | all (20) | 93 | Book | every test calls the ACSL verifier unit-11 fsa_eval (assets/verify), which is book content; the file SKIPS silently without it | - |  |
| test_acsl_eval_graph.py | all (46) | 62 | Book | every test calls the ACSL verifier unit-12 graph_eval (assets/verify), which is book content; the file SKIPS silently without it | - |  |
| test_acsl_eval_lisp.py | all (16) | 88 | Book | every test calls the ACSL verifier unit-07 lisp_eval (assets/verify), which is book content; the file SKIPS silently without it | - |  |
| test_acsl_eval_pip.py | all (7) | 23 | Book | every test calls the ACSL verifier unit-04 pip_eval (assets/verify), which is book content; the file SKIPS silently without it | - |  |
| test_aio_cases_fixture.py | all (1) | 1 | Book | says that site/test/fixtures/aio-cases is current with the real aio-ml (F1-p01, p03, p13, p20, C1-p10, C4-p16); make_aio_cases.py copies both aio books | - | UNSURE: AI book: py4aio session decides. To be shared, the fixture has to be remade from a demo aio book (see the feature list), and its site tests read the result |
| test_case_norm.py | `test_split_given_simple`<br>`test_split_given_several_names_with_comments_and_multiline_literals`<br>`test_split_given_without_names_keeps_the_source`<br>`test_split_given_rejects`<br>`test_replace_given_sets_the_case_values_and_keeps_the_rest`<br>`test_replace_given_keeps_accumulators_and_line_numbers`<br>`test_replace_given_rejects`<br>`test_replace_given_rejects_order_shared_lines_and_bad_solutions`<br>`test_replace_given_round_trips_literal_values`<br>`test_strip_top_level_asserts_exact_spans`<br>`test_strip_top_level_asserts_removes_the_sample_check_wherever_it_sits`<br>`test_definitions_only`<br>`test_canonical_values`<br>`test_canonical_mixed_type_keys_never_raise_and_ignore_insertion_order`<br>`test_canonical_self_reference`<br>`test_canonical_default_repr_raises`<br>`test_input_override_reads_lines_without_a_prompt_then_eof`<br>`test_input_override_rejects_non_lines`<br>`test_turtle_binding_reads_the_recorder_and_reset_clears_it`<br>`test_turtle_binding_defaults_to_the_sibling_fake_turtle`<br>`test_case_seed_and_prelude`<br>`test_redefines`<br>`test_redefines_reports_in_declared_order`<br>`test_globals_read`<br>`test_globals_read_rejects_statements`<br>`test_globals_bound`<br>`test_frame_observation_format`<br>`test_observed_none_differs_from_no_observation`<br>`test_frame_observation_has_no_collisions_through_stdout`<br>`test_frame_observation_rejects_inconsistent_arguments` | 98 | Shared | literals only; lost today because UNIT_03_NUMBERS reads the book at import | - |  |
| test_case_norm.py | `test_the_five_unparsable_debug_starters_split` | 5 | Borrowed input | tests case_norm.split_given on starters that do not parse; the texts come from python-concepts | units 01 (ex 6, 20), 03 (ex 6), 04 (ex 22, 23) exercises.ipynb -> the five starter texts as literals | UNSURE: could stay with the book: its docstring speaks of the real starters |
| test_case_norm.py | `test_unit_03_has_21_single_cell_solutions`<br>`test_unit_03_solution_through_replace_given_and_strip` | 22 | Book | a sweep over all 21 solutions of python-concepts unit 03; takes UNIT_03_NUMBERS (module level, the collection error), _starter, _solution, _leading_givens along | - |  |
| test_publication_polish.py | `test_check_lines_preserve_order_blank_lines_and_nested_asserts`<br>`test_student_answer_sources_are_odd_unit_only`<br>`test_real_version_keeps_student_wording_and_drops_no_real_panel`<br>`test_panels_and_directives`<br>`test_answer_labels_and_asset_number_boundary`<br>`test_student_phrase_and_panel_audits`<br>`test_leak_guard_catches_whole_and_embedded_but_not_shared_idioms`<br>`test_glossary_index_parser_and_prose_boundary`<br>`test_index_audit_rejects_glossary_only_case_duplicates_and_prose_keyword`<br>`test_cross_references_match_unit_and_exercise`<br>`test_audit_sentinels_for_index_labels_and_answer_coverage`<br>`test_challenge_heading_audit_accepts_explicit_exercise_label`<br>`test_lesson_panel_source_positions`<br>`test_check_lines_state_the_value_and_never_say_is_true`<br>`test_student_real_version_keeps_its_full_stop`<br>`test_glossary_units_take_the_first_unit_of_a_range`<br>`test_index_waits_for_the_teaching_unit`<br>`test_index_headword_can_be_suppressed_and_hyphenated_words_do_not_match` | 18 | Shared | synthetic; lost today because NAMES reads publication.yaml at import | - |  |
| test_publication_polish.py | `test_real_problem_11_check_precedes_output_file_read`<br>`test_real_u06_exercise_one_asset_does_not_include_exercise_ten`<br>`test_python_concepts_glossary_keys_are_precise_and_every_term_has_a_unit`<br>`test_python_concepts_python_names_wait_for_their_teaching_unit` | 4 | Book | python-concepts project-01 / unit-06 assets / glossary and lessons; the first two rules have synthetic twins (test_answer_labels_and_asset_number_boundary) | - |  |
| test_publication_polish.py | `test_index_aliases_share_one_entry_and_restricted_names_use_code_only`<br>`test_index_code_keys_match_real_code_only_and_case_sensitively`<br>`test_python_name_units_prefer_glossary_keys_then_first_lesson_use`<br>`test_python_name_mentioned_before_it_is_taught_is_not_indexed` | 4 | Borrowed input | use only NAMES | index_names of python-concepts/publication.yaml -> a literal set of the 12 names (print input range len str int float append split open sorted sum) |  |
| test_python_projects_curriculum.py | all (9) | 9 | Book | nine checks on the real python-projects curriculum | - |  |
| test_python_projects_units.py | all (8) | 71 | Book | eight checks per real python-projects unit; the file SKIPS silently without units | - |  |
| test_variants_acsl.py | all (6) | 8 | Book | ACSL generators, variants.yaml and shipped answers against a second method; the few functions that test only the second method belong with it | - |  |
| test_variants_acsl_assembly.py | all (25) | 195 | Book | ACSL generators, variants.yaml and shipped answers against a second method; the few functions that test only the second method belong with it | - |  |
| test_variants_acsl_lisp.py | all (22) | 272 | Book | ACSL generators, variants.yaml and shipped answers against a second method; the few functions that test only the second method belong with it | - |  |
| test_variants_acsl_logic.py | all (24) | 365 | Book | ACSL generators, variants.yaml and shipped answers against a second method; the few functions that test only the second method belong with it | - |  |
| test_variants_acsl_recursion.py | all (26) | 198 | Book | ACSL generators, variants.yaml and shipped answers against a second method; the few functions that test only the second method belong with it | - |  |
| test_variants_acsl_units.py | all (21) | 363 | Book | ACSL generators, variants.yaml and shipped answers against a second method; the few functions that test only the second method belong with it | - |  |
| test_variants_acsl_wdtpd.py | all (25) | 819 | Book | ACSL generators, variants.yaml and shipped answers against a second method; the few functions that test only the second method belong with it | - |  |
| test_variants_acsl_wdtpd_texts.py | all (20) | 380 | Book | ACSL generators, variants.yaml and shipped answers against a second method; the few functions that test only the second method belong with it | - |  |
| test_variants_netlists.py | `test_every_registered_fence_of_unit_13_is_a_netlist` | 1 | Book | all fences of ACSL unit 13 | - |  |
| test_variants_netlists.py | `test_each_fault_of_a_netlist_is_named`<br>`test_the_wiring_faults_are_all_named`<br>`test_the_gates_and_the_names_stay` | 28 | Shared | grammar on literals; lost today because LEXICON is loaded at import | - |  |
| test_variants_netlists.py | `test_the_wiring_varies_and_nothing_else`<br>`test_one_slot_may_be_both_inputs_of_a_gate`<br>`test_a_netlist_fence_is_checked_before_any_draw`<br>`test_a_netlist_fence_is_checked_again_with_its_values`<br>`test_swapped_gate_inputs_are_one_circuit`<br>`test_a_swap_of_the_authored_circuit_is_a_duplicate` | 28 | Borrowed input | needs only LEXICON | acsl/variants/lexicon.yaml and the folder names under acsl/units -> a copy of lexicon.yaml at tests/fixtures/variants/, loaded with its own unit names |  |
| test_variants_netlists.py | `test_a_gate_name_is_an_operator_of_the_unit` | 1 | Borrowed input | the slot rule is shared; that unit 13 lists the gate names is a fact of the book | acsl/variants/lexicon.yaml and the folder names under acsl/units -> a copy of lexicon.yaml at tests/fixtures/variants/, loaded with its own unit names | UNSURE: keep a one-line check of the real lexicon with the book |
| test_variants_operators.py | `test_a_boolean_expression`<br>`test_no_boolean_expression`<br>`test_a_value_may_not_complete_a_keyword_outside_the_slots` | 32 | Shared | literals; lost today because LEXICON is loaded at import | - |  |
| test_variants_operators.py | `test_every_expression_registered_in_unit_08_parses` | 1 | Book | all 24 short answers of ACSL unit 08 | - |  |
| test_variants_operators.py | `test_an_operator_slot_takes_every_listed_operator`<br>`test_the_other_operators_stay_in_their_places`<br>`test_an_operator_slot_outside_an_expression_fails`<br>`test_an_undeclared_slot_over_an_operator_fails`<br>`test_an_undeclared_slot_may_not_take_an_operator`<br>`test_an_operator_slot_takes_no_other_value`<br>`test_the_expression_is_checked_again_with_its_values`<br>`test_swapped_operands_are_one_question`<br>`test_a_swap_of_the_authored_question_is_a_duplicate`<br>`test_a_family_without_a_key_builds_as_before`<br>`test_a_key_is_a_string`<br>`test_a_drawn_key_is_a_string`<br>`test_a_key_is_never_asked_where_an_invariant_fails`<br>`test_a_key_that_raises_fails` | 35 | Borrowed input | needs only LEXICON | acsl/variants/lexicon.yaml and the folder names under acsl/units -> a copy of lexicon.yaml at tests/fixtures/variants/, loaded with its own unit names |  |
| test_variants_operators.py | `test_a_real_statement_with_every_operator_as_a_slot` | 1 | Borrowed input | tests the builder on one statement with seven operators | the statement of acsl unit-08 e-042 -> the same text as a literal; acsl/variants/lexicon.yaml and the folder names under acsl/units -> a copy of lexicon.yaml at tests/fixtures/variants/, loaded with its own unit names |  |
| test_variants_programs.py | `test_all_14_programs_of_unit_15_parse`<br>`test_all_10_definitions_of_unit_02_parse`<br>`test_the_definitions_of_the_lesson_parse`<br>`test_all_18_programs_of_unit_07_parse`<br>`test_the_programs_of_the_lesson_parse` | 5 | Book | sweeps over the programs of ACSL units 02, 07, 15 and their lessons | - |  |
| test_variants_programs.py | `test_each_fault_of_a_line_is_named`<br>`test_each_fault_between_lines_is_named`<br>`test_other_programs_of_the_language_parse`<br>`test_the_names_and_the_numbers_of_a_program`<br>`test_a_language_without_a_grammar_has_no_rules`<br>`test_everything_but_the_numbers_stays`<br>`test_other_definitions_of_the_notation_parse`<br>`test_each_fault_of_a_value_is_named`<br>`test_each_fault_of_a_condition_is_named`<br>`test_a_line_of_another_form_is_named`<br>`test_each_fault_between_definitions_is_named`<br>`test_the_names_and_the_numbers_of_a_definition`<br>`test_everything_but_the_numbers_of_a_definition_stays`<br>`test_other_programs_of_lisp_parse`<br>`test_each_fault_of_a_statement_is_named`<br>`test_each_fault_of_a_scope_is_named`<br>`test_the_names_and_the_literals_of_a_lisp_program`<br>`test_a_word_is_a_literal_only_without_a_meaning` | 283 | Shared | grammar on literals; lost today because LEXICON, LEXICON_02 and LEXICON_07 are loaded at import | - |  |
| test_variants_programs.py | `test_the_numbers_vary_and_nothing_else`<br>`test_a_program_fence_is_checked_before_any_draw`<br>`test_a_program_fence_is_checked_again_with_its_values`<br>`test_the_numbers_of_a_definition_vary_and_nothing_else`<br>`test_a_definition_is_checked_before_any_draw`<br>`test_a_definition_is_checked_again_with_its_values`<br>`test_a_value_brings_no_angle_bracket_into_the_prose`<br>`test_the_literals_of_a_lisp_program_vary_and_nothing_else`<br>`test_a_lisp_program_is_checked_before_any_draw`<br>`test_a_lisp_program_is_checked_again_with_its_values` | 94 | Borrowed input | goes through program()/definition()/lisp(), whose default lexicon is the book's (many cases override it with NO_LEXICON) | acsl/variants/lexicon.yaml and the folder names under acsl/units -> a copy of lexicon.yaml at tests/fixtures/variants/, loaded with its own unit names |  |
| test_variants_programs.py | `test_an_opcode_and_the_prose_sign_are_operators_of_the_unit`<br>`test_the_words_and_signs_of_a_definition_are_operators_of_the_unit`<br>`test_the_functions_quotes_and_brackets_are_operators_of_the_unit` | 22 | Borrowed input | the slot rule is shared; which words a unit lists is a fact of the book | acsl/variants/lexicon.yaml and the folder names under acsl/units -> a copy of lexicon.yaml at tests/fixtures/variants/, loaded with its own unit names | UNSURE: keep a one-line check of the real lexicon with the book |
| test_variants_programs_wdtpd.py | `test_all_67_programs_parse_with_their_inputs`<br>`test_the_five_programs_of_unit_00_parse_with_their_inputs` | 2 | Book | sweeps over the programs of ACSL units 00, 02, 03, 06, 10, 14 | - |  |
| test_variants_programs_wdtpd.py | `test_the_names_and_the_numbers_of_pseudocode`<br>`test_other_lines_of_pseudocode_parse`<br>`test_each_fault_of_a_line_of_pseudocode_is_named`<br>`test_each_fault_between_lines_of_pseudocode_is_named`<br>`test_every_branch_of_a_last_if_may_end_with_output`<br>`test_the_names_and_the_numbers_of_python`<br>`test_texts_and_signed_numbers_of_python`<br>`test_each_fault_of_a_text_of_python_is_named`<br>`test_each_fault_of_a_block_with_texts_is_named`<br>`test_each_fault_of_a_line_of_python_is_named`<br>`test_each_fault_of_a_block_of_python_is_named`<br>`test_a_function_has_plain_parameters`<br>`test_each_fault_of_a_functions_body_is_named`<br>`test_each_fault_between_lines_of_python_is_named`<br>`test_an_item_of_the_split_input_has_two_places`<br>`test_a_pair_is_read_by_its_two_numbers_alone`<br>`test_no_block_takes_a_pair_whole`<br>`test_a_double_assignment_stands_outside_every_block`<br>`test_the_new_forms_of_unit_00_parse`<br>`test_a_name_with_a_new_value_is_the_split_input_no_more`<br>`test_the_program_decides_the_form_of_its_input`<br>`test_a_counted_loop_keeps_its_bounds_and_its_counter`<br>`test_what_a_loop_may_do`<br>`test_a_statement_shows_the_input_that_its_program_reads`<br>`test_a_program_without_input_may_say_so`<br>`test_a_try_it_shows_its_input_with_a_colon`<br>`test_the_array_above_the_program_varies`<br>`test_an_array_above_belongs_to_its_program`<br>`test_a_slot_of_the_array_is_a_whole_value`<br>`test_a_value_of_the_array_is_a_whole_number`<br>`test_what_no_slot_covers`<br>`test_a_value_is_one_literal_of_the_same_kind`<br>`test_a_word_and_a_signed_number_of_the_input_stay_whole`<br>`test_a_slot_is_one_whole_number_of_the_program_or_its_input`<br>`test_the_digits_of_a_name_are_no_number`<br>`test_a_program_and_its_input_are_checked_again_with_their_values`<br>`test_the_count_of_the_inputs_numbers_stays`<br>`test_the_count_of_the_inputs_lines_stays` | 666 | Shared | literals with NO_LEXICON; lost today because LEXICON is loaded at import | - |  |
| test_variants_programs_wdtpd.py | `test_the_numbers_of_a_program_and_its_input_vary`<br>`test_a_word_varies`<br>`test_a_keyword_in_a_text_stays` | 10 | Borrowed input | needs only LEXICON.for_unit(unit) | acsl/variants/lexicon.yaml and the folder names under acsl/units -> a copy of lexicon.yaml at tests/fixtures/variants/, loaded with its own unit names |  |
| test_variants_programs_wdtpd.py | `test_units_03_and_14_have_more_words_and_signs`<br>`test_the_words_and_signs_are_operators_of_the_unit` | 7 | Book | state what the real lexicon.yaml lists per unit | - |  |

## 2. The 36 files where some tests pass: every function that does not

| File | Function | Cases | Kind | Reason | Input needed | Unsure |
|---|---|---|---|---|---|---|
| test_acsl_heading_splits.py | `test_openers_are_whole_original_cells`<br>`test_join_reproduces_the_original_cell`<br>`test_the_opener_renders_whole_in_the_book_and_on_the_site` | 48 | Book | pins cells, hashes and retired keys of ACSL lessons; the two that pass today (split_counts, retired_keys) read only the test's own table and site/ids/acsl-retired.yaml | - |  |
| test_acsl_short_answer_concepts.py | `test_overrides_are_authored_and_honoured` | 6 | Book | pins authored concepts of ACSL short answers; override_count reads the test's own table; acsl_pseudocode_only_... passes VACUOUSLY | - |  |
| test_acsl_tooling.py | `test_real_registry_peers_and_contest_books_close_separately`<br>`test_usaco_bronze_registry_does_not_allow_math_floor_or_sqrt` | 2 | Book | the real acsl and usaco-bronze registries and maps | - |  |
| test_acsl_tooling.py | `test_acsl_check_passes_a_valid_season`<br>`test_foundations_alone_needs_no_practice`<br>`test_manifest_accepts_acsl_block_only_on_acsl_books`<br>`test_manifest_still_rejects_other_unknown_keys_on_acsl_books`<br>`test_acsl_block_mutations_fail`<br>`test_missing_acsl_block_fails`<br>`test_division_tag_mutations_fail`<br>`test_question_tag_bounded_by_the_checkpoint_divisions`<br>`test_practice_checkpoint_closing_with_one_programming_question_passes`<br>`test_practice_checkpoint_programming_question_mutations_fail`<br>`test_out_of_season_order_fails`<br>`test_contest_before_foundations_fails`<br>`test_shipped_contest_unit_without_practice_fails`<br>`test_practice_before_its_last_unit_fails`<br>`test_practice_without_units_and_duplicate_practice_fail`<br>`test_season_file_is_required_and_practice_reserved`<br>`test_unit_divisions_must_take_the_category`<br>`test_unit_divisions_within_the_category_pass`<br>`test_season_units_schema_mutations_fail`<br>`test_short_answer_item_needs_no_solver`<br>`test_omitted_programming_solver_fails`<br>`test_acsl_short_answer_only_checkpoint_cannot_escape_solver_rule`<br>`test_short_answer_tag_on_a_solver_item_is_reported`<br>`test_untagged_short_answer_item_needs_a_solver`<br>`test_short_answer_static_mutations_fail`<br>`test_short_answer_rule_applies_to_checkpoint_questions`<br>`test_nested_verify_assert_does_not_count`<br>`test_exec_solutions_runs_verify_cells_and_skips_display_cells`<br>`test_changing_only_the_computation_fails_at_execution`<br>`test_a_wrong_answer_fails`<br>`test_exec_solutions_skips_display_only_notebooks`<br>`test_structure_check_skips_solve_asserts_for_acsl_entries`<br>`test_source_policy_skips_verify_cells`<br>`test_concept_scan_skips_verify_cells`<br>`test_wrong_line_layout_fails_in_acsl`<br>`test_wrong_line_layout_passes_token_judge`<br>`test_acsl_checkpoint_allows_six_to_ten_questions`<br>`test_acsl_checkpoint_question_count_bounds`<br>`test_nine_or_ten_questions_fail_outside_acsl`<br>`test_eight_questions_still_pass_outside_acsl`<br>`test_acsl_numbering_gaps_fail_at_nine_and_ten`<br>`test_judge_check_ignores_assets_verify`<br>`test_asset_reference_pass_compiles_assets_verify`<br>`test_source_policy_scans_assets_but_not_assets_verify`<br>`test_concept_scan_scans_assets_but_not_assets_verify` | 88 | Borrowed input | builds its book in tmp_path; only the season is real | acsl/curriculum/season.yaml -> tests/fixtures/season.yaml: the four contests and the divisions of Computer Number Systems, Recursive Functions, LISP, WDTPD – Arrays, Assembly Language, Graph Theory |  |
| test_book_ids.py | `test_live_file_set_covers_every_scope` | 1 | Book | every registered book has live files; the first lines (books.yaml, ci-local.sh, tools/publish.py, tests/test_books.py, historical prefixes) are about the shared tree | - | UNSURE: mixed: split into two functions, and the path tests/test_books.py changes if that file moves |
| test_books.py | `test_acsl_is_covered_by_the_id_guards`<br>`test_acsl_season_map_records_source_and_contests`<br>`test_book_roots_have_required_layout`<br>`test_site_config_real_books`<br>`test_real_slide_allow_lists`<br>`test_slide_tags_only_on_lesson_cells` | 6 | Book | facts of the real registry, season.yaml, folders, site.yaml files and lesson tags | - |  |
| test_books.py | `test_ci_local_step1_accepts_the_real_registry` | 1 | Book | the real books.yaml and its folders; the synthetic twins (step1_accepts_valid_models ...) stay | - |  |
| test_ci_aio.py | `test_a_failing_mirror_check_ends_the_gate_before_step_2` | 2 | Borrowed input | runs the real ci-local.sh, whose step 1 wants the folder of every registered book | books.yaml and the six book folders -> a copy of the script in a temporary tree with one py4kids and one aio demo book (the script does cd to its own parent) | UNSURE: if the mirror check goes away with the full separation, so does this test |
| test_concept_scan.py | `test_real_book_has_no_used_but_unlisted_concepts` | 1 | Book | concept-scan of the real python-projects | - |  |
| test_concept_scan.py | `test_real_usaco_bronze_profile_remove_never_emits_list_append` | 1 | Borrowed input | tests detect() with a registry that has set-ops and no string-methods | usaco-bronze/curriculum/concepts.yaml -> a short concept list with set-ops, without string-methods | UNSURE: the docstring is about the real catalog |
| test_judge_policy.py | `test_source_policy_full_current_usaco_bronze_clean` | 1 | Book | source policy of the real usaco-bronze | - |  |
| test_labs.py | `test_a_book_without_labs_passes` | 1 | Borrowed input | any book without the labs flag will do | python-projects (units and manifests) -> the demo book |  |
| test_patterns.py | `test_real_book_pattern_checks_pass_on_real_book` | 1 | Book | patterns of the real python-projects | - |  |
| test_publication_editions.py | `test_real_how_to_use_filters_for_every_edition`<br>`test_real_unit1_exercise20_broken_program_stays_in_print` | 2 | Book | python-concepts how-to-use.md and unit-01 exercise 20; the filter rules have synthetic tests beside them | - |  |
| test_publication_every_book.py | `test_python_concepts_config_holds_the_moved_constants` | 1 | Book | values of python-concepts/publication.yaml; the last six lines (publish and publish_audit hold no such constants) are shared | - | UNSURE: mixed: split off the last six lines |
| test_publication_plan099.py | `test_python_concepts_unit_08_pins_its_current_head` | 1 | Book | two real publication.yaml files | - |  |
| test_publication_regression.py | `test_output_matches_the_baseline` | 6 | Book | the real editions against tests/data/*-publish-baseline.json and *-allowed-diffs.yaml; the 11 cases that pass test this file's own helpers and the committed baselines | tests/data: the six publish files move along |  |
| test_runner_programs.py | `test_a_worker_keeps_what_a_late_import_adds_and_nothing_else` | 1 | Shared | skipped only for want of sklearn in the clone; no book | - |  |
| test_site_answer_model.py | `test_every_real_string_field_is_counted_or_tied`<br>`test_real_books_have_no_answer_model_fail` | 8 | Book | sweep over the real bundles; demo twins exist (every_demo_string_field..., clean_demo_bundle_passes) | - |  |
| test_site_answer_model.py | `test_real_hidden_canonical_in_uncounted_field_fails` | 4 | Borrowed input | "uncounted fields the demo bundle lacks" | bundles of python-projects and acsl -> demo with a turtle figure and a tagged lesson cell, and an acsl-flag book with item divisions and settings.acsl_divisions |  |
| test_site_answer_model.py | `test_real_acsl_variants_are_audited` | 1 | Book | counts of the real bundle (148 cards, 246 items); the planted answer could be tested on variants_book.py as well | - |  |
| test_site_answer_model.py | `test_real_acsl_injected_quick_reference_answer_fails` | 1 | Borrowed input | a hidden answer that the quick reference also shows | acsl bundle (unit-08 e-012, `A + ~B`) -> demo: an even short answer whose text is in back-matter/quick-reference.md |  |
| test_site_answer_model.py | `test_real_acsl_injected_5e_fails` | 2 | Borrowed input | a planted short hidden answer, alone and inside the solution's own sentence | acsl bundle (unit-01 e-046) -> demo: an even short answer `5E` with the prose "So the answer is 5E." | UNSURE: close to the demo test short_answer_bearing_prose_fails (159) |
| test_site_answer_model.py | `test_real_visible_hidden_code_is_counted_not_dropped`<br>`test_real_hidden_code_counts_occurrences_in_one_field`<br>`test_real_hidden_code_extra_copy_in_the_same_field_fails`<br>`test_real_hidden_code_extra_copy_in_one_copied_file_fails` | 4 | Borrowed input | hidden solution code that the book also shows: three occurrences in the sources | python-concepts bundle (checkpoint-03 Q3 `sum_to_n`) -> demo: a checkpoint solution function repeated in a lesson code block and twice in an odd exercise's released answer, plus one shipped .py file |  |
| test_site_answer_model.py | `test_real_acsl_verify_cell_in_starter_fails` | 1 | Borrowed input | a planted verify cell | acsl bundle (unit-08) -> demo unit-03-leaks | UNSURE: same rule as the demo test even_verify_cell_in_starter_fails: may be a duplicate |
| test_site_answer_model.py | `test_real_item_title_must_equal_exported_heading` | 1 | Borrowed input | title equal to a hidden canonical that the statement shows | python-concepts bundle (u02e043, `18`) -> demo: an expected-output item whose one-token answer stands in its statement |  |
| test_site_answers.py | `test_odd_answer_equals_appendix` | 4 | Book | sweep over four real books; the same function fits the contract suite on the demo book | - |  |
| test_site_answers.py | `test_real_sample_after_prose` | 1 | Book | pins ACSL unit 15 exercise 17 and its 11 cases; demo exercise 1 has its sample after prose too | - | UNSURE: could be borrowed: demo unit-05-stdin |
| test_site_answers.py | `test_self_check_requirements_real_broken_code`<br>`test_self_check_requirements_real_specification`<br>`test_plain_keeps_inline_code_verbatim`<br>`test_derived_checklists_keep_whole_sentences` | 6 | Borrowed input | tests the derived checklist on real sentences | python-projects units 02 (ex 4), 06 (ex 4), 09 (two items), checkpoint-01 (q 5) and python-concepts unit 01 (u01e15a) -> demo self-check statements: several prose sentences, a **Specification:** paragraph, a code span with double spaces, sentences around inline code |  |
| test_site_answers.py | `test_turtle_flag_from_assets_real` | 1 | Borrowed input | turtle code only in assets/*.py | python-concepts unit 06 and python-projects unit 03 -> demo unit with turtle starters and solutions in assets, and two items without a turtle |  |
| test_site_answers.py | `test_single_token_numeric_expected_output_is_flagged` | 1 | Borrowed input | one-token numeric answer gets a note, another question does not | python-concepts u02e043 and python-projects checkpoint-01 q 4 -> demo: an expected-output item that prints 18, and a question that prints words |  |
| test_site_bundle.py | `test_site_check_real_books` | 4 | Book | site-check of four real books | - |  |
| test_site_cards.py | `test_predict_cards` | 1 | Borrowed input | fixture lesson with the real registry | python-projects/curriculum/concepts.yaml (the fixture lesson itself is in tests/fixtures/site) -> demo registry |  |
| test_site_cards.py | `test_glossary_records_real_books`<br>`test_concept_cards_real_books` | 8 | Book | sweep over four real glossaries; synthetic twins exist | - |  |
| test_site_cards.py | `test_keys_unique_across_kinds` | 1 | Book | the first lines need only the fixture lesson; the loop runs over every real site book | - | UNSURE: mixed: split; the first part is borrowed (python-projects/curriculum/concepts.yaml (the fixture lesson itself is in tests/fixtures/site) -> demo registry), the loop also fits the contract suite |
| test_site_classify.py | `test_expected_output_real_free_design_items_are_self_check`<br>`test_expected_output_real_fix_the_bug_item_stays`<br>`test_expected_output_real_worked_sample_item_stays`<br>`test_real_predict_with_comment_only_starter`<br>`test_real_predict_the_values_statement`<br>`test_predict_which_message_prints_real` | 6 | Borrowed input | regressions of propose_kind on real statements | python-projects unit-01 (two items), unit-02 (dice), checkpoint-01 q 4; python-concepts u01 (two items), u02e058 -> demo items: free-design output, random dice, fix-the-bug (output in the starter only), **Expected output:** sample, predict with a comment-only starter, bare expressions, "Which one message prints" | UNSURE: each pins a real item: whether the book keeps a copy of the claim is open |
| test_site_confirmed.py | `test_every_item_has_exactly_one_check_tag`<br>`test_every_site_book_is_confirmed`<br>`test_tag_count_catches_missing_and_double_tags`<br>`test_classification_catches_proposed`<br>`test_single_token_expected_output_is_in_statement_body`<br>`test_single_token_ignores_the_heading_line`<br>`test_multi_token_answers_have_authored_hint`<br>`test_answer_format_catches_missing_and_empty_hint`<br>`test_phase_log_has_one_line_per_item`<br>`test_phase_log_catches_missing_duplicate_and_unknown_lines`<br>`test_checked_solutions_have_no_hidden_file_setup`<br>`test_checked_solutions_run_with_tracked_files_only`<br>`test_cross_item_dependent_items_are_self_check`<br>`test_kind_findings_catch_a_reverted_retag`<br>`test_review1_retags_are_self_check`<br>`test_review1_items_list_their_required_method`<br>`test_exact_whitespace_items_do_not_alias_a_tab` | 29 | Book | the confirmed checks of the four real books and docs/plans/102-logs; the detectors under test are defined in this file, so the whole file moves (site_books_are_the_four passes now from books.yaml; missing_file_finding needs no book) | - |  |
| test_site_confirmed.py | `test_hidden_setup_detector` | 1 | Book | detector of this file plus five real unit-09 items | - |  |
| test_site_consumer.py | `test_renders_every_real_entry`<br>`test_real_bundle_reads_only_declared_keys` | 8 | Book | sweep over four real bundles; demo twin exists for the second, the first fits the contract suite | - |  |
| test_site_consumer.py | `test_odd_turtle_answer_md_renders` | 1 | Borrowed input | renders a released turtle answer | python-concepts unit-06 bundle -> demo: an odd exercise with a turtle solution asset (test_site_timing already builds one) |  |
| test_site_consumer.py | `test_py4kids_bundles_emit_no_aio_fields` | 4 | Book | an exporter rule, checked on four real bundles | - | UNSURE: fits the contract suite; on the demo bundle alone it would be shared |
| test_site_entry_concepts.py | `test_real_contest_books_qualify_their_python_ids` | 2 | Book | counts 29 and 32 of the real manifests | - |  |
| test_site_items.py | `test_every_statement_cell_exported`<br>`test_real_items_validate` | 8 | Book | sweep over four real books; fixture twin exists for the second | - |  |
| test_site_items.py | `test_project_partition_real`<br>`test_real_statement_keeps_method_indentation` | 2 | Book | pins cells of two real projects and u13e066; the rules have synthetic tests | - |  |
| test_site_lesson.py | `test_blocks_types_and_keys`<br>`test_fixture_blocks_validate`<br>`test_unknown_route_fails`<br>`test_concept_override_unregistered_fails` | 4 | Borrowed input | fixture lesson with the real registry | python-projects/curriculum/concepts.yaml (the fixture lesson itself is in tests/fixtures/site) -> demo registry (needs print, variable) |  |
| test_site_lesson.py | `test_lesson_opener_real` | 2 | Borrowed input | opener equals render_chapter's | python-concepts unit-01 and acsl unit-12 lessons -> two demo lessons: a hook without a heading, a hook that opens with a heading |  |
| test_site_lesson.py | `test_cell_concepts` | 1 | Borrowed input | scanner profile of a registry | python-projects/curriculum/concepts.yaml (the fixture lesson itself is in tests/fixtures/site) -> demo registry (needs names with "for loops", "range", "printing") |  |
| test_site_lesson.py | `test_lesson_dirs_real`<br>`test_real_lessons_probed_validate` | 2 | Book | sweep over every real lesson | - |  |
| test_site_lesson.py | `test_lesson_deterministic_across_hashseed` | 1 | Borrowed input | two runs of a lesson that writes a file | python-concepts unit-12-files -> demo unit-01 lesson (writes scratch.txt, has a prelude cell) |  |
| test_site_schema.py | `test_entry_ids_accept_aio_and_py4kids` | 1 | Book | 27 real aio folder names | - | UNSURE: mixed: AIO_UNITS, the py4kids ids and the bad ids are literals and stay shared; only _real_aio_ids moves (AI books: py4aio session) |
| test_site_stdin_cases.py | `test_lines_mode_agrees_with_the_judge_on_every_fixture_and_its_near_misses` | 1 | Borrowed input | needs more than 100 output texts; 20 come from the fixture book | acsl/*/*/assets/*/*.out -> about 100 small .out texts, several with many tokens on a line, blank lines, empty output |  |
| test_site_stdin_cases.py | `test_python_concepts_case_hashes_and_cases_check_are_unchanged` | 1 | Book | python-concepts against tests/data/python-concepts-case-hashes.json (moves along) | - |  |
| test_site_timing.py | `test_real_timing_cache_matches_the_fixtures_items`<br>`test_real_books_without_fixtures_need_no_cache` | 4 | Book | the committed timing caches of the real books | - |  |
| test_teaching.py | `test_python_concepts_markers_pass` | 1 | Book | markers of the real python-concepts | - |  |
| test_tools.py | `test_real_book_passes_each_check` | 24 | Book | 24 checks on the real python-projects; 5 of them pass now without the book | - |  |
| test_turtle_real_programs.py | `test_python_concepts_21_rows` | 1 | Book | turtle programs of the real python-concepts | - |  |
| test_usaco_bronze_tooling.py | `test_dependent_checks_do_not_change_python_projects_output_in_process` | 1 | Borrowed input | checks on one root must not change those on another; any second root will do | python-projects curriculum and units -> the demo book, or a second copy of `base` |  |
| test_variants_confine.py | `test_a_verifier_cannot_be_imported` | 1 | Borrowed input | an importable module in the repository | acsl/units/unit-05-bit-string-flicking/assets/verify/bsf_eval.py -> any fixture folder in the repository with one module |  |
| test_variants_export.py | `test_two_acsl_exports_are_byte_identical` | 1 | Book | the real acsl; the twin two_exports_are_byte_identical uses variants_book.py | - |  |
| test_variants_markdown.py | `test_the_matrix_of_unit_12_varies_cell_by_cell` | 1 | Borrowed input | one statement with a matrix fence | acsl unit-12 e-026 -> the statement as a literal |  |
| test_variants_markdown.py | `test_every_statement_of_the_units_with_variants_is_supported`<br>`test_every_fence_of_unit_09_holds_commands_alone` | 2 | Book | sweeps over the ACSL statements | - |  |
| test_variants_spec.py | `test_every_acsl_unit_with_short_answers_is_complete`<br>`test_the_books_lexicon_has_entries_for_twelve_units` | 2 | Book | the real variants.yaml files and lexicon | - |  |

## 3. Functions that pass today and are not plainly shared

They pass because the clone kept books.yaml, site/ids, docs and tests/data, or because they find nothing to look at.

| File | Function | Cases | Kind | Reason | Input needed | Unsure |
|---|---|---|---|---|---|---|
| test_acsl_heading_splits.py | `test_split_counts`<br>`test_retired_keys_map_within_their_split_cell` | 2 | Book | pins cells, hashes and retired keys of ACSL lessons; the two that pass today (split_counts, retired_keys) read only the test's own table and site/ids/acsl-retired.yaml | - |  |
| test_acsl_short_answer_concepts.py | `test_override_count`<br>`test_acsl_pseudocode_only_where_the_student_reads_it` | 2 | Book | pins authored concepts of ACSL short answers; override_count reads the test's own table; acsl_pseudocode_only_... passes VACUOUSLY | - |  |
| test_acsl_tooling.py | `test_acsl_check_is_a_noop_for_other_books` | 1 | Borrowed input | passes now, from books.yaml flags alone | books.yaml -> the registry of _acsl_root (python-projects, usaco-bronze) |  |
| test_acsl_tooling.py | `test_real_usaco_bronze_solutions_have_no_live_cells` | 1 | Book | real usaco-bronze solutions; passes VACUOUSLY | - |  |
| test_book_ids.py | `test_no_old_book_ids_or_names_in_live_files` | 1 | Book | passes now, but then reads only tools/, tests/ and scripts/: a silently smaller scan | - | UNSURE: needed on both sides: the scan is about whatever tree it runs in |
| test_books.py | `test_registry_ids_order_and_dependencies`<br>`test_registry_ids_are_roots_and_unique`<br>`test_registry_titles_and_subtitles`<br>`test_registry_feature_flags_are_booleans`<br>`test_site_flag_books` | 5 | Book | passes now only because the clone keeps the real books.yaml | - |  |
| test_books.py | `test_dependency_group_is_a_string_not_a_flag`<br>`test_qualified_concept_ids_use_registry_owners`<br>`test_registry_content_model_and_aio_round`<br>`test_aio_books_are_not_py4kids_concept_owners_or_publications`<br>`test_py4kids_build_book_refuses_an_aio_publication_book_before_rendering` | 5 | Borrowed input | passes now only because the clone keeps the real books.yaml; the rule is shared, the ids are the books' | books.yaml -> a demo registry with two py4kids books and two aio books | UNSURE: mixed: the lists of real ids go with the books |
| test_books.py | `test_registry_documents_every_flag` | 1 | Shared | the flag documentation in books.yaml's header; passes now | books.yaml header | UNSURE: where the flag documentation lives after the split decides the place |
| test_publication_regression.py | `test_allowed_diff_reason_rule`<br>`test_baseline_covers_every_edition`<br>`test_normalisation_removes_only_data_file_panels_and_records` | 11 | Book | the real editions against tests/data/*-publish-baseline.json and *-allowed-diffs.yaml; the 11 cases that pass test this file's own helpers and the committed baselines | tests/data: the six publish files move along |  |
| test_retired_roots.py | `test_repository_list_names_the_moved_books` | 1 | Book | the repository's own list of moved books; passes now | - | UNSURE: depends on which repository keeps the list |
| test_site_confirmed.py | `test_site_books_are_the_four`<br>`test_missing_file_finding_from_a_real_sandbox_run` | 2 | Book | the confirmed checks of the four real books and docs/plans/102-logs; the detectors under test are defined in this file, so the whole file moves (site_books_are_the_four passes now from books.yaml; missing_file_finding needs no book) | - |  |
| test_site_stdin_cases.py | `test_python_concepts_has_no_short_answer_for_the_default_to_touch` | 1 | Book | real python-concepts exercises; passes VACUOUSLY | - |  |
| test_teaching.py | `test_ci_local_runs_teaching_check_for_flagged_books` | 1 | Shared | ci-local text; its last line reads the flag of python-concepts from books.yaml | books.yaml (last line) | UNSURE: drop or move the last line |
| test_tools.py | `test_ci_local_reads_books_from_registry` | 1 | Borrowed input | passes now from the real books.yaml | books.yaml -> demo registry | UNSURE: its point is that no REAL id stands in ci-local.sh |

## 4. Vacuous passes and silent skips

**In the 39 files that pass entirely: none found.** None of them globs, loops or parametrises over a real book folder; their registries are written in tmp_path. Checked by following every use of the repository root, every glob, every early return and every skip. Three things are weaker in a bare clone for other reasons:

- test_retired_roots.py:65 (`test_no_tracked_path_is_under_a_retired_root`) lists the tracked files: fewer files without books, but not none.
- test_runner_harness.py:96 checks the Pyodide lock only if runner/node_modules exists.
- test_compare_builds.py:396, test_publication_glyphs_render.py:45, test_publication_phase_b.py:202 and test_publication_plan100.py:140 skip without Node, LaTeX, Quarto or pandoc.

**In the files that pass in part:**

- test_acsl_short_answer_concepts.py:83: the glob over acsl/units finds nothing, so `wrong` stays empty.
- test_acsl_tooling.py:714: the glob over usaco-bronze finds nothing.
- test_site_stdin_cases.py:894: the glob over python-concepts finds nothing.
- test_tools.py:328, `test_real_book_passes_each_check`: five cases pass. `milestone-check` finds no notebooks. `judge-check`, `source-policy`, `acsl-check` and `variants-check` return early because python-projects has no such flag; they do so with the books too.
- test_book_ids.py:111: reads tools/, tests/ and scripts/ only.

**Whole files that skip without a word:** test_python_projects_units.py:23 (71 cases) and the nine test_acsl_eval_*.py (importorskip, 496 cases). Once they stand with the books, a missing folder should fail there.

## 5. Helper modules

| Module | Needed by | Place |
|---|---|---|
| conftest.py (`real_site_bundle`) | Book: test_site_answer_model, test_site_consumer, test_site_timing. The borrowed functions of the first two use it today and need a demo bundle instead | tests/books/conftest.py; nothing of it stays |
| publication_helpers.py | `fixture_config`, `write_publication_config`, `MINIMAL_CONFIG`: Shared. `python_concepts_config`: Book (test_publication_editions, _plan099) and the NAMES of _polish | split; the last function and REPO (line 10) move |
| variants_helpers.py | Shared and Borrowed (test_variants_build, _check, _confine, _spec, _netlists, _operators, _programs, _programs_wdtpd) | stays; no path in it |
| site_consumer.py | test_site_consumer, both parts | stays |
| acsl_second_method.py, _assembly, _lisp, _logic, _recursion, _wdtpd | Book only (test_variants_acsl_*) | move |
| acsl_wdtpd_items.py | Book only (test_variants_acsl_wdtpd, _wdtpd_texts); ROOT at line 30 | moves |
| fixtures/site/*.py, fixtures/site/units | Shared and Borrowed | stay |
| test_publication_every_book.py (`contest`), test_tryits.py, test_tryit_export.py | imported or loaded by path by other Shared tests | stay |
| test_book_ids.py (`_book_roots`, `live_files`) | imported by test_books `test_acsl_is_covered_by_the_id_guards` (Book) | the import has to work from tests/books/ |
| tests/data/*-publish-*.{json,yaml} (6), python-concepts-case-hashes.json | Book | move |
| tests/data/site-fixture-bundles-2.2.0.json | Shared | stays |

## 6. Paths that break on a move to tests/books/ (parents[1] becomes parents[2])

Helpers: conftest.py: 7; publication_helpers.py: 10 (if it moves); acsl_wdtpd_items.py: 30.

Files that move whole:

- test_acsl_eval_asm.py: 68
- test_acsl_eval_bool.py: 69
- test_acsl_eval_bsf.py: 33
- test_acsl_eval_circuit.py: 70
- test_acsl_eval_ds.py: 65
- test_acsl_eval_fsa.py: 47
- test_acsl_eval_graph.py: 97
- test_acsl_eval_lisp.py: 38
- test_acsl_eval_pip.py: 35
- test_acsl_heading_splits.py: 20
- test_acsl_short_answer_concepts.py: 18
- test_aio_cases_fixture.py: 9
- test_publication_regression.py: 17
- test_python_projects_curriculum.py: 15
- test_python_projects_units.py: 18
- test_site_confirmed.py: 29
- test_variants_acsl.py: 12
- test_variants_acsl_assembly.py: 34
- test_variants_acsl_lisp.py: 36
- test_variants_acsl_logic.py: 29
- test_variants_acsl_recursion.py: 33
- test_variants_acsl_units.py: 26
- test_variants_acsl_wdtpd.py: none of its own (takes ROOT from acsl_wdtpd_items)
- test_variants_acsl_wdtpd_texts.py: none of its own (takes ROOT from acsl_wdtpd_items)

Files that are split (the lines matter for what moves):

- test_acsl_tooling.py: 31 -- moves: `test_real_registry_peers_and_contest_books_close_separately`, `test_real_usaco_bronze_solutions_have_no_live_cells`, `test_usaco_bronze_registry_does_not_allow_math_floor_or_sqrt`
- test_book_ids.py: 20 -- moves: `test_no_old_book_ids_or_names_in_live_files`, `test_live_file_set_covers_every_scope`
- test_books.py: 21 -- moves: `test_registry_ids_order_and_dependencies`, `test_registry_ids_are_roots_and_unique`, `test_registry_titles_and_subtitles`, `test_registry_feature_flags_are_booleans`, `test_acsl_is_covered_by_the_id_guards`, `test_acsl_season_map_records_source_and_contests`, `test_book_roots_have_required_layout`, `test_site_flag_books`, `test_site_config_real_books`, `test_real_slide_allow_lists`, `test_slide_tags_only_on_lesson_cells`, `test_ci_local_step1_accepts_the_real_registry`
- test_case_norm.py: 25 -- moves: `test_unit_03_has_21_single_cell_solutions`, `test_unit_03_solution_through_replace_given_and_strip`
- test_concept_scan.py: 10, 300 -- moves: `test_real_book_has_no_used_but_unlisted_concepts`
- test_judge_policy.py: 13 -- moves: `test_source_policy_full_current_usaco_bronze_clean`
- test_patterns.py: 11 -- moves: `test_real_book_pattern_checks_pass_on_real_book`
- test_publication_editions.py: 23 -- moves: `test_real_how_to_use_filters_for_every_edition`, `test_real_unit1_exercise20_broken_program_stays_in_print`
- test_publication_every_book.py: 650, 732 -- moves: `test_python_concepts_config_holds_the_moved_constants`
- test_publication_plan099.py: none -- moves: `test_python_concepts_unit_08_pins_its_current_head`
- test_publication_polish.py: 348, 396 -- moves: `test_real_problem_11_check_precedes_output_file_read`, `test_real_u06_exercise_one_asset_does_not_include_exercise_ten`, `test_python_concepts_glossary_keys_are_precise_and_every_term_has_a_unit`, `test_python_concepts_python_names_wait_for_their_teaching_unit`
- test_retired_roots.py: 10 -- moves: `test_repository_list_names_the_moved_books`
- test_site_answer_model.py: 31 -- moves: `test_every_real_string_field_is_counted_or_tied`, `test_real_books_have_no_answer_model_fail`, `test_real_acsl_variants_are_audited`
- test_site_answers.py: 17, 364 -- moves: `test_odd_answer_equals_appendix`, `test_real_sample_after_prose`
- test_site_bundle.py: 22 -- moves: `test_site_check_real_books`
- test_site_cards.py: 17 -- moves: `test_glossary_records_real_books`, `test_concept_cards_real_books`, `test_keys_unique_across_kinds`
- test_site_consumer.py: 27 -- moves: `test_renders_every_real_entry`, `test_real_bundle_reads_only_declared_keys`, `test_py4kids_bundles_emit_no_aio_fields`
- test_site_entry_concepts.py: 24 -- moves: `test_real_contest_books_qualify_their_python_ids`
- test_site_items.py: 26 -- moves: `test_every_statement_cell_exported`, `test_project_partition_real`, `test_real_items_validate`, `test_real_statement_keeps_method_indentation`
- test_site_lesson.py: 24 -- moves: `test_lesson_dirs_real`, `test_real_lessons_probed_validate`
- test_site_schema.py: 13, 515, 748 -- moves: `test_entry_ids_accept_aio_and_py4kids`
- test_site_stdin_cases.py: 44 -- moves: `test_python_concepts_has_no_short_answer_for_the_default_to_touch`, `test_python_concepts_case_hashes_and_cases_check_are_unchanged`
- test_site_timing.py: 22 -- moves: `test_real_timing_cache_matches_the_fixtures_items`, `test_real_books_without_fixtures_need_no_cache`
- test_teaching.py: 15 -- moves: `test_python_concepts_markers_pass`
- test_tools.py: 15 -- moves: `test_real_book_passes_each_check`
- test_turtle_real_programs.py: 135 -- moves: `test_python_concepts_21_rows`
- test_variants_export.py: 35 -- moves: `test_two_acsl_exports_are_byte_identical`
- test_variants_markdown.py: 13 -- moves: `test_every_statement_of_the_units_with_variants_is_supported`, `test_every_fence_of_unit_09_holds_commands_alone`
- test_variants_netlists.py: 13 -- moves: `test_every_registered_fence_of_unit_13_is_a_netlist`
- test_variants_operators.py: 14 -- moves: `test_every_expression_registered_in_unit_08_parses`
- test_variants_programs.py: 15 -- moves: `test_all_14_programs_of_unit_15_parse`, `test_all_10_definitions_of_unit_02_parse`, `test_the_definitions_of_the_lesson_parse`, `test_all_18_programs_of_unit_07_parse`, `test_the_programs_of_the_lesson_parse`
- test_variants_programs_wdtpd.py: 15 -- moves: `test_all_67_programs_parse_with_their_inputs`, `test_the_five_programs_of_unit_00_parse_with_their_inputs`, `test_units_03_and_14_have_more_words_and_signs`, `test_the_words_and_signs_are_operators_of_the_unit`
- test_variants_spec.py: 13 -- moves: `test_every_acsl_unit_with_short_answers_is_complete`, `test_the_books_lexicon_has_entries_for_twelve_units`

Other things that a move breaks:

- tests/ has no `__init__.py`, and pytest's import mode is the default one: **two test files may not have the same name**. The half of a split file in tests/books/ needs a name of its own.
- test_book_ids.py:125 requires the path tests/test_books.py, and line 131 names tests/test_book_ids.py.
- scripts/build-release.sh:85 runs `tests/test_site_*.py`, which would no longer include the site tests of the real books.
- test_site_consumer.py:24 puts its own folder on sys.path to find site_consumer, and test_site_cards.py:18 and test_site_lesson.py:25 find the fixture lesson beside themselves: wrong from tests/books/.
- test_publication_polish.py (`real_problem_11`, `real_u06`) uses paths relative to the working folder: a move does not change them, but pytest has to run from the repository's root.

## 7. What the demo books need

Existing builders in tests/fixtures/site (demo_book, cases_book, stdin_cases_book, variants_book) already have: fixtures, answer, predict, asserts, expected-output and self-check items, a checkpoint, two projects, lessons with a prelude and a written file, glossary, quick reference, verify cells, solution assets, stdin cases, Try-its, variants.

To add:

1. A demo registry: two py4kids books and two aio books with folders (ci-local step 1, qualified ids, content model).
2. Concept registry for the fixture lesson: print, variable, for loops, range, printing.
3. A lesson with a turtle figure and a tagged cell; one lesson whose hook opens with a heading, one whose hook has none.
4. A unit with turtle starters and solutions in assets/*.py, one of them an odd exercise, and two items without a turtle.
5. An acsl-flag book: item divisions, settings.acsl_divisions; season.yaml with four contests.
6. Hidden answers: an even short answer also shown in the quick reference; an even `5E` with "So the answer is 5E."; a one-token expected output (`18`) that stands in its own statement.
7. Hidden code: a checkpoint function repeated in a lesson block and twice in an odd released answer; one shipped .py file.
8. Self-check statements: several prose sentences, a **Specification:** paragraph, a code span with double spaces, sentences around inline code.
9. Classification items: free-design output, random dice, fix-the-bug, **Expected output:** sample, comment-only predict starter, bare expressions, "Which one message prints".
10. Not a book, only literals or small files: lexicon.yaml, 12 index names, five unparsable starters, the statements of unit-08 e-042 and unit-12 e-026, a concept list with set-ops and without string-methods, about 100 .out texts, a folder with one module.
11. Only if site/test/fixtures/aio-cases is to be shared: a demo aio book with a several-part item with inputs in the Given code, a functions item, a ban with required answers that are not scored, a ban on one function, tests on an answer with one input set, and an item with a file.
