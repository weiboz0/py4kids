# sep-003 — The AI tools get their own package, and the grader its own place

**Status:** plan gate, v1.
**Design:** 020 v11 (weiboz0/py4aio), D4 and step 1; the inventory of step 1, PR 4 and PR 5.
**Repositories:** py4kids (phases A and B), py4aio (phases C and D, its own branches and pull requests, same plan).
**Kind:** moves and renames. No book content, no change of what a student sees.
**Needs first:** sep-001 merged, because its comparison is this plan's main verification; sep-002 A. In py4aio: the roll-outs aio-012, aio-013 and aio-015 merged, because they add files to the old folder.
**Autopilot** per AGENTS.md. The py4kids session reviews each pull request before its merge.

## Why

Once `tools` comes from the submodule `base/`, a folder `tools/aio/` beside it can no longer be imported. [tried] So the AI tools become the package `aio_tools`, in both repositories, before the move.
One file of them, `case_program.py`, is part of the code runner: the page's Python worker loads it, and it grades program answers. It belongs to the runner.

## Phase A (pull request 1, py4kids) — the grader moves to the runner

- `tools/aio/case_program.py` becomes `runner/py/case_program.py`, byte for byte.
- At the old place a file of about ten lines loads it under its own module name, and under the plain name `case_program` too. The 24 places that import it stay as they are.
- `runner/src/worker.ts`, `runner/scripts/python-files.ts` and `runner/py/harness.py` look in one folder only.
- The fixture of the AI tests that `runner/test/harness-programs.test.ts` reads moves to `runner/test/fixtures/`; the AI tests read it there.

**Intended difference, written down for the comparison:** `harness.py` loses a search folder, so the worker's file, its hashed name, the runner's release id and its shell change once. Nothing else.

## Phase B (pull request 2, py4kids) — `tools/aio` becomes `aio_tools`

176 files renamed, 39 changed. [tried] Docs and the two books keep the old words.

**What search and replace does not do**

| Place | What | If forgotten |
|---|---|---|
| four modules with `parents[2]` | `parents[1]` | the default root is the folder above the repository, **silently** |
| five tests with `parents[3]`; four places that build the path from parts | one level, new name | fails aloud |
| `case_runs.py`: the module's name **inside generated program text** | the text stays byte for byte; phase A's plain name answers | the browser records of 155 items go stale, and `site-check` does not notice |
| `tools/ci_scope.py`, `aio_tools/ci_scope.py` | the new folder is routed like the old one | every stage skips a change of the AI tools, **silently** |
| `tools/export/check.py` | the new folder in the cache key of AI books | a cached pass survives a changed exporter, **silently** |
| `scripts/ci-local.sh` | the new folder is linted and tested | not linted, **silently** |
| `pyproject.toml` | both packages | works by accident in an editable install |
| the first line of both books' `parity-audit.yaml` | keeps the old path for now: the books are mirrored | the books would differ |

**The mirror check narrows in the same pull request** to the two book folders. After it a correction of a wrong answer in the AI books still has to exist in both repositories; the tools no longer. py4kids goes first: if py4aio renamed first, py4kids' old check would block every correction.

## Phases C and D (two pull requests, py4aio) — the same there

C is phase A without the page's files, which py4aio does not have. D is phase B with py4aio's own `ci-local.sh`, pinned lines of `test_integration.py` and `output/README.md`; its shell function `aio_tools` gets another name.
D comes after the last roll-out. A branch that is still open then is merged with `merge.directoryRenames=true`, which solved the trial merges without a conflict, and searched for `tools.aio` afterwards.

## Governance

`AGENTS.md` of both repositories names `tools/aio/`: in py4kids the sentence on the AI laws' checks, in py4aio the structure paragraph and the list of shared paths. The owner approved py4aio's change with design 020; the exact words are shown before D merges. py4kids' sentence is shown to the owner by the py4kids session. Until then a note in the plan says that the old name means the new folder.

## Tests

- No code, test or script names `tools/aio` or `tools.aio` except the listed texts (a test with that list).
- The hash of the generated program text is what it is today (`65756242cc878d79`).
- **Single changes against a good cache and the scope,** committed, uncommitted and untracked: a file of `aio_tools/`, its browser records, `runner/py/case_program.py`: the right stages run, the cached pass is refused. Each has a twin in which the routing is taken out and the test fails.
- The default root of each command, run from another folder, is the repository.
- A built wheel holds both packages.
- The mirror check: a changed book file is refused, a changed tool is not.

## Verification (named)

- **sep-001's comparison** of main and each phase: bundles equal for all six books; the site equal; the runner equal but for the difference that phase A names. For phase B nothing differs.
- `browser-runs.sh --check` in full after A and after B: no row goes stale.
- The six AI site suites and `tests/test_aio_cases_fixture.py`, which the ordinary run leaves out.
- `scripts/ci-local.sh --all-books` for B, a plain run for A; in py4aio `--all-books` for D.
- The number of tests run and skipped, by file, before and after.

## Way back

Revert the pull request. B's revert brings the old folder back whole. After D, the two repositories are reverted in the order py4aio, py4kids.

## Out of scope

The exporter chosen by content model and the declared runner (sep-004); roots of the other packages; scope and cache for everything else; the submodule.

## Plan Review
