# Plan sav-005 — Short-answer variants for ACSL Unit 02 (recursive functions)

**v1** (2026-12-30) is the first draft.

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
   - One or more definitions, separated by one empty line. A definition is `name(v[, v]) = {` and its rows, one a line, each `{ value` then two or more spaces then `if condition`; the braces stand under one another.
   - A name is one small letter; so is a variable (`x`, `y`). A value is built from whole numbers, variables, `+`, `-`, `*`, `mod`, `abs(…)`, `floor(… / …)`, brackets and calls of the defined functions with the right number of arguments. A condition is one or two comparisons (`<`, `<=`, `>`, `>=`, `=`, `!=`) joined by `and` or `or`; it holds no call.
   - Refused by name: a call inside a call's argument (the lesson: "ACSL never asks about a function applied to its own result"), a call of an undefined function, a row without a condition, `otherwise` (no item uses it), implied multiplication (`2x`), a number with a leading zero or above three digits.
   - The literals are the whole numbers. A slot is one of them, whole. A number that several rows share, such as a threshold, is **one binding** with several places in `at`, so the rows can never disagree.
   - Substitution keeps the row's text, but a longer number moves the `if` of its row to the right. The build pads or trims the run of spaces before `if`, down to two, so that the column stays when it can. The second check compares the programs with literals and those runs taken out.
2. **`<` in a declared program fence** (`tools/variants/markdown.py`, `build.py`): `Statement` takes the entry's declaration. The scan for `<` skips the content of the one declared fence and still covers the rest of the source, `$` included everywhere. The site's own renderer escapes it; the parity tests cover it.
3. **Numbers in the prose:** the asked call (`` `f(11)` ``) stands in a code span, with its own slots: a whole number, whose sign is an ASCII `-` there (`f(-20)`). In 8a598b28 the prose names `f(6)`, `f(5)` and `f(4)`; in 3151445d the hint sentence names the size of the table. They are derived slots, and `check_params` and a rule tie them to the asked numbers.
4. **Lexicon:** Unit 02 adds the keywords `if`, `and`, `or`, `mod`, `abs`, `floor` and the symbols `<`, `>`, `=`, `*`. No slot value can hold one.
5. No schema, site or runner change.

## Part 2: content

1. **Who writes what** follows design D10. The packet: the 10 items without answers, the sampler, the interface, the notation page, the neutral rules.
2. **Generator:** `acsl/variants/recursion.py`: the interpreter, and the families `value` and `calls`.
   - Exactly one row must fit each argument; none or two is a fault. Comparisons, `mod` and `floor` are exact on whole numbers. `mod` of a negative number is a fault, because the lesson leaves it out.
   - `runs_cleanly`: no such fault, at most 3,000 calls, depth at most 60, and no value beyond ±9,999. The other rules are false on a run that is not clean.
   - An unknown construct raises.
3. **Items.** Every rule was run against the authored questions, and the versions were counted by a program of the planner's own. "Calls" counts the first one.

   | Item | Ranges | Rules besides `runs_cleanly` | Versions (at least) |
   |---|---|---|---|
   | 75f972fa "Step Down by Two" | the 3 added, 2 to 9; the 1 taken, 1 to 9; the threshold 3 to 7; the argument 9 to 20 | 3 to 7 calls; the answer at most 200 | 1,300 |
   | 0ff04372 "Odd, Even and Threes" | the 1 added, 1 to 9; the threshold 4 to 6; the argument 7 to 13 | 3 to 7 calls, with both recursive rows used; at most 1,000 | 180 |
   | fe9dfebf "Two Travellers" | the 2 added, 1 to 9; arguments 12 to 40 and 1 to 5 | 4 to 8 calls; at most 200 | 900 |
   | 80863612 "Branching Out" | the 1 taken and the 1 added, 1 to 5; the argument 6 to 8 | within ±200 | 71 |
   | 033f1c90 "Divide by Three" | the argument 27 to 242 | 4 or 5 calls | 160 |
   | d4d3e97c "Back and Forth" | the 2 and the 3 added and the 1, 1 to 9; the factor 2 or 3; the argument 6 to 12 | 4 to 8 calls; at most 500 | 1,800 |
   | 5f23eb55 "Around Zero" | the 7 taken, 5 to 9; the threshold 3 to 7; the 2 and the 4 added, 1 to 9; the argument ±15 to 40 | 3 to 7 calls; the base case is reached with a negative number; the answer is not 0 | 350 |
   | 8a598b28 "Counting the Calls" | the argument 4 to 9 | — | 6: `count` 5 |
   | 3151445d "Three Ways Down" | `x` 2 to 5, `y` 2 to 6 | at most 700; `key` is the pair in order of size, since the function is symmetric | 11 |
   | u02t01 "Down by Fours" | the factor 2 to 5; the 7 added, 1 to 9; the threshold 5 to 8; the argument 14 to 30 | 3 to 7 calls; at most 500 | 560 |

   `count` is 10 but for 8a598b28, and 8 for 3151445d.
   The numbers a title or the prose describes stay: the steps of "Step Down by Two" and "Down by Fours", the 3s of "Threes" and "Divide by Three", the 1 by which `y` grows, and the steps and threshold of the two-way recursions.
   033f1c90 has eight possible answers. Its target answer is drawn first, from 3 to 8.
4. **`answer_in_prompt`:** none planned. A small answer that equals a number in the definition is redrawn.
5. **No statement, title, hint or answer is changed.**

## Part 3: tests

- **Grammar:** each refusal of Part 1.1; slots over a sign, a name, a comparison or half a number; a threshold bound in one row only, which makes the rows overlap or leave a gap, is caught by `runs_cleanly`; all 10 definitions and those of the lesson that stay inside the grammar parse.
- **`<`:** accepted in the declared fence; refused in the prose of the same statement, in an undeclared fence, and in every other unit's statements as before.
- **Parity with the site** for a definition with `<`, `<=` and `!=`, columns included.
- **Second method** (`tests/acsl_second_method_recursion.py`), from the statement alone, written by the active session before the generator arrives, and importing only the standard library: it translates each row to Python, and fills a table upward from the base cases instead of recursing. It must agree with every authored answer, every row and boundary fixture, and 200 more draws of each item, or every version where there are fewer.
- **The interpreter:** each construct; two fitting rows, none, a negative `mod` and a loop without end each make every rule false and raise nothing; an unknown construct raises.
- **Rules:** a second definition of each, a refused value for each, no safe guess, every weighted answer present.
- **`complete: false`:** `variants-check` passes, and a test names e07cc1a2 as the one item not listed.
- **Pinned counts:** 151 registered items become 161.
- **Browser:** one item, at 390 px too.

## Phases

As in sav-004: A mechanism and B generator at the same time; C content and tests; D site tests; E content gate with a blind solve of every version; F `scripts/ci-local.sh --all-books`, comparison with the deployed site, PR, guard, merge, redeploy, `e2e:live`, one version checked live.

## Out of scope

- e07cc1a2 (Python), the other interpreter units, and Unit 00.
- Operators, conditions, steps named by a title, and the number of rows as slots.

## Plan Review

## Content Review

## Post-Execution Report
