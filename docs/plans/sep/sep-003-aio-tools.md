# sep-003 — The AI tools get their own package, and the grader its own place

**Status:** plan gate CLOSED on v3 (2026-12-31); starts when sep-001 is merged.
**Design:** 020 v11 (weiboz0/py4aio), D4 and step 1; the inventory of step 1, PR 4 and PR 5.
**Repositories:** py4kids (phases A and B), py4aio (phases C and D, its own branches and pull requests, same plan).
**Kind:** moves and renames. No book content, no change of what a student sees.
**Needs first:** sep-001 merged, because its comparison is this plan's main verification; sep-002 A. In py4aio: the roll-outs aio-012, aio-013 and aio-015 merged, because they add files to the old folder.
**Autopilot** per AGENTS.md. The py4kids session reviews each pull request before its merge.

## Why

Once `tools` comes from the submodule `base/`, a folder `tools/aio/` beside it can no longer be imported. [tried] So the AI tools become the package `aio_tools`, in both repositories, before the move.
One file of them, `case_program.py`, is part of the code runner: the page's Python worker loads it, and it grades program answers. It belongs to the runner.

## Phase A (pull request 1, py4kids) — the grader moves to the runner

- **First commit: the mirror check narrows** to the two book folders (`tools/aio_mirror.py`: no tool roots, no list of own files; its tests follow). The moved file, its test and its fixture are mirrored today, so A could not pass otherwise, and every later correction of a wrong answer would be stuck. A correction in the books still has to exist in both repositories; the tools no longer.
  Comparison point for the books: today py4aio's main already holds aio-011. So the check takes `AIO_VERIFIED_IN` as before, a commit of py4aio whose two book folders equal py4kids'; for corrections that is the one lasting branch `correction/py4kids-copy` in py4aio. It starts at `d1eda1b`, each correction is a commit on top of the one before, and the same correction goes to py4aio's main. (Tried: a second branch from `d1eda1b` is refused, because whole folders are compared.) If a correction changes an item's cases, its browser record, independent solutions and planted mistakes are carried over by hand: the narrowed check no longer compares them.
- `tools/aio/case_program.py` becomes `runner/py/case_program.py`, byte for byte.
- At the old place a file of about ten lines loads it under its own module name, and under the plain name `case_program` too. The 24 places that import it stay as they are.
- `runner/src/worker.ts`, `runner/scripts/python-files.ts` and `runner/py/harness.py` look in one folder only.
- **Every text that is built into the runner and names the old folder changes here:** the docstring of `program_runs.py`, the lines in `harness.py`, the comments in `envelope.ts` and `request.schema.json`. The Python files are built into the worker as text, so a comment changed in B would give readers a second update.
- The fixture that `runner/test/harness-programs.test.ts` reads moves to `runner/test/fixtures/`; the AI tests read it there.
- **The grader keeps its routing:** a change of `runner/py/case_program.py` alone asks for the same stages as today in both scope tools, editions and notebooks of the AI books included. `runner/py/` joins the global prefixes of the AI scope tool.
- **The wheel** holds the grader at a place that the loading file finds, in A already.

**Intended difference, written down before the run.**
*On disk:* `worker-<hash>.js` and `main-<hash>.js` of the runner under new names, its `index.html`, and both `release.json` (one release id for both origins; the site's also names the runner's size). Nothing else, apart from the names and bytes of the search index and of what lists it, which differ on every build.
*What sep-001's program prints for it* is another list, because it reads the two `release.json` by themselves and prints a renamed file only as "only in old" and "only in new": that list is made from a run on a throwaway build of A, read by both sessions, and then fixed.
*Inside the files,* which the program does not look at for renamed ones, a small script of this plan compares in full: the new worker equals the old one after the named edits to the Python text of `harness.py` and `program_runs.py`; `main` and `index.html` equal the old ones after the old addresses are replaced by the new; in `runner/release.json` only the release id, the sizes and the hashes that follow from these files differ, and every other file of `runner/` is equal. Of `site/` the script looks at `release.json` only, and there only at what names the runner. So its exit 0 is no verdict on the site: the rest of `site/`, whose search index has other bytes and names on every build, is compared by sep-001's program. It is tried with an extra changed character in each file, and must find it.

## Phase B (pull request 2, py4kids) — `tools/aio` becomes `aio_tools`

176 files renamed, 39 changed. [tried] Docs and the two books keep the old words.

**What search and replace does not do**

| Place | What | If forgotten |
|---|---|---|
| four modules with `parents[2]` | `parents[1]` | the default root is the folder above the repository, **silently** |
| five tests with `parents[3]`; four places that build the path from parts | one level, new name | fails aloud |
| the loading file of phase A, with `parents[2]` | `parents[1]` | the grader is not found, aloud |
| `tests/test_ci_aio.py`: its pattern for forbidden commands holds `tools\.aio` with a backslash | add `aio_tools\.` | a forbidden command in `ci-local.sh` goes unnoticed, **silently** |
| `tests/test_book_ids.py`, the mirror tests | new folder | fails aloud |
| sep-001's `scripts/build-for-compare.sh` and its test: the module that runs notebooks | the new default; the option stays, and the old tree is built with the old name | the comparison refuses a build, aloud |
| `case_runs.py`: the module's name **inside generated program text** | the text stays byte for byte; phase A's plain name answers | the browser records of 155 items go stale, and `site-check` does not notice |
| `tools/ci_scope.py`, `aio_tools/ci_scope.py` | the new folder is routed like the old one | every stage skips a change of the AI tools, **silently** |
| `tools/export/check.py` | the new folder in the cache key of AI books | a cached pass survives a changed exporter, **silently** |
| `scripts/ci-local.sh` | the new folder is linted and tested | not linted, **silently** |
| `pyproject.toml` | both packages | works by accident in an editable install |
| the first line of both books' `parity-audit.yaml` | keeps the old path for now: the books are mirrored | the books would differ |

B deletes phase A's script `tools/compare_runner_move.py` and its test `tests/test_compare_runner_move.py`: they belong to A alone.

No file that is built into the runner changes in B. Three scripts under `runner/scripts/` (`browser-runs.ts`, `case-runs.ts`, `rows.ts`) name files of the old folder that are right until B; they change in B and are in no build.

## Phases C and D (two pull requests, py4aio) — the same there

C is phase A without the page's files, which py4aio does not have: the move, the loading file, the routing of `runner/py/`, the wheel. Its fixture goes to `runner/test/fixtures/` too, so that both repositories have the same test. D is phase B with py4aio's own `ci-local.sh`, pinned lines of `test_integration.py` and `output/README.md`; its shell function `aio_tools` gets another name.
D comes after the last roll-out. A branch that is still open then is merged with `merge.directoryRenames=true`, which solved the trial merges without a conflict, and searched for `tools.aio` afterwards.

## Governance

`AGENTS.md` of both repositories names `tools/aio/`: in py4kids the sentence on the AI laws' checks, in py4aio the structure paragraph and the list of shared paths. The owner approved py4aio's change with design 020; the exact words are shown before D merges. py4kids' sentence is shown to the owner by the py4kids session. Until then a note in the plan says that the old name means the new folder.

**The note:** since phase B, `tools/aio/` in `AGENTS.md`, in `docs/architecture/decisions.md` (D-006), in the designs and in older plans means the folder `aio_tools/`.
The records of the past keep the old words.

## Tests

- No code, test or script names `tools/aio` or `tools.aio` except the listed texts (a test with that list).
- The hash of the generated program text is what it is today (`65756242cc878d79`).
- **Single changes against a good cache and the scope,** committed, uncommitted and untracked: a file of `aio_tools/`, its browser records, `runner/py/case_program.py`: the right stages run (the expected stages of each repository stand in a table in the test, C before D included); the cached pass, seen to be a hit first, is refused. Scope and cache are tested apart, and each has a twin in which its line is taken out and the test fails.
- The default root of `case_runs`, `publish`, `publish_output` and `site_runnable`, run from another folder, is the repository. (The other commands take the current folder, as today.)
- A wheel, built and installed outside the checkout, imports `aio_tools.parity_audit` and grades one program; it holds no tests. `uv.lock` does not change.
- The mirror check: a changed book file is refused, a changed tool is not.
- Grading through a real worker process (forkserver), with the preloaded module's new name.

## Verification (named)

- **sep-001's comparison of main and A:** bundles exit 0. Sites exit 1, because that program never excuses a runner file, and it should not: its complete output equals the fixed list, line for line; the script of phase A finds the named differences and no other inside the files; both `release.json` pass the program's own checks. The py4kids session reads the result.
- **Of A and B:** exit 0 in both stages. The old tree is built with the old module name, the new one with `--runs-module aio_tools.site_outputs`; the wrong name is seen to fail. Once, both trees export the two AI books with an empty output cache, because B renames the code that runs notebooks.
- `browser-runs.sh --check` in full after A and after B: no row goes stale.
- The six AI site suites and `tests/test_aio_cases_fixture.py`, which the ordinary run leaves out.
- The offline suite with old pages and a new runner, in A.
- `scripts/ci-local.sh --all-books` for B, a plain run for A. In py4aio, which has no site and no runner to build: `--all-books` for C and for D, and for D the bundles of its two books before and after.
- The tests run and skipped, by file and with their parameters, before and after, for each invocation; the replaced mirror tests are listed.

## Way back

B, then A; each step is tried on a clone with its checks. A's revert while B stands conflicts in the loading file, its test and the fixture, which is the sign that the order is wrong. In py4aio D, then C. The narrowed mirror check is a commit of its own and stays when A is reverted, unless py4aio's tools are the same as py4kids' again.
A correction of a wrong answer that landed in between touches the book folders, and sometimes records, independent solutions and mistakes in the AI tools' folder. Git carries those edits back to `tools/aio/` when B is reverted (tried, without a conflict).

## Out of scope

The exporter chosen by content model and the declared runner (sep-004); roots of the other packages; scope and cache for everything else; the submodule.

## Plan Review

### Round 1 (eb444ae2, v1)
- **[codex] gpt-6.3-astra: REJECT.** Three blocking, three further findings; all `[FIXED]` in v2.
- **[opus] Opus 5.6: REJECT,** after doing both phases on clones. Two blocking, five should-fix, four small; all `[FIXED]` in v2 but one: the open py4kids branch of aio-011 is not merged (design 020, section 6).
- The py4kids session: three must-fix, four small; all `[FIXED]` in v2.
- Found by all: A could not pass its own mirror check; the list of differences was incomplete; the comparison rightly refuses runner files.

### Round 2 (e3b2cf5c, v2)
- **[codex] gpt-6.3-astra: REJECT.** Five of six closed; the verification of A `[FIXED]` in v3: what changes on disk, what the program prints, and a full comparison inside renamed files are three things.
- **[opus] Opus 5.6: APPROVE WITH NITS,** with trials. Corrections must stack, three scripts change in B, the sentence on corrections: all in v3.

### Round 3 (dcff0e6c, v3): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE.** [opus] Opus 5.6 had approved v2; its nits are in v3.

## Rulings during implementation

Phase A, 2027-01-01: where the plan was wrong or silent, and what was decided.

1. **Routing of the Python books.** Under `tools/` a change of the grader also rendered the Python books' editions.
   So that the stages stay the same, `tools/ci_scope.py` names that one file, `runner/py/case_program.py`, and not its folder. Accepted.
2. **The global prefix is wider than the grader.** With `runner/py/` among the global prefixes of the AI scope tool, a change of any file there, `harness.py` too, runs the AI books' editions and notebooks. Accepted.
3. **The cached pass.** `tools/export/check.py` covered `runner/py` already and does not change.
   Its test for the grader, with a twin, came with the routing. Accepted.
4. **The grader's own tests were in no gate here.** py4kids' `ci-local.sh` ran two files of `tools/aio/tests`; the other tools were held by the mirror check, which tied them to the copy that py4aio tests.
   The narrowed check no longer does, so a fault in the code that grades students would have passed.
   Decided: step 2 also runs the tests of the code that grades students and builds their bundles, with the same group as the two before.
   The first list, made by hand, had six files and missed those of the in-class Try-its (round 1 below).
   Step 2 now runs fifteen files of `tools/aio/tests`: `test_site_export`, `test_site_outputs`, `test_case_program`, `test_case_runs`, `test_cases`, `test_site_cases`, `test_site_runnable`, `test_ci_scope`, `test_site_tryits`, `test_tryits`, `test_parity_audit`, `test_books`, `test_model`, `test_answerkey`, `test_publish`.
   It was wrong that py4aio runs the rest: it has no runner, so `test_case_runs`, `test_site_cases`, `test_site_runnable` and `test_site_tryits` skip there. All four run here.
   `tests/test_ci_aio.py` follows the imports of the website's modules inside `tools/aio`, and wants for each module its test file in step 2 or an excuse with a reason.
   Two are excused: `audit_curriculum`, whose test reads py4aio's own gate and fails here, and `checks.schedule`, which the website does not call.
5. **The script that looks inside renamed files** refuses (exit 2) an old build without the named edits, and a file whose name does not fit its content.
   In its lines, `old` is the old text after the named changes.
   Whoever changes those lines of `harness.py` or `program_runs.py` again in A also changes the script's list. Accepted.
6. **A test of the site that could leave too early.** The full run at `2b307168` failed in one browser test, `offline.spec.ts` for `aio-ml`: the record of the lesson's run was missing.
   The page shows a program's output first and stores the run after it (`site/src/scripts/lesson-run.ts`, unchanged here); the test went to the next page as soon as it saw the output.
   Tried on the same build: a page that is left at the very moment of the output lost 1 record of 5; one that is left after the record is there, none of 5.
   The test now waits for the record, as its other steps do for theirs. No limit raised, no retry. Not repaired: the page itself. A reader who leaves while the record is being written can lose one mark "has run".

Phase B, 2027-01-01:

6. **More places than the table has.** `aio_tools/checks/api_comments.py` lists the repository's own packages, which are no library to comment; the new name was missing there, silently. `tests/test_ci_aio.py` forbade the word `aio_tools` in `ci-local.sh`, because a shell function had that name once; it forbids the function now. `site/test/dist.test.ts` builds the path of the records from parts.
7. **The first lines of the audit tables** stand in the code too, and `--write` would have changed both books. The code keeps the old line, and a test compares it with the books.
8. **A Python book's cached pass** no longer depends on the AI tools, as the table says: its export does not import them. Its editions and the site are still built after such a change, as before.
9. **What is left of an old folder.** Caches, a file of someone's or the whole old package in `tools/aio/` are never imported: no code names the old package, and a test tries all three.

## Content Review

### Round 1 (c4cea584)
- **[codex] gpt-6.1-terra: REJECT.** Two findings.
- **[opus] Opus 5.6: APPROVE WITH NITS.**
- The py4kids session: one must-fix, two small.

- `[FIXED]` [codex must] With `runner/py` on `sys.path`, `import case_program` and then `tools.aio.case_program` gave two modules and two `Case` classes. The loading file takes the loaded module when it comes from the same file. `test_it_is_one_module_in_either_order_with_the_runner_on_the_path`, each order in a fresh process.
- `[FIXED]` [codex, opus should] After a failed load a half module stayed under the plain name, and the next import succeeded. Only a whole module gets that name, so what was there stays. `test_a_failed_load_leaves_nothing_and_can_be_tried_again`.
- `[FIXED]` [py4kids must, opus] The tests of the in-class Try-its ran in no gate: with `_tryit_leaks` returning `[]`, all eight files stayed green. `test_site_tryits`, `test_tryits` and `test_parity_audit` are in step 2, and ruling 4 is corrected. `test_what_skips_in_py4aio_runs_here`.
- `[FIXED]` [the author] The list by hand forgot them, so a test computes what the website uses (ruling 4). It asked for four more small files: `test_books`, `test_model`, `test_answerkey`, `test_publish`. `test_every_module_behind_the_website_has_its_tests_in_step_2_or_an_excuse`.
- `[FIXED]` [a CI run] `tests/test_aio_cases_fixture.py` needs the `aio` group but ran in the plain run, where it passed only if an earlier command had left the group's packages behind. The plain run leaves it out by name, and step 2 runs it with the group, as a command of its own, because the two folders' `conftest.py` exclude each other. `test_the_test_that_needs_the_aio_group_runs_with_it_and_not_in_the_plain_run`.
- `[FIXED]` [opus small] `cases.supervise` and the forkserver test share the list `PRELOAD`. An old `release.json` in another form is refused: `test_an_old_release_json_in_another_form_is_refused`.
- `[FIXED]` [py4kids small] `tests/test_wheel.py` says where hatchling comes from. The script of phase A and the plan say that B deletes it.
- `[FIXED]` [the author] One test of `tests/test_runner_programs.py` skips without scikit-learn, so a fresh worktree never ran it. Step 2 runs that file with the `aio` group too.

No file under `runner/` changed in these repairs.

### Round 2 (b6792f92)
- **The py4kids session: APPROVE,** by reading. **[codex] gpt-6.1-terra: REJECT;** its two findings of round 1 are closed, three new ones:
- `[WONTFIX]` Two threads that import the two names at the same moment, and `importlib.reload` of the grader. Searched: no code reloads it; the shared code imports it at the top of its modules, before any thread starts, and under the package's name only; the plain name is used by the page and by child programs, which have one thread and no loading file. A lock or a guard against reload would be code for a case that does not exist.
- `[FIXED]` The reading of imports follows no import by name and no package's `__init__.py`: it refuses the first, and a test holds that the second import nothing.

### Round 3 (8e878924)
- **[codex] gpt-6.1-terra: APPROVE WITH NITS.** Both `[WONTFIX]` confirmed by its own search. `[FIXED]` `from importlib import … as …` is refused too.

### Round 2 and 3, [opus] (b6792f92 and c4ea0ed6): CONSENSUS
- **[opus] Opus 5.6: APPROVE WITH NITS.** `[FIXED]` The five modules from which the reading of imports starts are compared with what the exporter and `browser-runs.sh` name. `[WONTFIX]` If the harness fails to load the grader, the error is caught, and the same process then imports `tools.aio.case_program`, it gets the half module; no export and no test run does that.

### The comparison of phase A (0769661c against faa16361, same books)
Both sessions ran it and read it. Bundles: exit 0, the same, 1,558 files. Sites: exit 1, 5,048 files compared, and this fixed list, hashes included:

```
DIFF runner/release.json: /shell/bytes: old 250065, new 249846
DIFF runner/release.json: /shell/files/0/url: old "/assets/main-45a7c6f93bc4.js", new "/assets/main-6e20f0c8f465.js"
DIFF runner/release.json: /shell/files/1/bytes: old 223773, new 223554
DIFF runner/release.json: /shell/files/1/url: old "/assets/worker-59adbac8962e.js", new "/assets/worker-9f87c797d413.js"
DIFF runner/assets/main-45a7c6f93bc4.js: only in old
DIFF runner/assets/main-6e20f0c8f465.js: only in new
DIFF runner/assets/worker-59adbac8962e.js: only in old
DIFF runner/assets/worker-9f87c797d413.js: only in new
DIFF runner/index.html: line 8, byte 271: the address of main, old and new
```

Two more values change and are not printed, because the program computes them for each build from that build's own files: `release_id` in both `release.json`, and `runner.bytes` in the site's (14116099, now 14115880: 219 bytes less, as in `/shell/bytes`).
Inside the files, `tools.compare_runner_move` (630e57fc): exit 0, the five named files, no other difference in the runner. Its first version also compared the search index by bytes, which differs on each build, also of the same code; the site is `compare_builds`' part.

### Round 4 (c74bd4a0), after compare_runner_move was narrowed
- **[codex] gpt-6.1-terra: APPROVE WITH NITS;** the sentence on what changes on disk names the search index, `[FIXED]`.

### Phase B, round 1 (27b53e6d)
- **[codex] gpt-6.1-terra: REJECT,** one finding, by reading. **[opus] Opus 5.6: APPROVE WITH NITS,** with its own trials in a clone. The py4kids session: no must-fix; its last word follows its trial of the Python books without the AI tools.
- `[FIXED]` [codex must, opus nit] An untracked old `tools/aio` in a worktree was packed into a wheel built there, and `tests/test_wheel.py` stayed green. The wheel leaves that folder out. `test_what_is_left_of_the_old_folder_is_not_packed`, with its twin.
- `[FIXED]` [opus, py4kids nit] A comment in `tools/export/check.py` in two broken halves.

### Phase B, round 2 (1035f874)
- **[codex] gpt-6.1-terra: APPROVE,** no findings; its blocker of round 1 is closed. Opus approved in round 1, and the repair is what its two nits asked for.
- **The py4kids session: APPROVE,** the code by reading. It ran `site-check` of the four Python books in a copy of 27b53e6d without `aio_tools/` and `scripts/aio/` and with the import blocked: no FAIL in any, and the package was never loaded (ruling 8). CONSENSUS.

## Post-Execution Report

### Phase A (2027-01-01)

**Done:** the grader is `runner/py/case_program.py`, `tools/aio/case_program.py` loads it, both scope tools route it, the mirror check compares the two book folders only, and step 2 runs the tests of the code that grades students. Code gate closed: Codex, Opus and the py4kids session.

On `e3d39cc4` (main with sep-002 A merged in), besides the comparison above:
- **Records of the browser's Python:** `scripts/browser-runs.sh --check` exit 0, no stale row. `aio-ml` 790 of 790 programs and 149 of 149 items with cases, `aio-dl` 25 of 25 and 6 of 6.
- **The six AI site suites** are `test_site_export`, `test_site_outputs`, `test_site_runnable`, `test_site_cases`, `test_case_runs` and `test_site_tryits` of `tools/aio/tests`: 246 passed, and `tests/test_aio_cases_fixture.py` 1. Since ruling 4 step 2 runs them too. The browser suites of the AI books: 117 passed, 2 skipped (they only make pictures).
- **Old pages, new runner.** The builds of the comparison are for the production addresses and cannot be served in a test, so release 0769661c was built again for local ones.
  - The update itself, old site and old runner saved, then the new runner: `update.spec.ts` 5 and, with hooks, 5 passed. It uses Python books only.
  - The whole offline suite on old pages and the new runner stamped as one release, which no student has: 40 and 10 passed.
  - A trial that is not in the repository: `aio-ml` saved under 0769661c, only the new runner installed, servers stopped, tabs closed and opened again. The new worker graded a Try-it (10 of 10; a wrong program 5 of 10) and the Set B item F1-p03 (10 of 10; an empty one 0). Nothing came from the network; the four update checks of the pages failed, as they should. `aio-dl` was not tried on this path.

- **Full gate:** `scripts/ci-local.sh` at `ac2dab7f`, with sep-002 B merged in, **ALL GREEN** in 3 h 15 min: 7,971, 1,694 and 31 tests, notebooks, editions, the site's 1,017 and the runner's 144 tests, 528 + 40 + 10 browser tests, and the 1,682 solver cases with no mismatch. Later commits change only this report.
- **Two runs failed before it,** neither on this phase's code: a browser test that left its page too early (ruling 6), and the offline suite, whose fixed ports another user's run of the same tests had taken. The third run used ports of its own (`PY4KIDS_SITE_ORIGIN`, `PY4KIDS_RUNNER_ORIGIN`).
- **Not deployed.** Students notice nothing until the next release; then a saved book fetches the runner's files again.

### Phase B (2027-01-02)

**Done:** the AI tools are the package `aio_tools`. Code gate closed: Codex, Opus and the py4kids session.
Main with sep-020 is merged in (`760c4ced`): both conflicts were test groups that sep-020 had moved to `tests/books/`; the py4kids session read the merge and approved it.

- **Comparison of main (`64739b0c`) and B (`760c4ced`),** both with an empty output cache: 119 notebooks ran and were stored in each tree, 18 run every time.
  Bundles: exit 0 with `sep-003-aio-tools.noise.yaml`, 1,558 files. The list excuses eleven numbers, in four outputs of three lessons that print times which they measured themselves.
  Sites and runner, both built from the old bundles: exit 0 with no list, 5,046 files.
  With the old module name the build of B is refused.
  The py4kids session read the three outputs and the list, and accepted them.
- **Records of the browser's Python:** `scripts/browser-runs.sh --check` exit 0, no stale row; `aio-ml` 149 of 149 items with cases, `aio-dl` 6 of 6.
- **Full gate:** `scripts/ci-local.sh --all-books` at `6cb1d313` **ALL GREEN** in about 2 h 40 min: 8,065 (2 skipped), 1,695 and 31 tests, notebooks, editions, the site's 1,017 and the runner's 144 tests, 528 + 40 + 10 browser tests, and the 1,682 solver cases with no mismatch.
  Later commits change texts only: this report, the header of the list of times, and the sentences of the rule files with the test that lists them.
- **Not deployed.** The built site is the same as before.
