# Plan cases-002 — Ten test cases for units 1, 2 and 5 (with their rewrites)

**v3.1** (2026-12-06) folds the round-3 nits. **Plan gate CLOSED (consensus, round 3).**
**v3** folded plan-review round 2 ([codex] APPROVE WITH NITS: 4 NIT; [opus] REJECT: 1 MUST, 3 NIT).
**v2** folded plan-review round 1 ([codex] REJECT: 3 MUST, 2 NIT; [opus] REJECT: 3 MUST, 6 NIT).
**v1** was the first draft.

**Design:** `docs/designs/015-test-cases-and-try-its.md` (v7.3), §4 row **cases-002…**: case sets for the remaining units, a few per plan, including their D1 rewrites. This is the first of four. The grouping comes from the measured inventory (`scratchpad/inv/inventory.md`):
- **cases-002:** units 1, 2, 5;
- **cases-003:** units 4, 7;
- **cases-004:** units 9, 10, 13;
- **cases-005:** units 6, 8, 11, 12.

**Precondition:** cases-001 merged (the mechanism, `cases-check`, schema 2.2.0).
**Autopilot** per AGENTS.md and design 015 §1a.

## Goal

Every case-able exercise in units 1, 2 and 5 gets exactly 10 cases, and each of those units' `cases.yaml` has `complete: true`. Unit 5's pilot file (`complete: false`, Ex 2 only) becomes complete.
- Unit 1: 18 of 20 exercises are case-able.
- Unit 2: 22 of 23.
- Unit 5: 31 of 31.

All are `check-expected-output`, given-values form. No mechanism changes.

## Global constraints

- **Rewrites are listed below before writing (D1).** Each keeps its number, title, tags and concept closure, and its worked sample becomes case 1.
  - If the case-set author finds another exercise that cannot give 10 distinct cases with results that are not all identical, autopilot stops the content phase and amends this plan through the gate.
- **`len()` is not taught until unit 7,** so no rewrite sizes text with it.
- **Statements describe givens generally, in every case-able exercise of units 1, 2 and 5** (a scope rule, not only the listed items).
  - The statement says "Given `x`", with its meaning and valid range.
  - Context sentences, `also_check` entries and `answer_format` hints never state a sample value or a sample-dependent count.
  - The sample value appears only in the worked sample, so cases 2–10 never contradict the text.
  - This covers, among others, the unit-5 items measured in plan review round 2 (listed below).
  - Sample-specific `answer_format` hints (for example "3 lines") become general or are dropped.
  - Each exercise's own non-sample requirements, such as Unit 1 Ex 14's purpose comment, are kept.
- **Debug starters** use the established shape: the givens plus the broken program in a `no-exec` cell, followed by an empty answer cell (as U01 6 and U02 7 do today). `split_given` and the item starter (`tools/export/items.py`) handle it.
- **Process:**
  - statements, starters and `cases.yaml` come from one Opus session;
  - rewritten solutions come from a separate fresh Opus session that works from the published statements (AGENTS.md);
  - case expected results are always computed by the exporter.

## Phases

### Phase A — rewrites and declarations (Opus: statements; separate Opus: solutions)

**Unit 1**
- **Ex 6 *Repair the Badge*** (debug, the no-exec plus empty-cell shape): a new given, `badge_type` (str). The broken line becomes `print(badge_type + " badge ready!)`, and the repaired program prints `<badge_type> badge ready!`. The sample is `"Visitor"`. The SyntaxError lesson is kept.
- **Ex 14 *Escape Poem*** (no input): the givens `first_line`, `second_line` and `ending` (str). The program builds one string with `\n` and `\n\t` escapes and prints it once. It keeps its purpose-comment requirement.
- **Ex 17 *Fix the NameError*** (debug, the no-exec plus empty-cell shape): `favorite` (str) becomes the given, and the no-exec cell holds the broken `print(Favorite)`.
- **Ex 18 *Triple-Quote Cat*** (no input): the picture stays one triple-quoted string, printed as before. After it comes a caption line, `print(f"{name} says hi")`, with the given `name` (str).
  - This uses only u01 string-literal, triple quotes and f-string, in separate statements.
  - An f-string over triple quotes is deliberately avoided, because the lessons never show that pairing.
  - Its `answer_format` hint (three lines) becomes four lines.
- **Unit 1 notes:** Ex 6, 14, 17 and 18's "No real version: … fixed art" notes are updated to name the givens.
- **Ex 20:** declare `given: [activity_name, room_name]` only.

**Unit 2**
- **Ex 7** (debug, already the no-exec plus empty-cell shape): `given: [age]`. The statement's required output becomes `Age: <age>` (it was "exactly `Age: 12`"); the `str()` repair and the sample age 12 are kept.
- **Ex 18 *Read the ValueError*** (no input): the given `price_text` (str, a decimal such as `"6.25"`). The broken `print(int(price_text))` is repaired with `float()`. It becomes debug in the no-exec plus empty-cell shape, and the statement's "Put the repaired instruction in the starter cell" now refers to the answer cell.
- **Ex 21 *The 1089 Trick*:** today every valid input prints `1089`, so all ten results are identical. The program now prints its working in two f-string lines, `841 - 148 = 693` then `693 + 396 = 1089`.
  - The trick's constant still ends every case.
  - Cases include a difference of 99 (for example 312 and 201).
  - The statement adds one sentence: a reverse with a leading zero is printed without it (`210 - 12 = 198`).
- **Ex 16 *Box Banner* and Ex 23 *Framed Title*:** no task rewrite, but the statements are reworded:
  - 16: "Given an 8-character `title`" (the example `STAR LAB` stays only in the worked sample);
  - 23: "Given `title` and `width`, where `width` is the title's length plus 4" (today it states `width = 11` and the literal middle row).

  The domain stays unbounded, so 10 distinct cases exist without `len()`. Every case keeps title length 8 (16) and `width == len(title) + 4` (23); a Phase C script asserts this mechanically (`cases-check` cannot).
- **Floats:** cases for Ex 3 (`/`), Ex 8 (`* 2`) and Ex 22 (`:.2f` rounding, for example 2.675) avoid values whose printed float or rounding would surprise a student.

**Unit 5:** Ex 3, 4, 7, 27 and 28 (no input) take the given `upper` (int; "1 through `upper`" is inclusive), replacing the literal bound.
- **Ex 3:** multiples of 4; sample `26` → `Count: 6`.
- **Ex 4:** FizzBuzz to `upper`; sample `18` (today's interval); cases include 14, 15, 16, 30 and 31.
- **Ex 7:** nested ifs; sample `12` → `Count: 2`.
- **Ex 27:** an even-number sum, `range(2, upper + 1, 2)`; sample `20` → `Sum: 110`; odd bounds are allowed.
- **Ex 28:** primes, with bounds on primes (13, 23).

Any literal `range` header in a statement or `also_check` is reworded, so the stop bound is the student's choice (the cases-001 unit-5 Ex 2 precedent). The "real version" notes are updated to read `upper`.

**Statement rewordings, no task change.** These exercises already read their givens, but their text or `also_check` hard-codes the sample:
- **U02 Ex 3:** "**Four** teammates share" → "the `teammates` share".
- **U05 Ex 17:** `also_check` "build the four pyramid rows" → "build one row per level"; the fixed row-count hint is generalised.
- **U05 Ex 19:** "Use a `for` loop over 1 through 20" → "… over 1 through `limit`" (statement and `also_check`).
- **U05 Ex 21:** "print `28 is perfect`" → "print `<n> is perfect`" (and its other branch likewise).
- **U05 Ex 24:** "`a < b < c <= 20`" → "`a < b < c <= limit`".
- **U05 Ex 31:** "`row` from 0 through 4" → "`row` from 0 through `rows - 1`" (statement and `also_check`; the declared given is `rows`).
- **U05 Ex 11:** "from four to one" → "from `height` down to one". **U05 Ex 26:** "make 50 cents" → "make `target` cents" (the existing given names).
- **Titles that name the sample** (U05 Ex 6 *Four-by-Four Times Table*, Ex 30 *Primes up to 50*, U04 31 later) keep their titles (D1 keeps titles). The statement's first line notes that the title describes the worked sample.
- **"Exactly as shown" requirements** (U01 Ex 13 and 20, U05 Ex 25) are generalised to describe the format; the worked sample stays as it is.
- **Domains:**
  - U05 Ex 10 takes positive **even** starts (an odd start would print odd numbers);
  - U05 Ex 9's domain is exactly n = 1…10, so its 10 cases are {1, …, 10}.
- **Recorded, not changed:** U01 Ex 19 varies only badge 1; badge 2 is fixed by its task.
- **Further unit-5 items under the general rule** (measured in plan review round 2):
  - **"Given `x = v`" specifications** become "Given `x`":
    - Ex 1 `n`; Ex 6 `table_size`; Ex 8, 11, 12, 15, 17 `height`; Ex 10 `start`;
    - Ex 13 `width`/`height`; Ex 14 `size`; Ex 16 `size`; Ex 18 `rows`;
    - Ex 20 `limit`; Ex 21 `n`; Ex 22 `n`; Ex 23 `start`/`end`;
    - Ex 25 `heads`/`legs`; Ex 26 `target`; Ex 29 `size`; Ex 30 `limit`; Ex 31 `rows`.
  - **Context sentences:** Ex 3 "in the first 26 games" → "in the first `upper` games"; Ex 28 "from 2 through 20" → "from 2 through `upper`".
  - **`answer_format` hints:** Ex 12, 13, 15 "four lines", Ex 16 "five lines" and Ex 29 "six lines" become a general description (for example "one line per row").
  - **`also_check`:** Ex 4 "Use a `for` loop over 1 through 18" → "… over 1 through `upper`".
- **Domains (case sets must respect them; checked in C.4):**
  - U05 Ex 25: only solvable (heads, legs) pairs;
  - U05 Ex 13 (*Hollow Box*): `width`, `height` ≥ 2;
  - U05 Ex 16 (*Diamond*): `size` ≥ 1, with 1 included on purpose as the smallest diamond;
  - U05 Ex 26: `target` a positive multiple of 5 (stated in the statement), so every case counts real ways.
- **Wording fits the new output:**
  - U01 Ex 18: "the indent on the cat's last row is one space; then the caption line";
  - U02 Ex 21: "print the sum of the difference and its reverse" and "treated as `099`, whose reverse is `990`" are reworded for the two-line output; the 99 case prints `99 + 990 = 1089`.

### Phase B — case sets (the same statements session)

- `python-concepts/units/unit-01-output-and-variables/cases.yaml`, `unit-02-numbers-and-arithmetic/cases.yaml` and the completed `unit-05-for-and-range/cases.yaml`, each with `complete: true`.
- Ten distinct cases per case-able exercise, chosen on every branch and every numeric boundary in the statement. Each entry's comment names its boundaries.
- Case 1 is the worked sample.

### Phase C — verification (named)

1. **Checks:** `cases-check` PASS on python-concepts (units 1, 2, 3 and 5 complete), with coverage per exercise.
2. **Notebook and site checks:** `teaching-check`, `exec-solutions`, hygiene, structure, cell-lint and site-check.
3. **Bundle comparison** (the site-ux-001 C.5 method). Only units 1, 2 and 5 change:
   - their items' `given`/`cases`;
   - under the general rule, any case-able exercise's statement, context sentences, `also_check` and `answer_format`; the rewritten exercises' starters, sample checks and answers as well;
   - nothing else in any unit or book.
4. **Domain script:**
   - U02 Ex 16: title length 8;
   - U02 Ex 23: `width == len(title) + 4`;
   - U05 Ex 10: starts positive and even;
   - U05 Ex 25: every pair solvable;
   - U05 Ex 13: `width`, `height` ≥ 2;
   - U05 Ex 16: `size` ≥ 1;
   - U05 Ex 26: `target` a positive multiple of 5.

   A sample-text scan of every case-able exercise also fails if a statement, `also_check` or hint quotes a case-1 given value outside the worked sample. It matches whole tokens (so a `4` never flags `% 4`), and skips the `###` title heading and its note (titles are kept by D1). It exempts constants that are not given values (for example a fixed `10`-wide border) and an example value the plan itself requires (for example U02 Ex 18's "a decimal such as `"6.25"`"); each exemption is listed in the report.
5. **The `also_check` to statement tie** (`tools/export/answers.py` `statement_tie_findings`, run by site-check) passes after the rewordings.
6. **Site:**
   - vitest;
   - e2e on one exercise per unit: a correct solution scores 10/10, and a single hard-coded print scores fewer;
   - the dist leak test.
7. **`TMPDIR=/dev/shm bash scripts/ci-local.sh`** green; `pre-merge-guard.sh --pr` OK.
8. **The report records:** the rewrites, a per-exercise coverage table, every `unreachable:` with its reason, and the bundle comparison.

## Out of scope

Units 4 and 6–13 (cases-003…005); Try-its (tryit-001…).

This plan ships content, so Phase C is its named verification phase.

## Plan Review

### Round 1 — [codex] gpt-6.2-sol (2026-12-06), on v1
- **Verdict**: REJECT (3 MUST, 2 NIT). The listed rewrites keep their tasks and concept closure; the case-able counts (71) agree; the verification phase is valid.
1. `[FIXED]` MUST: U05 17, 19, 21, 24 and 31 hard-code sample bounds and results. → Statement rewordings list.
2. `[FIXED]` MUST: U02 Ex 7 requires exactly `Age: 12`. → `Age: <age>`.
3. `[FIXED]` MUST: the bundle allowlist was too narrow. → C.3.
4. `[FIXED]` NIT: keep U01 14's comment requirement; sample-specific hints. → Global constraints and Ex 18.
5. `[FIXED]` NIT: the U05 Ex 10 countdown domain. → positive even starts.

### Round 1 — [opus] Opus 5.5 (2026-12-06), on v1
- **Verdict**: REJECT (3 MUST, 6 NIT). Classification, declare-only claims, concept closure and each rewrite's case space were all verified empirically.
1. `[FIXED]` MUST: hard-coded sample text (U02 3, 7, 16, 23; U05 17, 19, 21, 24, 31). → Statement rewordings, plus the general "Given `x`" rule.
2. `[FIXED]` MUST: U02 16 and 23 need statement edits and a domain rule. → Unit 2 section; C.4 domain script.
3. `[FIXED]` MUST: the cell shape of the new debug starters. → Global constraints; U01 6, 17 and U02 18.
4. `[FIXED]` NIT: the float warning was on the wrong exercise. → U02 3, 8, 22.
5. `[FIXED]` NIT: U02 21's leading-zero sentence. → added.
6. `[FIXED]` NIT: U05 Ex 4's sample bound. → 18.
7. `[FIXED]` NIT: U01 notes. → updated.
8. `[FIXED]` NIT: the U01 19 limitation. → recorded.
9. `[FIXED]` NIT: U05 9's domain is exactly 1…10. → noted.
10. Verification additions: the domain script and the `also_check` tie. → C.4 and C.5.

### Round 2 — [codex] gpt-6.2-sol (2026-12-06), on v2
- **Verdict**: APPROVE WITH NITS (4 NIT). All 74 exercises were scanned; all round-1 findings are closed.
1. `[FIXED]` NIT: U05 Ex 31's given is `rows`. → "0 through `rows - 1`".
2. `[FIXED]` NIT: more sample narrative and titles (U05 11, 26; titles of 6, 30). → listed; titles keep a note.
3. `[FIXED]` NIT: "exactly as shown" (U01 13, 20; U05 25). → generalised.
4. `[FIXED]` NIT: `statement_tie_findings` lives in `answers.py`. → corrected.

### Round 2 — [opus] Opus 5.5 (2026-12-06), on v2
- **Verdict**: REJECT (1 MUST, 3 NIT). The rewrites hold; the explicit sweep was incomplete.
1. `[FIXED]` MUST: about 20 unit-5 "Given `x = v`" specifications, context sentences, hints and one `also_check` were not listed, and C.3 forbade editing them. → The general rule is now a scope rule for every case-able exercise; the measured items are listed; C.3 is widened; C.4 adds a sample-text scan.
2. `[FIXED]` NIT: the U01 18 indent hint. → reworded.
3. `[FIXED]` NIT: domains for U05 25, 13 and 16. → stated and checked.
4. `[FIXED]` NIT: U02 21's existing sentences. → reworded.

### Round 3 — [codex] gpt-6.2-sol (2026-12-06), on v3
- **Verdict**: APPROVE WITH NITS (2 NIT). All round-2 findings are closed except one partial, fixed here.
1. `[FIXED]` NIT: U05 Ex 11 uses `height` and Ex 26 uses `target`. → corrected.
2. `[FIXED]` NIT: the scan must distinguish titles and coincidental constants; U02 16's example belongs in the worked sample. → C.4 exemptions; U02 16 reworded.

### Round 3 — [opus] Opus 5.5 (2026-12-06), on v3
- **Verdict**: APPROVE WITH NITS (3 NIT). The scope rule plus the widened C.3 cover every sample-text item found, and autopilot can implement without amending the plan.
1. `[FIXED]` NIT: the scan conflicts with plan-required text (U02 16 example, the U05 30 title, U02 18 "such as 6.25"); whole tokens. → C.4.
2. `[FIXED]` NIT: given names for U05 11 and 26. → corrected (as [codex] 1).
3. `[FIXED]` NIT: the U05 Ex 26 domain. → a positive multiple of 5.

**Consensus (round 3):** [codex] APPROVE WITH NITS and [opus] APPROVE WITH NITS; nits folded into v3.1. The plan gate is CLOSED.

## Content Review

### Review 1 — [opus] Opus 5.5 (2026-12-07)
- **Verdict**: APPROVE WITH NITS. Blind solve of all 12 rewritten exercises agrees on 120/120 runs; checks, domains, floats and the sample-text scan were re-run independently.
1. `[FIXED]` U05 Ex 4's statement contradicted its report-building solution. → Reworded (statement and `also_check`). `cbc9f554`.
2. `[FIXED]` The report lacked C.4/C.6 results. → Recorded (C.6 runs in the combined CI). `cbc9f554`.
3. `[FIXED]` The plan-review rounds sat under the report. → Moved. `cbc9f554`.
4. `[FIXED]` Teacher notes for Triple-Quote Cat and the 1089 Trick were stale. → Updated. `cbc9f554`.
5. `[FIXED]` U05 27's `upper = 1` and U02 18's `"8"` case. → "print `Sum: 0`" added; the case is now `"8.0"`. `cbc9f554`.

### Review 1 — [codex] gpt-6.1-terra (2026-12-07)
- **Verdict**: APPROVE. No defects in the changed statements or case sets. A narrow-scope rerun; the first full-scope attempt timed out.

**Consensus:** [opus] APPROVE WITH NITS (all fixed) and [codex] APPROVE.


## Post-Execution Report

**Status:** content written and verified on its branch (statements and case sets by one Opus session; solutions by a separate fresh session where needed). Recent commits:
```
46f88273 cases-002: units 1, 2 and 5 case sets, rewrites and sample-text generalisation
8d965d83 cases-002: plan v3.1 (plan gate closed, 2-way consensus round 3)
1694d738 cases-001: content review rounds 2-3 recorded; consensus
```

### What changed (units 1, 2 and 5 (71 exercises))
- Unit 1: Ex 6 (+`badge_type`), 14 (+three poem lines), 17 (`favorite` as given), 18 (cat + caption `<name> says hi`); Ex 20 declared.
- Unit 2: Ex 7 (`Age: <age>`), 18 (`price_text`, float repair), 21 (two working lines); 3, 16, 23 reworded with domains.
- Unit 5: Ex 3, 4, 7, 27, 28 take `upper`; every "Given `x = v`" generalised; context sentences, counts and hints reworded; domains stated (Ex 9, 10, 13, 16, 25, 26, 29).
- The general sample-text rule is applied to every case-able exercise. Exemption: U02 18's "such as `"6.25"`".
- U05 Ex 4 (FizzBuzz) wording now matches its solution: one result in `line` per pass, added to the report, which is printed once after the loop (content-gate nit).
- Content-gate nits: U05 Ex 27 states `Sum: 0` when no even integer is visited (`upper = 1`); U02 Ex 18's whole-valued case is the decimal text `"8.0"`; the unit-1 and unit-2 teacher notes describe the new Triple-Quote Cat caption and the two 1089 working lines.

### Verification so far
- **Book-wide checks:** `cases-check` PASS, `site-check` PASS (391/391), `exec-solutions` (changed units), hygiene, structure and cell-lint PASS, and the `also_check` statement tie PASS.
- **Plan C.4 checks** (recorded 2026-12-06, after the content-gate nits):
  - **Domain script:** every case is inside its domain for the seven C.4 domains (U02 16 title length 8; U02 23 `width == len(title) + 4`; U05 10 positive even start; U05 25 solvable pairs; U05 13 `width`, `height` ≥ 2; U05 16 `size` ≥ 1; U05 26 positive multiple of 5) and for U05 9's exact 1…10. A wider pass over every stated domain in units 2 and 5 (45 exercises) finds no violation.
  - **Sample-text scan** (71 case-able exercises; case-1 given values (for the expression form, the literal arguments of case 1's calls) as whole tokens in the statement text before the worked sample, in `also_check` and in `answer_format`; titles skipped): 1 hit, exempt as the plan requires: U02 Ex 18's "a decimal number such as `"6.25"`". No other hit.
  - **Statement-block and mutation checks:** this plan names none (they start with cases-003).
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
  The python-concepts bundle was exported with `python -m tools.cli --book python-concepts export` at the tip of `feature/cases-001` and at this branch, on 2026-12-08, and compared file by file and field by field.
  - 4 of 46 files differ: `book.json` only in its `release.content_hash` digest, and the entries of units 1, 2 and 5.
  - 70 items change (unit 1: 18, unit 2: 22, unit 5: 30), and each gains `given` and `cases`.
    With U05 Ex 2, unchanged since cases-001, that is all 71 case-able exercises; the 3 unchanged items are U01 7 and 15 and U02 17 (self-check and predict).
  - Under the general rule, on case-able exercises:
    - `statement_md`: 41 items;
    - `also_check`: 11 items;
    - the check's `answer_format` hint only: U05 12, 13, 15, 16, 17, 29.
  - On the rewritten exercises only:
    - `starter`: U01 6, 14, 17, 18; U02 18; U05 3, 4, 7, 27, 28;
    - `answer_md`: U02 21; U05 3, 7;
    - the sample check's hash (with its `answer_format`): U01 18, U02 21;
    - the item `concepts`, which the exporter derives from the rewritten starter and solution: U01 6 and 14 gain `string-concat`, U01 18 `f-string`, U02 21 `f-string` and `string-literal`.
  - Nothing else differs in any unit or book: no other entry, item, field, or `files/` asset.

  The python-concepts publication baseline is re-baselined only for files whose diff is this plan's intended content change.

### Coverage (per exercise, from `answers.case_runs`; every measured region fully covered, no `unreachable:`)
| Unit | Ex | Title | Form | Distinct results | Lines covered |
|---|---|---|---|---|---|
| 01 | 1 | Welcome Sign | given-values | 10 of 10 | 2/2 |
| 01 | 2 | Supply Label | given-values | 10 of 10 | 4/4 |
| 01 | 3 | Repeat the Motto | given-values | 10 of 10 | 6/6 |
| 01 | 4 | Full-Name Label | given-values | 10 of 10 | 2/2 |
| 01 | 5 | Team Greeting | given-values | 10 of 10 | 2/2 |
| 01 | 6 | Repair the Badge | given-values | 10 of 10 | 2/2 |
| 01 | 8 | Fixed-Value Greeting | given-values | 10 of 10 | 2/2 |
| 01 | 9 | Tidy Fact Card | given-values | 10 of 10 | 8/8 |
| 01 | 10 | Apostrophe Notice | given-values | 10 of 10 | 2/2 |
| 01 | 11 | Event Ticket | given-values | 10 of 10 | 8/8 |
| 01 | 12 | Comma Print | given-values | 10 of 10 | 4/4 |
| 01 | 13 | Room Sign | given-values | 10 of 10 | 2/2 |
| 01 | 14 | Escape Poem | given-values | 10 of 10 | 3/3 |
| 01 | 16 | More Practice: Swap Two Values | given-values | 10 of 10 | 7/7 |
| 01 | 17 | More Practice: Fix the NameError | given-values | 10 of 10 | 2/2 |
| 01 | 18 | More Practice: Triple-Quote Cat | given-values | 10 of 10 | 5/5 |
| 01 | 19 | Two Member Badges | given-values | 10 of 10 | 12/12 |
| 01 | 20 | Error Detective Card | given-values | 10 of 10 | 6/6 |
| 02 | 1 | Supply Total | given-values | 9 of 10 | 3/3 |
| 02 | 2 | Trip Time | given-values | 10 of 10 | 4/4 |
| 02 | 3 | Equal Share | given-values | 10 of 10 | 3/3 |
| 02 | 4 | Next-Year Age | given-values | 10 of 10 | 3/3 |
| 02 | 5 | Compare Two Scores | given-values | 3 of 10 | 4/4 |
| 02 | 6 | Two-Digit Report | given-values | 10 of 10 | 6/6 |
| 02 | 7 | Repair the Age Label | given-values | 10 of 10 | 2/2 |
| 02 | 8 | Price Calculator | given-values | 10 of 10 | 4/4 |
| 02 | 9 | Coin Change | given-values | 10 of 10 | 14/14 |
| 02 | 10 | Seconds Breakdown | given-values | 10 of 10 | 10/10 |
| 02 | 11 | Boolean Report | given-values | 4 of 10 | 6/6 |
| 02 | 12 | More Practice: Three-Digit Sum | given-values | 8 of 10 | 6/6 |
| 02 | 13 | More Practice: Power Pair | given-values | 10 of 10 | 6/6 |
| 02 | 14 | More Practice: Clock Arithmetic | given-values | 5 of 10 | 3/3 |
| 02 | 15 | More Practice: Progress Bar | given-values | 7 of 10 | 3/3 |
| 02 | 16 | More Practice: Box Banner | given-values | 10 of 10 | 6/6 |
| 02 | 18 | More Practice: Read the ValueError | given-values | 10 of 10 | 2/2 |
| 02 | 19 | Reverse Two Digits | given-values | 10 of 10 | 5/5 |
| 02 | 20 | Three-Digit Places | given-values | 10 of 10 | 9/9 |
| 02 | 21 | The 1089 Trick | given-values | 10 of 10 | 14/14 |
| 02 | 22 | Receipt Line | given-values | 10 of 10 | 3/3 |
| 02 | 23 | Framed Title | given-values | 10 of 10 | 6/6 |
| 05 | 1 | Triangle Number | given-values | 10 of 10 | 5/5 |
| 05 | 2 | Stop-Bound Inspector | given-values | 10 of 10 | 5/5 |
| 05 | 3 | Divisible-by-Four Census | given-values | 7 of 10 | 6/6 |
| 05 | 4 | FizzBuzz Board | given-values | 10 of 10 | 13/13 |
| 05 | 5 | Prime-Flag Test | given-values | 10 of 10 | 7/7 |
| 05 | 6 | Four-by-Four Times Table | given-values | 10 of 10 | 11/11 |
| 05 | 7 | Nested Classification Count | given-values | 6 of 10 | 7/7 |
| 05 | 8 | Growing Signal Triangle | given-values | 10 of 10 | 9/9 |
| 05 | 9 | Factorial over a Range | given-values | 10 of 10 | 5/5 |
| 05 | 10 | Countdown by Twos | given-values | 10 of 10 | 6/6 |
| 05 | 11 | Inverted Triangle | given-values | 10 of 10 | 7/7 |
| 05 | 12 | Right-Aligned Triangle | given-values | 10 of 10 | 7/7 |
| 05 | 13 | Hollow Box | given-values | 10 of 10 | 14/14 |
| 05 | 14 | More Practice: Checkerboard | given-values | 10 of 10 | 11/11 |
| 05 | 15 | More Practice: Pyramid | given-values | 10 of 10 | 7/7 |
| 05 | 16 | More Practice: Diamond | given-values | 10 of 10 | 10/10 |
| 05 | 17 | More Practice: Tree with Trunk | given-values | 10 of 10 | 8/8 |
| 05 | 18 | More Practice: Floyd's Triangle | given-values | 10 of 10 | 13/13 |
| 05 | 19 | More Practice: Skip the Sevens | given-values | 7 of 10 | 7/7 |
| 05 | 20 | More Practice: Multiples of 3 or 5 | given-values | 8 of 10 | 6/6 |
| 05 | 21 | More Practice: Perfect Number Check | given-values | 10 of 10 | 8/8 |
| 05 | 22 | More Practice: Divisor Count | given-values | 10 of 10 | 6/6 |
| 05 | 23 | More Practice: Leap Years in a Range | given-values | 6 of 10 | 9/9 |
| 05 | 24 | More Practice: Pythagorean Triples | given-values | 8 of 10 | 10/10 |
| 05 | 25 | More Practice: Chickens and Rabbits | given-values | 10 of 10 | 6/6 |
| 05 | 26 | More Practice: Coin Combinations | given-values | 9 of 10 | 8/8 |
| 05 | 27 | Step-Range Total | given-values | 7 of 10 | 5/5 |
| 05 | 28 | Count the Primes | given-values | 8 of 10 | 11/11 |
| 05 | 29 | Aligned Times Table | given-values | 10 of 10 | 10/10 |
| 05 | 30 | Primes up to 50 | given-values | 9 of 10 | 15/15 |
| 05 | 31 | Pascal's Triangle | given-values | 10 of 10 | 13/13 |
