# Plan cases-003 — Ten test cases for units 4 and 7 (with their rewrites)

**v2.1** (2026-12-06) folds the round-2 nits. **Plan gate CLOSED (consensus, round 2).**
**v2** folded plan-review round 1 ([codex] REJECT: 2 MUST, 2 NIT; [opus] REJECT: 1 MUST, 5 NIT). Where this plan and the companion differ, **this plan wins**: it records each correction below.
**v1** was the first draft.

**Design:** `docs/designs/015-test-cases-and-try-its.md` (v7.3), §4 row **cases-002…**, the second of four case-set plans (units 4 and 7).
**Precondition:** cases-002 merged (its general sample-text rule and debug-starter shape are the precedent).
**Autopilot** per AGENTS.md and design 015 §1a.
**Companion:** `docs/plans/cases/cases-003-rewrites.md` is part of this plan and binding:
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

## Content Review

## Post-Execution Report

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

