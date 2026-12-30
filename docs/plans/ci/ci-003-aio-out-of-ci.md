# Plan ci-003 — The AI Olympiad books leave py4kids' CI

**v2** (2026-12-30) folds plan-review round 1 ([codex] REJECT, [opus] REJECT): the site-export tests stay, a checked mirror rule, the release procedure, the parts that must stay, no change under `tools/aio/`.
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

1. It takes the changed files from `tools.ci_scope.changed_files`: committed since the merge base, staged, unstaged, untracked, deleted, and both ends of a move. If git cannot tell, it FAILs.
2. The **mirrored paths** are `aio-ml/`, `aio-dl/`, `scripts/aio/` and `tools/aio/`, but for a list of this repository's own files: `tools/aio/site_export.py`, `site_outputs.py`, their two test files, and the three test files that name the gate (`ci_local_text.py`, `test_integration.py`, `test_r2_001_checks.py`). A later plan that adds such a file (design 019 plans one) adds it to the list, where a reviewer sees it.
3. With no changed mirrored path it prints one line and passes. This is every ordinary branch.
4. Otherwise it needs `AIO_VERIFIED_IN`, the full 40-digit SHA of a py4aio commit, and a local checkout that holds it (`AIO_CHECKOUT`, by default `../py4aio`). Each changed path must have exactly the content it has in that commit, or be absent from both. A malformed value, an unknown commit, a missing checkout or a difference FAILs, and names the path. No network is used.
5. That the commit passed `ci-local.sh --all-books` in py4aio cannot be seen from here. The plan or PR that carries the mirror records the SHA and that run, and the content gate checks it.

**Accepted risk:** a change of the `aio` dependency group in `pyproject.toml` or `uv.lock` is not compared, because the two lock files differ. It still meets the site's lessons, which step 6 runs. A plan that changes that group must say how py4aio verified it.

## Change 3: documents

- `output/README.md`: its opening lines on what CI builds, and "Publishing a release". Step 1 stays for the py4kids-model books. For the aio books, the release PDFs come from py4aio's `ci-local.sh --all-books`, ALL GREEN, at a commit whose `aio-ml/`, `aio-dl/`, `scripts/aio/` and `tools/aio/` equal this repository's (rule 2 above, checked with `python -m tools.aio_mirror --all`, which compares every mirrored path, changed or not). They are staged from that checkout's `output/`, by the same allowlist, after this checkout's `output/aio-*` has been removed, so that no old file can slip in.
- `docs/designs/014-aio-books.md` is shared with py4aio, whose rules ask for both copies to change together. It stays as it is. This plan is the record of the change here, and `docs/architecture/decisions.md` is not touched.
- Comments that would become false: `books.yaml:58–59`, `pyproject.toml:27`, the header of `ci-local.sh`.
- **AGENTS.md is not part of this plan** unless the author approves it: two of its sentences ("enforced by its own checks in `tools/aio/`", and the standing skip of the overlap scan) should then say that py4aio runs those checks. The duties themselves do not change. The author has been asked.

## Tests

- **Nothing under `tools/aio/` changes.** Its suite stays a mirrored copy that is not run here, but for the two site files. The probes and gate texts that some of its tests read exist in py4aio.
- `tests/test_books.py`: `test_ci_local_reads_content_model_separately_from_the_flags` pins `ROUND` and the printed `aio_round`; it pins `MODEL` alone afterwards.
- `tests/test_ci_scope.py`: one more assertion, that step 5 skips an aio book before either PDF command.
- New `tests/test_ci_aio.py`, on the script's text: the one permitted `tools/aio` command in step 2 and no other call of `tools.aio`, `scripts/aio` or `py4kids-tools aio`; the NOTE; every `is_aio` skip; no unused function or variable of the removed parts.
- New `tests/test_aio_mirror.py`, on small git repositories: no mirrored change; a changed, added, deleted, moved, staged and untracked path; each own file; equal content; other content; a malformed SHA, an unknown commit, no checkout, no merge base; `--all`.

## Verification

- `bash -n scripts/ci-local.sh`; the changed and new tests; the two aio site test files under `--group aio`.
- `python -m tools.aio_mirror` on this branch, and `--all` against py4aio's `main`.
- One full `scripts/ci-local.sh --all-books` with the new script, ALL GREEN, with the time of each step and whether `build/aio-outputs/` was warm.

## Risks

- **A fault of the aio pages:** steps 2, 4 and 6 still cover them.
- **Two sessions work on this script.** `feature/aio-005-runner` and a planned mirror PR touch `tools/aio`. Their session has this plan and the mirror rule.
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

## Content Review

## Post-Execution Report
