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
Rules 2–6 and 8 run only once rule 1's shape is right, so they are measured after Phase B, not now.

| Unit | Program exercises | Cases today |
|---|---|---|
| 04 prefix-infix-postfix | 4 | 7 7 9 5 |
| 05 bit-string-flicking | 4 | 4 6 8 6 |
| 06 wdtpd-looping | 3 | 5 6 5 |
| 07 lisp | 4 | 4 3 7 **13** |
| 08 boolean-algebra | 4 | 7 8 8 7 |
| 09 data-structures | 5 | 5 6 **12** 7 6 |
| 10 wdtpd-arrays | 3 | 6 6 6 |
| 11 fsas-regular-expressions | 3 | 6 5 5 |
| 12 graph-theory | 4 | 6 5 7 5 |
| 13 digital-electronics | 5 | 4 6 6 6 6 |
| 14 wdtpd-strings | 3 | 8 9 7 |
| 15 assembly-language | 5 | 8 6 7 **11** 8 |

Totals: **166 new inputs** across 44 exercises, and **6 cases to remove** from the three exercises with more than ten.

## Decision: the three exercises with more than ten cases are trimmed to ten

Fixture rule 1 requires exactly the ten pairs `1..10`, and the author's 2026-12-08 decision is "exactly 10 each".
Neither design 015 nor acsl-cases-001 says how to choose which cases to drop, so this plan records the rule:
- case 1 (the statement's sample) is always kept;
- a case is dropped only if every line it covers and every distinct branch outcome it shows is also shown by a kept case;
  among such cases, the one closest to another kept case (same size class, same branch) goes first;
- the kept cases are renumbered `1..10` in their original order, with `git mv` so the history follows them;
- the judge's verdict on the reference solver is unchanged (the kept fixtures are a subset), and rule 4's coverage still passes.
The plan's report lists each dropped case and why it was redundant.

## Global constraints (from acsl-cases-001, unchanged)

- **Expected outputs are computed, never typed:** `py4kids-tools --book acsl --unit <u> fixture-outputs` writes each missing `.out` from the reference solver and refuses to overwrite a differing one.
- **Content law:**
  - new inputs are original test data, never ACSL contest text;
  - statements do not change, and every new input respects its statement's stated constraints and input format;
  - a solver bug exposed by a new case is an erratum, recorded here with an `ERRATA.md` entry in the unit.
- **Case 1 stays the statement's sample** (rule 5); existing cases 1..k are kept as they are (no rewrites), and new cases are `k+1..10`.
- **Boundary-aware selection** for the new inputs: each constraint's edges (smallest and largest sizes and values), each branch of the statement, and inputs that separate the solution from the common wrong answers the unit's teacher-notes name.
- **Browser budget:** a correct but naive solution must fit the per-case browser budget (the Double Palindromes lesson of 001); a largest-size case is checked against a naive solution, not only the reference solver.
- **No edits** to `python-concepts/`, design 015, tools, the schema or the site code.

## Phases

- **Phase A: inputs (content).**
  1. Per unit, read each program exercise's statement, its solver and its existing fixtures; write the new `.in` files `k+1..10` (or trim, per the Decision).
  2. `fixture-outputs` writes the `.out` files.
  3. Each exercise passes `cases-check` rules 1–8; an `unreachable.yaml` is added only where a solver line cannot be reached by any input the statement allows, each with its reason.
- **Phase B: opt-in and tags.**
  1. `fixture-cases.yaml`: units 04–15 listed, `complete: true` (its validity rule then requires every unit).
  2. Each converted exercise's heading tag `check-fixtures` → `check-stdin-cases` (rule 9).
  3. Each converted unit's `teacher-notes.md` gets 001's one-line release note.
  4. The timing cache `tools/export/timings/acsl.json` is refreshed (`export --measure`).
  5. Tests that pin the converted list follow it: `site/e2e/acsl-cases.spec.ts`'s unit list; any pytest pin found by `grep`.
- **Phase C: short-answer attribution check.** The units 04–15 rows of `companions/acsl-cases-001-attribution.md` were authored and gated in 001; they are re-checked against the current notebooks, and only real errors are fixed.
- **Phase D: verification (the named verification phase).**
  - `cases-check` for acsl: no `FAIL:`; `judge-check`, `teaching-check`, `site-check`, the slide audit and `build-pdf` pass for acsl.
  - A per-exercise table in the report: case count, new inputs, which boundary each new case covers.
  - Naive-solution budget: for each exercise whose largest case is near a size limit, a naive correct solution's browser time is within budget.
  - Other books: usaco-bronze, python-projects and python-concepts bundles byte-identical once schema version and `release.content_hash` are normalised.
  - Site (Playwright, `acsl-cases.spec.ts`): every converted item's reference solver scores 10/10 in the browser, now over units 00–15.
  - `scripts/ci-local.sh --all-books` solo, once `pgrep -f ci-local.sh` is empty.
- **Phase E: content gate, report, PR, merge, redeploy.**
  - Both reviewers solve a sample of the converted exercises blind (at least one per unit across the two) and check the new inputs against the statements' constraints.
  - After the merge, redeploy from an up-to-date `main` once `pgrep -f "build-release|deploy-pages"` is empty:
    `bash scripts/build-release.sh pdfs-2026-12-10`, `bash scripts/deploy-pages.sh site`, `pnpm -C site e2e:live`.

## Notes for the release

Students' earlier passes on the 47 converted items become "passed an earlier version" (design 015 D5); each converted unit's teacher notes say so.

## Out of scope

- Checkpoints (`acsl-cases-005`), Try-its (`acsl-tryit-…`), statement rewrites, and any tooling change. If a tooling change proves necessary, this plan stops and reports rather than expanding.

## Plan Review

## Content Review

## Post-Execution Report
