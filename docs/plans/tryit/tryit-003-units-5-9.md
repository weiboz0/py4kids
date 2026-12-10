# Plan tryit-003 — Try-its for units 5–9

**v1.1** (2026-12-09) folds plan-review round 1 ([codex] APPROVE WITH NITS: 4 SHOULD, 2 NIT; [opus] APPROVE WITH NITS: 6 SHOULD, 5 NIT). **Plan gate CLOSED (consensus, round 1).**
**v1** (2026-12-09) was the first draft.

**Design:** `docs/designs/015-test-cases-and-try-its.md` (v7.3), §4 row **tryit-002…**: D4 (Try-its, teaching markers, ordered closure, forms), D5, D7/D8.
**Mechanism:** tryit-001 (`docs/plans/tryit/tryit-001-mechanism.md`), with tryit-002's Phase 0 fixes (`docs/plans/tryit/tryit-002-units-1-2-4.md`: exact loop counters, the old cells' slide label, comment-only solutions in the publish audit). This plan adds content, plus Phase 0's one marker change.
**Precondition:** tryit-002 merged. This branch is stacked on `feature/tryit-002-units-1-2-4` and is rebased onto main after tryit-002 merges.
**Autopilot** per AGENTS.md and design 015 §1a.

## Goal

Every concept introduced in units 5–9 of *Python, Concept by Concept* gets its Try-it: one per concept, 17 in all.
Each of the five units then sets `try-its-complete: true`.

| Unit | Concepts without a Try-it (manifest `introduces:`) | New Try-its |
|---|---|---|
| 5 For and range | for-loop, range-function, nested-loops | 3 |
| 6 Turtle geometry | import-statement, turtle-basics (`turtle-drawing` shipped in tryit-001, u06t01) | 2 |
| 7 Functions | def-function, parameters, return-value, builtin-functions, scope | 5 |
| 8 Randomness | random-module | 1 |
| 9 Strings | string-index, string-slice, string-methods, in-operator, transform-each, linear-search | 6 |

tryit-004 covers units 10–13 (17 Try-its) and adds the book-wide completeness rule. With tryit-001's 6 and tryit-002's 22, that is all 62.

## Global constraints

- **No other mechanism change.** Everything is tryit-001's and tryit-002's, apart from Phase 0. If authoring finds another mechanism defect, it is a separate fix plan.
- **Every tryit-001 rule applies to every new Try-it:**
  - placement after its concept's `teaches:` marker, before the next marker or the end of that marker's `## Lesson N` band;
  - ordered closure over the starter and solution;
  - exact stdin, so no Try-it here reads `input()`;
  - starters run clean and hold no solution;
  - D3 case rules 1–8;
  - tryit-002's Phase 0 rules (exact loop counters; comment-only solutions) apply as shipped.
- **Check forms (D4).**
  - **Unit 6:** `import-statement` and `turtle-basics` take given sizes or counts and observe `turtle_segments()`, like u06t01. The starter is `no-exec`, and the solution is `assets/solutions_tryit_<id>.py` run through the stub.
  - **The other 15:** 10 given-values cases, or the expression form where the Try-it is a function call or a single expression. None is single-check.
- **Randomness (unit 8).** The `random-module` Try-it takes a given `seed` and calls `random.seed(seed)` before its first random choice, as the lesson does (cells 7–14).
  - Its 10 cases vary the seed and the other givens, and every expected result is computed by the exporter, as for the unit's exercises.
  - The case prelude seeds `random` itself, so a solution that leaves out `random.seed(seed)` still runs deterministically. The varied seeds exist so that such an answer scores below 10/10, and it is the reviewers' plausible wrong answer.
- **Turtle observation (unit 6).** `turtle_segments()` records segment endpoints, colour and width, not the final heading (`runner/py/fake_turtle.py`). Every assessed drawing requirement must be visible in the recorded segments, so no task assesses a final turn with no drawn move after it.
- **Short tasks.** One to eight lines each, a variation of an existing exercise, never a copy of the lesson demo just before it (tryit-002's content finding 3).
- **Asserts.** Each case-backed solution asserts a computed result, not only a given (tryit-002's content finding 4).
- **Unit 6's two remaining "Try it yourself" cells** (`u06l2try1` in Lesson 2, `u06l3try1` in Lesson 3) stay as old cells.
  - tryit-001 planned to convert them "in unit 6's Try-it plan".
  - Placement forbids it: Lessons 2 and 3 open no `teaches:` marker, so a Try-it there belongs to no concept band.
  - They keep the old `tryit` block type, and their slide label is "Try it yourself" (tryit-002 Phase 0.2).
  - This deviates from design 015 D4 (`docs/designs/015-test-cases-and-try-its.md:199`, which promises all three conversions) as well as from tryit-001 E.3. The report records the placement-driven exception. Neither the placement rule nor the markers are bent to force the conversion.
  - `publication.yaml` `turtle_tryits: {unit-06-turtle-geometry: 2}` counts exactly these two cells and stays 2.
- **Separate sessions.** Statements, starters and case sets come from one Opus session. Solutions come from a separate, fresh Opus session. Teacher notes are written by the active session inline.
- **Revision stability:** every existing item's check revision is unchanged. Only new Try-it items and their panels add keys, and no key retires. Phase 0's marker move changes no item or check.

## Phases

### Phase 0 — unit 5's shared marker (active session, inline)

- **The defect:** `for-loop`'s marker (`u05l003h`, cell 4) precedes `range-function`'s (`u05l006`, cell 7). The `for-loop` band (cells 4–6) has nothing to loop over without `range`: strings are unit 9 and lists unit 10. So no `for-loop` Try-it can pass ordered closure. The lesson's own demo there (cell 5) already uses `range(1, 101)`.
- **The fix:** `u05l003h` teaches `[for-loop, range-function]`, and `u05l006` loses its `teaches:`. This is the shared-marker form units 2, 4, 6 and 7 already use. Each concept is still marked exactly once (design 015's marker rule).
- **What follows** (intentional presentation changes, recorded in the report):
  - the lesson page shows `range-function` with `for-loop` in its first concept section; the former range card stays, without its concept label;
  - the structure report and the TOC change accordingly;
  - the D5 teaching link for `range-function` (`site/src/lib/mastery.ts`) resolves to `u05l003h`;
  - both concept chips appear on the slide holding the shared marker (`site/src/lib/slides.ts`);
  - today's `WARN: … concept range-function: detection first finds it in cell u05l004…` disappears.
- teaching-check and site-check pass. No item revision moves (revisions hash only check data, design 015 D5).

### Phase A — statements, starters and case sets (one Opus session)

For each of the 17 Try-its:
1. the `try-it` markdown cell and its starter in `lesson.ipynb`, placed by the rule;
2. its `cases.yaml` `try-its:` entry;
3. `try-its-complete: true` for units 5–9.

**The brief gives each unit's teaching-marker order** (after Phase 0):

| Unit | Marker order |
|---|---|
| 5 | {for-loop, range-function} → nested-loops |
| 6 | {import-statement, turtle-basics} → turtle-drawing (shipped) |
| 7 | {def-function, parameters} → return-value → builtin-functions → scope |
| 8 | random-module |
| 9 | string-index → string-slice → string-methods → in-operator → transform-each → linear-search |

**Marker availability is not instruction.** Ordered closure says which concept ids are available, not which API or form has been shown. So each Try-it sits after the particular operation it exercises has been demonstrated, and uses only forms its band shows.

**Shared-marker pairs get clearly different tasks** (tryit-002's accumulator/running-total rule):
- **unit 5:** `for-loop` repeats a body `range(n)` times; `range-function` needs a given start, stop or step (for example a countdown by a step), placed after the form it uses is shown;
- **unit 6:** the `import-statement` starter holds no `import turtle` and no `turtle.done()` (so it still runs clean), and the student writes the import and the `turtle.` prefix; `turtle-basics` gives the import and checks a given `pencolor`/`pensize`, which the segments record;
- **unit 7:** `def-function` varies the number of calls (a given count) or prints only literals, and its function never reads an outer name (that would be `scope`, taught at cell 54 and undetected); `parameters` sits after cell 8 and uses no default parameters.

**It also states the closure limits per Try-it:**
- **Unit 5:**
  - no lists or strings as iterables;
  - Lesson 1's Try-its use one loop only, since `nested-loops` comes in Lesson 3.
  - Bands: `for-loop`/`range-function` cells 4–23; `nested-loops` 47–83.
- **Unit 6** (cells 3–10, before `turtle-drawing` at 11):
  - no `penup`/`pendown`;
  - turtle methods are only `forward`, `left`/`right`, `pencolor` and `pensize`, as the first demos do. `for`/`range` loops are allowed (unit 5, and shown at cell 9), but a loop-based drawing sits after cell 10;
  - no later polygon, star or nested-pattern material;
  - `import-statement` must need the `turtle.` prefix: a program that imports the module and draws.
- **Unit 7:**
  - the `def-function` and `parameters` Try-its (cells 3–8) define functions that print, with no `return` (taught at cell 9);
  - `return-value` uses the expression form, a call;
  - `builtin-functions` uses only built-ins the lesson shows by its marker band;
  - `scope` (cells 54–66) uses no `global` and is not a near-copy of `add_bonus` (cell 55). Its plausible wrong answer must change the output. For example, the function returns an updated value, and the program prints both the caller's unchanged value and the saved result, so calling it without saving the result scores lower.
- **Unit 8:**
  - only `random.seed`, `random.randint` and `random.choice` (the lesson's functions); no `random.random`, `shuffle` or `uniform`;
  - a `random.choice` task sits after its demonstration (cells 17–23), choosing from a range or a string only;
  - the task is short and seeded.
- **Unit 9:**
  - bands: `string-index` 3–8, `string-slice` 9–23, `string-methods` 25–54, `in-operator` 55–79, `transform-each` 81–86, `linear-search` 87–95 (before the Challenge at cell 96);
  - `string-index` uses indexes only, no slices; `string-slice` uses no methods; `string-methods` uses only the methods its band shows and no `in`;
  - no `for ch in text` before cell 73 (where character iteration is first shown, in the `in-operator` band);
  - `transform-each` makes an explicit per-character decision and accumulation that `.upper()`/`.replace()` cannot do;
  - `linear-search` iterates explicitly and stops at the first match; it finds something a single `.find()` cannot (for example the first digit or first vowel, or a last occurrence); no `.find()` or `.index()` as the search;
  - `.split()` only to visit words, as the lesson does, never as a list to manipulate;
  - no lists anywhere (unit 10).

### Phase B — solutions (a separate, fresh Opus session)

1. **`lesson-solutions.ipynb`:** one solution per Try-it in each unit. Units 5, 7, 8 and 9 gain the file; unit 6 already has one.
   - Unit 6's two solutions are `assets/solutions_tryit_<id>.py`, each with its own `#### Try it:` group in unit 6's notebook running it through the stub, with asserts on the computed drawing, as u06t01 does.
   - Each case-backed solution asserts a computed result.
2. **Runs:** the solutions run clean, and the case machinery agrees with every case.
3. **Disagreements:** the active session resolves them against the statement and records each one.

### Phase C — teacher notes (active session, inline)

1. **Pacing:** each unit's pacing names its Try-its, with minutes, and stays within 60–90 min a lesson. Each 60-MINUTE CUT line names the Try-its to drop first.
2. **Old cells:** every teacher-note reference that calls an old cell a "try-it cell" uses the cell's own name instead ("Try it yourself", or "real-input cell" for the real-input cells): unit 5 `teacher-notes.md:23,26,37,40`, unit 7 `:24,27,36`, unit 8 `:22,25,35`, unit 9 `:35`. "Try it" alone then always means the new Try-its.
3. **Unit 6:** the notes say its Lesson 2 and 3 "Try it yourself" cells remain, and why.

### Phase D — verification (named)

0. **Phase 0:**
   - teaching-check and site-check pass;
   - the unit-5 structure-report change is recorded, the `range-function` strip link resolves to `u05l003h`, both chips sit on the shared-marker slide, and the old detection WARN is gone.
1. **Checks:**
   - `cases-check` and `teaching-check` (placement, closure, exact stdin, starters, `try-its-complete`) pass;
   - the notebook checks pass, `lesson-solutions.ipynb` included;
   - site-check passes;
   - the publish audit passes.
2. **Bundle comparison:**
   - only units 5–9 change, by new `try-it` items and `#panel` blocks;
   - unit 5's lesson blocks also change for the marker move;
   - every existing item's revision is unchanged, and no key retires.
3. **Site:** the Try-it e2e (tryit-001, tryit-002) still passes. A sampled e2e opens one case-backed Try-it in each of units 5, 7, 8 and 9: a correct answer scores 10/10 and a wrong one lower. One new unit-6 e2e, on the `turtle-basics` Try-it, follows tryit-001's turtle pattern: a correct drawing 10/10, a wrong colour or size lower. Both new turtle Try-its are verified on all 10 cases by cases-check.
4. **Editions:** units 5–9 build with the boxes, and the publish audit passes. `turtle_tryits` (2) and `teacher_turtle_drawings` (21) are unchanged; any change means the old cells were touched. The publication baseline is re-baselined after confirming that the diff is only the new boxes, the Teacher Edition solutions and the teacher notes.
5. **Content gate:**
   - **blind solving:** both reviewers solve all 17 and run them against the cases, and one plausible wrong answer per Try-it scores below 10/10 (for unit 8, a solution without `random.seed(seed)`; for unit 6, a wrong geometry or styling);
   - **boundaries and fairness** of each case set;
   - **closure,** including what CI cannot see: MANUAL_ONLY `scope` and `string-index`; the undetected `transform-each` and `linear-search`; `for ch in text` (detected only as `for-loop`); `global`; `.count`/`.title`/`.capitalize`; `random.random`/`shuffle`/`uniform`; `.split()` (seen only as string-methods); a trailing space (output is compared with whitespace collapsed, so u05t03's "no space at the end" is the teacher's to check); and each placement-after-demonstration limit above;
   - **no near-copies** of lesson demos.
6. **CI, merge and deploy:**
   - `TMPDIR=/dev/shm bash scripts/ci-local.sh` green;
   - `pre-merge-guard.sh --pr` OK;
   - redeploy (`build-release.sh --after-ci`, deploy the runner and the site, `e2e:live`).
7. **The report records:**
   - each Try-it's id, concept, form and coverage;
   - the Phase 0 marker move;
   - the bundle comparison and the re-baseline;
   - unit 6's kept cells;
   - any disagreements.

## Out of scope

- Units 1–4 (tryit-001, tryit-002) and 10–13 (tryit-004).
- The book-wide completeness rule (tryit-004).
- Converting any old "Try it yourself" cell, including unit 6's two (see Global constraints).
- Any mechanism change beyond Phase 0.

This plan ships content, so Phase D is its named verification phase.

## Plan Review

### Round 1 (v1, 71ef7022)

**[codex] gpt-6.2-sol: APPROVE WITH NITS** (4 SHOULD, 2 NIT; scope, forms, feasibility, Phase 0 and the kept unit-6 cells confirmed)
1. `[FIXED]` SHOULD: unit-9 manual limits (no `in` in string-methods; character iteration first at the in-operator band; no `.find()`/`.index()` as the search; explicit per-character transform; `split()` only to visit words). → Phase A unit 9.
2. `[FIXED]` SHOULD: marker availability is not instruction. → Phase A "Marker availability" and per-unit placement limits.
3. `[FIXED]` SHOULD: Phase 0's other consumers (the D5 link, slide chips). → Phase 0 and D.0.
4. `[FIXED]` SHOULD: turtle tasks only assess what the segments record. → Global constraints; D.5 wrong geometry/styling.
5. `[FIXED]` NIT: the kept unit-6 cells also deviate from design 015 D4:199. → Global constraints.
6. `[FIXED]` NIT: unit 6 notebook groups and the sampled turtle e2e. → Phase B.1, D.3.

**[opus] Opus 5.5: APPROVE WITH NITS** (6 SHOULD, 5 NIT; ran the detector on candidate code in every risky band)
1. `[FIXED]` SHOULD: `.find()` solves linear-search; transform-each needs a per-character decision. → Phase A unit 9.
2. `[FIXED]` SHOULD: shared-marker pairs need clearly different tasks; def-function must not read outer names. → Phase A "Shared-marker pairs".
3. `[FIXED]` SHOULD: the scope Try-it's wrong answer must change the output. → Phase A unit 7.
4. `[FIXED]` SHOULD: "try-it cell" wording in units 5, 7, 8, 9 notes. → Phase C.2.
5. `[FIXED]` SHOULD: name what the detector cannot see; no `for ch in text` before cell 73. → Phase A unit 9, D.5.
6. `[FIXED]` SHOULD: the case prelude seeds `random`, so a no-seed answer still runs. → Global constraints (randomness), D.5.
7. `[FIXED]` NIT: only unit 6 has `lesson-solutions.ipynb`. → Phase B.1.
8. `[FIXED]` NIT: record the range-function WARN disappearing. → Phase 0, D.0.
9. `[FIXED]` NIT: the linear-search Try-it sits before the Challenge (cell 96). → Phase A unit 9 bands.
10. `[FIXED]` NIT: turtle methods vs loops. → Phase A unit 6.
11. `[FIXED]` NIT: the turtle counts stay 2 and 21. → Global constraints, D.4.

**Gate: CLOSED** — consensus (both APPROVE WITH NITS), no open blockers.

## Content Review

### Round 1 (at 59ac62ef)

**[codex] gpt-6.1-terra: REJECT** (1 MUST, 1 SHOULD). **Blind solve:** all 17 agree on 10/10 cases; one plausible wrong answer per Try-it scores 0–5/10.
1. `[FIXED]` MUST: u09t03 and u09t06 were near-copies of demos u09l012 and u09l027. → Reworked as **Read a Field** (`find`, a slice, `strip`) and **Spot the Typo** (the first index where two strings differ), statements `c2566d89`, solutions from a separate fresh session `68d7d2cb`, notes `f43e5f84`.
2. `[FIXED]` SHOULD: the units 7–9 60-minute cuts named no Try-its. → `6339542c`.

**[opus] Opus 5.5: APPROVE WITH NITS** (1 SHOULD, 6 NIT). **Blind solve:** all 17 agree; every wrong answer scores below 10/10.
1. `[FIXED]` SHOULD: u05t03's "no space at the end" is invisible to the whitespace-collapsing check. → Kept; D.5 lists it and unit-5 notes tell teachers to look for it. `af768cb5`.
2. `[FIXED]` NIT: u09t01 "joined with `+`" wording. → `c2566d89`.
3. `[FIXED]` NIT: u07t02 asserted only `result is None`. → Plus a computed printed-line assert. `68d7d2cb`.
4. `[FIXED]` NIT: u08t01's top-level `random.seed(4)`. → Kept (the lesson-solutions policy requires it) and commented. `68d7d2cb`.
5. `[FIXED]` NIT: u09t04 had one both-words case. → "SMOKE then Fire" added. `c2566d89`.
6. `[FIXED]` NIT: unit-6 Try-it minutes disagreed. → `af768cb5`.
7. `[WONTFIX]` NIT: the new e2e blocks `test.skip` when the lookup is null. → The pattern tryit-001/002 use; a missing Try-it fails cases-check through `try-its-complete: true` anyway (accepted by [opus] in round 2).

The publication baseline was refreshed for these changes (`b5e8050d`).

### Round 2 (at b5e8050d)

**[opus] Opus 5.5: APPROVE.** Read a Field and Spot the Typo blind-solved 10/10, wrong answers 0–8/10; all round-1 findings closed; WONTFIX accepted.

**[codex] gpt-6.1-terra: APPROVE.** Both findings closed; both new Try-its blind-solved 10/10, wrong answers 5/10.

**Gate: CLOSED** — consensus (both APPROVE), no open findings.

## Post-Execution Report

**Status:** all phases implemented; both gates closed (content gate: 2 rounds, consensus at `b5e8050d`).

### What changed
- **Units 5–9:** 17 new in-class Try-its — statements, starters, ten-case sets and solutions.
  Units 5, 6, 7, 8 and 9 now hold 3, 3, 5, 1 and 6 Try-its, counting tryit-001's unit-6 pilot.
  Unit 6's are turtle drawings, scored by self-check lists.
- **Unit 9:** Try-its u09t03 (Read a Field) and u09t06 (Spot the Typo) were reworked in content-review round 1, with new solutions and teacher notes naming them.
- **Teacher notes:** each unit's 60-minute cuts name the Try-its to move first, with Try-it minutes for unit 6 and the unit-5 trailing-space caveat.
- The publication digests were re-baselined (`b5e8050d`).
- **e2e:** one case-backed Try-it each in units 5, 7, 8 and 9 scores 10/10 with its reference and lower with a wrong answer (unit 8: without `random.seed(seed)`). Unit 6's `turtle-basics` Try-it scores 10/10, and lower with a wrong pen size or colour.

### Verification
- Blind solves by both reviewers: all 17 agree on 10/10 cases, and every wrong answer scores below 10/10.
- `cases-check`, the publication tests and the e2e above run in the combined CI below.

### Full CI
Run once, combined, on `integration/m0-stack` (all queued M0 branches on `main`; the author's decision of 2026-12-09):
- `ci-local.sh` steps 1–5 passed at `aabcc67e`.
- Steps 6–7 were re-run in full at `d58a3b46`, after tryit-001's site fixes (its Content Review, Review 4), and passed: site vitest 625/625, runner 33/33, Playwright e2e (including `tryit.spec.ts`), PWA and solver e2e, and the pre-merge guard.

