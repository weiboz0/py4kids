# Plan acsl-cases-002 — Units 04–15 to ten fixture cases, and the conversion made book-complete

**Goal:** finish design 015's ten-case rule for *Contest Python: ACSL* program exercises.
acsl-cases-001 (#189) built the whole mechanism and converted units 00–03.
This plan converts units 04–15, the remaining 47 program exercises, and sets `complete: true` in `acsl/curriculum/fixture-cases.yaml`.
It is a content plan: no tool, schema, exporter or site code changes.

One plan for twelve units, not the three plans 001 sketched (`acsl-cases-002…004`), because each plan needs a full `ci-local.sh --all-books` run of several hours and the content is uniform.
`acsl-cases-005` (the checkpoints) and the `acsl-tryit-…` plans keep their names.

**Spec:** `docs/designs/015-test-cases-and-try-its.md` (v7.3), plan acsl-cases-001 (its author decisions of 2026-12-08, global constraints and recorded extension of design 015 apply unchanged), and `tools/cases.py`'s nine fixture case rules.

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

Totals: **166 new inputs** across 44 exercises, and **6 cases to remove** from the three exercises with more than ten.
All existing `.in` files are canonical under rule 8, and no exercise has duplicate inputs ([opus] round 1 checked).

## Decision: trimming the three exercises with more than ten cases

Fixture rule 1 requires exactly the ten pairs `1..10`, and the author's 2026-12-08 decision is "exactly 10 each".
Cases are kept in this priority order, and dropped from the lowest tier first:
1. case 1 (the statement's sample, rule 5);
2. inputs quoted in the statement's prose;
3. one case per input variant the statement lists (operator spellings, command kinds);
4. each constraint edge (smallest and largest sizes and values);
5. each discriminator for a common wrong answer the teacher-notes or the statement name;
6. anything else needed for rule 4's line coverage.

A drop that loses a tier 1–4 property goes to the author.
The kept cases are renumbered `1..10` in their original order with `git mv`, so history follows them; the judge's verdict on the reference solver is unchanged (the kept fixtures are a subset).

| Exercise | Drop | Why |
|---|---|---|
| unit-07 ex4 | 6 `(EXP 7 0)`, 10 `(DIV 0 -5)`, 11 `(SUB -1000 1000)` | Tiers 1–3 plus coverage need 11 cases (all ten operator spellings, the whole and the decimal `DIV` results, an `EXP` that loops), so one spelling must go. **Author decision (AskUserQuestion, 2026-12-12): drop the `SUB` case**; subtraction stays tested by the `-` spelling in the statement's own example (case 2). Case 10 duplicates case 3's whole-quotient branch; case 6's zero-exponent edge is lost (tier 4), its lines are covered by case 7. |
| unit-09 ex21 | 3 (`KEYBOARD`, delete `O`), 7 (`BRAVE`, delete `B`) | Case 3 is a leaf deletion in the same tree as case 2. Case 7 is a root deletion with two children whose left child has no right subtree, as in case 1; case 12 keeps the deeper right-most descent. Case 9 is kept: it is the only tree with repeated letters. |
| unit-15 ex17 | 4 (power, base 3), 9 (`DIV` sign mix, positive `N`) | Case 4 runs the same program as case 5, which keeps the negative-base product. Cases 8 and 9 both separate rounding toward zero from rounding down; case 8 keeps it. Case 11 (`N = 1`, the loop exits at once) is kept as the size edge. |

## Global constraints

- **Expected outputs are computed, never typed:** `py4kids-tools --book acsl --unit <u> fixture-outputs` writes each missing `.out` from the reference solver and refuses to overwrite a differing one.
- **Every expected output is checked independently:** a separate fresh Opus session, which never reads the solvers, writes a blind solution for each of the 47 exercises from its statement alone; it is run on all 10 cases, and any disagreement is triaged (a solver bug is an erratum; a blind-solution bug is noted). This replaces nothing in the content gate's own blind solving.
- **Content law:**
  - new inputs are original test data, never ACSL contest text;
  - statements do not change, and every new input respects its statement's stated constraints and input format;
  - a solver bug exposed by a new case is an erratum, recorded here with an `ERRATA.md` entry in the unit.
- **Existing cases stay as they are,** with two exceptions, each listed in the report: the trims above, and narrowing an existing case's input (within its statement's constraints) when a naive correct solution would exceed the browser budget, as 001 did for Double Palindromes. A narrowed case's old `.out` is deleted first, so the writer recomputes it.
- **Case 1 stays the statement's sample** (rule 5); new cases are `k+1..10`.
- **Boundary-aware selection** for the new inputs: each constraint's edges, each branch of the statement, and inputs that separate the solution from common wrong answers.
- **Small domains:** an exercise whose statement allows fewer than 10 distinct valid inputs goes to the author (001's clause). None is expected.
- **No edits** to `python-concepts/`, design 015, tools, the schema or the site code.

## Phases

- **Phase A: inputs and opt-in, unit by unit.**
  For each unit 04–15 in turn:
  1. Write the new `.in` files (or trim, per the Decision), from each statement, its existing fixtures and its solver. The author asked this session to do the work itself, so the active session writes the inputs (AGENTS.md lists test data under neither statements nor solutions; 001 used an Opus subagent).
  2. `fixture-outputs` for the unit writes the `.out` files; any refusal or solver failure is resolved, never overwritten by hand.
  3. List the unit in `fixture-cases.yaml` and retag its program exercises `check-fixtures` → `check-stdin-cases` (rule 9), together, so `cases-check` runs every fixture rule on it.
  4. `cases-check --unit <u>` has no `FAIL:`; an `unreachable.yaml` is added only where no input the statement allows reaches a solver line, each with its reason.
  5. Add 001's one-line release note to the unit's `teacher-notes.md`.

  Then `complete: true`, and a book-wide `cases-check`.
- **Phase B: timing, tests and attribution.**
  1. Refresh `tools/export/timings/acsl.json` with `export --measure`. Because this rewrites the whole cache, the report lists the checkpoints' shipped budgets before and after; they must not change beyond measurement noise.
  2. Test pins:
     - `site/e2e/acsl-cases.spec.ts`: the header comment (line 6), the test title "units 00-03 are converted", the unit list (all 16 units) and `toHaveLength(21)` → 68;
     - `site/e2e/checks.spec.ts`'s acsl line-exact `fixtures` test: pin it explicitly to a checkpoint item (checkpoint 01 question 8, whose case 5 output has several tokens on a line), so it no longer depends on which units are converted;
     - `tests/test_site_answers.py::test_real_sample_after_prose` builds unit-15 ex17's check from disk; it still holds after the trim and is re-run;
     - `tests/test_site_stdin_cases.py`'s opt-in tests use a synthetic book and keep their staged expectations.
     - `site/e2e/solvers.spec.ts` falls back to locally measured CPU time for `stdin-cases` items (001's behaviour); 47 more solvers now take that path, which the report notes.
  3. The units 04–15 rows of `companions/acsl-cases-001-attribution.md` (authored and gated in 001) are re-checked against the current notebooks; only real errors are fixed.
- **Phase C: verification (the named verification phase).**
  - `cases-check` for acsl: no `FAIL:`; `judge-check`, `teaching-check`, `site-check`, the slide audit and `build-pdf` pass for acsl.
  - The blind solutions (Global constraints) agree with every `.out`, or each disagreement is resolved and recorded.
  - A per-exercise table in the report: case count, the new inputs and the boundary or branch each covers.
  - **Browser budget.** For each candidate, a naive correct solution is timed on its heaviest case in the browser runner, and the report records the case, the measured time and the shipped per-case budget (`caseBudget(cpu_ms)`). Candidates are chosen by work, not only by input size: unit-04 ex23 (60 tokens), unit-05 ex13, ex19 (12-bit brute force) and ex21, unit-06 ex7 and ex17, unit-08 ex25 and ex27 (40 literals × 16 rows), unit-09 ex8 and ex16 (30-letter chains), unit-10 ex14 and ex17, unit-11 ex4, ex12 and ex17 (backtracking), unit-12 ex18, ex23 and ex26 (cycle enumeration), and unit-15 ex16 and ex17 (up to 10,000 instructions run).
  - **Revisions.** A merge-base/head bundle comparison shows that all 47 converted items change revision, and that every other item (other ACSL items, the ACSL checkpoints and the short answers) keeps its revision.
  - **Other books:** usaco-bronze, python-projects and python-concepts bundles are byte-identical once the schema version and `release.content_hash` are normalised.
  - **Site (Playwright, `acsl-cases.spec.ts`):** every converted item's reference solver scores 10/10 in the browser, now over all 68 items.
  - `scripts/ci-local.sh --all-books` solo, once `pgrep -f ci-local.sh` is empty.
- **Phase D: content gate, report, PR, merge, redeploy.**
  - Both reviewers apply `docs/content-review-gate.md`'s blind-solving duty to a sample of the converted exercises (together covering every unit), and review **every** final case set against its statement: the new inputs, the retained ones, the three trims and each `unreachable.yaml` reason.
  - After the merge, redeploy from an up-to-date `main` once `pgrep -f "build-release|deploy-pages"` is empty:
    `bash scripts/build-release.sh pdfs-2026-12-10`, `bash scripts/deploy-pages.sh site`, `pnpm -C site e2e:live`.

## Notes for the release

Students' earlier passes on the 47 converted items become "passed an earlier version" (design 015 D5); each converted unit's teacher notes say so.

## Out of scope

- Checkpoints (`acsl-cases-005`), Try-its (`acsl-tryit-…`), statement rewrites, and any tooling change. If a tooling change proves necessary, this plan stops and reports rather than expanding.

## Plan Review

### Round 1 (9e8e48d7)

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

## Content Review

## Post-Execution Report
