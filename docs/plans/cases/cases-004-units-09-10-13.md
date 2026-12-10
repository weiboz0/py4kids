# Plan cases-004 — Ten test cases for units 9, 10 and 13

**v2.1** (2026-12-06) — **Plan gate CLOSED (consensus, round 3).** Folds round 2 ([codex] REJECT: 1 MUST, 1 NIT, both folded; [opus] APPROVE WITH NITS: 3 NIT).
**v2** folded plan-review round 1 ([codex] REJECT: 2 MUST, 2 NIT; [opus] REJECT: 2 MUST, 5 NIT).
**v1** was the first draft.

**Design:** `docs/designs/015-test-cases-and-try-its.md` (v7.3), §4 row **cases-002…**, the third of four case-set plans.
**Precondition:** cases-003 merged.
**Autopilot** per AGENTS.md and design 015 §1a.
**Companion:** `docs/plans/cases/companions/cases-004-companion.md` is part of this plan and binding (§1 rewrites, §2 sample-text sweep, §3 ten-case sketches, §4 domains). It was measured at `5548c500`. Where this plan and the companion differ, **this plan wins**.

## Goal

Every case-able exercise in units 9, 10 and 13 gets exactly 10 cases, and each unit's `cases.yaml` has `complete: true`.
- **Unit 9:** 29 exercises.
- **Unit 10:** 32 of 37.
- **Unit 13:** 4 of 24 (Ex 8, 16, 18, 19; the rest are self-check or predict).

All are `check-asserts`, in expression form. No exercise needs a code rewrite.

## Global constraints

- **cases-002/003's rules apply unchanged:** the general sample-text rule, statement code blocks in sync with the starters, the separate statement and solution sessions, and expected results computed by the exporter.
- **Expression-form observation rules:**
  - an object is built in `expr` and observed through method results or attributes, never returned (`canonical()` rejects a default `repr`);
  - a function that **changes its input list on purpose** (U10 16 `after_rush`, U10 24 `drop_seven`) is observed as `setup: q = [...]`, `expr: (f(q), q)`, plus one `f(q) is q` case whose input is actually changed (it contains a `7` for Ex 24, and a later `"Cal"` for Ex 16); case 1 stays the plain sample call;
  - **every exercise whose specification requires a new list, or builds a result list from its input** (U10 1, 2, 3, 6, 7, 11, 13, 15, 22, 26, 28, 29, 31, 34, 35; and U10 27 `is_sorted`, whose specification uses the non-mutating `sorted`) has at least one case observing `(f(x), x)` (both input lists where there are two), with an input the wrong in-place implementation would actually change (for example unsorted input where a `.sort()` mutant is possible).
- If the content author finds an exercise outside the companion's lists that cannot give 10 distinct cases with results that are not all identical, autopilot stops and amends this plan through the gate.

## Phases

### Phase A — statement rewordings (Opus: statements; separate Opus: solutions only if a solution must change)

- **U10 Ex 16:** "The sample line starts with exactly the three names shown" becomes a domain sentence: `"Cal"` appears after position 0, and only the first `"Cal"` left is removed. The real-version line "the three starting names" becomes "the starting names".
- **Stand-in reports where the function itself must not print** (a literal reader would print inside the function, and that stdout is scored). The wording becomes "Outside the function, print `f"…{f(...)}"`; `f` itself does not print", and each sample is split into a plain call line plus a separate `print(...) -> …` line, as U09 8 already does:
  - U09 Ex 8 (`word_count`, "Words: …");
  - U09 Ex 11 (`longest_word`, "Longest: …");
  - U10 Ex 11 (`median`, "Median: …"; also "for example the integer `5`, not `5.0`");
  - U10 Ex 30 (`average_of`, "Average: …");
  - U10 Ex 9 (the same clause, as a nit).

  Each `also_check` matches its new text.
- **U13 Ex 19 *Fix the Attribute Typo*:** the statement adds "Store the height as `self.height`", and its `also_check` quotes it. Two of its ten cases observe `.height`, so "repairing" `volume` to read the typo does not pass. (Decided: the companion's recommended option.)
- **Domain sentences**, the companion §2/§4 list:
  - U09 1: code of at least 5 characters;
  - U09 4: `ch` is one character;
  - U09 17: `width` ≥ `len(text)`;
  - U10 18: values ≥ 1;
  - U09 10 and 29: plain keyboard characters, with no symbols such as `²` (the statement's wording; it means ASCII text, so nondigit rejection cases like `"40a1"`, `"-3"` and `" 7"` stay valid);
  - U09 2: any underscore sits between two words (never doubled, and never next to the surrounding spaces), and whitespace is spaces only, no tabs. Space-separated words such as `"already UPPER"` and `"  plain  "` stay legal; `"__"` and `"  _lead"` are out of domain, and companion §3's two such cases are replaced (for example by `"a_b"` and `"  x_y_z  "`);
  - U10 19: values 0 or 1;
  - U10 20: no board where both X and O win;
  - U10 33: max ≥ 1;
  - U10 34 and 35: rectangular boards;
  - plus the rest the companion lists (U09 2, 6, 7, 19, 20, 23, 27, 28; U13 8).
- **Kept as they are:** statements that show the broken program's own call result (U10 23–25). That output is not scored (the U07 precedent).
- **Companion corrections:** U09 27's sketch case `position(alphabet, "!")` writes the alphabet literal (rule 8).
- **The companion §2 sweep, in full:** any other sample text the content author finds is generalised under the general rule.

### Phase B — case sets (the statements session)

- `unit-09-strings/cases.yaml`, `unit-10-lists/cases.yaml`, `unit-13-objects/cases.yaml`, each `complete: true`, in expression form, with ten distinct cases per case-able exercise.
- Every branch and boundary is covered; each entry's comment names its boundaries.
- Case 1 is the worked sample call.
- Coverage items from companion §3:
  - U09 13: an empty string;
  - U09 16 and 23: inputs of length ≥ 2 and ≥ 3;
  - U09 28: an input that wraps to 3 or more lines;
  - U10 9: 3 or more distinct values;
  - U10 21: separate row-fail, column-fail, diagonal-fail and True grids;
  - U09 7: the printed table, which is scored, with a None return.
- U13 8 observes only `.width`, as its specification names only it.

### Phase C — verification (named)

1. **Checks:** `cases-check` PASS (units 1–5, 7, 9, 10 and 13 complete), with coverage per exercise.
2. **Notebook and site checks:** `teaching-check`, `exec-solutions`, hygiene, structure, cell-lint and site-check (including the `also_check` tie).
3. **Bundle comparison:**
   - only units 9, 10 and 13 change: their items' `given`/`cases` (expression-form `cases`), and the reworded statements, `also_check` and real-version lines;
   - nothing else.
4. **Domain script, sample-text scan and statement-block check** (the cases-003 C.4 method), plus a **mutation check with named mutants**:
   - U10 16 and 24: a mutant that returns a new list (or returns a copy only when it removes something) fails at least one case;
   - every new-list exercise in the Global constraints list: a named in-place mutant fails at least one case. Examples: `.sort()` for 11, 15, 26; in-place prefix sums for 6; `.remove` filtering for 28.
5. **Site:**
   - vitest;
   - e2e on one exercise per unit: a correct solution 10/10, a hard-coded answer lower; for unit 13, an object case;
   - the dist leak test.
6. **`TMPDIR=/dev/shm bash scripts/ci-local.sh`** green; `pre-merge-guard.sh --pr` OK.
7. **The report records:** a per-exercise coverage table, every `unreachable:` with its reason, the scan exemptions, and the bundle comparison.

## Out of scope

Units 6, 8, 11 and 12 (cases-005); Try-its.

This plan ships content, so Phase C is its named verification phase.

## Plan Review

### Round 1 — [codex] gpt-6.2-sol (2026-12-06), on v1
- **Verdict**: REJECT (2 MUST, 2 NIT). Counts 29/32/4 confirmed; no code rewrite is needed; the sweep of all 65 statements is otherwise sound.
1. `[FIXED]` MUST: the mutation inventory omitted U10 1, 3, 13, 28, 29, 31, 34, 35. → The global rule now covers every new-list exercise, observing both inputs.
2. `[FIXED]` MUST: "ASCII digits only" contradicts the nondigit rejection cases. → ASCII text.
3. `[FIXED]` NIT: the U10 11 and 30 stand-in reports. → The function-call wording and the integer note.
4. `[FIXED]` NIT: discriminating identity tests (U10 24 with a `7`; Ex 16). → Global constraints.

### Round 1 — [opus] Opus 5.5 (2026-12-06), on v1
- **Verdict**: REJECT (2 MUST, 5 NIT). Counts, the absence of rewrites, the observation rules, the U13 19 decision, the domains and the statement blocks were verified empirically.
1. `[FIXED]` MUST: U09 2's sketch cases `"__"` and `"  _lead"` are out of domain. → A domain sentence and replacement cases.
2. `[FIXED]` MUST: the U10 11 and 30 print trap. → Moved from "kept" into the stand-in rewording, with split samples.
3. `[FIXED]` NIT: the U09 8/11 wording named a nonexistent `line`. → "Outside the function, print … `f(...)`".
4. `[FIXED]` NIT: the new-list exercises 1, 3, 28, 29. → Included (as [codex] 1).
5. `[FIXED]` NIT: U09 27 read an unbound `alphabet`. → The literal.
6. `[FIXED]` NIT: named mutants, unsorted inputs. → C.4.
7. `[FIXED]` NIT: U13 19's sentence tied by `also_check`. → Added.

### Round 2 — [codex] gpt-6.2-sol (2026-12-06), on v2
- **Verdict**: REJECT (1 MUST, 1 NIT). All 11 round-1 findings are closed.
1. `[FIXED]` MUST: U10 22 `running_max` was missing from the new-list mutation inventory. → Added (v2.1).
2. `[FIXED]` NIT: check input preservation for U10 27 `is_sorted`. → Added (v2.1).

### Round 2 — [opus] Opus 5.5 (2026-12-06), on v2
- **Verdict**: APPROVE WITH NITS (3 NIT).
  - All round-1 findings are closed.
  - The stand-in print-trap sweep is complete.
  - v2 introduces no defect; executable without the author.
1. `[FIXED]` NIT: U10 22 belongs in the new-list list (as [codex] 1).
2. `[FIXED]` NIT: U09 2's domain sentence must keep space-separated words legal. → Reworded.
3. `[FIXED]` NIT: "ASCII text" is jargon. → "plain keyboard characters, with no symbols such as `²`".

### Round 3 — [codex] gpt-6.2-sol (2026-12-06), on v2.1
- **Verdict**: APPROVE. The round-2 MUST and NIT, and [opus]'s three round-2 nits, are all closed.

**Consensus:** [opus] APPROVE WITH NITS (round 2, nits folded into v2.1) and [codex] APPROVE (round 3). The plan gate is CLOSED.

## Content Review

### Review 1 — [opus] Opus 5.5 (2026-12-07)
- **Verdict**: APPROVE WITH NITS.
  - Blind solve of 27 exercises agrees 10/10.
  - Print-inside-the-function variants score 0/10, as intended, and the reworded statements make the correct reading clear.
  - Every named mutant is caught; all domains hold.
1. `[FIXED]` U13 18 checked `.width`/`.height` that the statement never named. → "Keep the attributes `self.width` and `self.height`" with `also_check`. `8c516d8c`.
2. `[FIXED]` The report lacked C.4/C.5 results. → Recorded. `8c516d8c`.
3. `[FIXED]` U10 22 never said to return the list. → "Return the new list." `8c516d8c`.

### Review 1 — [codex] gpt-6.1-terra (2026-12-07)
- **Verdict**: REJECT (1 finding).
1. `[FIXED]` U09 `word_box("1234")` lay outside the letters-only domain. → Replaced by `"abcd"`. `f2b77eab`.

### Review 2 — [codex] gpt-6.1-terra (2026-12-07)
- **Verdict**: APPROVE. Finding 1 is closed.

**Consensus:** [opus] APPROVE WITH NITS (all fixed) and [codex] APPROVE (round 2).


## Post-Execution Report

**Status:** content written and verified on its branch (statements and case sets by one Opus session; solutions by a separate fresh session where needed). Recent commits:
```
783aa287 cases-004: units 9, 10 and 13 case sets and statement rewordings
57ca67b7 cases-004: plan v2.1 with its binding companion (plan gate closed, 2-way consensus round 3)
5548c500 cases-003: units 4 and 7 case sets, rewrites, reorders and rewordings
```

### What changed (units 9, 10 and 13 (65 exercises))
- No code rewrites and no solution changes.
- Stand-in print traps reworded: U09 8, 11; U10 9, 11, 30.
- Domain sentences added across units 9, 10 and 13; U13 19 must store `self.height`.
- Content-gate nits: U13 Ex 18 says to keep `self.width` and `self.height` (cases 9 and 10 read them), with a matching `also_check`; U10 Ex 22 says to return the new list.
- Mutating functions are observed as `(f(q), q)` plus a discriminating `is` case. Every new-list exercise has an input-preservation case, and named in-place mutants each fail at least one case (recorded by the content author's mutation check).

### Verification so far
- **Book-wide checks:** `cases-check` PASS, `site-check` PASS (391/391), `exec-solutions` (changed units), hygiene, structure and cell-lint PASS, and the `also_check` statement tie PASS.
- **Plan C.4 checks** (recorded 2026-12-06, after the content-gate nits):
  - **Domain script** (40 exercises, the companion §4 list): no violation. It covers U09 1, 2, 4, 6, 7, 10, 17, 19, 20, 23, 27, 28, 29; U10 1, 3, 5, 7, 11, 12, 22, 23, 30, 32 nonempty, 8 and 25 space-separated integers, 9, 15, 16, 18, 19, 20, 21, 26, 33, 34, 35; U13 8 `width`, `height` ≥ 1 and U13 16, 18, 19 positive sizes.
  - **Sample-text scan** (65 case-able exercises; case-1 given values (for the expression form, the literal arguments of case 1's calls) as whole tokens in the statement text before the worked sample, in `also_check` and in `answer_format`; titles skipped): 13 hits, all exempt: U09 27 the alphabet literal (a task constant); U10 23, 24, 25 and U13 18, 19, the broken program's own call and its result (kept by the plan, the U07 precedent).
  - **Statement-block check:** not applicable. Units 9, 10 and 13 have no given-values entry and no `no-exec` cell.
  - **Mutation checks** (mutant → failing case numbers; every mutant fails at least one case):
    - new-list exercises, named in-place mutant: U10 1 (rewrite `scores` in place) → 10; 2 (scale in place) → 9, 10; 3 (differences in place) → 10; 6 (in-place prefix sums) → 10; 7 (`.remove` filtering) → 10; 11 (`.sort()`) → 10; 13 (`pop` duplicates in place) → 10; 15 (`.sort()`) → 10; 22 (in-place running max) → 10; 26 (`.sort()`) → 10; 27 (`copy = numbers; copy.sort()`) → 2, 6, 9, 10; 28 (`.remove` filtering) → 10; 29 (`.remove` from `first`) → 10; 31 (`.remove` from `values`) → 10; 34 (write each row back into the board) → 10; 35 (write each row back into the board) → 1, 6, 8, 10;
    - in-place exercises, new-list mutants: U10 16 (works on `names + [...]`) → 2–10; U10 24 (copies only when it removes a 7) → 2, 3, 4, 5, 9, 10; U10 24 (always copies) → 2, 3, 4, 5, 9, 10.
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
  The python-concepts bundle was exported with `python -m tools.cli --book python-concepts export` at the tip of `feature/cases-003` and at this branch, on 2026-12-08, and compared file by file and field by field.
  - 4 of 46 files differ: `book.json` only in its `release.content_hash` digest, and the entries of units 9, 10 and 13.
  - 65 items gain expression-form `cases` (unit 9: 29, unit 10: 32, unit 13: 4).
  - Reworded `statement_md`: 25 items (unit 9: 11, unit 10: 11, unit 13: 3).
  - Reworded `also_check`: 7 items (U09 8, 11; U10 9, 11, 30; U13 18, 19).
  - No `given`, starter, answer or check changes.
  - Nothing else differs: no other entry, item, field, or `files/` asset.

  The python-concepts publication baseline is re-baselined only for files whose diff is this plan's intended content change.

### Coverage (per exercise, from `answers.case_runs`; every measured region fully covered, no `unreachable:`)
| Unit | Ex | Title | Form | Distinct results | Lines covered |
|---|---|---|---|---|---|
| 09 | 1 | Badge Line | expression | 10 of 10 | 3/3 |
| 09 | 2 | Clean a Route Label | expression | 10 of 10 | 2/2 |
| 09 | 3 | Palindrome Gate | expression | 2 of 10 | 5/5 |
| 09 | 4 | Classify a Character | expression | 3 of 10 | 6/6 |
| 09 | 5 | Mask the Vowels | expression | 10 of 10 | 6/6 |
| 09 | 6 | First Matching Position | expression | 5 of 10 | 4/4 |
| 09 | 7 | Alphabet Scan Report | expression | 9 of 10 | 10/10 |
| 09 | 8 | Word Count | expression | 5 of 10 | 4/4 |
| 09 | 9 | Initials | expression | 10 of 10 | 4/4 |
| 09 | 10 | Valid PIN | expression | 2 of 10 | 5/5 |
| 09 | 11 | More Practice: Longest Word | expression | 10 of 10 | 5/5 |
| 09 | 12 | More Practice: Sentence Palindrome | expression | 2 of 10 | 2/2 |
| 09 | 13 | More Practice: Run-Length Encoding | expression | 10 of 10 | 12/12 |
| 09 | 14 | More Practice: Atbash Cipher | expression | 10 of 10 | 7/7 |
| 09 | 15 | More Practice: File Type | expression | 3 of 10 | 5/5 |
| 09 | 16 | More Practice: Word Triangle | expression | 10 of 10 | 6/6 |
| 09 | 17 | More Practice: Center Text | expression | 10 of 10 | 3/3 |
| 09 | 18 | More Practice: Letter Spacer | expression | 10 of 10 | 1/1 |
| 09 | 19 | More Practice: Rotate Left | expression | 10 of 10 | 1/1 |
| 09 | 20 | More Practice: Ends of a Word | expression | 10 of 10 | 1/1 |
| 09 | 21 | More Practice: Spam Check | expression | 2 of 10 | 2/2 |
| 09 | 22 | More Practice: Common Letters | expression | 8 of 10 | 5/5 |
| 09 | 23 | More Practice: Word Box | expression | 10 of 10 | 4/4 |
| 09 | 24 | More Practice: First Vowel | expression | 7 of 10 | 4/4 |
| 09 | 25 | More Practice: Has a Digit | expression | 2 of 10 | 4/4 |
| 09 | 26 | Alternating Case | expression | 10 of 10 | 6/6 |
| 09 | 27 | Caesar Shift | expression | 9 of 10 | 14/14 |
| 09 | 28 | Word Wrap | expression | 10 of 10 | 16/16 |
| 09 | 29 | Safe Number | expression | 6 of 10 | 3/3 |
| 10 | 1 | Score Snapshot | expression | 10 of 10 | 1/1 |
| 10 | 2 | Scale Every Score | expression | 10 of 10 | 4/4 |
| 10 | 3 | Round-to-Round Changes | expression | 10 of 10 | 5/5 |
| 10 | 5 | Winning Position | expression | 3 of 10 | 5/5 |
| 10 | 6 | Progress Totals | expression | 10 of 10 | 6/6 |
| 10 | 7 | Above the Team Average | expression | 9 of 10 | 6/6 |
| 10 | 8 | Numbers on One Line | expression | 10 of 10 | 5/5 |
| 10 | 9 | Second Largest | expression | 9 of 10 | 6/6 |
| 10 | 11 | More Practice: Median | expression | 9 of 10 | 5/5 |
| 10 | 12 | More Practice: Mode | expression | 9 of 10 | 11/11 |
| 10 | 13 | More Practice: Remove Duplicates | expression | 10 of 10 | 5/5 |
| 10 | 15 | More Practice: Top Three | expression | 9 of 10 | 2/2 |
| 10 | 16 | More Practice: Queue at the Counter | expression | 8 of 10 | 5/5 |
| 10 | 17 | More Practice: Find the Seat | expression | 4 of 10 | 3/3 |
| 10 | 18 | More Practice: Bar Chart | expression | 10 of 10 | 4/4 |
| 10 | 19 | More Practice: Grid Printer | expression | 9 of 10 | 9/9 |
| 10 | 20 | More Practice: Tic-Tac-Toe Winner | expression | 3 of 10 | 21/21 |
| 10 | 21 | More Practice: Magic Square Check | expression | 2 of 10 | 16/16 |
| 10 | 22 | More Practice: Running Maximum | expression | 10 of 10 | 7/7 |
| 10 | 23 | More Practice: Fix the Index Error | expression | 8 of 10 | 1/1 |
| 10 | 24 | More Practice: Fix the Missing Value | expression | 9 of 10 | 3/3 |
| 10 | 25 | More Practice: Fix the String Sum | expression | 7 of 10 | 5/5 |
| 10 | 26 | More Practice: Smallest Gap | expression | 6 of 10 | 7/7 |
| 10 | 27 | More Practice: Is It Sorted? | expression | 3 of 10 | 1/1 |
| 10 | 28 | More Practice: Long Words | expression | 8 of 10 | 5/5 |
| 10 | 29 | More Practice: Common Elements | expression | 8 of 10 | 5/5 |
| 10 | 30 | More Practice: Class Average | expression | 9 of 10 | 4/4 |
| 10 | 31 | Keep Approved Values | expression | 8 of 10 | 5/5 |
| 10 | 32 | Longest Word Position | expression | 3 of 10 | 5/5 |
| 10 | 33 | Vertical Bar Chart | expression | 10 of 10 | 11/11 |
| 10 | 34 | Minesweeper Counts | expression | 10 of 10 | 18/18 |
| 10 | 35 | Game of Life Step | expression | 10 of 10 | 20/20 |
| 13 | 8 | Draw a Rectangle | expression | 10 of 10 | 6/6 |
| 13 | 16 | More Practice: Total Area | expression | 10 of 10 | 7/7 |
| 13 | 18 | More Practice: Fix the Missing self | expression | 9 of 10 | 3/3 |
| 13 | 19 | More Practice: Fix the Attribute Typo | expression | 9 of 10 | 4/4 |
