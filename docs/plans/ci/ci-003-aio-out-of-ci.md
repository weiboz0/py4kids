# Plan ci-003 — The AI Olympiad books leave py4kids' CI

**v1** (2026-12-30) is the first draft.

**Origin:** the author, 2026-12-30: "let's remove aio related content from ci".
**Design:** design 014 D2, D4 and D9 (how the aio books run in this gate); split-001 and the author's decision of 2026-12-12 (the aio books live in `weiboz0/py4aio`, with a copy here as the site's source).
**Autopilot** per AGENTS.md.

## Why

A full `scripts/ci-local.sh --all-books` takes about four hours, and most of it is the aio suite, every aio notebook, the aio mutation checks and the aio PDFs and editions.
None of the changes made here touches those books.
`py4aio` holds the same books (on 2026-12-30 the trees `aio-ml`, `aio-dl` and `scripts/aio` are byte-identical in both repositories), and its own `scripts/ci-local.sh` runs all of these checks.
So this gate repeats work that the books' own repository does.

## Change

`scripts/ci-local.sh`, on every run and with `--all-books`:

| Step | Leaves | Stays |
|---|---|---|
| 1 | the aio catalog adapter's records and root validation | the check of `books.yaml`: an aio entry's `content_model`, `aio_round`, flags and `dependency_group` |
| 2 | `pytest tools/aio/tests` | the group-free suite, with its tests of the aio site export |
| 3 | aio hygiene, and the run of every aio notebook with its routes | — |
| 4 | the per-book and all-books aio checks, the overlap scan, register verification, generated evidence, the three mutation verifiers | `site-check` of the aio books |
| 5 | aio PDFs, aio editions and their routes, `publish_audit` | — |
| 6 | — | the site build with the aio books, and every site and browser test. The live site publishes these books, so their pages stay verified |

- The two probes (`--registry-probe`, `--solution-probe`) and the shell functions that only the removed parts use go too.
- **In place of the removed parts, one line per aio book in step 1:** `NOTE: aio-ml: its content is verified in weiboz0/py4aio, not here (plan ci-003)`. It is not a `SKIP`: nothing here is waiting for a plan.
- **A change to aio content here fails, unless it is a declared mirror.** Step 1 compares the branch with its merge base. If a file under `aio-ml/`, `aio-dl/`, `scripts/aio/` or `tools/aio/` changed (the site's own modules `site_export.py` and `site_outputs.py` excepted), the gate stops unless the environment names the verified commit of py4aio, `AIO_VERIFIED_IN=<commit>`, and prints it. So unverified aio content cannot reach `main` by accident. The check needs no network.
- **Tests:** `tools/aio/tests` keeps the tests of the aio tools and content, which run in py4aio. The tests there that read this gate's text or its probes (`ci_local_text.py` and its users) test parts that are gone here, so they are removed here only where they cannot pass; py4aio has its own copies. `tests/` files that pin the removed text are changed to pin the new text: `test_books.py`, `test_ci_scope.py`, `test_tools.py`, `test_guard_aio.py`, `test_variants_check.py` where they name it.
- `tools/aio/ci_scope.py` has no caller left here. It stays, because `tools/aio` is mirrored as a whole.
- `scripts/build-release.sh`, `build-site.sh`, `pre-merge-guard.sh`: unchanged.

## Documents

- `docs/designs/014`: a dated amendment under D2, D4 and D9 that points here.
- `docs/development-workflow.md` and `AGENTS.md` are governance. The author asked for the CI change, so two places that would become false are corrected, and nothing else: AGENTS.md "Verification" (the standing skip of the overlap scan, which no longer runs here) and "Content models" ("enforced by its own checks in `tools/aio/`", now in py4aio).

## Verification

- `bash -n`, and shellcheck where it is installed.
- `pytest` of the changed test files, and new tests: the NOTE for each aio book; a changed aio file fails without `AIO_VERIFIED_IN` and passes with it; the two site modules do not trigger it; a branch without aio changes prints no failure; no command of `ci-local.sh` calls `tools.aio` or `scripts/aio` any more.
- One full `scripts/ci-local.sh --all-books` of the new script, ALL GREEN, with its time.

## Risks

- **An aio fault that only this repository would show:** the site's export and pages of the aio books. They stay in steps 2, 4 and 6.
- **Drift between the two copies.** Before this plan nothing here compared them either. A content change is now refused unless it names the commit it mirrors.
- **The next PDF release.** `docs/publication/` releases are cut from CI's PDFs. The aio PDFs now come from a run in py4aio, or from `scripts/aio/build-book.sh` by hand. The next release plan must say which.

## Out of scope

- Removing the aio books, `tools/aio` or `scripts/aio` from this repository (the site needs them).
- Tooling only: no unit, project or checkpoint ships.

## Plan Review

## Content Review

## Post-Execution Report
