# Plan tryit-002 — Try-its for units 1, 2 and 4

**v2.3** (2026-12-09) adds Phase 0.3 after a Phase D finding (the publish audit false-flags the `comment` Try-it) and folds its round-3 nits. **Plan gate CLOSED again (consensus, round 3).**
**v2.2** (2026-12-09) folds round 2's nits. Plan gate closed (consensus, round 2).
**v2** (2026-12-09) folds plan-review round 1 ([codex] APPROVE WITH NITS: 1 SHOULD, 1 NIT; [opus] REJECT: 1 MUST, 3 SHOULD, 3 NIT).
**v1** (2026-12-09) was the first draft.

**Design:** `docs/designs/015-test-cases-and-try-its.md` (v7.3), §4 row **tryit-002…**: D4 (Try-its, teaching markers, ordered closure, forms), D5 (Try-its count toward their concept), D7/D8 (the panel and the TOC).
**Mechanism:** tryit-001 (`docs/plans/tryit/tryit-001-mechanism.md`): the `try-it` kind, schema 3.0.0, `tools/tryits.py`, the cases-check and teaching-check rules, `lesson-solutions.ipynb`, the site panel and the edition boxes. This plan adds content, plus Phase 0's two narrow fixes.
**Precondition:** tryit-001 merged. This branch is stacked on `feature/tryit-001` and is rebased onto main after tryit-001 merges.
**Autopilot** per AGENTS.md and design 015 §1a.

## Goal

Every concept introduced in units 1, 2 and 4 of *Python, Concept by Concept* gets its Try-it: one per concept, 22 in all.
Each of the three units then sets `try-its-complete: true`.

| Unit | Concepts (manifest `introduces:`) | New Try-its |
|---|---|---|
| 1 Output and variables | run-program, print, comment, string-literal, variable, naming, string-concat, f-string, error-messages (`input` shipped in tryit-001) | 9 |
| 2 Numbers and arithmetic | int-type, float-type, arithmetic, type-conversion, boolean, comparison | 6 |
| 4 Loops and counting | while-loop, break-statement, loop-counter, accumulator, sentinel-loop, running-total, count-by-condition | 7 |

The remaining Try-its are planned separately: tryit-003 (units 5–9, 17 Try-its, including unit 6's other two "Try it yourself" conversions) and tryit-004 (units 10–13, 17 Try-its, plus the book-wide completeness rule). Including tryit-001's 6, that is all 62.

## Global constraints

- **No other mechanism change.** Schema 3.0.0, the enumerator, the checks, the exporter, the site and the editions are tryit-001's, apart from Phase 0. If authoring finds another mechanism defect, it is a separate fix plan, not a change here.
- **Every tryit-001 rule applies to every new Try-it.**
  - **Placement:** after its concept's `teaches:` marker, before the next marker or the end of that marker's `## Lesson N` band.
  - **Ordered closure** over the actual task source (starter and solution).
  - **Exact stdin:** only the `input` concept uses the stdin form, so no Try-it here reads `input()`. That includes unit 2's `type-conversion` and unit 4's `sentinel-loop`: the unit-4 lesson's sentinel is a computed stop value, and its exercises are given-values.
  - **Starters:** they run clean and hold no solution.
  - **Cases:** D3 rules 1–8.
- **Check forms (D4, its complete single-check list).**
  - **`print` and `string-literal`:** a single `expected-output` check, an exact print task (they precede `variable`, so a given block would break closure).
  - **`run-program`, `comment` and `naming`:** a single `self-check`.
  - The unit-1 Lesson-1 closure exception covers `run-program`, `print` and `comment`.
  - **`error-messages`:** a repair Try-it. The broken program is given in an `error-demo` starter, and 10 given-values cases test the repaired program.
  - **Everything else** (the other 16): 10 given-values cases, or the expression form where the Try-it is a single expression.
- **Short tasks.** One to eight lines each, a duplicate or a variation of an existing exercise, never a copy of a lesson demo (tryit-001's content finding 1).
- **Existing "Try it yourself" cells.** The old interactive cells (old `tryit` block type) stay as they are, keys and revisions unchanged:
  - unit 1: cells 69, 72, 75 and the "real card" at 95;
  - unit 2: cells 62 and 89;
  - unit 4: cells 23, 46, 65 and 75.

  They are mechanically safe (tryit-001 consumes `try-it` cells before the old route, and the lesson run drops Try-it starters). For clarity, Phase 0 gives them their own slide label and Phase C renames every teacher-note reference to them "Try it yourself" (tryit-001's content finding 3).
- **Separate sessions.** Statements, starters and case sets come from one Opus session. Solutions come from a separate, fresh Opus session that never reads the first session's outlines. Teacher notes are written by the active session inline (AGENTS.md).
- **Revision stability:** every existing item's check revision is unchanged. Only new Try-it items and their panels add keys; no key retires.

## Phases

### Phase 0 — two narrow fixes (Opus subagent, before Phase A)

1. **Exact loop counters are not `accumulator` in Try-it closure** (`tools/teaching.py` `_tryit_findings`).
   - **The defect:** the closure detector reports `accumulator` for any read-modify-write, `i = i + 1` included. Unit 4's `while-loop` and `loop-counter` share the Lesson-1 marker (`u04l006`, cell 7), and `accumulator`'s marker comes later (cell 31). So every Lesson-1 loop that ends without `break` (taught at cell 67) fails teaching-check. The K2 exact-counter rule (`tools/concept_scan.py` `_exact_counter_statement`) does not reach `_tryit_findings`.
   - **The fix:** when `loop-counter` is already allowed at the Try-it, drop `accumulator` from the early set if every read-modify-write in that source is an exact counter statement (`name = name + 1`, as `_exact_counter_statement` defines it). Reuse that function and do not copy it.
   - **Unchanged:** every other read-modify-write (`+=`, `n = n - 1`, `n = n // 2`, `total = total + x`) is still `accumulator`.
   - **Tests:** a fixture passes with `i = i + 1` after the `loop-counter` marker. Fixtures fail with `i += 1` there, with `total = total + x` there, with `i = i + 1` before the marker, and with `i = i + 1` and `total = total + x` together after the marker (every statement must be exact, not any one).
2. **The old cells' slide label** (`site/src/lib/slide-view.ts` `LABELS`). The old `tryit` block's label `'Try it'` matches the new Try-it panel's. It becomes `'Try it yourself'`, the old cells' own heading. Any test pinning the old label is updated.


3. **The publish audit and comment-only solutions** (`tools/publish_audit.py`, added in v2.3).
   - **The defect:** the audit compares code by `code_tokens`, which drops comments. The `comment` Try-it's solution (u01t04, Science Fair Sign) is its starter plus comments, so its token stream equals the printed starter. `solution_leak` treats a block equal to a hidden stream as a leak whatever its length, so the Student Editions FAIL on a leak that shows nothing hidden. No comment-only solution could ever pass.
   - **The fix:** in the Try-it leak loop, a Try-it's solution stream that equals its **own** starter's token stream (from the source `lesson.ipynb`, tokenized with `_tokenize_if_complete`) is dropped from the comparison against every printed block. Its code tokens are already public by design (the starter, and here also the statement, print them), and the tokens cannot see the comments that make the solution. Every other solution stream, turtle assets included, is still compared against every printed block. The skip keys on the Try-it id, never on "equals any starter", and never fires on an empty stream (`()` against `()`).
   - **The comments stay guarded:** for a skipped solution only, its comment lines (stripped of `#` and whitespace, non-empty) must not appear in any printed student-family block, since the token audit cannot see them.
   - **Unchanged:** the exercise, challenge and section leak guards, and `solution_leak` itself.
   - **Tests** (`tests/test_publication_tryit.py`): a fixture Try-it whose solution is its starter plus comments passes the audit. A solution with one more real token printed in the body still FAILs. A solution that equals **another** Try-it's starter but differs from its own still FAILs (ownership). An empty or untokenizable starter never triggers the skip. A skipped solution whose comment line is printed in the body FAILs. The existing Try-it leak test (`tryit_double`, `tryit_square`) still FAILs as before.

### Phase A — statements, starters and case sets (one Opus session)

For each of the 22 Try-its, in units 1, 2 and 4:
1. **`lesson.ipynb`:** the `try-it` markdown cell (`#### Try it: <title>`, statement and worked sample) and its starter cell, placed by the rule.
2. **`cases.yaml` `try-its:`:** its entry (`concept:` plus the case form or `check:`).
3. **Unit setting:** `try-its-complete: true` for units 1, 2 and 4.

**The brief gives each unit's teaching-marker order.** Concepts that share a marker become available together, and a Try-it may use only what its position allows:

| Unit | Marker order |
|---|---|
| 1 | run-program → print → comment → string-literal → variable → naming → input → string-concat → f-string → error-messages |
| 2 | {arithmetic, int-type} → float-type → type-conversion → {boolean, comparison} |
| 4 | {loop-counter, while-loop} → {accumulator, running-total} → count-by-condition → sentinel-loop → break-statement |

**It also states the closure limits per Try-it.** Some ids are MANUAL_ONLY, so CI cannot see them and the brief must:
- **Unit 1:**
  - no `int()` and no arithmetic (unit 2);
  - `print`, `run-program` and `comment` use only the syntax in Lesson 1's demos (the D4 exception);
  - `variable` (cells 54–60) uses only `print(a, b, ...)` with string literals: no string `+`, no f-strings, no `input`;
  - `string-concat` uses no f-strings;
  - `error-messages`: the bug lies in the task region, not the given block. It is a NameError or SyntaxError using only unit-1 constructs (no ints, so no `"x" + 1` TypeError).
- **Unit 2:**
  - `arithmetic` and `int-type` (cells 4–37) use int givens and `+ - * // % **` only: no `/` (taught at cell 39) and no float literals;
  - `float-type` uses no `int()`/`float()`/`str()` (`type-conversion` is MANUAL_ONLY);
  - `type-conversion` converts given strings (for example `age_text = "12"`);
  - nowhere: no `if` (unit 3), no `and`/`or`/`not` (unit 3), no `round()` (unit 7);
  - `boolean` and `comparison` print or assign comparison results.
- **Unit 4:**
  - no `for`/`range` (unit 5), and no lists or string methods; the loops run over given values and computed stop conditions;
  - the Lesson-1 Try-its (`while-loop`, `loop-counter`) step only with `i = i + 1`: no `+=` (Lesson 2), no countdown `n = n - 1`, no `n = n // k` (Phase 0). They count passes only: no `if`-guarded counting (count-by-condition) and no stop on a computed value (sentinel-loop);
  - `accumulator` and `running-total` share a marker, and their two tasks are clearly different;
  - `sentinel-loop` sits in cells 61–66, before the `break` marker at 67, and uses no `break`. It stops on a plain computed condition, not a counter bound, and does not reuse the lesson's Collatz demo. Its stated domain guarantees every case ends.

### Phase B — solutions (a separate, fresh Opus session)

1. **`lesson-solutions.ipynb`:** per Try-it, a `#### Try it: <title>` cell with metadata `tryit: <id>` and its solution cell.
   - A case-backed solution asserts at least once, at the top level.
   - A `self-check` solution has no asserts.
2. **Runs:** solutions run clean under `exec-solutions`, and the case machinery agrees with every case.
3. **Disagreements:** where the solution and the case set disagree, the active session resolves it against the statement, and the report records the resolution.

### Phase C — teacher notes (active session, inline)

1. **Pacing.** `teacher-notes.md` for units 1, 2 and 4 gains the Try-it minutes, and each Try-it is named in its lesson's pacing line. Each lesson stays within the 60–90 min law. Where it would not, the existing 60-MINUTE CUT line names the Try-its that are dropped first. Unit 1 gains 9 (4 in Lesson 1) and unit 4 gains 7.
2. **Names.** Every reference to the old interactive cells becomes "Try it yourself". That covers unit-1 `teacher-notes.md:37` ("the 'real card' try-it cell"), unit-2 `teacher-notes.md:25,27` and unit-4 `teacher-notes.md:24,27,33,39`. "Try it" alone then always means the new Try-its.

### Phase D — verification (named)

0. **Phase 0:** its fixtures and the slide-label test pass.
1. **Checks:** `cases-check` and `teaching-check` (placement, closure, exact stdin, starters, `try-its-complete`) pass for the book; the notebook checks pass, `lesson-solutions.ipynb` included; site-check passes.
2. **Bundle comparison:** only units 1, 2 and 4 change, and only by new `try-it` items and their `#panel` blocks. Every existing item's revision is unchanged.
3. **Site:** the existing Try-it e2e (tryit-001) still passes. A sampled e2e opens one case-backed Try-it per unit in the reading view: a correct answer scores 10/10, and a wrong one scores lower. For unit 4 the wrong answer is a loop that never stops, which shows the stop path scores below 10/10.
4. **Editions:** the Student and Teacher Editions of units 1, 2 and 4 build with the boxes, and the publish audit passes. The python-concepts publication baseline is re-baselined for those units after confirming the diff is only the new boxes (and the Teacher Edition's solutions).
5. **Content gate:**
   - **blind solving:** both reviewers solve all 22 from their statements:
     - the 17 case-backed ones run against their 10 cases;
     - the two `expected-output` ones (`print`, `string-literal`) are checked pass/fail on exact output;
     - the three `self-check` ones (`run-program`, `comment`, `naming`) are checked for a complete checklist that a correct answer satisfies;
   - **boundary coverage** of each case set;
   - **fairness:** no case lies outside a stated domain;
   - **closure:** each starter, solution and statement uses only what was taught before it. The MANUAL_ONLY ids are the reviewers' explicit duty, since CI cannot see them: here `type-conversion`, `boolean`, `int-type`, `loop-counter`, `naming` and `error-messages`, plus the undetected `sentinel-loop`, `running-total` and `count-by-condition`.
6. **CI, merge and deploy:** `TMPDIR=/dev/shm bash scripts/ci-local.sh` green; `pre-merge-guard.sh --pr` OK; then redeploy learn.futurespark.cc (standing authorisation: `build-release.sh --after-ci`, then deploy the runner and the site, then `e2e:live`).
7. **The report records:**
   - each Try-it's id, concept, form and case coverage;
   - the placement and closure results;
   - the bundle comparison and the re-baseline;
   - any statement/solution disagreements and their resolution.

## Out of scope

- Units 3, 5–13 (unit 3 shipped in tryit-001; the rest are tryit-003 and tryit-004).
- Converting the old interactive "Try it yourself" cells of units 1, 2 and 4.
- The book-wide completeness rule (tryit-004).
- Any mechanism change beyond Phase 0 (see Global constraints).

This plan ships content, so Phase D is its named verification phase.

## Plan Review

### Round 1 (v1, a89e8936)

**[codex] gpt-6.2-sol: APPROVE WITH NITS** (1 SHOULD, 1 NIT)
1. `[FIXED]` SHOULD: give the brief the actual marker order (unit 4's differs from its manifest). → Phase A table.
2. `[FIXED]` NIT: separate the verification of the single-check forms. → Phase D.5.

**[opus] Opus 5.5: REJECT** (1 MUST, 3 SHOULD, 3 NIT)
1. `[FIXED]` MUST: unit 4's Lesson-1 Try-its cannot pass closure, because `i = i + 1` is detected as `accumulator`. → Phase 0.1, plus the `i = i + 1`-only limit in the brief.
2. `[FIXED]` SHOULD: incomplete closure limits. → Phase A's per-Try-it limits.
3. `[FIXED]` SHOULD: old interactive cells in units 1, 2 and 4, the teacher-note wording, and the slide-label clash. → Global constraints, Phase 0.2, Phase C.2.
4. `[FIXED]` SHOULD: pacing. → Phase C.1.
5. `[FIXED]` NIT: the error-messages bug lies in the task region. → Phase A brief.
6. `[FIXED]` NIT: unit 4's wrong e2e answer is a loop that never stops. → Phase D.3.
7. `[FIXED]` NIT: MANUAL_ONLY ids are the reviewers' duty. → Phase D.5.

### Round 3 (v2.3, the Phase 0.3 amendment, 7cde29b6)

**[codex] gpt-6.2-sol: APPROVE WITH NITS** (2 NIT). Defect confirmed; the fix is narrow; a content rewrite would distort the `comment` objective.
1. `[FIXED]` NIT: the exemption drops the stream against every printed block (the statement also prints the program). → Phase 0.3 fix wording.
2. `[FIXED]` NIT: an ownership test (another Try-it's starter still FAILs). → Phase 0.3 tests.

**[opus] Opus 5.5: APPROVE WITH NITS** (2 NIT). Defect confirmed; the fix hides no real leak; better than a rewrite.
1. `[FIXED]` NIT: key the skip on the id; never skip on an empty stream. → Phase 0.3 fix and tests.
2. `[FIXED]` NIT: a skipped solution's comments are invisible to the token audit. → A comment-line guard for skipped solutions, with a test.

**Gate: CLOSED** — consensus (both APPROVE WITH NITS) on the amendment.

### Round 2 (v2, 4d21ea5a)

**[opus] Opus 5.5: APPROVE WITH NITS** (2 NIT; all 7 round-1 findings closed)
1. `[FIXED]` NIT: Lesson-1 Try-its could use undetected count-by-condition or sentinel-loop. → Phase A brief (count passes only); D.5 adds `sentinel-loop`, `running-total` and `count-by-condition` to the reviewers' closure duty. (v2.1, 3212a97a)
2. `[FIXED]` NIT: the out-of-scope line named unit 1 only. → Units 1, 2 and 4. (v2.1)

**[codex] gpt-6.2-sol: APPROVE WITH NITS** (1 NIT; both round-1 findings closed)
1. `[FIXED]` NIT: a mixed-counter fixture, so `any()` cannot pass for `all()`. → Phase 0.1 tests. (v2.2)

**Gate: CLOSED** — consensus (both APPROVE WITH NITS), no open blockers.

## Content Review

### Round 1 (at 51f6010b)

**[codex] gpt-6.1-terra: REJECT** (2 MUST, 1 NIT). **Blind solve:** all 22 agree with the references (170 case outputs; the 2 expected-output Try-its match exactly; the 3 self-check lists are satisfiable and clear). No closure violation; cases inside their domains and covering their boundaries.
1. `[FIXED]` MUST: the audit skipped a turtle asset stream equal to the starter, without guarding its comments. → Only a notebook solution cell may be skipped; assets are always compared, with an asset regression. `94a380f3`.
2. `[FIXED]` MUST: the skipped-solution comment guard scanned only Python fences. → The whole printed chapter text is scanned, with prose and non-Python-fence regressions. `94a380f3`; completed in round 2's fix.
3. `[FIXED]` NIT: the unit-1 notes said "Four" single checks and named five. → "Five". `893ee6a8`.

**[opus] Opus 5.5: APPROVE WITH NITS** (5 NIT). **Blind solve:** all 22 agree; one plausible wrong answer per case-backed Try-it scores below 10/10.
1. `[FIXED]` NIT: no test pinned the old cells' slide label. → `site/test/slides.test.ts`. `94a380f3`.
2. `[FIXED]` NIT: the unit-4 notes called the infinite-loop hang-demo a "Try it yourself" cell. → Reworded. `893ee6a8`.
3. `[FIXED]` NIT: u04t03 Range Sum nearly copied the lesson demo. → Reworked as **Square Tiles** (a sum of squares): statement, starter and cases `8f528abc`; its solution from a separate fresh session `288af28e`.
4. `[FIXED]` NIT: some solution asserts checked only givens. → u01t10 and u02t05 assert computed lines `288af28e`. `[WONTFIX]` u01t06 Pet Card: at the `variable` marker only `print(a, b)` with literals is taught, so nothing computed exists to assert (accepted by [opus] in round 2).
5. `[FIXED]` NIT: the unit-2 cut line read two ways. → "Move at most one Try-it per lesson to homework." `893ee6a8`.

The publication baseline was refreshed for these content changes (`7d1ab0d6`).

### Round 2 (at 7d1ab0d6)

**[opus] Opus 5.5: APPROVE WITH NITS** (1 NIT). Square Tiles blind-solved 10/10, wrong answers score 0/10; all round-1 NITs closed; `94a380f3` sound and narrow.
1. `[FIXED]` NIT: u02t05 said "print three boolean results directly" while the reference prints saved variables. → "directly" dropped `4e72a121`; baseline `e2d2136e`.

**[codex] gpt-6.1-terra: REJECT** (1 MUST). Round-1 MUST 1 and the NIT closed; Square Tiles blind-solved, all 10 cases agree; the u01t10/u02t05 asserts are consistent.
1. `[FIXED]` MUST (round-1 MUST 2, still open): the comment guard dropped every token-equal fence in the Try-it's own box, so a statement fence with a hidden comment escaped. → Only the exact rendered starter block is removed, with a regression. `c9b0cc57`.

### Round 3 (at e2d2136e)

**[codex] gpt-6.1-terra: APPROVE.** MUST 2 closed; no new findings.

**Gate: CLOSED** — consensus ([opus] APPROVE WITH NITS round 2, [codex] APPROVE round 3), no open findings.

## Post-Execution Report

**Status:** all phases implemented; both gates closed (content gate: 3 rounds, consensus at `e2d2136e`).

### What changed
- **Phase 0.3 (tooling):**
  - the publish audit skips only a Try-it's solution cell, and guards that Try-it's comments against the whole chapter (`94a380f3`);
  - only the rendered starter block is exempt from the Try-it comment guard (`c9b0cc57`).
- **Units 1, 2 and 4:** 22 new in-class Try-its — statements, starters, ten-case sets and solutions — plus teacher-notes pacing.
  Units 1, 2 and 4 now hold 10, 6 and 7 Try-its, counting tryit-001's unit-1 pilot.
  Square Tiles was added in content-review round 1, and u02t05's statement was reworded in round 2.
- The publication digests were re-baselined after each content change (`7d1ab0d6`, `e2d2136e`).
- **e2e:** one case-backed Try-it per unit in `site/e2e/tryit.spec.ts` (D.3): 10/10 with the reference; lower with a hard-coded answer (units 1 and 2) or a loop that never stops (unit 4).

### Verification
- Blind solves by both reviewers: all 22 agree with the references, and one plausible wrong answer per case-backed Try-it scores below 10/10.
- `cases-check`, the publication tests and the e2e above run in the combined CI below.

### Full CI
Run once, combined, on `integration/m0-stack` (all queued M0 branches on `main`; the author's decision of 2026-12-09):
- `ci-local.sh` steps 1–5 passed at `aabcc67e`.
- Steps 6–7 were re-run in full at `d58a3b46`, after tryit-001's site fixes (its Content Review, Review 4), and passed: site vitest 625/625, runner 33/33, Playwright e2e (including `tryit.spec.ts`), PWA and solver e2e, and the pre-merge guard.

