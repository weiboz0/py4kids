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
*On disk:* `worker-<hash>.js` and `main-<hash>.js` of the runner under new names, its `index.html`, and both `release.json` (one release id for both origins; the site's also names the runner's size). Nothing else.
*What sep-001's program prints for it* is another list, because it reads the two `release.json` by themselves and prints a renamed file only as "only in old" and "only in new": that list is made from a run on a throwaway build of A, read by both sessions, and then fixed.
*Inside the files,* which the program does not look at for renamed ones, a small script of this plan compares in full: the new worker equals the old one after the named edits to the Python text of `harness.py` and `program_runs.py`; `main` and `index.html` equal the old ones after the old addresses are replaced by the new; in both `release.json` only the release id, the sizes and the hashes that follow from these files differ. It is tried with an extra changed character in each file, and must find it.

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

No file that is built into the runner changes in B. Three scripts under `runner/scripts/` (`browser-runs.ts`, `case-runs.ts`, `rows.ts`) name files of the old folder that are right until B; they change in B and are in no build.

## Phases C and D (two pull requests, py4aio) — the same there

C is phase A without the page's files, which py4aio does not have: the move, the loading file, the routing of `runner/py/`, the wheel. Its fixture goes to `runner/test/fixtures/` too, so that both repositories have the same test. D is phase B with py4aio's own `ci-local.sh`, pinned lines of `test_integration.py` and `output/README.md`; its shell function `aio_tools` gets another name.
D comes after the last roll-out. A branch that is still open then is merged with `merge.directoryRenames=true`, which solved the trial merges without a conflict, and searched for `tools.aio` afterwards.

## Governance

`AGENTS.md` of both repositories names `tools/aio/`: in py4kids the sentence on the AI laws' checks, in py4aio the structure paragraph and the list of shared paths. The owner approved py4aio's change with design 020; the exact words are shown before D merges. py4kids' sentence is shown to the owner by the py4kids session. Until then a note in the plan says that the old name means the new folder.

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
   Decided: step 2 also runs `test_case_program`, `test_case_runs`, `test_cases`, `test_site_cases`, `test_site_runnable` and `test_ci_scope`, with the same group as the two before. No file was left out, because none of them reads py4aio's gate.
   `tests/test_ci_aio.py` fails when one of the eight is taken out again.
5. **The script that looks inside renamed files** refuses (exit 2) an old build without the named edits, and a file whose name does not fit its content.
   In its lines, `old` is the old text after the named changes.
   Whoever changes those lines of `harness.py` or `program_runs.py` again in A also changes the script's list. Accepted.

## Content Review

## Post-Execution Report
