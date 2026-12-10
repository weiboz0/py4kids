# Plan cases-003 — Ten test cases for units 4 and 7 (with their rewrites)

**v2.1** (2026-12-06) folds the round-2 nits. **Plan gate CLOSED (consensus, round 2).**
**v2** folded plan-review round 1 ([codex] REJECT: 2 MUST, 2 NIT; [opus] REJECT: 1 MUST, 5 NIT). Where this plan and the companion differ, **this plan wins**: it records each correction below.
**v1** was the first draft.

**Design:** `docs/designs/015-test-cases-and-try-its.md` (v7.3), §4 row **cases-002…**, the second of four case-set plans (units 4 and 7).
**Precondition:** cases-002 merged (its general sample-text rule and debug-starter shape are the precedent).
**Autopilot** per AGENTS.md and design 015 §1a.
**Companion:** `docs/plans/cases/companions/cases-003-rewrites.md` is part of this plan and binding:
- §1 has the rewrite specs;
- §2 has the complete sample-text sweep, each item with its exact text and rewording;
- §3 has the unit-7 expression-case sketches;
- §4 has the domains.

It was measured on the notebooks at `46f88273`.

## Goal

Every case-able exercise in units 4 and 7 gets exactly 10 cases, and both units' `cases.yaml` have `complete: true`.
- **Unit 4:** 34 of 34, all `check-expected-output`, given-values form.
- **Unit 7:** 26 of 32, all `check-asserts`, expression form (`setup` + `expr` calls).

## Global constraints

- **cases-002's rules apply unchanged:**
  - the general sample-text rule (every case-able exercise's statement, context, `also_check` and hints describe givens generally; the sample value appears only in the worked sample; titles are kept with a note);
  - the debug-starter shape (a `no-exec` cell, then an **empty** answer cell);
  - the separate statement and solution sessions;
  - expected results always computed by the exporter.
- **Statement code blocks match the starters.** Every statement code block that shows the given values, or a broken program, is updated with its starter:
  - a given-values block opens with exactly the case-1 given lines (for example only `limit = 300` for Ex 19);
  - a debug statement's broken-program block equals its `no-exec` cell (the U02 18 precedent).

  C.4 checks both mechanically.
- If the content author finds an exercise outside the companion's lists that cannot give 10 distinct cases with results that are not all identical, autopilot stops and amends this plan through the gate.

## Phases

### Phase A — rewrites, reorders and rewordings (Opus: statements; separate Opus: solutions)

**Unit 4** (companion §1, §2):
- **Debug, the loop bound becomes the given:**
  - Ex 2: `last` ≥ 0; prints 0 through `last`; `observe: i`.
  - Ex 20: `stop` ≥ 1.
  - Ex 21 and 23: `last` ≥ 1; the same task with different bugs (NameError / IndentationError) is accepted.
  - Ex 22: declare `given: [n]`, with "counts down from `n` to 1".
  - The answer cells of Ex 20–23 are **emptied** to the precedent shape.
  - Each broken-program block in the statements of Ex 2, 20, 21 and 23 gains its new given line (`last = 5`, `stop = 5`, `last = 4`, `last = 3`).
- **Ex 9:** the solution reads its given (`while score <= last_score`); cases straddle the 4|5 and 8|9 thresholds.
- **Ex 33:** a new leading given `count` (1–16). `power = 1` and `exponent = 0` stay as accumulators **in the editor body** below the given, not "optionally". It prints `2^k = …` for k = 0…`count`−1, then `Total: <total>`.
  - The statement keeps its sentence "Build powers by doubling and add each to a total" verbatim; its `also_check` quotes it. This corrects companion §1.
  - Its given-values block shows `count = 8` instead of `power`/`exponent`.
- **Reorders:** Ex 19 and Ex 26 move `limit` before their counters, in starter and solution, and declare `given: [limit]`, so the counter is never a given and the redefinition check does not flag the `n = 1` students are asked to write.
  - Their statement blocks show only `limit = 300` / `limit = 50`.
  - Their case sets choose limits whose results differ, except deliberate boundary pairs (Ex 19: 300 and 323 share a result, and limits 1–3 share one, so use for example 5 or 10; Ex 26: 16 gives a new result, and 46/50 is a boundary pair).
- **Missing output:** Ex 13's statement adds its "is not a palindrome" output line.
- **Sample-text rewordings:** every item in companion §2, including:
  - Ex 25's "deposits 10 … for 8 weeks";
  - the unit header's "use the fixed given values … produce the exact output shown" becomes "produce the specified output for the given values; the worked sample illustrates the format";
  - Ex 31's "begins at 19";

  The titles Ex 31 *Probe Mission 19* and Ex 19 *First Square Over 300* are kept, each with its note.

**Unit 7** (companion §1, §3):
- **Ex 17** (a zero-argument `set_total` plus a printing `show`): **no signature change**. The repaired `show(value)` is the function that "gains a parameter" (design D1 case 4's first branch); `set_total`'s constant return is intentional.
  - Phase A adds to the statement: "`show` prints whatever value it is given".
  - Cases vary `show`'s argument, for example `show(5)` and `show(set_total() + 1)`, observing printed output.
  - A hard-coded `print(12)` fails, and the statement's "prints 12" for its own sample call stays true.
- **Ex 23** (module global `total = 100`): no signature change.
  - Every case's `setup` rebinds `total` to a varied value (D3 rule 8), and **every one of the ten cases** observes `(add_up(n), total)`, so a function that changes the global for any input is caught.
  - The worked sample shows that tuple form, and the statement's block shows the tuple's value (`(6, 100)` for `add_up(3)`). This corrects companion §3, which observed only `add_up(n)`.
  - The statement adds one sentence: "Check may set `total` to other values".
- **Ex 15** (`weekday_name`, 7 inputs): 7 `weekday_name` calls plus 3 `day_of_week`/combined calls. Companion §3's sketch of `weekday_name(day_of_week(31, 5))` is corrected to Sunday; expected results are computed by the exporter anyway.
- **Ex 1:** rectangle cases use positive sizes only (companion §3's `(0, 4)` and `(6, 0)` are dropped).
- **Ex 24:** "Check the intermediate `69.8` before rounding 21 Celsius" → a general wording.
- **Ex 2, 18 and 19 need nothing.** Statements that show a sample call's result keep it: the student's own top-level output is not scored.

### Phase B — case sets (the statements session)

- `unit-04-loops-and-counting/cases.yaml` and `unit-07-functions/cases.yaml`, each `complete: true`, with ten distinct cases per case-able exercise.
- Every branch and boundary is covered; each entry's comment names its boundaries.
- Case 1 is the worked sample.
- Unit 7 entries use the expression form. Its `setup` rebinds every global its `expr` reads.
- The companion §4 domains are respected:
  - U04 5 is exactly 1…10;
  - U04 12: positive `n` with a nonzero last digit (decided; checked by the domain script);
  - U04 14: limit ≥ 2·value;
  - U04 28: secret 1–100, excluding 50;
  - the lower bounds of U04 2, 10, 18, 20–23, 25, 26, 29, 33;
  - U07 12 and 30: n ≥ 2;
  - U07 13: 1–39; U07 14: months 1–12; U07 15 and 31: weekday 0–6, days 1–31;
  - U07 24: integer Celsius.

### Phase C — verification (named)

1. **Checks:** `cases-check` PASS (units 1, 2, 3, 4, 5 and 7 complete), with coverage per exercise.
2. **Notebook and site checks:** `teaching-check`, `exec-solutions`, hygiene, structure, cell-lint and site-check (including the `also_check` tie).
3. **Bundle comparison** (the C.5 method):
   - only units 4 and 7 change: their items' `given`/`cases`, the reworded statements, context, `also_check` and hints, and the rewritten or reordered exercises' starters, sample checks and answers;
   - nothing else.
4. **Domain script and sample-text scan** (the cases-002 C.4 method: whole tokens, titles skipped, listed exemptions), plus the statement-block check:
   - every given-values statement block (unit 4) opens with exactly its case-1 given lines;
   - for items **that have a `no-exec` cell**, the statement's broken-program block equals it. Unit 7's debug items have none, and their blocks stay as they are.
5. **Site:** vitest; e2e on one exercise per unit (a correct solution 10/10, a hard-coded answer lower; for unit 7, an expression case with `setup`); the dist leak test.
6. **`TMPDIR=/dev/shm bash scripts/ci-local.sh`** green; `pre-merge-guard.sh --pr` OK.
7. **The report records:** the rewrites, a per-exercise coverage table, every `unreachable:` with its reason, the scan exemptions, and the bundle comparison.

## Out of scope

Units 6 and 8–13 (cases-004, cases-005); Try-its.

This plan ships content, so Phase C is its named verification phase.

## Plan Review

### Round 1 — [codex] gpt-6.2-sol (2026-12-06), on v1
- **Verdict**: REJECT (2 MUST, 2 NIT).
  - Classifications agree; rewrites keep identity and closure.
  - U07 17 option A is sound; U07 23's setup satisfies rule 8; domains and verification are adequate.
1. `[FIXED]` MUST: U07 23's observation was inconsistent with the companion. → All ten cases observe `(add_up(n), total)`.
2. `[FIXED]` MUST: U04 33 dropped "Build powers by doubling and add each to a total". → Kept verbatim.
3. `[FIXED]` NIT: the U07 15 sketch result. → Sunday.
4. `[FIXED]` NIT: the unit-4 header's "exact output shown". → Reworded.

### Round 1 — [opus] Opus 5.5 (2026-12-06), on v1
- **Verdict**: REJECT (1 MUST, 5 NIT).
  - Measured empirically: counts, the complete rewrite list, `split_given` on new starters, rules 3 and 7, the case outputs, U07 17's repair test, U07 23's tuple with rule 8, and the domains.
1. `[FIXED]` MUST: statement code blocks (U04 2, 20, 21, 23 broken programs; 19, 26, 33 given-values blocks) were not listed or tied. → Global constraint, Phase A items, C.4 block check.
2. `[FIXED]` NIT: the U04 12 open choice. → Nonzero last digit, script-checked.
3. `[FIXED]` NIT: "optionally" for the U04 33 accumulators. → Kept in the editor body.
4. `[FIXED]` NIT: U07 17's citation and "prints whatever value". → Corrected; the sentence is added.
5. `[FIXED]` NIT: U07 1 degenerate rectangles. → Positive sizes.
6. `[FIXED]` NIT: U04 19 and 26 repeated results. → Distinct-result limits where possible.

### Round 2 — [codex] gpt-6.2-sol (2026-12-06), on v2
- **Verdict**: APPROVE WITH NITS (1 NIT). All round-1 findings are closed.
1. `[FIXED]` NIT: U04 19/26's example limits still duplicate results. → Corrected examples; boundary pairs allowed.

### Round 2 — [opus] Opus 5.5 (2026-12-06), on v2
- **Verdict**: APPROVE WITH NITS (3 NIT).
  - All 34 unit-4 statement blocks were checked: Phase A names every one that changes.
  - v2 introduces no defect, and autopilot can implement it without amending.
1. `[FIXED]` NIT: the C.4 block-check scope (unit 7 has no `no-exec` cells). → Limited to items with one.
2. `[FIXED]` NIT: Ex 19's example. → As [codex] 1.
3. `[FIXED]` NIT: U07 23's statement block. → It shows the tuple's value.

**Consensus (round 2):** [codex] APPROVE WITH NITS and [opus] APPROVE WITH NITS; nits folded into v2.1. The plan gate is CLOSED.

## Content Review

### Review 1 — [opus] Opus 5.5 (2026-12-07)
- **Verdict**: APPROVE WITH NITS. Blind solve of U04 2, 9, 19, 20, 21, 23, 26, 33 and U07 17, 23 agrees 10/10 each; named mutants are caught; distinct-result counts match.
1. `[FIXED]` U07 17: a correct `show` that also returns its value would fail. → "prints whatever value it is given and returns nothing". `af1a795a`.
2. `[FIXED]` The report lacked C.4 results and the exemptions. → Recorded. `af1a795a`.
3. `[FIXED]` U04 2's answer-cell wording. → "the empty answer cell". `af1a795a`.
4. `[FIXED]` The report header's count. → "60 case-able exercises". `af1a795a`.

### Review 1 — [codex] gpt-6.1-terra (2026-12-07)
- **Verdict**: APPROVE. No actionable defects (narrow-scope run).

**Consensus:** [opus] APPROVE WITH NITS (all fixed) and [codex] APPROVE.


## Post-Execution Report

**Status:** content written and verified on its branch (statements and case sets by one Opus session; solutions by a separate fresh session where needed). Recent commits:
```
5548c500 cases-003: units 4 and 7 case sets, rewrites, reorders and rewordings
b4b4999d cases-003: plan v2.1 with its binding companion (plan gate closed, 2-way consensus round 2)
46f88273 cases-002: units 1, 2 and 5 case sets, rewrites and sample-text generalisation
```

### What changed (units 4 and 7, 60 case-able exercises)
- Unit 4:
  - debug Ex 2, 20, 21, 23 take their loop bound (answer cells emptied); Ex 22 is declared;
  - Ex 9 reads `last_score`; Ex 33 takes `count`;
  - Ex 19 and 26 are reordered so `limit` is the given;
  - Ex 13 states its non-palindrome output;
  - the header and every sample value are generalised; statement blocks match the starters; domains are stated;
  - the real-version lines of Ex 9 and 25 are aligned with the new solutions.
- Unit 7:
  - Ex 17 tests `show`'s argument;
  - Ex 23 rebinds `total` and observes `(add_up(n), total)`;
  - Ex 24 takes whole Celsius, and its real program reads `int(input())`.
- Content-gate nits: U07 Ex 17 says `show` returns nothing; U04 Ex 2 points to the empty answer cell.

### Verification so far
- **Book-wide checks:** `cases-check` PASS, `site-check` PASS (391/391), `exec-solutions` (changed units), hygiene, structure and cell-lint PASS, and the `also_check` statement tie PASS.
- **Plan C.4 checks** (recorded 2026-12-06, after the content-gate nits):
  - **Domain script** (50 exercises, the companion §4 list): no violation. It covers U04 5 exactly 1…10; U04 12 positive with a nonzero last digit; U04 14 `limit` ≥ 2·`value`; U04 19 1 ≤ `limit` < 10000; U04 26 `limit` ≥ 2; U04 28 `secret` 1–100 except 50; U04 33 1 ≤ `count` ≤ 16; the lower bounds of U04 2, 10, 18, 20–23, 25, 29 and every positive-input exercise; U07 3, 5, 6, 8, 10, 11, 23, 29, 32; U07 12 and 30 `n` ≥ 2; U07 13 1–39; U07 14 months 1–12; U07 15 weekdays 0–6; U07 24 integer Celsius; U07 31 days 1–31 and weekday 0–6.
  - **Sample-text scan** (60 case-able exercises; case-1 given values (for the expression form, the literal arguments of case 1's calls) as whole tokens in the statement text before the worked sample, in `also_check` and in `answer_format`; titles skipped): unit 4 has no hit. Unit 7 has 12 hits, all exempt: Ex 6 "0, 1, 1, 2, 3, 5" (the sequence description); Ex 15 "0 for Sunday", "0–6" (domain); Ex 18 `print(area(5, 3))` and Ex 19 `print(triple(4))` prints `12` (the broken program's own call, kept by companion §2); Ex 23 `total = 100` (a program constant, kept by companion §2).
  - **Statement-block check:** all 34 unit-4 given-values statements open their first code block with exactly the case-1 given lines; the 5 items with a `no-exec` cell (U04 2, 20, 21, 22, 23) have a statement program block equal to it. No failure.
  - **Mutation checks:** this plan names none.
- **Site checks** (vitest, e2e on one exercise per unit, dist leak test): run in the combined ci-local run — its GREEN result below covers them (vitest 600/600, Playwright 222 passed).
- **`ci-local.sh`:** GREEN.
  One combined `scripts/ci-local.sh` run, on the top of the stacked branches, after rebasing onto `main`, by the author's decision of 2026-12-06.
  It ran on 2026-12-08 at `feature/cases-005` `67960bd3`, which contains this branch.
  - Steps 1–6 passed:
    - registry and lint;
    - the unit tests;
    - notebook execution and hygiene;
    - curriculum and assets (register verification 437/437);
    - the PDF build;
    - the site: vitest 600/600, runner 33/33, Playwright 222 passed, e2e:pwa 25 passed (9 hooks-only skipped), pwa-hooks 10 passed, plus 5 more.
  - Lighthouse medians: book page 0.97, lesson 0.98; accessibility and best practices 1.
  - Step 7, the pre-merge guard, flagged duplicate `docs/plans/cases` numbers.
    These came from the cases-003/004/005 companion files.
    Those files moved under `docs/plans/cases/companions/` (a docs-only rename).
    After the move, the guard passes on every branch, and `tests/test_guard.py` with the other plan-path tests passes 90/90.
- **Bundle comparison and publication baseline:** PASS, exactly as C.3 allows.
  The python-concepts bundle was exported with `python -m tools.cli --book python-concepts export` at the tip of `feature/cases-002` and at this branch, on 2026-12-08, and compared file by file and field by field.
  - 3 of 46 files differ: `book.json` only in its `release.content_hash` digest, and the entries of units 4 and 7.
  - Unit 4: all 34 items gain `given` and `cases`.
    - Reworded: `statement_md` (18 items), `also_check` (Ex 25, 26, 29), and the unit's exercise header (the intro prose, Phase A's "produce the specified output for the given values").
    - `starter`: the rewritten or reordered Ex 2, 19, 20, 21, 22, 23, 26 and 33 (Ex 22's answer cell emptied).
    - `answer_md`: the rewritten or reordered Ex 9, 19, 21, 23 and 33, and Ex 25's real program, which now reads both givens (the real-version alignment under "What changed").
    - No check changes.
  - Unit 7: 26 items gain `cases` (the expression form, so no `given`), and `statement_md` changes for Ex 17, 23 and 24.
  - Nothing else differs: no other entry, item, field, or `files/` asset.

  The python-concepts publication baseline is re-baselined only for files whose diff is this plan's intended content change.

### Coverage (per exercise, from `answers.case_runs`; every measured region fully covered, no `unreachable:`)
| Unit | Ex | Title | Form | Distinct results | Lines covered |
|---|---|---|---|---|---|
| 04 | 1 | Training-Lap Counter | given-values | 10 of 10 | 5/5 |
| 04 | 2 | Repair the Last Number | given-values | 10 of 10 | 6/6 |
| 04 | 3 | Fundraiser Running Total | given-values | 10 of 10 | 7/7 |
| 04 | 4 | Multiples-of-Four Count | given-values | 6 of 10 | 8/8 |
| 04 | 5 | Factorial Machine | given-values | 10 of 10 | 7/7 |
| 04 | 6 | Digit-Sum Scanner | given-values | 7 of 10 | 7/7 |
| 04 | 7 | Computed Stop: Collatz Steps | given-values | 10 of 10 | 8/8 |
| 04 | 8 | Shared-Tile Size | given-values | 6 of 10 | 6/6 |
| 04 | 9 | Score-Tier Census | given-values | 10 of 10 | 21/21 |
| 04 | 10 | Countdown Liftoff | given-values | 10 of 10 | 10/10 |
| 04 | 11 | Count the Digits | given-values | 5 of 10 | 6/6 |
| 04 | 12 | Reverse a Number | given-values | 10 of 10 | 7/7 |
| 04 | 13 | More Practice: Palindrome Number | given-values | 10 of 10 | 10/10 |
| 04 | 14 | More Practice: Doubling Past a Limit | given-values | 8 of 10 | 8/8 |
| 04 | 15 | More Practice: Sum of Even Digits | given-values | 7 of 10 | 12/12 |
| 04 | 16 | More Practice: Count the Odd Digits | given-values | 6 of 10 | 8/8 |
| 04 | 17 | More Practice: Largest Digit | given-values | 5 of 10 | 8/8 |
| 04 | 18 | More Practice: Loop-Built Star Bar | given-values | 10 of 10 | 7/7 |
| 04 | 19 | More Practice: First Square Over 300 | given-values | 10 of 10 | 8/8 |
| 04 | 20 | More Practice: Fix the Infinite Loop | given-values | 10 of 10 | 7/7 |
| 04 | 21 | More Practice: Fix the Missing Starting Value | given-values | 10 of 10 | 7/7 |
| 04 | 22 | More Practice: Fix the Missing Colon | given-values | 10 of 10 | 6/6 |
| 04 | 23 | More Practice: Fix the Unindented Body | given-values | 10 of 10 | 7/7 |
| 04 | 24 | More Practice: Lucky Sevens | given-values | 5 of 10 | 8/8 |
| 04 | 25 | More Practice: Savings Streak | given-values | 10 of 10 | 8/8 |
| 04 | 26 | More Practice: Triangular Numbers | given-values | 9 of 10 | 11/11 |
| 04 | 27 | More Practice: Decimal to Binary | given-values | 10 of 10 | 6/6 |
| 04 | 28 | More Practice: Guessing Robot | given-values | 10 of 10 | 19/19 |
| 04 | 29 | More Practice: Countdown Bars | given-values | 10 of 10 | 7/7 |
| 04 | 30 | Remainder GCD | given-values | 7 of 10 | 6/6 |
| 04 | 31 | Probe Mission 19 | given-values | 10 of 10 | 10/10 |
| 04 | 32 | Collatz Peak | given-values | 7 of 10 | 9/9 |
| 04 | 33 | Powers of Two | given-values | 10 of 10 | 14/14 |
| 04 | 34 | Count the Steps | given-values | 10 of 10 | 22/22 |
| 07 | 1 | Garden Border | expression | 10 of 10 | 1/1 |
| 07 | 2 | Repair the Ride-Cost Tool | expression | 9 of 10 | 1/1 |
| 07 | 3 | Exact-Multiple Test | expression | 2 of 10 | 1/1 |
| 07 | 4 | Score Span | expression | 9 of 10 | 4/4 |
| 07 | 5 | Total through an Endpoint | expression | 10 of 10 | 4/4 |
| 07 | 6 | Fibonacci Signal | expression | 9 of 10 | 7/7 |
| 07 | 8 | Triangle Picture | expression | 10 of 10 | 6/6 |
| 07 | 9 | Name Banner | expression | 10 of 10 | 2/2 |
| 07 | 10 | Least Common Multiple | expression | 9 of 10 | 6/6 |
| 07 | 11 | More Practice: Digital Root | expression | 6 of 10 | 8/8 |
| 07 | 12 | More Practice: Primes Below | expression | 8 of 10 | 9/9 |
| 07 | 13 | More Practice: Roman Numeral | expression | 10 of 10 | 17/17 |
| 07 | 14 | More Practice: Days in a Month | expression | 5 of 10 | 8/8 |
| 07 | 15 | More Practice: Weekday Name | expression | 9 of 10 | 14/14 |
| 07 | 16 | More Practice: Bar with a Default | expression | 9 of 10 | 1/1 |
| 07 | 17 | More Practice: Fix the Scope Bug | expression | 9 of 10 | 3/3 |
| 07 | 18 | More Practice: Fix the Missing Argument | expression | 9 of 10 | 1/1 |
| 07 | 19 | More Practice: Fix the Call Before Define | expression | 10 of 10 | 1/1 |
| 07 | 23 | More Practice: Two Totals | expression | 10 of 10 | 4/4 |
| 07 | 24 | More Practice: Rounded Fahrenheit | expression | 10 of 10 | 2/2 |
| 07 | 25 | More Practice: Distance Apart | expression | 9 of 10 | 1/1 |
| 07 | 26 | More Practice: Clamp a Score | expression | 6 of 10 | 1/1 |
| 07 | 29 | Euclid's GCD Tool | expression | 7 of 10 | 5/5 |
| 07 | 30 | Prime Gate | expression | 2 of 10 | 4/4 |
| 07 | 31 | Month Calendar | expression | 10 of 10 | 19/19 |
| 07 | 32 | Longest Collatz | expression | 10 of 10 | 15/15 |
