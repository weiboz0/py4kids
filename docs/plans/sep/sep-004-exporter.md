# sep-004 — The exporter finds a book's own code through the registry

**Status:** plan gate CLOSED on v3 (2027-01-01).
Part of design 020 (py4aio `docs/designs/020-full-separation.md`), step 1. Starts when sep-003 B is in py4kids' main; its py4aio part when sep-003 D is in py4aio's main. Tooling only; no unit or mock test changes.

## Goal

1. No Python file under `tools/` imports the AI books' package. `books.yaml` says where a book's exporter lies.
2. A book whose code runs on the site says so. If the runner is then missing, the export **fails**; today it silently makes read-only pages.
3. `site-check` never repeats a failure whose cause is gone, and its key covers every committed file that it reads.

The exported bundles stay the same, apart from noise that is listed before the comparison.

## Why now

The shared code becomes a repository without books (design D4). There, `from aio_tools.site_export import ...` would import something that is not there, and a missing runner would be the normal case for a while in py4aio.
The third point cost two full runs in sep-002 A: a failure from a folder that was not copied yet was repeated after it had been copied.

## Phase A — the exporter and the command line

**Registry.** `books.yaml` gets one new top-level key:

```yaml
content_models:
  aio: {exporter: "aio_tools.site_export:export_aio", cli: "aio_tools.cli:main"}
```

- **The list of models stays closed:** `py4kids` and `aio`, fixed in `tools/books.py`, in `ci-local.sh` step 1 and in the merge guard, as today. The row only says where the code of `aio` lies. So no book of an unknown model can slip past the guard's rules for AI books, and `content_model()` keeps its meaning. A row for any other name, `py4kids` included, is refused.
- **No row for a model that needs one** is an error when the exporter is looked up, and in `ci-local.sh` step 1. It never leads to the Python path.
- **`aio_tools/books.py`** refuses unknown keys today. Its catalog accepts exactly these two new ones: top level `content_models` (checked by shape), per book `runs_code` (in `_BOOK_FLAGS`, so a quoted `"true"` is refused). All other unknown keys stay refused.
- **Which code is run.** `tools/books.py` gets one function that turns a row into a callable, with `importlib`, only when it is used. The form is `package.module:name`. The package's folder must be exactly `<root>/<package>`, where the root is the repository whose book is exported or the one that `tools/` comes from (`.venv/` lies inside a checkout, so "somewhere below" is not enough); a package that merely is installed, or has been imported from another checkout, is refused with both paths. Two roots, because a fixture repository has the registry and this checkout has the code.
- `py4kids-tools aio ...` takes the row from the `books.yaml` of the folder it runs in. `--root` goes on to the AI command line as it does now. No registry or no row: a message and exit 2.

**The contract of an exporter** is written in `tools/export/bundle.py` as a `Protocol` named `BookExport` (`Assembly` exists already and has no guard): `book_doc`, `documents`, `files`, `keys`, `report`, `guard.check(contents)`. The report's keys that `check.py` reads are part of it, by name: `tag_findings`, `metadata_findings`, `concept_findings`, `classification`, `probes`, `over_budget`, `unmatched_samples`, `browser_runs`. A missing field or key is an error with its name; `report.get("browser_runs", [])` becomes a plain read, and the Python path gets the key.
**Errors:** `AioExportError` becomes a subclass of `ExportError` **without an `__init__` of its own.** With one, the findings fall into single letters, none begins with `FAIL:`, and a failed export would count as a pass.

**Uses changed:** `tools/export/bundle.py`, `tools/cli.py`, `tools/export/check.py` (the package in the key is the exporter's top folder), their docstrings, `tests/test_ci_aio.py:146-150` (follows the row, so that lost coverage of the exporter shows), `tests/test_cli_aio_delegate.py`.
**Uses that stay, and why:**
- which kind of book this is: `tools/books.py`, `concept_scan.py`, `variants/check.py`, `compare_builds.py`, `aio_mirror.py`, `guard.py`, `check.py:129` (turned round: the answer model runs for `py4kids` books), the site, the schema;
- names of the package outside `tools/`: `scripts/browser-runs.sh`, `scripts/build-for-compare.sh`, `runner/scripts/{rows,case-runs,browser-runs}.ts` (comments and messages), `site/test/dist.test.ts`, `site/test/fixtures/make_aio_cases.py`. They move with the browser runs in design step 2; the message in `tools/export/answer_model.py:177` loses the path;
- `tools/ci_scope.py`: scope has its own plan (STEP1, part 9).

**Fixtures.** `site_fixture.site_book()` and `make_aio_cases.py` write the row. Registries on which a test runs `ci-local.sh` step 1 with an AI book need it too (`tests/test_books.py`); those that only ask for a book's kind do not.

## Phase B — `runs_code`

- New flag `runs_code: true` on `aio-ml` and `aio-dl`; a real boolean, checked in `ci-local.sh` step 1 too, allowed only on an `aio` book. `Runnable.enabled` is this flag. Python books run without it, as today; `books.yaml` says so.
- **Flag set, `runner/packages.json` or `runner/package.json` missing:** one clear `FAIL`, raised when `Runnable` is made, before any item is read.
- **Flag not set:** read-only pages. If `runner/packages.json` is there all the same and `browser_runs.json` has rows of the book, each is a finding. Without that file nothing is said: py4aio has the folder `runner/py/` and committed rows, and no runner.
- The runner's two files are in the key of `site-check` for every aio book, flag or not, and an absent one is in it as absent: without the flag their mere presence makes findings, and a key that needs them would never exist in py4aio.
- `scripts/browser-runs.sh` chooses its books by the flag.
- **Fixtures:** the flag is set where the runner's files are copied (`runner_files()` in `test_site_runnable.py` and the places that use it), not in `site_book()`. `test_a_repository_without_the_runner_exports_everything_read_only` becomes two tests: no flag, read-only; flag, `FAIL`. They run without the runner's packages, so the module's skip does not take them along.

**Counts as a record.** A fault that turns off half of the blocks breaks no test today.
- `aio_tools/runnable_counts/<book>.json`, one file for each book with the flag: runnable blocks, runnable items, scored items, cases, Try-its.
- They are counted **from the exported documents,** by the site's own rule (`site/src/lib/checks.ts`, `isRunnable`), not from the report's counters. The comparison happens in the exporter, and a difference is a finding among `browser_runs`; so every gate has it, and a stored pass has it too, because `aio_tools/` is in the key.
- With the flag set, a missing file is a finding. Tests put their own folder in its place, as they do with `RUNS`: the made-up books are called `aio-ml` too and must not be compared with the real one.
- `py4kids-tools aio --book aio-ml runnable-counts --write` rewrites a book's file. Whoever changes a book's content does it in the same commit, and the numbers stand in the pull request.
- No conflict between sessions: py4kids takes no new AI content, so its two files stand still; py4aio, which has no runner, gets its files in design step 5.

## Phase C — `site-check`'s memory

`build/site-check/<book>/findings.json`:

1. **A list with a `FAIL:` is not stored.** It is computed again until it passes. Nothing that passes gets slower.
2. **The key covers what is read.** Added:
   - `pyproject.toml` and `.python-version`; a file that is absent is in the key as absent;
   - the folders of other books that the export reads: `depends_on`, transitively, `variant_of`, `peers`, and for an aio book the round 1 aio book (`site_outputs.py` reads its `curriculum/artifacts.yaml`). Today a changed concept list of `python-projects` leaves the key of `acsl` as it was;
   - for a book with an exporter of its own, what stands in the repository's top folder, each name with its kind (folder, file, link), as far as git tracks it or shows it as untracked: the AI catalog refuses undeclared roots, and a stored pass would skip that. What git ignores is left out; otherwise `build/`, which `site-check` itself makes, would change the key.
3. **Renames.** The state is asked with `--no-renames`, so that both names are seen. Today a ledger renamed away is not noticed, because only the new name is read.
4. `CACHE_VERSION` 13.

**The store of notebook outputs beneath it** (`build/aio-outputs/`) leaves out inputs of its own: the Python version, the code that runs a notebook (`site_outputs.py`), and which cells it leaves out as starters. All three join its key. For the starters that is the result, the list of cell numbers, because several functions in two packages decide it. Its `FORMAT` is raised, so the first export in each checkout runs all stored notebooks again (about 10 minutes when aio-003 measured it). Otherwise `site-check` would compute again and read old outputs.

**What a stored pass does not promise,** written into the docstring: outputs of runs that the recorder calls uncacheable, and reads from places that it allows without a hash (`~/.cache`, the temporary folder, matplotlib's settings, site-packages). In aio-ml 18 of its notebooks are uncacheable on every run, all because they read the system's time zone file; refusing to store them would run them again each time for nothing. They are run afresh in every real export, which does not read `findings.json` (a test holds that). Declared files under `reference/cache/` are compared with their committed SHA-256 before use.

## Verification (named)

- **Comparison** with sep-001's program, both stages: bundles with ids and ledgers, then the sites with progress maps and check files. Old side sep-003 B, new side this branch, output store empty on both. Differences allowed: the measured times and the other noise that `compare-builds.md`, sections 3 and 4, names; the list is made from two runs of the old side first.
- **Tests run and skipped,** parametrised ones included, before and after, for each command of `ci-local.sh`.
- **Phase A:** no row; a row for `py4kids` or for an unknown model; wrong form, module or name; a package that is only installed; two roots one after the other in one process; an exporter that leaves out each field and each report key in turn; a failure while assembling and one in the last guard, each through `site-check`: whole messages, exit 1, nothing stored. `py4kids-tools aio` with its exit codes, 3 included, and with `--root`. A scan that no Python file under `tools/` imports `aio_tools`.
- **Phase B:** flag without runner, without `package.json` only, runner without flag, quoted flag, flag on a Python book; one block's `runnable` turned off in the exported documents while the counters stay: noticed.
- **Phase C:** a failure from a missing ignored file passes once the file is there, nothing deleted. For a Python book with and without `depends_on` and for both aio books: first a stored pass that is really read again, then each input of the key changed alone, committed, uncommitted and untracked, and the list is refused. An undeclared `aio-extra/` with a file in it (git does not show an empty one), a file `aio-extra` that becomes a folder, `runner/packages.json` added for a book without the flag, and a ledger renamed away, each on a warm store. The output store: another Python version, and a changed `is_tryit_cell` in `tools/tryits.py` that turns a starter into an ordinary cell, give new outputs and not only a new key.
- `scripts/browser-runs.sh --check`; `scripts/ci-local.sh --all-books`.

## py4aio

Its own branch, after sep-003 D. It takes the row, the catalog's two keys, the exporter lookup, the errors, `runs_code` in the code and the key of the output store; **not the flag, no counts, and not phase C 1 to 3:** its `tools/export/check.py` is an older one that goes away in design step 5. Its `ci-local.sh` step 1 and the tests that pin it follow.
Its `AGENTS.md` asks that these books' `books.yaml` entries are mirrored. The flag is an exception until step 5; the words for it are shown to the owner together with those of sep-003 D.
Verification: its bundles of both books before and after are the same; `ci-local.sh --all-books`.

## Way back

Revert the pull request, and set `CACHE_VERSION` to 14 in the revert: back at 12, a failure stored before this plan would be believed again. The two assertions on the number in `tests/test_site_bundle.py` follow, and a fresh check and then a read of its stored pass are tried. In py4aio a plain revert; the output store's old entries are still right for the old key.

## Out of scope

The scope table and its silent gaps (own plan), separate roots for code and books, the schema's version range, archives, demo books, a third content model, the recorder's list of allowed places.

## Plan Review

### Round 1 (44802dc9, v1)
- **[codex] gpt-6.3-astra: REJECT,** six must-fix, six should-fix, one nit.
- **[opus] Opus 5.6: REJECT,** five must-fix, eight should-fix, three nits, with trials on a copy.

All `[FIXED]` in v2. Found by both: the strict catalog of `aio_tools/books.py`; the error class that would turn failures into passes; fixtures without row and flag; the rule on uncacheable runs, which aio-ml breaks 18 times on every run (dropped); counts with no place to run and no owner; py4aio needs sep-003 D first. Changed on their advice: the list of models stays closed (a missing row would have made an AI book a Python book); counts come from the documents; the output store gets its two missing inputs; renames and the top folder's names in the key; the revert gets a new version number.

### Round 2 (2cfe220b, v2)
- **[codex] gpt-6.3-astra: REJECT:** two kinds of stored pass that could still be wrong (names without their kind; the runner's file for a book without the flag), the starters' key, and three smaller points.
- **[opus] Opus 5.6: APPROVE WITH NITS:** the top folder's names would change by `build/`; counts against fixtures; installed packages inside `.venv/`; the starters' key; two nits.

All `[FIXED]` in v3.

### Round 3 (9bb01bb8, v3): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE WITH NITS.** All closed; the nit on an empty folder is in. [opus] Opus 5.6 had approved v2; its points are in v3.

## Rulings during implementation

**Phase A**
1. `ExportError` stands in `tools/export/__init__.py`, and `bundle.py` hands it on. As a base class it is needed when `aio_tools/site_export.py` is imported, and `bundle.py` reads the runner's `case_norm.py` then, which the wheel does not have (`tests/test_wheel.py` failed).
2. `ci-local.sh` step 1 takes the check of the rows from `tools/books.py` (`content_model_findings`), so that the form is written once. Its own list of models stays.
3. `make_aio_cases.py` needs no change: its repository links the real `books.yaml`, so it has the row and the flag.
4. The code is never looked for by adding a folder to Python's path. A package that lies in the exported repository must be importable already.

**Phase B**
5. `Runnable` takes the book's id instead of its folder, since the flag is the book's.
6. `runnable-counts` without `--write` compares. With it, it writes nothing while a browser run is missing or stale: such a block counts as read-only, and the numbers would be too low. It does not say whether the rows of the test cases (`#cases`) are current: their digest is of every program of an item and its verdicts, and so takes a run of all items. The numbers of scored items and cases come from the documents; whether those rows are current is for `scripts/browser-runs.sh --check`. The command's output says so.
7. `scripts/browser-runs.sh` fails when no book has the flag; before, it would have run with an empty name.
8. The tests are a file of their own, `aio_tools/tests/test_runs_code.py`, in step 2 of `ci-local.sh`. They bring small runner files, so they run without `runner/`.

**Phase C**
9. Other books are followed through all three relations, also from book to book: `acsl` has `usaco-bronze` and `python-projects` in its key. That is a little more than is read, and never less. So `acsl` is computed again after any commit in `usaco-bronze` or `python-projects` (7.5 minutes measured), on purpose.
10. A file that may be absent, is not in HEAD and stands there all the same is one that git ignores. Nothing would show its changes, so there is no key then.

## Content Review

### Round 1 (4b48e03e)
- **[codex] gpt-6.1-terra: REJECT,** one must-fix, one should-fix.
- **[opus] Opus 5.6: APPROVE WITH NITS,** one should-fix, six nits; the should-fix is taken as asked.
- **The py4kids session: APPROVE WITH NITS,** with an audit hook that showed every committed file read by its four books under the key.

Findings; the tests are in `tests/test_content_models.py` where no file is named:
1. `[FIXED]` [codex], must-fix: `model_code` looked only at the top package's place, so a module that was loaded from elsewhere was taken. Now each module on the way is looked at, loaded or not, before it is run and after. `test_a_module_from_outside_its_package_is_refused_with_both_paths`.
2. `[FIXED]` [opus], should-fix: a failed export without a `FAIL:` line passed and was stored. `failure_lines` gives at least one, for `site-check` and for `export`; the latter had exit 1 already, and printed an empty line. `test_a_failure_that_does_not_say_so_is_one_all_the_same`.
3. `[WONTFIX]` [codex], should-fix: `runnable-counts --write` takes an old `#cases` row by its result. The current digest needs a run of every item with all its changed programs. The output and ruling 6 say who checks it. `test_the_command_says_what_it_does_not_look_at` in `aio_tools/tests/test_runs_code.py`.
4. `[FIXED]` nits:
   - a record that is no JSON or no mapping is a finding that names the file (found twice): `test_a_record_that_cannot_be_read_is_a_finding`, same file;
   - a `report` that is no mapping: `test_a_report_that_is_no_mapping`;
   - the other half of ruling 6, rows for nothing: `test_numbers_beside_a_row_for_nothing_are_not_written` in `test_runs_code.py`;
   - the key takes a book's folder from the registry: `test_a_book_is_looked_for_in_its_registered_folder` in `tests/test_site_check_memory.py`;
   - the reason given for `--no-renames`, and the comment in `ci-local.sh` on what is stored: words only, no test.
5. `[FIXED]` [py4kids session], nit: ruling 9 says what `acsl` costs. Words only.

### Round 2 (d5c7c882): CONSENSUS
- **[codex] gpt-6.1-terra: APPROVE;** the `[WONTFIX]` is accepted.

## Post-Execution Report

**Done (2027-01-02):** phases A to C as planned. Both gates are closed.
sep-003 B and sep-020 are merged in (`cc5bb299`); three lines on the new flag moved with their two tests to `tests/books/`. The py4kids session read that merge and approved it.

- **Comparison with sep-003 B** (`760c4ced`; later commits of it change texts only), empty output stores on both sides.
  Bundles: exit 0 with sep-003's list of measured times, 1,558 files. Without the list only those four outputs differ, and the two content hashes that follow from them.
  Sites and runner, both built from one content folder: exit 0 with no list, 5,046 files.
- **Records of the browser's Python:** `scripts/browser-runs.sh --check` exit 0; `aio-ml` 790 of 790 programs and 149 of 149 items with cases, `aio-dl` 25 of 25 and 6 of 6.
