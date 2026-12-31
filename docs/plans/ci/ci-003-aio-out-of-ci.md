# Plan ci-003 — The AI Olympiad books leave py4kids' CI

**Plan gate CLOSED (consensus, round 4, 2026-12-30).** v4.1 folds the last nit.
**v4** (2026-12-30) folded plan-review round 3 ([codex] REJECT) and [opus]'s round 2 (APPROVE WITH NITS): the committed tree on an up-to-date branch is what is compared.
**v3** (2026-12-30) folded plan-review round 2 ([codex] REJECT): the whole mirrored tree is compared, git's exit codes find a change, fresh PDFs from py4aio, the duties that move.
**v2** (2026-12-30) folded plan-review round 1 ([codex] REJECT, [opus] REJECT): the site-export tests stay, a checked mirror rule, the release procedure, the parts that must stay, no change under `tools/aio/`.
**v1** (2026-12-30) was the first draft.

**Origin:** the author, 2026-12-30: "let's remove aio related content from ci".
**Design:** design 014 D2, D4 and D9 (how the aio books run in this gate); split-001 and the author's decision of 2026-12-12 (the aio books live in `weiboz0/py4aio`, with a copy here as the site's source).
**Autopilot** per AGENTS.md.

## Why

A full `scripts/ci-local.sh --all-books` takes about four hours, and most of it is the aio suite, every aio notebook, the aio mutation checks and the aio PDFs and editions.
`weiboz0/py4aio` holds the same books: on 2026-12-30 the trees `aio-ml`, `aio-dl` and `scripts/aio` have the same git hashes in both repositories, and in `tools/aio` only three test files differ, which name each repository's own gate.
Both reviewers confirmed that py4aio's `scripts/ci-local.sh` runs every check that leaves here.
Its overlap scan against the corpus, and the full run of every notebook and edition, need `--all-books` there.

## Change 1: `scripts/ci-local.sh`

| Step | Leaves | Stays |
|---|---|---|
| 1 | the aio catalog adapter's records, the comparison with them, root validation | the check of `books.yaml` as it is, aio entries included; the rule that an aio book has `dependency_group: aio`; the variant-source check and the lint |
| 2 | `pytest tools/aio/tests` as a whole | the group-free suite; **`uv run --group aio pytest -q tools/aio/tests/test_site_export.py tools/aio/tests/test_site_outputs.py`**: they prove that no answer leaks from the aio pages, against this repository's exporter |
| 3 | aio hygiene, the run of every aio notebook, its routes | — |
| 4 | the per-book and all-books aio checks, the overlap scan, register verification, step 4b | `site-check` of the aio books |
| 5 | aio PDFs, aio editions, their routes and audit | the py4kids-model books' PDFs and editions |
| 6 | — | the site build with the aio books and every site and browser test |
| 7 | — | the guard, with its rules for aio books |

- **Must stay in the script:** `MODEL`, `GROUP`, `is_aio`, `has_flag`, `book_run`, `scope_args`, `rendered` and `skipped`; the `is_aio … continue` in the loops of steps 2, 3 and 4.
- **Step 5 needs its skip moved:** an aio book must be skipped *before* `build-pdf.sh`. Deleting the `else` branch alone would run the py4kids builder on it.
- **Goes with its users:** `AIO_IDS`, `AIO_ROUNDS`, `AIO_ROOTS`, `ROUND`, `aio_tools`, the round lookups, `aio_registry_records`, `run_solution_notebook`, the edition routes, `all_books`, and the two probes.
- One line for each aio book in step 1, from the registry, never from an id: `NOTE: <book>: its content is verified in weiboz0/py4aio, not here (plan ci-003)`.
- `site-check` and the site build still run the aio lessons through `tools/aio/site_outputs.py`, so the `aio` group and the provisioned `reference/cache/` stay required. `build/aio-outputs/` is their cache.

## Change 2: aio content here must equal py4aio's

A new module `tools/aio_mirror.py`, called in step 1 of every run (`uv run python -m tools.aio_mirror`):

1. The **mirrored tree** is everything that git tracks under the folders of the books that `books.yaml` registers with `content_model: aio`, and under `scripts/aio/` and `tools/aio/`, but for a list of this repository's own files: `tools/aio/site_export.py`, `site_outputs.py`, their two test files, and the three test files that name the gate (`ci_local_text.py`, `test_integration.py`, `test_r2_001_checks.py`). A later plan that adds such a file (design 019 plans one) adds it to the list, where a reviewer sees it.
2. **Has it changed?** Limited to the mirrored tree by git's own path arguments and exclusions, and answered by exit codes and by whether NUL-separated output is empty, so no file name is parsed: does `HEAD` differ from the merge base with `origin/main`; does the index differ from `HEAD`; does the working tree differ from the index; is there an untracked file that is not ignored? Each is asked by itself, so no two changes can hide each other. Any git error, or no merge base, FAILs.
3. Nothing changed: one line, and it passes. This is every ordinary branch, and it needs no py4aio checkout. If one of this repository's own files changed, the line names it, as a reminder that py4aio holds a copy.
4. Something changed. Then all of this must hold, or it FAILs and names up to ten paths:
   - the mirrored tree is clean: nothing staged, unstaged or untracked. So `HEAD` is what is judged, and what is pushed;
   - the branch contains `origin/main`. So the squash merge lands exactly `HEAD`'s mirrored tree; the merge is pinned to that base already (`docs/development-workflow.md`, Step 6), and a `main` that has moved on means a new run. The check prints the SHA of `origin/main` that it used, to be compared with the base that the guard prints before the merge;
   - `AIO_VERIFIED_IN` is the full 40-digit SHA of a py4aio commit, in a local checkout that holds it: `AIO_CHECKOUT`, by default the folder `py4aio` beside this repository's main checkout, also from a worktree;
   - **the whole mirrored tree** of `HEAD` equals that commit's: the same paths, modes and blobs, in both directions. So a part of a verified change cannot be taken alone, and neither can two of them be mixed.
   No network is used.
   `--all` makes the comparison of point 4 also when nothing changed; it needs `AIO_VERIFIED_IN` too.
5. That the commit passed `ci-local.sh --all-books` in py4aio cannot be seen from here. The plan or PR that carries the mirror records the SHA and that run, and the content gate checks it.

**Accepted risk:** a change of the `aio` dependency group in `pyproject.toml` or `uv.lock`, or of the aio entries of `books.yaml`, is not compared, because those files differ between the repositories. It still meets the site's lessons, which step 6 runs. A plan that changes that group must say how py4aio verified it.

## Change 3: documents

- `output/README.md`: its opening lines on what CI builds, and "Publishing a release". Step 1 stays for the py4kids-model books. For the aio books, the release PDFs come from py4aio's `ci-local.sh --all-books`, ALL GREEN, at a commit whose `aio-ml/`, `aio-dl/`, `scripts/aio/` and `tools/aio/` equal this repository's (rule 2 above, checked with `python -m tools.aio_mirror --all`, which compares every mirrored path, changed or not). The steps, in this order:
  1. In py4aio, a clean checkout at that commit. Look at `output/aio-ml/` and `output/aio-dl/`, and remove the PDFs in them, so that every PDF there afterwards is new.
  2. `ci-local.sh --all-books` there, ALL GREEN, with **no** `SKIP` line for a PDF or an edition (it tolerates a missing toolchain).
  3. Compare the PDFs with the allowlist's inventory, which the section will list by pattern and count: every unit has a handout, every mock test a paper, each book its syllabus and its student editions. A missing one stops the release.
  4. Stage from that `output/`, by the same allowlist as today.
- **Which duties move, and what meets them.** For this repository, this plan replaces design 014's assignment of the aio checks to this gate (D2's steps 2 to 5, D4's fail-closed overlap scan with `--all-books`, D9's routing and budget). The duties themselves go on: py4aio's gate meets them, and the evidence for a change of aio content here is the SHA with its green `--all-books` run (Change 2, point 5). AGENTS.md's rule that a plan which changes aio content may not skip the overlap scan is met by the same run.
- `docs/designs/014-aio-books.md` is shared with py4aio, whose rules ask for both copies to change together. It stays as it is. This plan is the record of the change here; the next mirror PR amends design 014 in both. And `docs/architecture/decisions.md` is not touched.
- Comments that would become false: `books.yaml:58–59`, `pyproject.toml:27`, the header of `ci-local.sh`.
- **AGENTS.md is not part of this plan** unless the author approves it: two of its sentences ("enforced by its own checks in `tools/aio/`", and the standing skip of the overlap scan) should then say that py4aio runs those checks. The duties themselves do not change. The author has been asked.

## Tests

- **Nothing under `tools/aio/` changes.** Its suite stays a mirrored copy that is not run here, but for the two site files. The probes and gate texts that some of its tests read exist in py4aio.
- `tests/test_books.py`: `test_ci_local_reads_content_model_separately_from_the_flags` pins `ROUND` and the printed `aio_round`; it pins `MODEL` alone afterwards.
- `tests/test_ci_scope.py`: one more assertion, that step 5 skips an aio book before either PDF command.
- New `tests/test_ci_aio.py`, on the script's text: a list of permitted aio commands, which holds the one of step 2 now and to which a later plan adds its own, and no other call of the package `tools.aio.…`, of `tools/aio`, `scripts/aio` or `py4kids-tools aio` (`tools.aio_mirror` is another module); the mirror check stands in step 1 without a condition; the NOTE; every `is_aio` skip; no unused function or variable of the removed parts. And one test that runs the script up to the check, in an ordinary run and with `--all-books`, with a stand-in `uv` on `PATH` whose mirror command fails: it must end with that failure, before step 2.
- New `tests/test_aio_mirror.py`, on small git repositories: no mirrored change; a changed, added, deleted, moved, staged and untracked path; a name with quotes and non-ASCII letters; a staged change undone only in the working tree; **a committed change whose reversal is only staged**; a branch behind `origin/main`, where another mirror has landed; each own file; the whole tree equal; **a part of a verified change alone**; a file that only py4aio has; a changed mode; an ignored file on either side; a run from a worktree; a malformed SHA, an unknown commit, no checkout, no merge base; `--all` with nothing changed, equal and not.

## Verification

- `bash -n scripts/ci-local.sh`; the changed and new tests; the two aio site test files under `--group aio`.
- `python -m tools.aio_mirror` on this branch, and `--all` against py4aio's `main`.
- One full `scripts/ci-local.sh --all-books` with the new script, ALL GREEN, with the time of each step and whether `build/aio-outputs/` was warm. The worktree needs the provisioned `aio-ml/reference/cache/` first.

## Risks

- **A fault of the aio pages:** steps 2, 4 and 6 still cover them.
- **Two sessions work on this script.** `feature/aio-005-runner` and a planned mirror PR touch `tools/aio`. Their session has read this plan; it confirms that no check is missing in py4aio, and that its coming changes fit the rule (it will add one or two aio steps of its own here, for files that only this repository's runner can verify).
- `scripts/aio/verify-clean-checkout.sh` runs `ci-local.sh` in a clone. A pass here no longer speaks for aio content; the script says so in py4aio, where it belongs.

## Out of scope

- Removing the aio books, `tools/aio` or `scripts/aio` from this repository (the site needs them).
- Tooling only: no unit, project or checkpoint ships.

## Plan Review

### Round 1 (v1, 48d78055)

- [codex] gpt-6.3-astra: **REJECT** (5 Must Fix, 2 Should Fix, 1 Nit). [opus] Opus 5.6: **REJECT** (3 Must Fix, 5 Should Fix, 4 Nits). Both confirmed that py4aio's gate runs every check that leaves, and that the site's release path needs none of the removed steps.

Folded, by subject:
1. `[FIXED]` The tests that prove the aio pages leak no answer live in `tools/aio/tests` → those two files stay in step 2.
2. `[FIXED]` The plan broke its own mirror rule by editing `tools/aio/tests` → nothing there changes.
3. `[FIXED]` `AIO_VERIFIED_IN` proved nothing → the content is compared with the named commit; every kind of change counts; it fails closed.
4. `[FIXED]` The PDF release procedure would have been false → `output/README.md`, with py4aio's run as the source.
5. `[FIXED]` AGENTS.md without the author's word → out of the plan, and asked.
6. `[FIXED]` What must stay in the script, the moved skip of step 5, the cache → listed.
7. `[FIXED]` The tests that change → named; design 014 is shared, so it stays.
8. `[FIXED]` `--all-books` in py4aio, the dependency group, this repository's own files under `tools/aio` → stated.

### Round 2 (v2, 643701c9)

- [codex] gpt-6.3-astra: **REJECT** (3 Must Fix, 2 Should Fix, 1 Nit); five of eight round-1 findings closed.
  1. `[FIXED]` Must: a part of a verified change would pass → the whole mirrored tree is compared.
  2. `[FIXED]` Must: change discovery could miss quoted names and a staged change undone in the working tree → exit codes, NUL separation, index and working tree apart.
  3. `[FIXED]` Must: old PDFs in py4aio's `output/` → removed first, no skip, an inventory.
  4. `[FIXED]` Should: which duties move → stated.
  5. `[FIXED]` Should and Nit: the check in both modes; `tools.aio_mirror` is not `tools.aio`.

[opus] Opus 5.6 on v2: **APPROVE WITH NITS** (5 Should Fix, 6 Nits). Its first four points are the ones above, and the rest are folded in v4: `HEAD` as well as the working tree; the default checkout from a worktree; own files that changed are named; roots from the registry; `books.yaml` in the accepted risk; design 014 in the next mirror PR.

### Round 3 (v3, ef85872c)

- [codex] gpt-6.3-astra: **REJECT** (1 Must Fix, 1 Should Fix).
  1. `[FIXED]` Must: a committed change could hide behind a staged reversal, and two mirrors could mix on `main` → `HEAD` is compared, on a clean mirrored tree and a branch that contains `origin/main`.
  2. `[FIXED]` Should: the failure of the check was only read in the text → a test runs the script up to it.

### Round 4 (v4, f149fdfa) — CONSENSUS

- [codex] gpt-6.3-astra: **APPROVE WITH NITS**; its nit is folded. [opus] Opus 5.6: its round-2 **APPROVE WITH NITS** stands; its findings were folded in v4.

## Content Review

### Round 1 (bf51ef8b)

- [codex] gpt-6.1-terra: **APPROVE WITH NITS** (2 Should Fix, 1 Nit).
  1. `[FIXED]` `--all` passed on a branch behind `origin/main` → the branch must contain it whenever the trees are compared.
  2. `[FIXED]` An own file whose reversal is only staged was not named → each state is asked by itself.
  3. `[FIXED]` Nit: what `ci-local.sh` runs, in `output/README.md`.
- [opus] Opus 5.6: **APPROVE WITH NITS** (2 Should Fix, 4 Nits). It broke the check in a scratch clone in two ways.
  1. `[FIXED]` The caller's `GIT_` variables could hide a change or answer for another repository → they are dropped, with a test for each case.
  2. `[FIXED]` This repository could stand in for py4aio → refused, its worktrees and folders too.
  3. `[FIXED]` Nits: the comments in `pyproject.toml`, `books.yaml` and step 5; the open AGENTS.md sentences are a follow-up in the report.

### Round 2 (1ca76ddd) — CONSENSUS

- [opus] Opus 5.6: **APPROVE WITH NITS**; its two attacks fail now, and others it tried do too. `[WONTFIX]` a second clone of this repository named as py4aio, and git's replace refs: both take a deliberate wrong setting, and the recorded SHA with its run is checked by the content gate.
- [codex] gpt-6.1-terra: its round-1 **APPROVE WITH NITS** stands; its points are folded with tests.

**Content gate closed.** No `[OPEN]` items.

## Post-Execution Report

Branch `feature/ci-003-aio-out-of-ci`, merged into `feature/sav-006-variants-unit-07`, so that one full CI run and one PR carry both (see below).

### What shipped

- `scripts/ci-local.sh`: 604 lines become 310. The aio suite, notebooks, checks, mutation verifiers, PDFs and editions are gone; the site's side of those books stays.
- `tools/aio_mirror.py`: a change of the aio copy here must be a whole py4aio commit. On 2026-12-30 all 1,601 mirrored files equal py4aio `b36fe324`.
- `output/README.md`: how a release gets the aio PDFs.

### Verification

- A first full run of `1ca76ddd` reached the browser tests in 1 h 25 min; the old script was still building PDFs after three hours. Steps 1 to 5 passed: 3,453 unit tests in 32 min, the 82 aio site-export tests, every notebook, the curriculum checks, the PDFs; then 750 and 33 vitest tests.
- It ended red: 359 browser tests passed and 1 failed, `acsl-cases.spec.ts` "a passing Check and a correct short answer …". The page shows "Correct." just before it saves the result, and the test left the page in between. The test now waits until the form is free again. It passed 12 of 12 repeats before the change too, so only the order in the code shows the cause.
- The run that counts, on the merged branch: ALL GREEN on the merged branch at `525b88c9`, 2026-12-30, 16:31 to 19:28 (2 h 57 min): 5,538 unit tests (2 skipped) and the 82 aio site-export tests; every notebook, curriculum check, PDF and edition; 765 and 33 vitest tests; 420 browser, 26 and 10 offline tests; 314 reference solvers, 1,682 cases, no mismatch. One run covers ci-003 and sav-002 to sav-006.

### Deviations from the plan

1. One line of an unrelated browser test, above.
2. The full run and the PR are shared with sav-002 to sav-006, to save a second run of two hours.

### Follow-ups

- **AGENTS.md** still says that `tools/aio/` enforces the aio laws here and that `ci-local.sh --all-books` runs the overlap scan. The author has been asked. Until then those two sentences are out of date.
- The next mirror PR amends design 014 in both repositories.
- `practice.ts` could save a result before it shows the verdict.
