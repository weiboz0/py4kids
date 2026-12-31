# Plan sav-005 — Short-answer variants for ACSL Unit 02 (recursive functions)

**Plan gate CLOSED (consensus, round 2, 2026-12-30).** v2.1 folds the last notes.
**v2** (2026-12-30) folded plan-review round 1 ([codex] REJECT, [opus] REJECT): the spacing never changes, reachable target answers, one use of `mod`, tied slots, a stated second method.
**v1** (2026-12-30) was the first draft.

**Origin:** the author's rollout choice of 2026-12-17 and answer of 2026-12-29 (small interpreters).
**Design:** design 018 D9.3 (a), with the v17 amendment (the cases notation; `<` in a declared program fence).
**Base:** stacked on sav-004. **Autopilot** per AGENTS.md.

## Goal

A student on a short answer in ACSL Unit 02 can press "Try other values", get the same recursive definition with other numbers, and check an answer to it. It is practice only.

## Survey

11 short answers, the Try-it included. **10 are registered.**
The eleventh, e07cc1a2 "Trace the Python Function", holds a Python program. It waits for the plan that brings the Python fence (Units 06 and 10), so this unit has `complete: false` until then, with a comment that names the item. It is not exempt.

## Part 1: mechanism

1. **`recursion` in `tools/variants/programs.py`,** beside `assembly`, with the same four functions. The grammar, from the lesson's "The cases notation":
   - One or more definitions, separated by one empty line. A definition is `name(v[, v]) = {` and its rows, one a line, each `{ value` then two or more spaces then `if condition`. The braces of a definition stand under one another; its `if`s need not (3151445d).
   - A name is one small letter; so is a variable (`x`, `y`). A value is built from whole numbers, variables, `+`, `-`, `*`, `mod`, the built-in `abs(…)` and `floor(… / …)`, brackets, and calls of the defined functions with the right number of arguments. `abs` and `floor` are not calls. A condition is one or two comparisons (`<`, `<=`, `>`, `>=`, `=`, `!=`) joined by `and` or `or`; it holds no call.
   - `mod` stands alone inside brackets or alone on one side of a comparison, as in every item, because the lesson gives it no place in the order of operations. A `-` always stands between two operands.
   - Refused by name: any other use of `mod`; a unary minus; a defined function's call inside a call's argument (the lesson: "ACSL never asks about a function applied to its own result"), a call of an undefined function, a row without a condition, `otherwise` (no item uses it), implied multiplication (`2x`), a number with a leading zero or above three digits.
   - The literals are the whole numbers. A slot is one of them, whole. A number that several rows share, such as a threshold, is **one binding** with several places in `at`, so the rows can never disagree.
   - **The spacing never changes.** Every slot in a fence is one digit, in the authored text and in its whole range, so no `if` can move. The check of sav-004 applies as it is: with the literals taken out, the two programs are equal.
2. **`<` in a declared program fence** (`tools/variants/markdown.py`, `build.py`): `Statement` takes the entry's declaration, in both places where the builder makes one. The scan for `<` skips the content of the one declared fence and still covers the rest of the source, `$` included everywhere. The site's own renderer escapes it; the parity tests cover it.
3. **Numbers in the prose:** the asked call (`` `f(11)` ``) stands in a code span, with its own slots: a whole number, whose sign is an ASCII `-` there (`f(-20)`). In 8a598b28 the prose names `f(6)`, `f(5)` and `f(4)`; in 3151445d the hint sentence names the size of the table. How each is tied:
   - Every place that shows the asked number is one binding: the three `f(6)`; the 3 of `f(3, 4)` with "from 0 to 3", and its 4 with "from 0 to 4".
   - `f(5)` and `f(4)` are derived slots. The rule `children_named` requires them to be the asked number less 1 and less 2.
   - `check_params` compares the whole question with its template, as the assembly families do.
4. **Lexicon:** Unit 02 adds the keywords `if`, `and`, `or`, `mod`, `abs`, `floor` and the symbols `<`, `>`, `=`, `*`. No slot value can hold one.
5. No schema, site or runner change.

## Part 2: content

1. **Who writes what** follows design D10. The packet: the 10 items without answers, the sampler, the interface, the notation page, the neutral rules.
2. **Generator:** `acsl/variants/recursion.py`: the interpreter, and the families `value` and `calls`.
   - Exactly one row must fit each argument; none or two is a fault. A condition is worked out in full, so both sides of an `and` must have a value. Comparisons, `mod` and `floor` are exact on whole numbers. `mod` of a negative number, and a division by 0 in `mod` or `floor`, are faults: the lesson leaves them out.
   - `runs_cleanly`: no such fault, at most 3,000 calls, depth at most 60, and no value beyond ±9,999. The other rules are false on a run that is not clean.
   - `one_row_fits`, on every item: exactly one row fits each whole number from 0 to 50 (−50 to 50 for 5f23eb55), and each pair from 0 to 10 with two variables, met by the run or not.
   - An unknown construct raises.
3. **Items.** Every rule was run against the authored questions, and the versions were counted by a program of the planner's own, after the own-answer guard. They are lower bounds from 700 to 2,500 draws; [opus] enumerated every legal setting and found the same or more. "Calls" counts the first one.

   | Item | Ranges | Rules besides `runs_cleanly` | Versions (at least) |
   |---|---|---|---|
   | 75f972fa "Step Down by Two" | the 3 added, 2 to 9; the 1 taken, 1 to 9; the threshold 3 to 7; the argument 9 to 20 | 3 to 7 calls; the answer at most 200 | 1,300 |
   | 0ff04372 "Odd, Even and Threes" | the 1 added, 1 to 9; the threshold 4 to 6; the argument 7 to 13 | 3 to 7 calls, with both recursive rows used; at most 1,000 | 180 |
   | fe9dfebf "Two Travellers" | the 2 added, 1 to 9; arguments 12 to 40 and 1 to 5 | 4 to 8 calls; at most 200 | 900 |
   | 80863612 "Branching Out" | the 1 taken and the 1 added, 1 to 5; the argument 6 to 8 | within ±200 | 71 |
   | 033f1c90 "Divide by Three" | the argument 27 to 242 | 4 or 5 calls | 151 |
   | d4d3e97c "Back and Forth" | the 2 and the 3 added and the 1, 1 to 9; the factor 2 or 3; the argument 6 to 12 | 4 to 8 calls; at most 500 | 940 |
   | 5f23eb55 "Around Zero" | the 7 taken, 5 to 9; the threshold 3 to 7; the 2 and the 4 added, 1 to 9; the argument −40 to −15 | 3 to 7 calls; the base case is reached with a negative number; reading `abs(x)` as `x` gives another value or none, which no positive argument allows; the answer is not 0 | 350 |
   | 8a598b28 "Counting the Calls" | the argument 4 to 9 | — | 6: `count` 5 |
   | 3151445d "Three Ways Down" | `x` 2 to 5, `y` 2 to 6 | at most 700; `key` is the pair in order of size, since the function is symmetric | 11 |
   | u02t01 "Down by Fours" | the factor 2 to 5; the 7 added, 1 to 9; the threshold 5 to 8; the argument 14 to 30 | 3 to 5 calls; at most 200, because it is the unit's first practice | 930 |

   `count` is 10 but for 8a598b28, and 8 for 3151445d.
   The numbers a title or the prose describes stay: the steps of "Step Down by Two" and "Down by Fours", the 3s of "Threes" and "Divide by Three", the 1 by which `y` grows, and the steps and threshold of the two-way recursions.
   033f1c90 has ten possible answers, but 3 and 7 are always shown (`x / 3`, "like `42` or `-7`"). Its target answer is drawn first from 4, 5, 6, 8 and 9.
   In d4d3e97c each argument reaches only one of the two base rows. Its `key` leaves out the number of the base row that is not reached, so two versions never have the same working.
4. **`answer_in_prompt`:** none planned. A small answer that equals a number in the definition is redrawn.
5. **No statement, title, hint or answer is changed.**

## Part 3: tests

- **Grammar:** each refusal of Part 1.1; slots over a sign, a name, a comparison or half a number; `mod` beside another operator; a unary minus; an `if` in another column is fine; all 10 definitions and those of the lesson that stay inside the grammar parse.
- **Tied numbers:** for every shipped row and boundary fixture of Units 02 and 15, the program in the statement equals the template in `params` filled with the row's values, and so does the question. So a threshold bound in one row only, or a corrupted place of the asked number, FAILs even when the run never meets the gap. A negative fixture for each: one threshold of 75f972fa fixed in the template and in the bindings alike, with an argument that skips the gap, refused by a second definition of `one_row_fits` that reads the statement alone; each of the three `f(6)`; swapped table ends.
- **`<`:** accepted in the declared fence; refused in the prose of the same statement, in an undeclared fence, and in every other unit's statements as before.
- **Parity with the site** for a definition with `<`, `<=` and `!=`, columns included.
- **Second method** (`tests/acsl_second_method_recursion.py`), from the statement alone, written by the active session before the generator arrives, and importing only the standard library: it translates each row to Python, collects every call that the asked one can reach, across both functions where there are two, and fills a table of values until nothing changes; a call that never fills has no value. For 8a598b28 it fills a second table, of calls: 1 plus the counts of the calls a row makes, repeats included. It must agree with every authored answer, every row and boundary fixture, and 200 more draws of each item, or every version where there are fewer.
- **The interpreter:** each construct; total calls against distinct arguments; both base rows of a pair of functions; two fitting rows, none, a negative `mod` and a loop without end each make every rule false and raise nothing; an unknown construct raises.
- **Rules:** a second definition of each, a refused value for each, no safe guess, every weighted answer present.
- **`complete: false`:** `variants-check` passes, and a test names e07cc1a2 as the one item not listed, and as the one statement of the unit that the parser refuses.
- **Pinned counts:** 151 registered items become 161. The test that pins the languages to assembly alone (`tests/test_variants_programs.py`) gets `recursion`, and keeps its refusal of an unknown one.
- **Browser:** one item, at 390 px too.

## Phases

As in sav-004: A mechanism and B generator at the same time; C content and tests; D site tests; E content gate with a blind solve of every version; F `scripts/ci-local.sh --all-books`, comparison with the deployed site, PR, guard, merge, redeploy, `e2e:live`, one version checked live.

## Out of scope

- e07cc1a2 (Python), the other interpreter units, and Unit 00.
- Operators, conditions, steps named by a title, and the number of rows as slots.

## Dispatch record

- Phase A (Part 1 and its tests): an Opus 5.6 subagent, 2026-12-30, in this branch's worktree.
- Phase B, the packet: written by the active session, 2026-12-30, outside the repository, as in sav-004; the scan of every canonical answer against its pages is recorded with the comparison.
- Phase B, the generator: a separate Opus 5.6 subagent, 2026-12-30, given only that folder. It wrote sav-004's interpreter and has seen no answer of Unit 02.
- Phase C, the second method: the active session, before the generator arrived. It gives the authored answer for all 10 items.
- The packet scan before the dispatch: every hit of a canonical answer in the pages was a one- or two-digit number standing for a range or a count. The weights of one item were taken out of the packet before the dispatch.
- Phase C, the comparison (2026-12-30): on the first build nine of ten items matched the authored answers at once. The tenth, d4d3e97c, failed because the assembly script dropped the empty line between its two definitions; with it, the interpreter matched too, unchanged. The second method agrees on all 103 rows and boundary fixtures.
- Phases C and D, the remaining tests: the Opus 5.6 subagent that wrote sav-004's, 2026-12-30.

## Plan Review

### Round 1 (v1, 6fda09af)

- [codex] gpt-6.3-astra: **REJECT** (3 Must Fix, 2 Should Fix, 1 Nit). [opus] Opus 5.6: **REJECT** (1 Must Fix, 4 Should Fix, 7 Nits). Both ran their own evaluator: the authored questions pass every rule, and the grammar takes all 10 definitions.

Folded, by subject:
1. `[FIXED]` Padding the spaces before `if` broke the design and the build, and no slot needs it → removed.
2. `[FIXED]` Two target answers of 033f1c90 are always shown → reachable targets.
3. `[FIXED]` A threshold bound in one row only could pass → every shipped program is compared with its filled template.
4. `[FIXED]` The asked numbers and the derived slots → one binding for each number, a rule, negative fixtures.
5. `[FIXED]` `mod` beside another operator is open in the lesson → refused.
6. `[FIXED]` The second method did not fit every item → stated, with its count of calls.
7. `[FIXED]` The design did not allow a partial unit → v17 does.
8. `[FIXED]` Nits: `abs` and `floor` are not calls; unary minus; faults of `mod` and `floor`; the columns of `if`; the unread base row of d4d3e97c; lower bounds; both uses of `Statement`; the status line.

### Round 2 (v2, 9a17bd77) — CONSENSUS

- [codex] gpt-6.3-astra: **APPROVE WITH NITS**. [opus] Opus 5.6: **APPROVE WITH NITS**. Every round-1 finding is closed.
  1. `[FIXED]` Should: a template and bindings that agree on a mistake would pass → the rule `one_row_fits`, with a second definition.
  2. `[FIXED]` Should: two version counts too high → corrected.
  3. `[FIXED]` Nits: the pinned language test; the design's status line.

## Content Review

### Round 1 (296cc73a..6af0aed6)

- **Blind solve 1,** every version and boundary fixture (103 rows): [codex] 103 of 103, [opus] 103 of 103.
- [codex] gpt-6.1-terra: **REJECT** (1 Must Fix, 1 Should Fix).
  1. `[FIXED]` Must: the grammar accepts `f(x mod 3)` and `abs(x mod 3)`, and the interpreter could not read them → it reads both.
  2. `[FIXED]` Should: a key that drops the argument's sign was checked on the authored example only → the key is gone, since the argument is now always negative.
- [opus] Opus 5.6: **APPROVE WITH NITS**, on condition that the first item is fixed and its rows are solved again. Its own evaluator agrees with all 103 rows, every legal setting of eight items and thousands of the others.
  1. `[FIXED]` Should: u02t01 is much heavier than the Try-it it replaces → 3 to 5 calls, at most 200.
  2. `[FIXED]` Nits: the missing records; the grammar and the interpreter.
  3. `[WONTFIX]` Nit: the answer 4 in three of nine versions of 033f1c90 → other weights give the same or lose a target.
- From the blind solvers' notes: `[FIXED]` versions of 5f23eb55 in which `abs` does nothing. `[WONTFIX]` the title "Odd, Even and Threes" and the column of an `if`, which are the book's; the longest calls of 8a598b28, which a table shortens.

### Round 2 (dae18939) — CONSENSUS

- **Blind solve 2,** every version of the two changed items (22 rows): [codex] 22 of 22, [opus] 22 of 22. [opus] had seen three of its rows with their answers in round 1.
- [codex] gpt-6.1-terra: **APPROVE**, no findings.
- [opus] Opus 5.6: **APPROVE**, no findings; its evaluator agrees with all 103 rows again.

**Content gate closed.** No `[OPEN]` items. The remaining tests and full CI are conditions of merge.

## Post-Execution Report

Branch `feature/sav-005-variants-unit-02`, stacked on sav-004. Plans sav-003, sav-004 and sav-005 are verified and merged together, by one full CI run on this branch.

### What shipped

- **10 more short answers with variants** in ACSL Unit 02. The book now has 161. e07cc1a2 waits for the Python fence, so the unit has `complete: false`.
- **Mechanism:** the cases notation as a program fence, and `<` inside a declared program fence (design 018 v17).
- **Interpreter:** `acsl/variants/recursion.py`, written from a packet without answers.
- **Tests:** a second method that fills tables and never recurses; 198 tests of the unit, with 200 more draws of each item or every setting; every shipped program and question of Units 02 and 15 compared with its filled template; one item in the browser test.
- No statement, title, hint or authored answer changed, and no production site file.

### Verification

- Before full CI: 1,919 tests of `tests/test_variants_*.py`, 198 of the unit, 9 of the answer model, and the vitest file (28 passed; the 13 checks of a built site run in CI). In a one-off check the site and Python showed the same text for all 1,568 statements of the 161 items.
- `scripts/ci-local.sh --all-books`: ALL GREEN on the merged branch at `525b88c9`, 2026-12-30, 16:31 to 19:28 (2 h 57 min): 5,538 unit tests (2 skipped) and the 82 aio site-export tests; every notebook, curriculum check, PDF and edition; 765 and 33 vitest tests; 420 browser, 26 and 10 offline tests; 314 reference solvers, 1,682 cases, no mismatch. One run covers ci-003 and sav-002 to sav-006.
- Comparison with the deployed build: the site that CI built differs from the deployed one only in `variants` on 138 ACSL items (sav-002 to sav-006 together) and in the release fields; no other book's content differs.

### Deviations from the plan

1. The content gate made u02t01 lighter and kept 5f23eb55 to negative arguments. They are in Part 2.
2. 033f1c90 has 151 versions within its target answers, fewer than 200, so its test compares all 216 settings that keep the rules.

