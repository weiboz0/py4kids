# Plan sav-007 — Short-answer variants for ACSL Units 06 and 10 (pseudocode and Python), and the last item of Unit 02

**v1** (2026-12-30), the first draft.

**Origin:** the author's rollout choice of 2026-12-17 and answer of 2026-12-29 (small interpreters).
**Design:** design 018 D9.3 (a), with a v19 amendment (Part 0).
**Base:** main after PR #200. **Autopilot** per AGENTS.md.

## Goal

A student on a "What does this program do?" question in Unit 06 or 10 can press "Try other values", get the same program with other numbers, and check an answer to it. It is practice only.

## Survey

33 short answers: 16 in Unit 06, 16 in Unit 10, and `e07cc1a2` of Unit 02. 22 programs are ACSL pseudocode and 11 are Python.
**All 33 are registered.** Units 06 and 10 get `complete: true`, and Unit 02's `complete: false` becomes `true`.
Every program prints one line of whole numbers. Seven have an input: four in a code span such as `n = 7` (5435da91, b65b7a35, 5290304a, d58a828d) and three in an Input block (9b7f57ab, 7d665dc6, 8825c521).

## Part 0: design amendment v19

- Two languages, `wdtpd` (ACSL pseudocode, info string `text`) and `python` (info string `python`).
- The literals of both are the whole numbers. A `-` is a sign only where the grammar has a signed number: after `STEP ` in pseudocode, and as the third argument of `range`. There the slot is the digits alone, so a direction never changes.
- **The input.** A statement with a program fence may show its input in one more place, and slots may stand there:
  - a paragraph that is `**Input.**` and one code span `name = number`, where `name` is the program's `INPUT` name; or
  - the paragraph `**Input**` followed at once by one `text` fence with one line of whole numbers separated by single spaces.
  The program's fence stays the only one with the language's info string and must come first. A second fence anywhere else is refused, as before.
- A program that reads input must have one of the two, and a program that reads none must have neither.

## Part 1: mechanism

1. **`wdtpd` in `tools/variants/programs.py`.** Blocks are indented by three spaces and must close: `FOR v = e TO e [STEP e]` with `NEXT v`; `WHILE c` with `END WHILE`; `IF c THEN`, `ELSE`, `END IF`. Other lines: `INPUT v`; `OUTPUT e, …` as the last line only; `target = e`; and the first line of an array, `A(1) = 5, A(2) = 8, …`.
   - An expression holds whole numbers, names, `A(e)`, `A(e, e)`, `int(e)`, `abs(e)`, brackets, and `+ - * / %` with one space on each side. A condition is one comparison (`<= >= == < >`). `/` stands only inside `int( … )`, as the lesson says.
   - Every other construct of Unit 03's table (`^`, `!`, `&&`, `||`, `ELSE IF`, strings, `sqrt`) is refused here and waits for sav-008.
2. **`python`.** The grammar is Python's own `ast`, restricted to an allow-list of nodes: assignment to a name or an item, `for … in range(…)` and `for … in <name>`, `while`, `if/else`, one `def` with `return`, `print` of values, `int(input())`, `input().split()`, `.append`, `len`, `abs`, list literals, `+ - * // %`, one comparison. The text must also tokenize without comments or strings. The literals are the `NUMBER` tokens.
3. **`markdown.py`** places the input. **`build.py`** checks the program and the input together. The generator gets both templates in `params` (`program`, `input`) and `check_params` compares them with the statement in full.
4. No schema, runner or production site change is expected. The site highlights `python` fences today.

## Part 2: content

1. **Who writes what** follows design D10: a packet without answers.
2. **Generator** `acsl/variants/wdtpd.py`: one interpreter with two front ends, and one family, `output` (the printed line, one space between values). Python is **not** run with `exec`: the interpreter walks the tree, so that the tests can use real Python as the second method.
   - `int(a / b)` is exact, with fractions, and rounds down. `//` too.
   - `runs_cleanly` is false for a fault of the values: a box read before it is set or, in Python, past the end; a division by 0; `%` with a number below 0, which Unit 06 leaves out; a value beyond ±99,999; more than 400 passes.
   - It raises for a construct outside the language: a counter read after its loop, a counter assigned inside it, `STEP 0`, a negative list index.
   - `FOR` evaluates its bounds once. No program changes a bound inside its loop, and the grammar refuses one that does.
3. **Items.** Every rule was run against the authored questions, and the versions were counted from 700 draws, both by a throwaway translator of the planner's; the counts are lower bounds, before the own-answer guard. "End" and "Floor" stand only where the authored question catches that mistake too: d8eacfd1 and fa934184 do not hit their end, so they have no "End" rule. "End" rule: reading `TO` as stopping before its end, or `range` as including it, changes the answer. "Floor" rule: chopping toward zero changes it.

   | Item | Varies | Rules besides `runs_cleanly` | Versions |
   |---|---|---|---|
   | c9aeac8c "Up in Threes" | start 1–9, end 15–30; step stays | end is hit, so "End" holds | 48 |
   | d8eacfd1 "Range Stops Early" | start 1–9, end 20–40, step 2–5 and not 3 | both branches run | 349 |
   | fa934184 "Counting Down" | start 9–20, end 1–4, step 3–6, `p` 1–3 | 3 to 5 passes | 288 |
   | afe7eb96 "Zero Passes or More?" | `x` 20–40, bounds 6–12 and 1–5, limit 8–20, step 2–5 | the first loop never starts; the second runs 2 to 6 times; running the first loop downward changes the answer | 483 |
   | 9b7f57ab | a number of 5 digits | one digit is 0, not the first or last; odd and even digits | 154 |
   | 5435da91 | `n` 2–50, no multiple of 11 | the best is not in the last pass | 36 |
   | d3796d53 | `a` 2–9, passes 5–7 | a difference below 0 occurs before `abs`; "End" | 15 |
   | 1c8d4cef "Floor Division Below Zero" | `x` 2–12, step 3–7 | "Floor" | 41 |
   | 044994d3 "Halving Past Zero" | `x` 25–70, 8–15 | "Floor"; 3 to 6 passes | 168 |
   | cce0ac2b "Pairs That Add to Threes" | size 3–7 | — | 5 |
   | 7d665dc6 "Stepping Down Inside" | `n` 4–9 | — | 6 |
   | b65b7a35 "Powers of Three" | `n` 28–300 | — | 255 |
   | e7c1fdf0 "Biggest Jump" | `prev` 2–9, factor 3–8 | — | 48 |
   | a6114ad2 | `a` 1–4, `b` 50–150 | 4 to 6 passes | 293 |
   | 5290304a | `n` 7–13 | — | 7 |
   | 63d63e74 | start 85–120, end 50–65, step 6–9 | 4 to 7 passes; both parities occur | 369 |
   | d58a828d "Squares Minus Threes" | `n` 5–8, the box printed 1–5 | — | 20 |
   | c91c1886 | seven values 1–9 | some value equals its position | 355 |
   | b7d59c39 | five values 1–9 | all differ | 172 |
   | 7c9c0e85 | six values 1–9 | the largest or the smallest value stands twice, so `>=` and `<` matter | 318 |
   | b59b6dc0 | six values 1–9 | 2 to 4 swaps; one pass does not sort them | 538 |
   | 9d9b8421 | five values 1–9, turns 2–4 | all differ | 178 |
   | c50d8794 "Shifting the Wrong Way" | five values 1–9 | all differ; a correct shift gives another answer; `key` is the first value | 9 |
   | 8825c521 "Tally of Values" | ten values 1–6 | — | 701 |
   | dd73c17e | five values 1–9 | adding the old neighbours gives another answer | 698 |
   | 8e33229f | seven values 1–9 | all differ | 27 |
   | 1e554a86 "The Heaviest Row" | factor 2–4, modulus 4–9 | the heaviest is not row 0 | 16 |
   | 59fd0235 "Both Diagonals" | size 3–6, the `5` follows as size + 1 | — | 4 |
   | ed29c57f | nine values 1–9 | all differ | 701 |
   | 1ee5e3e7 "Equal Neighbours" | modulus 2–5 | — | 4 |
   | c64b4187 "Marking Multiples" | the bound 20–36, in its four places | — | 17 |
   | d8a8467a "The Snake Grid" | first number 1–9, the box printed: row 2–4, column 1–4 | — | 108 |
   | e07cc1a2 | a number of 4 digits | the digits differ | 331 |

   `count` is 10, except where the last column says fewer than 12: there it is the number of versions that exist, and 4 at least.
   In d8a8467a the second number printed is always the same, because the snake's two diagonals do not depend on the first number. The box printed carries the practice.
   "Up in Threes", "Powers of Three", "Pairs That Add to Threes" and "Squares Minus Threes" name their 3, which stays.
4. **No statement, title, hint or answer is changed.**

## Part 3: tests

- **Grammar:** a refusal for every rule of Part 1; a slot over a name, a keyword, an operator, a sign or half a number; the input block missing, doubled or misplaced; a `python` fence without its declaration. All 33 programs parse.
- **Parity with the site** for a `python` fence, an input code span and an Input block.
- **Second method** (`tests/acsl_second_method_wdtpd.py`), written by the active session before the generator arrives, from the statement alone: ACSL is translated to Python line by line with the lesson's table and run; Python is run as it is, in a subprocess, with the statement's input. It must agree with every authored answer, every row and boundary fixture, and 200 more draws of each item.
- **Rules:** a second definition of each, and a refused value for each. Every fault makes all rules false and raises nothing. No safe guess: at most a third of an item's versions share an answer (an item with fewer than 8 versions: all differ).
- **Independence:** the import scan covers the new module and `assets/trace*.py`.
- **Pinned counts:** 175 registered items become 208.
- **Browser:** three items (pseudocode with an input span, Python with an Input block, an array), at 390 px too.

## Phases

As in sav-004 to sav-006: A mechanism and B generator at the same time; C content and tests; D site tests; E content gate with a blind solve of every version; F `scripts/ci-local.sh --all-books`, comparison with the deployed site, PR, guard, merge, redeploy, `e2e:live`, one version of each unit checked live.

## Out of scope

- Units 03 and 14 (strings, real numbers, `&&`, `ELSE IF`): sav-008, on the same interpreter. Unit 00.
- Changing an operator, a comparison, a name or the direction of a loop.

## Plan Review

## Content Review

## Post-Execution Report
