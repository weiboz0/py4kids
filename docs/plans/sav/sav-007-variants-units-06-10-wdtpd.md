# Plan sav-007 — Short-answer variants for ACSL Units 06 and 10 (pseudocode and Python), and the last item of Unit 02

**Plan gate CLOSED (consensus, round 3, 2026-12-30).** v2.1 folds round 2.
**v2** (2026-12-30) folded plan-review round 1 (both REJECT): exact grammars, one input form per language, counts after the own-answer guard, the tie of "Biggest Jump", the list of faults, the tests that change.
**v1** (2026-12-30) was the first draft.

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

- Two languages, `wdtpd` (ACSL pseudocode, info string `text`) and `python` (info string `python`). D2's list of info strings and D3.1's sentence on other fences are updated.
- The literals of both are the whole numbers in decimal digits, `0|[1-9][0-9]*`, at most four digits in a program and five in an input (`40721`). A minus sign is never part of a slot, so a direction or a sign never changes. Digits inside a name (`d1`) are no literal.
- **The input.** Slots may stand in one more place, after the program:
  - `wdtpd`: a paragraph that is `**Input.**` and one code span `name = number`, where `name` is the program's `INPUT` name;
  - `python`: the paragraph `**Input**` followed at once by one `text` fence with one line of whole numbers separated by single spaces.
  A program that reads input must have its language's form, and one that reads none must have neither; it may say `**Input.** None: the program reads no input.`, in exactly these words. `int(input())` needs exactly one number, `input().split()` one or more. Any other second fence is refused, as before.
- Every slot of these two languages is exactly one whole numeral of the program or of the input, before and after substitution. A slot in the prose is refused. The names, the separators and how many numbers the input has never change.
- An interpreter must agree with every authored item in its language **of the units that are registered**; Units 00, 03 and 14 join with their own plans.

## Part 1: mechanism

1. **`wdtpd` in `tools/variants/programs.py`.** Blocks are indented by three spaces and must close: `FOR v = e TO e`, with or without ` STEP e`, and `NEXT v`; `WHILE c` and `END WHILE`; `IF c THEN`, with or without `ELSE`, and `END IF`. Other lines: `INPUT v`; `OUTPUT e, …`, as the last line only; `target = e`; and, as the first line only, the filling of one array, `A(0) = 4, A(1) = 9, …`, from position 0 or 1 upward.
   - A name is a small letter with more small letters or digits after it (`best`, `d1`); an array is one capital letter.
   - An expression holds numerals, names, `A(e)`, `A(e, e)`, `int(e)`, `abs(e)`, brackets, and `+ - * / %` with one space on each side, read with the usual precedence from left to right. `/` stands only inside `int( … )`.
   - A signed numeral (`-20`, no space) stands only after `STEP ` and as the whole right side of a comparison (044994d3).
   - A condition is one comparison (`<= >= == < >`).
   - An array has one number of positions throughout, and no name is both a variable and an array.
   - Refused, waiting for sav-008: `^`, `!`, `!=`, `&&`, `||`, `ELSE IF`, strings, `sqrt`.
2. **`python`:** Python's own `ast` with an allow-list, and everything else refused by node name.
   - Statements: an assignment to one name or one item; `for name in range(1 to 3 arguments)`; `for name in name`; `while`; `if` with or without `else`; one `def` at the top with plain parameters, whose body is `if` and `return`; a last line `print(e, …)`; `name.append(e)`.
   - Expressions: whole numbers, names, items `A[e]` and `A[e][e]`, list literals (nested ones too), `+ - * // %`, a minus sign before a numeral as the third argument of `range`, one comparison, and the calls `len(name)`, `abs(e)`, `int(input())`, `input().split()`, `int(name)` for a loop variable over the split input, and the defined function with as many arguments as it has parameters.
   - Refused by a test each: keyword, default and starred arguments, decorators, chained comparisons, `True`, `False` and `None` (constants that are no plain `int`), `1.5`, `1e3`, `3j`, `0x10`, `1_000`, strings, comments.
3. **Both:** the bounds of a counted loop (`FOR`, `range`, and the list that a `for` goes through) may not change inside it: no name in them is assigned there, and no list whose `len` they use is appended to. Assigning to an item is fine (b59b6dc0). A counter is not assigned in its loop, and is not read after it before it has a new value. Using its name again for a later loop is fine. None of this concerns `WHILE`: its condition is worked out again before every pass, the first included, and what it names usually changes (a6114ad2).
4. **`markdown.py`** places the input and lets `<` stand in the program's fence when there are two fences (`_outside_fence`, `Statement.info`). **`build.py`:** `_fence_problems` and `_changed_problems`, which assume one fence, take the program and the input together, and refuse a slot that is not one numeral of either. The generator gets both templates in `params` (`program`, `input`), and `check_params` compares them with the statement in full.
5. **Lexicon:** Units 06 and 10 add their keywords, function names and operators except `-`.
6. No schema, runner or production site change: the site highlights `python` fences today. The site's **test helper** `visibleText` changes in Phase D: a highlighted Python line has several tokens.

## Part 2: content

1. **Who writes what** follows design D10: a packet without answers.
2. **Generator** `acsl/variants/wdtpd.py`: one interpreter with two front ends, and one family, `output` (the printed line, one space between values). Python is **not** run with `exec`: the interpreter walks the tree, so that the tests can use real Python as the second method.
   - Evaluation is from left to right. `int(a / b)` and `//` are exact and round down. `FOR` works out its bounds once. A list assigned to a second name is the same list. Each call of a function has its own parameters.
   - **A fault of the draw** makes `runs_cleanly`, and every other rule, false: a name or box read before it has a value; a Python position past the end or below 0, for reading or writing; a division by 0; `%` with a number below 0, which Unit 06 leaves out; a computed step of 0; input that runs out; a value beyond ±99,999; more than 400 passes over all loops together (the largest item needs about 150); more than 50 calls, or calls more than 20 deep.
   - **A defect** raises: anything outside the grammars, `STEP 0` as written, a wrong number of arguments or positions, a value of the wrong kind.
3. **Items.** Every rule was run against the authored questions, and the versions were counted from 700 draws, both by a throwaway translator of the planner's; the counts are lower bounds, **after** the own-answer guard and with the authored question included. "End" and "Floor" stand only where the authored question catches that mistake too: d8eacfd1 and fa934184 do not hit their end, so for them it is an "often" rule.
   **"Often" rules** (content gate): two draws out of three aim for them, and the authored question need not pass them. "Equal" is the rule that reading `>` as `>=` and `<` as `<=` changes the answer; "Strict" is the opposite reading. "End" rule: reading `TO` as stopping before its end, or `range` as including it, changes the answer. "Floor" rule: chopping toward zero changes it.

   | Item | Varies | Rules besides `runs_cleanly` | Versions |
   |---|---|---|---|
   | c9aeac8c "Up in Threes" | start 1–9, end 15–30; step stays | end is hit, so "End" holds | 48 |
   | d8eacfd1 "Range Stops Early" | start 1–9, end 20–40, step 2–5 and not 3 | both branches run; often "End" | 349 |
   | fa934184 "Counting Down" | start 9–20, end 1–4, step 3–6, `p` 1–3 | 3 to 5 passes; often "End" | 288 |
   | afe7eb96 "Zero Passes or More?" | `x` 20–40, bounds 6–12 and 1–5, limit 8–20, step 2–5 | the first loop never starts; the second runs 2 to 6 times; running the first loop downward changes the answer; often "Equal" | 395 |
   | 9b7f57ab | a number of 5 digits | one digit is 0, not the first or last; odd and even digits | 146 |
   | 5435da91 | `n` 2–50, no multiple of 11 | the best is not in the last pass | 36 |
   | d3796d53 | `a` 2–9, passes 5–7 | a difference below 0 occurs before `abs`; "End" | 15 |
   | 1c8d4cef "Floor Division Below Zero" | `x` 2–12, step 3–7 | "Floor" | 41 |
   | 044994d3 "Halving Past Zero" | `x` 25–70, 10–15; the −20 stays | "Floor" (a chopped trace that never ends counts as different); 3 to 6 passes; often "Equal" | 181 |
   | cce0ac2b "Pairs That Add to Threes" | size 3–7 | — | 5 |
   | 7d665dc6 "Stepping Down Inside" | `n` 4–9 | — | 6 |
   | b65b7a35 "Powers of Three" | `n` 27–300 | often "Strict" (`n` is a power of 3) | 249 |
   | e7c1fdf0 "Biggest Jump" | `prev` 1–22, factor 3–9 | reading `>=` as `>` changes the answer | 22 |
   | a6114ad2 | `a` 1–4, `b` 50–150 | 4 to 6 passes; often "Equal" | 281 |
   | 5290304a | `n` 6–14 | — | 7 |
   | 63d63e74 | start 85–120, end 50–65, step 6–9 | 4 to 7 passes; both parities occur | 357 |
   | d58a828d "Squares Minus Threes" | `n` 5–8, the box printed 1–5 | — | 20 |
   | c91c1886 | seven values 1–9 | some value equals its position | 347 |
   | b7d59c39 | five different values 1–9 | — | 686 |
   | 7c9c0e85 | six values 1–9 | reading `>=` as `>` changes the answer, so the largest stands at least twice; often "Equal" | 205 |
   | b59b6dc0 | six values 1–9 | 2 to 4 swaps; a full sort would print other values; often "Equal" | 484 |
   | 9d9b8421 | five values 1–9, turns 2–4 | all differ | 185 |
   | c50d8794 "Shifting the Wrong Way" | five values 1–9 | all differ; a correct shift gives another answer; `key` is the first value | 8 |
   | 8825c521 "Tally of Values" | ten values 1–6 | at least four different values; the last two printed numbers differ, so the most frequent value is not 4; a tie for the most frequent is a boundary fixture | 645 |
   | dd73c17e | five values 1–9 | adding the old neighbours gives another answer | 698 |
   | 8e33229f | seven different values 1–9 | — | 700 |
   | 1e554a86 "The Heaviest Row" | factor 2–4, modulus 4–9 | one row alone is the heaviest, and it is not row 0 | 13 |
   | 59fd0235 "Both Diagonals" | size 3–6, the `5` follows as size + 1 | — | 4 |
   | ed29c57f | nine values 1–9 | all differ | 700 |
   | 1ee5e3e7 "Equal Neighbours" | modulus 2–5 | — | 4 |
   | c64b4187 "Marking Multiples" | the bound 20–36, in its four places | — | 17 |
   | d8a8467a "The Snake Grid" | first number 1–9, the box printed: row 2–4, column 2–4 | row and column differ | 54 |
   | e07cc1a2 | a number of 4 digits | the digits differ | 334 |

   `count` is 10, except: cce0ac2b 5, 7d665dc6 6, 5290304a 7, c50d8794 8, 59fd0235 4, 1ee5e3e7 4. Those are all the versions there are. Of the four of 1ee5e3e7, the one with modulus 4 gives the same number twice, so it does not catch swapping rows and columns; the others do.
   In d8a8467a the second number printed is always the same, because the snake's two diagonals do not depend on the first number. The box printed carries the practice.
   "Up in Threes", "Powers of Three", "Pairs That Add to Threes" and "Squares Minus Threes" name their 3, which stays.
4. **No statement, title, hint or answer is changed.**

## Part 3: tests

- **Grammar:** a refusal for every rule of Parts 0 and 1, among them `x -20`, `- 20`, a slot over part of a numeral, a name, an operator, a sign or a number in the prose; an input missing, doubled, misplaced, of the other language's form or with another count of numbers. All 33 programs parse. An input of five digits is accepted and one of six is refused.
- **Parity with the site** for a `python` fence, an input code span and an Input block; a test of the changed helper, which still refuses malformed markup.
- **Second method** (`tests/acsl_second_method_wdtpd.py`), written by the active session before the generator arrives, from the rendered statement alone, its input included. ACSL is translated to Python line by line with the lesson's table; Python runs as it is. Both run in a subprocess, in an empty folder, with a time limit, and the output is compared character by character after its final newline. It must agree with every authored answer, every row and boundary fixture, and 200 accepted draws of each item (a refused draw is drawn again and not compared).
- **Fixtures against its own mistakes:** an inclusive end, a negative step, floor against chopping, a tie, the order of the input, an update in place, two names for one list, separate calls.
- **Rules:** a second definition of each, and a refused value for each. Every fault above makes all rules false and raises nothing; every defect raises. No safe guess: at most a third of an item's versions share an answer; in an item with fewer than 9 versions all answers differ.
- **Independence:** the import scan covers the generator, the second method and `assets/trace*.py`.
- **Existing tests that change:** `tests/test_variants_programs.py` and `tests/test_variants_spec.py` (use `python` as a language without a grammar); `tests/test_variants_markdown.py` and `tests/test_variants_acsl_recursion.py` (e07cc1a2 waits; every Unit 02 item is of one family); `tests/test_site_answer_model.py` and `site/test/answer-variants.test.ts` (175 items become 208; Unit 02 has 11, Units 06 and 10 have 16 each). The comment in Unit 02's `variants.yaml` goes.
- **Browser:** three items (pseudocode with an input span, Python with an Input block, an array), at 390 px too.

## Phases

As in sav-004 to sav-006: A mechanism and B generator at the same time; C content and tests; D site tests and the helper; E content gate with a blind solve of every version and boundary fixture, and the dispatch record that D10 asks for; F **verification and release**: `scripts/ci-local.sh --all-books`, comparison with the deployed site, PR, guard, merge, redeploy, `e2e:live`, one version of each unit checked live.

## Out of scope

- Units 03 and 14 (strings, real numbers, `&&`, `ELSE IF`): sav-008, on the same interpreter. Unit 00.
- Changing an operator, a comparison, a name or the direction of a loop.

## Dispatch record

- Phase A (Part 1 and its tests): an Opus 5.6 subagent, 2026-12-30, in this branch's worktree.
- Phase B, the packet: written by the active session, 2026-12-30, outside the repository, and scanned: no row holds its item's authored answer.
- Phase B, the generator: a fresh Opus 5.6 subagent, given only that folder.
- Phase C, the second method: the active session, before the generator arrived. It gives the authored answer for all 33 items.
- Phase C, the comparison (2026-12-30): on the first build every answer of the interpreter equalled the authored one, for all 33 items, with no finding. The second method agrees on all 338 rows and boundary fixtures.
- Phase E: the reviewers as recorded under Content Review; the active session made the changes.
- Phases C and D, the remaining tests: an Opus 5.6 subagent, 2026-12-30.

## Plan Review

### Round 1 (v1, 19d1b089)

- [codex] gpt-6.3-astra: **REJECT** (4 Must Fix, 4 Should Fix, 1 Nit). [opus] Opus 5.6: **REJECT** (3 Must Fix, 7 Should Fix, 6 Nits). Both: all 33 items can stay, and no exemption is needed. [opus] ran all 33 programs with its own translation and got every authored answer.

Folded, by subject:
1. `[FIXED]` The grammars refused 044994d3, 8825c521, e07cc1a2 and an `IF` without `ELSE` → exact lists of forms.
2. `[FIXED]` A slot could cover part of a number, and Python has other number forms → one whole decimal numeral, checked in the program and the input.
3. `[FIXED]` The input rules contradicted themselves for pseudocode → one form per language.
4. `[FIXED]` Counts before the own-answer guard → counted after it; 5290304a runs to 14.
5. `[FIXED]` "Biggest Jump" lost its tie → a rule, and a wider range.
6. `[FIXED]` Open cases without a class → faults and defects listed.
7. `[FIXED]` Rules of 7c9c0e85, b59b6dc0, 8825c521, 1e554a86, 044994d3, d8eacfd1, fa934184 → as in the table.
8. `[FIXED]` A bound "changed" by assigning to an item; reuse of a counter's name → defined.
9. `[FIXED]` The site's test helper, the existing tests, the lexicon, the second method's limits, the design's sentences → named.

### Round 2 (v2, c3f4040e)

- [codex] gpt-6.3-astra: **REJECT** (1 Must Fix, 1 Should Fix, 1 Nit). [opus] Opus 5.6: **REJECT** (1 Must Fix, the same), and APPROVE once that word is changed. Every other round-1 finding is closed; both enumerated the small items and reach every count.
  1. `[FIXED]` Four digits refuse the input `40721` → five in an input.
  2. `[FIXED]` The rule on changing bounds read as if it covered `WHILE` → counted loops only.
  3. `[FIXED]` Nit: the dispatch record → Phase E.

### Round 3 (v2.1, 457d7e12) — CONSENSUS

- [codex] gpt-6.3-astra: **APPROVE**, no open findings.
- [opus] Opus 5.6: **APPROVE**, given in round 2 on condition of the five-digit input, which v2.1 has.

## Content Review

### Round 1 (6009b255)

- **Blind solve 1,** every version and boundary fixture (338 rows): [codex] 338 of 338, [opus] 338 of 338.
- [codex] gpt-6.1-terra, three packets: generator **REJECT** (2 Must Fix, 2 Should Fix), tooling **APPROVE WITH NITS**, content **REJECT** (4 Should Fix). [opus] Opus 5.6: **APPROVE WITH NITS** (7 Nits); its own evaluator agrees on 9,596 draws and 9,150 random programs, and 136 of 137 bad bindings were refused, the last one harmless.

By subject:
1. `[FIXED]` "Range Stops Early" and "Counting Down" never hit their end; few versions of other items touch a tie or an equal comparison (both reviewers' notes) → "often" rules, for eight items. The rule that kept the end from being hit is gone.
2. `[FIXED]` "Tally of Values" could print one count twice; "The Snake Grid" could print a box of the diagonal → a rule each.
3. `[WONTFIX]` [codex] `key` of c50d8794 uses the first value alone → intended: the answer depends on nothing else, so two such versions would be one question.
4. `[WONTFIX]` [codex] An append through a second name for a list → no wrong answer can ship: the generator raises when a loop goes through that list, and `range(len(A))` is worked out once, as in Python. Now said in the code.
5. `[WONTFIX]` [codex] The generator does not check the width of a numeral → the mechanism does, on every version. `passes` may name fewer loops than there are, on purpose.
6. `[FIXED]` [codex] The sentence "None: the program reads no input." was allowed and not in the plan → in the plan and the design. `[WONTFIX]` The lexicon's missing `+` stands in the book's own list.
7. `[WONTFIX]` [codex] "The Snake Grid" hides a wrong direction → its second number is −4 for the snake and 0 for rows that all run one way, in every version.
8. `[WONTFIX]` "Equal Neighbours" with modulus 4, equal answers for neighbouring bounds of "Marking Multiples", and answers with a pattern ("Shifting the Wrong Way", "Mirror Differences") → they come from the authored programs, whose text does not change. The same holds for the notes that ask for another operator, output line or title.
9. `[WONTFIX]` Boundary fixtures repeat drawn versions → fixtures are for the tests and are not shown.
10. `[FIXED]` [opus] Nits: capitals in names, a tab before `elif`, letters that Python reads as others, indentation. `[WONTFIX]` The pattern of 5435da91 also matches multiples of 11, which `in_range` refuses; `__Input.__` stands where no slot can.

### Round 2 (548a98fa)

- **Blind solve 2,** the 11 changed items (122 rows): [codex] 122 of 122, [opus] 122 of 122.
- [codex] gpt-6.1-terra: **REJECT** (1 Should Fix).
  1. `[WONTFIX]` "The Snake Grid" may print a box of the other diagonal → so does the authored question, `A(3, 2)`. The rule is there because a box with equal row and column hides filling the grid by columns.
- [opus]'s notes: `[FIXED]` the "often" rule of "Odd Digit Sums" made its answers alike → removed, which gives back its versions of round 1. `[WONTFIX]` fewer versions with a tie or an exact power than the best possible, equal answers in a few versions, repeated fixtures: every item has versions that catch its mistake.

### Round 3 — CONSENSUS

- [codex] gpt-6.1-terra: **APPROVE**; the open finding is closed as `[WONTFIX]`.
- [opus] Opus 5.6, on 548a98fa with 62dcc5ad: **APPROVE WITH NITS**. Its evaluator agrees on 7,912 more draws of the changed items and on all 338 rows; every rule and "often" rule agrees with its own definition; it accepts every `[WONTFIX]`. It had found the alike answers of "Odd Digit Sums" too. `[FIXED]` Nits: this record.

**Content gate closed.** No `[OPEN]` items.

## Post-Execution Report

Branch `feature/sav-007-variants-units-06-10`, from main after PR #200.

### What shipped

- **33 more short answers with variants** in ACSL Units 06 (16), 10 (16) and 02 (e07cc1a2). All three units are complete; the book now has 208.
- **Mechanism:** the languages `wdtpd` (ACSL pseudocode) and `python` for program fences, and slots in a program's input (design 018 v19); `tools/variants/` gains `reading.py`, `pseudocode.py` and `pythoncode.py`.
- **Interpreter:** `acsl/variants/wdtpd.py`, written from a packet without answers. It matched every authored answer on the first build.
- **"Often" rules** (content gate): for eight items, two draws out of three aim for a version that catches the usual mistake.
- **Tests:** a second method that runs the programs in real Python; a second definition of every rule; three items in the browser test.
- `visibleText` in the site's test helper reads a highlighted Python line. No statement, title, hint or authored answer changed, and no production site file.

### Verification

- Before full CI: 1,483 tests of the new and changed modules, the site answer model's audit of the 208 items, vitest (33 passed; the 13 checks of a built site run in CI), tsc.
- `scripts/ci-local.sh --all-books` (one run for sav-007, sav-008 and sav-009, on `e33967cf`, 2026-12-31 03:24 to 05:40): ALL GREEN.
  7,447 unit tests and 82 runner harness tests passed; vitest 773 and 43; browser 456, offline 26 (9 skipped) and hooks 10; solvers 1,682 cases with 0 mismatches.
  The first run, on `f5c9d71b`, failed in one outdated browser test (sav-009, deviation 3).
- Comparison with the deployed build: in the four Python and contest books, only `variants` on the 71 ACSL items of the three plans and the release fields (`pdfs`, `content_hash`, `tag`) differ.

### Deviations from the plan

1. The content gate dropped the rule that two items must miss their loop's end, and added "often" rules and three small rules. They are in Part 2.
2. Names in pseudocode have no capitals, and a Python program is ASCII: stricter than the first draft of Part 1.

### Follow-ups

- Units 03 and 14 (sav-008) add strings, `ELSE IF`, `&&`, `||`, `^` and real numbers to the same two languages.
