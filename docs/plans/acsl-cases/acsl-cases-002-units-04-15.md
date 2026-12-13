# Plan acsl-cases-002 — Ten cases become a minimum; units 04–15 converted, and the conversion made book-complete

**Goal:** finish design 015's case rule for *Contest Python: ACSL* program exercises.
acsl-cases-001 (#189) built the whole mechanism and converted units 00–03.
This plan:
- **Part 1 (tooling):** makes ten cases a **minimum**, not an exact count, for every case item (author direction, below);
- **Part 2 (content):** converts units 04–15, the remaining 47 program exercises, and sets `complete: true` in `acsl/curriculum/fixture-cases.yaml`.

One plan, not the three content plans 001 sketched (`acsl-cases-002…004`), because each plan needs a full `ci-local.sh --all-books` run of several hours and the content is uniform.
`acsl-cases-005` (the checkpoints) and the `acsl-tryit-…` plans keep their names.

**Spec:** `docs/designs/015-test-cases-and-try-its.md` (v7.3), plan acsl-cases-001 (its author decisions of 2026-12-08, global constraints and recorded extension of design 015 apply, except as the author's 2026-12-12 direction below changes them), and `tools/cases.py`'s nine fixture case rules.

## The author's direction (2026-12-12): ten cases is a minimum

After plan v2 proposed trimming the three exercises with more than ten cases, the author said:
"shouldn't drop cases for the cause of 10 cases" and "We can make 10 cases a minimum".

**Recorded extension of design 015 (not an edit to it).** Design 015 D1 and the author's 2026-12-08 ACSL decision say each case item has exactly 10 cases, scored passed/10.
From this plan on, a case item has **at least 10** cases, scored **passed/N** over its own N cases; the 80% "done" rule applies to that share.
No existing case is removed to meet a count. Every existing item keeps its count (python-concepts and units 00–03 have exactly 10), so their content and revisions do not change.
The v2 trims, and the author's earlier choice of which `SUB` case to drop, are withdrawn.

## Survey (measured on `main` at `a6c2b4ca`, with units 04–15 opted in on a scratch copy)

`cases-check` gives 94 `FAIL:` lines, exactly two per exercise and nothing else:
fixture rule 1 (not exactly 10 pairs) and fixture rule 9 (the exercise is still tagged `check-fixtures`).
Rules 2–6 and 8 run only once rule 1's shape is right, so they are measured in Phase A, not now.

| Unit | Exercises (cases today) |
|---|---|
| 04 prefix-infix-postfix | ex16 (7), ex17 (7), ex21 (9), ex23 (5) |
| 05 bit-string-flicking | ex13 (4), ex14 (6), ex19 (8), ex21 (6) |
| 06 wdtpd-looping | ex7 (5), ex11 (5), ex17 (6) |
| 07 lisp | ex4 (**13**), ex13 (4), ex14 (3), ex20 (7) |
| 08 boolean-algebra | ex18 (7), ex19 (8), ex25 (8), ex27 (7) |
| 09 data-structures | ex7 (7), ex8 (6), ex16 (5), ex17 (6), ex21 (**12**) |
| 10 wdtpd-arrays | ex8 (6), ex14 (6), ex17 (6) |
| 11 fsas-regular-expressions | ex4 (5), ex12 (6), ex17 (5) |
| 12 graph-theory | ex17 (6), ex18 (5), ex23 (7), ex26 (5) |
| 13 digital-electronics | ex10 (4), ex11 (6), ex12 (6), ex18 (6), ex22 (6) |
| 14 wdtpd-strings | ex8 (7), ex13 (8), ex17 (9) |
| 15 assembly-language | ex4 (8), ex10 (6), ex11 (7), ex16 (8), ex17 (**11**) |

Totals: **166 new inputs** across 44 exercises. The three exercises with more than ten cases (unit-07 ex4: 13, unit-09 ex21: 12, unit-15 ex17: 11) keep all of them, under Part 1.
All existing `.in` files are canonical under rule 8, and no exercise has duplicate inputs ([opus] round 1 checked).

## Part 1: ten cases as a minimum (tooling)

Every place that assumes exactly ten, and its change:
- **`tools/cases.py`:** `CASE_COUNT` becomes the minimum (`MIN_CASES = 10`). The `cases.yaml` count rule ("needs exactly 10") becomes "at least 10". Fixture rule 1 becomes: N is the highest number among the folder's `.in`/`.out` files; the pairs must be exactly `1..N` with no gap, each `.in` with its `.out`, and N ≥ 10. A stray file beyond a gap fails rule 1 instead of being ignored (today `fixture_entry` builds `wanted` as `1..10` and silently skips `11.in`+). The other fixture rules already run per case.
- **Schema** `tools/export/schema/bundle.schema.json`: an item's `cases` keeps `minItems: 10` and drops `maxItems: 10`; the `case` def's `n` maximum rises from 10 to 1000, the runner request schema's existing bound (`runner/schema/request.schema.json`), and both authoring paths (`cases.yaml` and fixtures) enforce the same 1000 cap; the descriptions "One of an item's 10 test cases" and "The item's 10 test cases" say "at least 10". This is a minor step, **3.1.0 → 3.2.0**, migrated everywhere the version is named:
  `tools/export/__init__.py` `SCHEMA_VERSION`; the schema's own version constants; `site/src/lib/bundle.ts` `SCHEMA_ID`; the `BookFile` and `EntryFile` literals in `site/src/lib/types.ts`; the aio adapter `tools/aio/site_export.py`; the demo and aio-demo test bundles and `site/test/helpers/fake-book.ts`; the current-version assertions (`site/test/tryit-schema.test.ts`, `tests/test_site_schema.py`, `tests/test_site_timing.py`, `tests/test_tryit_export.py`, `tests/test_site_stdin_cases.py`); and the revision golden set following 001's pattern (`golden.json` gains a 3.2.0 set; `items-3.2.0.json`). The runner request envelope stays at its version. The site-check findings cache `CACHE_VERSION` (`tools/export/check.py`) goes 6 → 7 by the repository's convention of one step per schema step, with its pin in `tests/test_site_bundle.py`; `tests/site_consumer.py` and `tests/test_site_bundle.py` are checked for current-version assertions.
  Count-related test assertions follow the new rule: the `CASE_COUNT` imports and `isFullCaseRun` signature (`site/test/cases.test.ts`), and the old "needs exactly 10" error assertions (`tests/test_cases_format.py`, `tests/test_site_cases.py`). Revisions do not include the schema version, so no item revision changes across the step; a test shows it.
- **Site:**
  - `site/src/lib/check-model.ts`: `CASE_COUNT` → `MIN_CASES`; `isFullCaseRun(cases, total)` compares with the item's own case count. `casesOutcome` and `casesVerdictText` already take `total`.
  - `site/src/lib/mastery-score.ts`: `SCORED_CASES` goes. A case item carries its case count (`ProjectedItem.cases`, set by `mastery.ts` from the bundle item); a Check scores only when it ran all N cases, as passes/N. An event with fewer results than the item's count is a stopped run and is never scored; an event with more is never scored either.
  - `site/src/lib/entry.ts`: "Checked by running your program on N test inputs" uses the item's count; `TryitPanel` gains `cases` (the item's case count).
  - **The scoring call sites that read the page, not `mastery.json`:** `site/src/scripts/practice-pager.ts` (from `PracticeItem.astro`'s data attributes) and `site/src/scripts/toc.ts` (from `LessonToc.astro`'s Try-it links). Both gain a `data-cases` attribute (the item's case count) and pass it to `itemProgress`/`stepStatus`. A missing `data-cases` behaves as today (10), so a page built before this plan scores as before.
  - **Leak checks:** `site/test/helpers/stdin-cases-leak.ts`'s `cases.length !== 10` becomes "the projection's count equals the bundle item's count, and is at least 10"; the live leak test probes every fixture URL of an item, including `11.in`–`13.in`, for 404 (today it probes 1, 2 and 10).
  - **Generic site tests** that assume ten rows or `10/10`: the wrong-answer and answer-gating tests (`site/e2e/acsl-cases.spec.ts`, `site/e2e/checks.spec.ts`) derive their verdicts and row counts from each item's N, or are pinned explicitly to a ten-case item; the unit-00 done-rule tests and named python-concepts/Try-it fixtures keep their ten-case assertions.
  - **Comments and docstrings** that state the exact count, swept to "at least 10" / "all its cases": `tools/cases.py` (module docstring and `fixture_entry`), `tools/notebooks.py`, `tools/export/answers.py` (docstrings and the reason strings "its 10 cases"), `site/src/lib/types.ts` (`Case.n`, the `cases` field), `site/src/lib/pager.ts`, `site/src/lib/progress.ts`, `site/src/lib/mastery-score.ts` (module doc), `site/src/lib/check-model.ts` (the verdict example), `site/src/scripts/practice.ts`.
- **Tests:**
  - pytest: an 11-case `cases.yaml` entry and an 11-pair fixture exercise pass; a 9-case one fails; a gap (`1..9, 11`) fails rule 1.
  - vitest: an 11-case item scores passes/11 (11/11 = 1); the unit's done rule (every core item ≥ 0.8, `mastery-score.ts`) is tested separately: a unit whose only core item is at 8/11 (0.73) is not done, at 9/11 (0.82) it is; a stopped 10-of-11 run is never scored; the "How this is checked" line says 11; `scores.test.ts`'s `SCORED_CASES === CASE_COUNT` pin is replaced by these.
  - Schema: an item with 11 cases (`n` up to 11) validates; one with 9 does not.
  - vitest: the pager status and the Try-it contents glyph for an 11-case item through the `data-cases` path: 10/11 shows `91%` in the pager and `best 91%` in the Try-it contents, 11/11 is full, a stopped 10-of-11 run earns no score; a missing `data-cases` scores as 10, and existing python-concepts Try-its keep their scores.
  - Playwright: an ACSL exercise with more than 10 cases shows "k/N cases passed" with its own N, and its jump-list glyph shows done after N/N.
- **Other books' site output:** bundles of every other book, including `aio-ml` and `aio-dl` (whose adapter emits the same version), stay byte-identical once normalised; `mastery.json` and practice HTML gain only the new case-count field/attribute, and the report shows the dist diff for one other book is exactly that, after normalising the bundle content hash (the schema bump changes `release.content_hash`, which practice pages embed in their report links).

## Global constraints

- **Expected outputs are computed, never typed:** `py4kids-tools --book acsl --unit <u> fixture-outputs` writes each missing `.out` from the reference solver and refuses to overwrite a differing one.
- **Every expected output is checked independently:** a separate fresh Opus session, which never reads the solvers, writes a blind solution for each of the 47 exercises from its statement alone; it is run on all its cases, and any disagreement is triaged (a solver bug is an erratum; a blind-solution bug is noted). This replaces nothing in the content gate's own blind solving.
- **Content law:**
  - new inputs are original test data, never ACSL contest text;
  - statements do not change, and every new input respects its statement's stated constraints and input format;
  - a solver bug exposed by a new case is an erratum, recorded here with an `ERRATA.md` entry in the unit.
- **Existing cases stay as they are,** with one exception, listed in the report: narrowing an existing case's input (within its statement's constraints) when a naive correct solution would exceed the browser budget, as 001 did for Double Palindromes. A narrowed case's old `.out` is deleted first, so the writer recomputes it.
- **Case 1 stays the statement's sample** (rule 5); new cases are `k+1..max(10, k)`; the three exercises with more than ten get none.
- **Boundary-aware selection** for the new inputs: each constraint's edges, each branch of the statement, and inputs that separate the solution from common wrong answers.
- **Small domains:** an exercise whose statement allows fewer than 10 distinct valid inputs goes to the author (001's clause). None is expected.
- **No edits** to `python-concepts/` content or to design 015; tools, schema and site code change only as Part 1 lists.

## Phases

- **Phase 0: Part 1, the ten-case minimum** (tooling, with its tests above), committed and verified before any content.
- **Phase A: inputs and opt-in, unit by unit.**
  For each unit 04–15 in turn:
  1. Write the new `.in` files, from each statement, its existing fixtures and its solver. The author asked this session to do the work itself, so the active session writes the inputs (AGENTS.md lists test data under neither statements nor solutions; 001 used an Opus subagent).
  2. `fixture-outputs` for the unit writes the `.out` files; any refusal or solver failure is resolved, never overwritten by hand.
  3. List the unit in `fixture-cases.yaml` and retag its program exercises `check-fixtures` → `check-stdin-cases` (rule 9), together, so `cases-check` runs every fixture rule on it.
  4. `cases-check --unit <u>` has no `FAIL:`; an `unreachable.yaml` is added only where no input the statement allows reaches a solver line, each with its reason.
  5. Add 001's one-line release note to the unit's `teacher-notes.md`.

  Then `complete: true`, and a book-wide `cases-check`.
- **Phase B: timing, tests and attribution.**
  1. Refresh `tools/export/timings/acsl.json` with `export --measure`. Because this rewrites the whole cache, the report lists the checkpoints' shipped budgets before and after; they must not change beyond measurement noise.
  2. Test pins:
     - `site/e2e/acsl-cases.spec.ts`: the header comment (line 6), the test title "units 00-03 are converted", the unit list (all 16 units), `toHaveLength(21)` → 68, the per-item verdict test (title and the expected `10/10 cases passed (100%)`) → each item's `N/N`, the doc comment's "10/10"/"k/10", `fullMarks` writing `f.item.cases.length` results, and the per-item `toHaveLength(10)` (line 40) → at least 10, with the three larger items' own counts (13, 12, 11) asserted;
     - `site/e2e/checks.spec.ts`'s acsl line-exact `fixtures` test: pin it explicitly to a checkpoint item (checkpoint 01 question 8, whose case 5 output has several tokens on a line), so it no longer depends on which units are converted;
     - `tests/test_site_answers.py::test_real_sample_after_prose` builds unit-15 ex17's check from disk; it is re-run;
     - `tests/test_site_stdin_cases.py`'s opt-in tests use a synthetic book and keep their staged expectations.
     - `site/e2e/solvers.spec.ts` falls back to locally measured CPU time for `stdin-cases` items (001's behaviour); 47 more solvers now take that path, which the report notes.
  3. The units 04–15 rows of `companions/acsl-cases-001-attribution.md` (authored and gated in 001) are re-checked against the current notebooks; only real errors are fixed.
- **Phase C: verification (the named verification phase).**
  - `cases-check` for acsl: no `FAIL:`; `judge-check`, `teaching-check`, `site-check`, the slide audit and `build-pdf` pass for acsl.
  - The blind solutions (Global constraints) agree with every `.out`, or each disagreement is resolved and recorded.
  - A per-exercise table in the report: case count, the new inputs and the boundary or branch each covers.
  - **Browser budget.** For each candidate, a naive correct solution is timed on its heaviest case in the browser runner, and the report records the case, the measured time and the shipped per-case budget (`caseBudget(cpu_ms)`). Candidates are chosen by work, not only by input size: unit-04 ex23 (60 tokens), unit-05 ex13, ex19 (12-bit brute force) and ex21, unit-06 ex7 and ex17, unit-08 ex25 and ex27 (40 literals × 16 rows), unit-09 ex8 and ex16 (30-letter chains), unit-10 ex14 and ex17, unit-11 ex4, ex12 and ex17 (backtracking), unit-12 ex18, ex23 and ex26 (cycle enumeration), and unit-15 ex16 and ex17 (up to 10,000 instructions run).
  - **Revisions.** A merge-base/head bundle comparison shows that all 47 converted items change revision, and that every other item (other ACSL items, the ACSL checkpoints and the short answers) keeps its revision.
  - **Other books:** usaco-bronze, python-projects, python-concepts, aio-ml and aio-dl bundles are byte-identical once the schema version and `release.content_hash` are normalised.
  - **Site (Playwright, `acsl-cases.spec.ts`):** every converted item's reference solver scores N/N (its own count) in the browser, over all 68 items.
  - `scripts/ci-local.sh --all-books` solo, once `pgrep -f ci-local.sh` is empty.
- **Phase D: content gate, report, PR, merge, redeploy.**
  - Both reviewers apply `docs/content-review-gate.md`'s blind-solving duty to a sample of the converted exercises (together covering every unit), and review **every** final case set against its statement: the new inputs, the retained ones and each `unreachable.yaml` reason; and review Part 1's tooling diff.
  - After the merge, redeploy from an up-to-date `main` once `pgrep -f "build-release|deploy-pages"` is empty:
    `bash scripts/build-release.sh pdfs-2026-12-10`, `bash scripts/deploy-pages.sh site`, `pnpm -C site e2e:live`.

## Notes for the release

Students' earlier passes on the 47 converted items become "passed an earlier version" (design 015 D5); each converted unit's teacher notes say so.

## Out of scope

- Checkpoints (`acsl-cases-005`), Try-its (`acsl-tryit-…`) and statement rewrites.
- Tooling beyond Part 1. If another tooling change proves necessary, this plan stops and reports rather than expanding.
- Adding cases to python-concepts or units 00–03 items (they stay at 10).

## Plan Review

### Round 1 (9e8e48d7, v1)

- [codex] gpt-6.2-sol: **REJECT** (4 Must Fix, 1 Should Fix), all folded in v2:
  1. `[FIXED]` Fixture verification ran before opt-in → Phase A now lists and retags each unit, then runs `cases-check` on it.
  2. `[FIXED]` Trim trade-offs not explicit → the keep tiers and the named drops; the one forced loss went to the author.
  3. `[FIXED]` Browser count and the legacy line-exact test → Phase B.2 names the count 68 and pins `checks.spec.ts` to a checkpoint item.
  4. `[FIXED]` Full case-set review → Phase D reviews every final case set, trims and `unreachable.yaml` reasons.
  5. `[FIXED]` Budget and revision evidence → Phase C records case, time and budget per candidate (chosen by work), the revision comparison, and the checkpoints' budgets across `--measure`.
- [opus] Opus 5.5: **REJECT** (2 Must Fix, 3 Should Fix, 3 Nice to Have), all folded in v2:
  1. `[FIXED]` The trim rule could not be met for unit-07 ex4 → ordered keep tiers, the named drops, author decision on the lost spelling.
  2. `[FIXED]` "No rewrites" contradicted the budget rule → narrowing allowed only for the budget, with the `.out` deleted first.
  3. `[FIXED]` Phase order → per-unit opt-in and retag before `cases-check` (same as [codex] 1).
  4. `[FIXED]` Thin independent check → a blind solution per exercise from a separate Opus session, on all 10 cases.
  5. `[FIXED]` Test pins → named in Phase B.2.
  6. `[FIXED]` Vague budget candidates → listed in Phase C.
  7. `[FIXED]` Small-domain clause → carried over.
  8. `[FIXED]` Survey order → the table names the exercises.

### v2 (4b14d763) — superseded, not reviewed

Round 2 was dispatched on v2 and stopped when the author directed that no case be dropped and that ten be a minimum; v3 replaces v2's trim decision with Part 1.
Round-1 findings about trims ([codex] 2, [opus] 1) are resolved by the author's direction: nothing is trimmed.

### Round 2 (a095ce60, v3)

- [codex] gpt-6.2-sol: **REJECT** (4 Must Fix), all folded in v4:
  1. `[FIXED]` `case.n` maximum 10 → raised to the runner's 1000, enforced in both authoring paths.
  2. `[FIXED]` The pager and Try-it TOC readers lacked the count → `data-cases` through `PracticeItem.astro`, `LessonToc.astro`, both scripts; the "cannot happen" claim about mismatched counts corrected; 91%, stopped-run and python-concepts tests.
  3. `[FIXED]` Verification still assumed ten → `N/N`, blind solutions on all N cases, the leak helper and the live probe of fixtures 11–13, generic tests derive N or pin a ten-case item.
  4. `[FIXED]` Schema migration list → every version constant, literal, demo bundle and assertion named; aio books in the normalised comparison.
- [opus] Opus 5.5: **REJECT** (3 Must Fix, 3 Should Fix, 1 Nice to Have), all folded in v4:
  1. `[FIXED]` `case.n` maximum (same as [codex] 1), descriptions, an `n: 11` schema test.
  2. `[FIXED]` DOM-built scoring call sites (same as [codex] 2), fallback to 10 when `data-cases` is missing.
  3. `[FIXED]` The leak helper's hard-coded 10.
  4. `[FIXED]` `acsl-cases.spec.ts`'s per-item verdict, doc comment and `fullMarks`; Phase C's "N/N".
  5. `[FIXED]` The plan's own "all 10 cases" and "`k+1..10`".
  6. `[FIXED]` The comment and docstring sweep, listed file by file.
  7. `[FIXED]` Fixture rule 1 derives N from the highest file number; a stray file beyond a gap fails.
  - (8–10: the revision reasoning confirmed; the other-books dist diff is documented as exactly the new field.)

### Round 3 (3866a008, v4)

- [opus] Opus 5.5: **APPROVE WITH NITS**. All seven round-2 findings verified resolved against the code. Nits folded in v5:
  1. `[FIXED]` `CACHE_VERSION` 6 → 7 with its pin.
  2. `[FIXED]` Check `tests/site_consumer.py` and `tests/test_site_bundle.py` for current-version assertions.
- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix); all four round-2 findings closed. Folded in v5:
  1. `[FIXED]` The DOM tests conflated an item's score with the unit's done rule → the pager and contents show `91%` at 10/11; the done rule is tested on the unit at 8/11 and 9/11.
  2. `[FIXED]` The other-book dist comparison → the bundle content hash is normalised first.

### Round 4 (9e6bb7c2, v5) — CONSENSUS

- [codex] gpt-6.2-sol: **APPROVE**. Both round-3 findings closed; no new blockers.
- [opus] Opus 5.5: APPROVE WITH NITS at round 3 (v4); v5 changes only its two nits and [codex]'s two round-3 findings.

**Plan gate closed:** [codex] APPROVE, [opus] APPROVE WITH NITS; no open blockers.

## Content Review

### Review 1 (108d9ea9)

- [codex] gpt-6.1-terra: **REJECT**, in three passes (the first ran out of scope before the full case-set and tooling review, so those were re-dispatched as two narrower passes):
  - Blind solving: unit-04 ex16 10/10, unit-05 ex13 10/10, unit-06 ex7 10/10, unit-07 ex4 13/13, unit-08 ex18 10/10, unit-09 ex7 10/10, all agreeing with the shipped outputs. The five `unreachable.yaml` reasons agree with the solvers and the statements.
  1. `[FIXED]` Case sets: two **existing** inputs (from before this plan) broke the statements' `k <= 100`: unit-05 ex13 `2.in` (`LCIRC-102`) and ex14 `4.in` (`LCIRC-101`). They now use `LCIRC-97` and `LCIRC-96`, the same remainders for their 5-bit strings, so the expected outputs are unchanged (`fixture-outputs` wrote nothing; the blind solutions agree).
  2. `[FIXED]` Tooling: the Try-it contents score path (`toc.ts` reading `data-cases`) had no test of its own → its per-link scoring moved into `tryitLinkScore` (`mastery-score.ts`), which `toc.ts` calls; vitest drives it with link attributes (10/11 → `best 91%`, 11/11, a stopped 10-of-11 run, no `data-cases`, another revision), and `dist.test.ts` checks that every case item's built section and Try-it contents link carry `data-cases` with its own count.
- [opus] Opus 5.5: **APPROVE WITH NITS** (reviewed 108d9ea9, then re-checked the d5341548 delta).
  - Blind solving: every program exercise of units 10–15, 23 of them, all agreeing (unit-15 ex17 11/11, the rest 10/10). Every `.in` of units 04–15 validated by script against its statement (counts, ranges, well-formed expressions and netlists, graph rules, FSA pairs, the assembly `ACC` range and steps, byte hygiene): no duplicate or violation beyond [codex]'s two, whose fix is correct. All five `unreachable.yaml` reasons are correct. Heaviest naive case: unit-12 ex26 `9.in` by brute-force permutations, about 87 ms in CPython (an estimated 0.3–0.9 s in Pyodide, under the 1 s budget).
  1. `[FIXED]` Phase C evidence missing from the report → added after the CI run (below).
  2. `[FIXED]` "No existing case was changed" was stale after the unit-05 correction → reworded.
  3. `[FIXED]` Stale "ten" wording in the schema's `stdin-cases` description, `types.ts` and `tools/cases.py`'s rule 3–4 docstring.
  4. `[WONTFIX]` `isFullCaseRun` is used only by tests: `mastery-score.ts` is kept dependency-free (it imports nothing from `check-model.ts`, as its module comment requires), so it states the same rule inline; `scores.test.ts` keeps the two minimums equal.


### Review 2 (ad72b341) — CONSENSUS

- [codex] gpt-6.1-terra: **APPROVE**. Both review-1 findings closed (the replaced counts keep their remainders mod 5; `toc.ts` calls the tested `tryitLinkScore`); no new blocking problem in the delta.
- [opus] Opus 5.5: APPROVE WITH NITS at review 1; its nits are folded (ad72b341).

**Content gate closed:** [codex] APPROVE, [opus] APPROVE WITH NITS; no `[OPEN]` items.

## Post-Execution Report

**Shipped: ten cases became a minimum, and every ACSL unit is converted** (`fixture-cases.yaml` `complete: true`).

### Part 1: ten cases is a minimum (Phase 0, `e680eaf0`)

- `tools/cases.py`: `MIN_CASES = 10`, `MAX_CASES = 1000` (the runner's `case.n` bound). A `cases.yaml` entry needs 10 to 1000 cases. Fixture rule 1 takes N as the highest fixture number and needs `1..N` with no gap, N from 10 to 1000; before this plan `fixture_entry` read only `1..10` and silently ignored `11.in`+.
- Schema **3.1.0 → 3.2.0**: an item's `cases` is 10..1000 (`minItems: 10`, `maxItems: 1000`, matching the 1000 cap of both authoring paths rather than dropping the bound) and `case.n` goes up to 1000. Every version constant, literal, demo bundle and assertion follows; `CACHE_VERSION` 7. The revision golden gains a 3.2.0 set (3.1.0's items plus an 11-case item), computed by an independent Python implementation that first reproduces the 3.1.0 set exactly; no existing revision changes.
- Site: `isFullCaseRun(cases, total)`; `itemProgress` scores passes/N over the item's own count and never scores a run with a different count. The count reaches the scorers through `mastery.json` (`ProjectedItem.cases`), the practice page (`data-cases`) and the Try-it contents links; a missing count scores as 10, as before. The `stdin-cases` "How this is checked" line names the item's count.
- Tests: pytest (an 11-case `cases.yaml` entry parses; 9 cases fail; fixture rule 1 with 11 pairs passes, with 9, a gap or a stray `.out` fails; the schema takes 11 cases and refuses 9); vitest 623 (an 11-case item scores 10/11 = 91% and 11/11 = 1, a stopped 10-of-11 run scores nothing, 8/11 leaves the unit in progress and 9/11 makes it done, `data-cases` parsing and the fallback, the 3.2.0 revision golden); Playwright (`acsl-cases.spec.ts`: 68 items with their own counts, N/N for every reference solver, the 13-case item's verdict, rows, `data-cases` and jump-list glyph, every fixture URL including 11–13 is 404; `checks.spec.ts` pins the line-exact fixtures test to a checkpoint and derives the answer-gating verdict from N).

### Part 2: units 04–15 (Phase A, B)

- **166 new inputs** in 44 exercises; outputs written by the reference solvers (`fixture-outputs`); the three larger exercises keep all their cases (unit-07 ex4: 13, unit-09 ex21: 12, unit-15 ex17: 11). No existing case was narrowed; two existing unit-05 inputs that broke `k <= 100` were corrected with unchanged outputs (Content Review 1).
- 47 exercises retagged `check-stdin-cases`; units 04–15 listed; `complete: true`; book-wide `cases-check` and `judge-check` PASS.
- **`unreachable.yaml`** (5): unit-07 ex14 (`show` never receives an empty list: it only prints results of `cons`), and unit-12 ex17, ex18, ex23, ex26 (`spot` is only asked for letters the statements make vertices).
- **Independent check of every expected output:** a separate Opus session, given only the 47 statements, wrote blind solutions (all match their samples and the statements' prose examples). Run on all 476 cases, they agree with every `.out` under the judge's line rule: **0 disagreements**. No erratum.
- Timing cache re-measured: every ACSL item, checkpoints included, keeps `cpu_ms` 100 (budget 1 s per case); the slowest reference solver measures 91 ms per case. The checkpoints' budgets are unchanged (1000 ms before and after).
- Teacher notes: each converted unit says its program exercises now have at least ten test cases and earlier passes show as "passed an earlier version".

### Verification (Phase C)

- **`scripts/ci-local.sh --all-books`** on `2e6c13fa` (5 h 7 min, the machine shared and loaded): steps 1–5 green (registry and lint; 3023 unit tests passed, 2 skipped; the routed aio suite; notebook execution; curriculum checks including the fail-closed aio overlap scan; PDFs and editions). Step 6 failed on three Playwright tests:
  - two were this plan's own e2e bug (the larger exercises were looked up by `…/exercises/ex4`, but item keys are ids), fixed in `338a94f3`;
  - one was `runner.spec.ts`'s SharedArrayBuffer hang test, which fell back to the restart path under a load average of about 18. The branch does not touch the runner; the same test passed 2 of 3 times when re-run alone, and passed in the re-run below.

  The only change after `2e6c13fa` is the e2e spec file, so steps 1–5 stand. **Steps 6 and 7 were re-run verbatim** (`scripts/ci-local.sh`'s own commands) on `338a94f3`: vitest 691, runner 33, Playwright 282 passed (9 skipped), the offline site 25, its hooks 10, the browser solver shards 5, `pre-merge-guard`: OK — **green**. A first unrelated run on `2e6c13fa`'s predecessor failed in step 2 on two stale timing fingerprints (the corrected unit-05 inputs), fixed in `2e6c13fa`.
- **Revisions** (merge base `a6c2b4ca` vs the head's bundles, revisions computed by the independent Python implementation): of ACSL's 359 items, exactly the **47 converted items** of units 04–15 change revision; the other 312 (units 00–03, the checkpoints, every short answer) keep theirs.
- **Other books:** python-projects, python-concepts and usaco-bronze bundles are byte-identical once the schema version and `release.content_hash` are normalised. aio-ml and aio-dl differ only in three lesson outputs that print wall-clock timings (`0.0605 seconds`, `speedup ~44x`, `'seconds': 5.29`), which differ between any two exports; nothing else differs. ACSL's bundle shrinks from 717 to 97 files: converted items ship no fixture files.
- **Browser budget:** every one of the 47 independent blind solutions (written from the statements alone, plain brute force where the limits allow) was run through the practice page's Check on the built site, under the shipped per-case budget (`cpu_ms` 100, 1 s per case): **47/47 scored N/N** (12/12, 13/13 and 11/11 on the larger items). A Check took 19.6–27.6 s for its 10–13 cases, about 2 s per case, uniformly: each case runs in a fresh worker, so this is the worker's start, not the solutions' work. The slowest reference solver measures 91 ms per case in CPython.
- **Attribution (Phase B.3):** the units 04–15 rows of `companions/acsl-cases-001-attribution.md` hold: `tests/test_acsl_short_answer_concepts.py` passes on the converted notebooks; no row changed.
- `site/e2e/solvers.spec.ts` measures CPU time locally for `stdin-cases` items (001's behaviour); 47 more solvers take that path, and its shards passed.
- ACSL `cases-check`, `judge-check`, `teaching-check` (14 `WARN:`, as reviewed in 001), `site-check` (359/359 classified: answer 287, fixtures 4, stdin-cases 68) and `build-pdf` pass.

| Exercise | Cases | New inputs cover |
|---|---|---|
| u04 ex16 | 7→10 | the value floor −1000000; a 39-token, 20-deep stack; a negative base to the power 5, divided |
| u04 ex17 | 7→10 | a negative base to the 5th (−100000); a 39-token right-nested chain; an exponent of 0 inside a sum |
| u04 ex21 | 9→10 | ten letters (the maximum), some unused, giving a non-whole result |
| u04 ex23 | 5→10 | a number division; a left-nested chain; 59 tokens (the size edge) with all five operators; every operator once; multi-digit numbers |
| u05 ex13 | 4→10 | a 1-bit board; every command kind with `RCIRC` by the length; a shift by length−1 on 30 bits; 20 commands; a shift by exactly the length; `LCIRC-100` on 7 bits |
| u05 ex14 | 6→10 | three `NOT`s on one bit; ten operators with shifts by the length and more; `RSHIFT-29` on 30 bits; circulates that cancel |
| u05 ex19 | 8→10 | ten `NOT`s on 12 bits (one answer); a `NOT` under a shift (two answers) |
| u05 ex21 | 6→10 | ten 1-bit strings over all three binary operators; `NOT` of a shift by more than the length; `RCIRC-31` on 30 bits; left-to-right `XOR` with `AND` first |
| u06 ex7 | 5→10 | 7, 1000 (the upper edge), 4 (a power of two), 3, 999 |
| u06 ex11 | 5→10 | n > m with m = 1; n = 1 with m = 1000; 2 9; 50 999; n = m |
| u06 ex17 | 6→10 | the smallest n with m = 1; 10 6; 199 997 (prime m); 150 12 |
| u07 ex4 | 13 | none: it keeps all 13 (author, 2026-12-12) |
| u07 ex13 | 4→10 | 20 atoms (the size edge) mixing words and numbers; repeated atoms; a number first; 11 numbers; 20 letters; two atoms |
| u07 ex14 | 3→10 | X equal to L's only atom; 20 atoms; a word X; repeated numbers; mixed atoms; a one-atom list; a 12-number list |
| u07 ex20 | 7→10 | `CADDR` on 20 numbers; `CDDR` leaving one atom; `CADR` on the shortest list |
| u08 ex18 | 7→10 | the XOR column; 15 of 16 four-variable rows; one middle row of three variables |
| u08 ex19 | 8→10 | eight terms (the size edge) with repeats and a contradiction; a two-literal term |
| u08 ex25 | 8→10 | 40 literals (the size edge) over every operator; `XNOR` against `*` and `+` precedence |
| u08 ex27 | 8→10 | first difference at the last quadruple; two 40-literal expressions; `XNOR` vs `~A XOR B` (equivalent) |
| u09 ex7 | 7→10 | 100 commands (the size edge) on a queue; a single `POP` on an empty stack; words and numbers on a queue |
| u09 ex8 | 6→10 | 30 letters (the size edge, a chain then repeats); a balanced tree; two letters; a zigzag |
| u09 ex16 | 5→10 | two letters; a balanced tree; 30 letters; all-equal letters; three letters |
| u09 ex17 | 6→10 | 50 numbers (the size edge) on a max-heap; descending through 0 on a min-heap; −1000 and 1000; all equal |
| u09 ex21 | 12 | none: it keeps all 12 |
| u10 ex8 | 6→10 | 100 values (the size edge); alternating ±1000; a tie for the leader; two values |
| u10 ex14 | 6→10 | a 20 × 20 grid (the size edge); one middle value; 2 × 5 (no middle); 3 × 2 with negatives |
| u10 ex17 | 6→10 | 30 0; 30 30; 10 3; 20 19 |
| u11 ex4 | 5→10 | ten states with digits in their names, 30-symbol strings and an unused symbol; three final states including the initial; a single transition; digit symbols; 20 states × 5 symbols = 100 transitions with 20 strings |
| u11 ex12 | 6→10 | a 20-character pattern of `?`s; backtracking over `a*a*a*b` up to 20 letters; `z+y*`; an exact two-letter pattern |
| u11 ex17 | 5→10 | a 29-character pattern with every item kind; `.` alone; `[^a]*`; letter and digit classes with `+`; `x.*y` |
| u12 ex17 | 6→10 | 10 vertices and 27 edges; a directed two-cycle; a directed edge from the last letter; an undirected graph with an isolated vertex |
| u12 ex18 | 5→10 | 10 vertices, 25 edges; a one-edge graph; a vertex back to itself through two edges; a triangle with a two-cycle; 10 vertices back to a vertex |
| u12 ex23 | 7→10 | a cheap long path beating a direct 99; all weights 99 on a cycle; no path between two components |
| u12 ex26 | 5→10 | a two-cycle; one 8-cycle; no cycle; a dense 8-vertex graph with 22 edges; three two-cycles in a path |
| u13 ex10 | 4→10 | 100 lines (the size edge) over all eight gates; `BUFFER 1`; two `NOT`s; the full `NAND`, `XNOR` tables; mixed |
| u13 ex11 | 6→10 | 20 gates (the size edge) on four inputs; an output using only the last input; every gate type once; one input |
| u13 ex12 | 6→10 | 20 gates; only D used; `XNOR` of two inputs; an always-true four-input circuit |
| u13 ex18 | 6→10 | 20 gates wanting 1; a one-input circuit wanting 0; all 16 tuples; none of 16 |
| u13 ex22 | 6→10 | a difference only at (1,1,1,1); two identical 20-gate netlists; a difference at the first tuple; one input |
| u14 ex8 | 7→10 | 50 letters (the size edge); 49 vowels and one consonant; vowels at both ends |
| u14 ex13 | 8→10 | 50 letters with the longest run last; a three-way tie (the first wins) |
| u14 ex17 | 9→10 | 80 characters (the size edge) of single letters and spaces, a palindrome |
| u15 ex4 | 8→10 | 100 −100; −7 3 (a negative `A`) |
| u15 ex10 | 8→10 | −999999 (the lower edge); −10 (the loop stops after a zero digit) |
| u15 ex11 | 6→10 | 20 instructions (the size edge) through ±; −999999 (the lower edge); runs of spaces and `MULT =0`; exact negative divisions |
| u15 ex16 | 7→10 | 871 (the longest chain under 1000); 3; 512 (only halving) |
| u15 ex17 | 11 | none: it keeps all 11 |

