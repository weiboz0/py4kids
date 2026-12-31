# Plan sav-008 — Short-answer variants for ACSL Units 03 and 14 (branching and strings)

**Plan gate CLOSED (consensus, round 2, 2026-12-30).** v2.1 folds its last points.
**v2** (2026-12-30) folded plan-review round 1 (both REJECT): exact literals and inputs, the open cases, "Two-Letter Pieces", word lists per item, the tests that change.
**v1** (2026-12-30) was the first draft.

**Origin:** the author's rollout choice of 2026-12-17 and answer of 2026-12-29 (small interpreters).
**Design:** design 018 D9.3 (a), with a v20 amendment (Part 0).
**Base:** stacked on sav-007. **Autopilot** per AGENTS.md.

## Goal

A student on a "What does this program do?" question in Unit 03 or 14 can press "Try other values", get the same program with other numbers or words, and check an answer to it. It is practice only.

## Survey

34 short answers: 18 in Unit 03 (two Try-its) and 16 in Unit 14; 22 are ACSL pseudocode and 12 are Python. **33 are registered and 1 is exempt**; both units get `complete: true`.

| Exempt | Reason |
|---|---|
| 1f485ade "The Same Word, ACSL's Rules" | It is "Exercise 2's program written in ACSL pseudocode", and its point is the same word under other rules. With another word, its first sentence and its title would be false. |

## Part 0: design amendment v20

- **Numerals.** A program may hold numerals of five digits (`count + 10000`); a slot in a program stays at four.
- **Text literals.** A program may hold a text in double quotes: letters, `@`, `+` and single spaces between words, or nothing. A **slot** is one whole word, 1 to 15 capital letters, of a text that is the whole right side of an assignment to a name outside every block. A text of several words has one literal per word. Every other text is fixed: one that is compared, joined, replaced or put in (`"AN"`, `"a"`, `"@"`, `"+"`), one inside a block (a grade), and `""`. Quotes and spaces never vary, and a word that is a lexicon keyword (`AND`) stays.
- **Signed literals.** Where a number is the whole right side of an assignment, or a number of a pseudocode input, the literal is the numeral **with** its minus sign (`a = -17`, `y = -9`), and a slot covers all of it. `-0` is refused. Everywhere else (`STEP -3`, a subtraction, a comparison) a minus sign stays outside, as in v19. No program of sav-007 has a signed right side, so none of its slots changes.
- **The input,** once and after the program, as in v19, with these additions:
  - `wdtpd`: one code span for each name of the `INPUT` line, in its order, separated by a comma and a space: `` `x = -4`, `y = -9` ``. A capital name takes a text of one word, `[A-Z]{1,15}`, as in `` `S = "PROGRAMMING"` ``, and a small name a number. In a Try-it the paragraph starts with `**Input:**`.
  - `python`: the one line may be one word, `[A-Z]{1,15}` or `[A-Z][a-z]{1,14}`, for a program with `input()` alone. The word keeps its form.
- **The array above the program** (56c02bd7). One paragraph before the fence may end with an array in code spans and a full stop, `` `A(1) = 4`, `A(2) = 9`, … ``: one array, positions 1, 2, 3 …, whole numbers, and an array that the program uses and has no filling line for (it may assign to single boxes). Slots are the numbers after the `=`. The program is then checked as if the array stood on its first line. With it, and only with it, the input paragraph is `**Input.** None: the array is given above.`, in exactly these words.
- The number, order and kind of the inputs and of the array's boxes never change. Every slot is one whole literal of the program, its input or that array, before and after substitution.

## Part 1: mechanism

1. **`wdtpd`** adds:
   - `ELSE IF c THEN`, any number of them; conditions with `&&` and `||`, no brackets around a comparison or a group of them (brackets inside an expression stay as in v19); `!=`; `^` with a numeral 2 or 3 as exponent; `/` outside `int( … )`; `INPUT` of several names; the array above the program.
   - Texts: `"…"`, `len(S)`, `S[e]`, `S[:e]`, `S[e:]`, `S[e:e]`, `+` between two texts, `==` and `!=` between two texts, `<` and `>` between two single letters.
   - Names: a capital letter is an array where `(` follows it everywhere, and a text otherwise. A small name holds a number or a text, one kind throughout (`out`, `first`). A name that is both is refused.
   - `OUTPUT` is the last line, or the last line of every branch of a last `IF` that has an `ELSE` (b396abfe). A way through the program without an `OUTPUT` is refused.
   - `!` and ACSL's `sqrt` occur in no question and stay refused.
2. **`python`** adds: `elif`; `and`, `or` and `not` with brackets; `!=`; `in` between two texts; `==` and `!=` between texts, and the order comparisons between two single letters; a negative numeral on the right of an assignment; texts; `S[e]`, `S[e:]`, `S[:e]`, `S[e:e]`; `+` between texts; `.upper()`, `.lower()`, `.replace(text, text)`; `len` of a text or of an item (`len(grid[0])`, which counts `grid` as sized for the loop rule); `for ch in S`; `input()` as a text; `import math` as the first line, with `math.sqrt(e)` and `math.floor(name)`. `/` stays refused: no question has it. Texts side by side, escapes, single quotes and f-texts are refused.
3. **Lexicon:** Units 03 and 14 add the keywords, function names and operators of both languages except `-`.
4. **`markdown.py`, `build.py`:** the new forms of the input and the array above the program, checked together with the program as in sav-007.
5. No schema, runner or production site change.

## Part 2: content

1. **Who writes what** follows design D10: a packet without answers.
2. **Generator:** `acsl/variants/wdtpd.py` grows; the family stays `output`, with the interpreter's meanings of Unit 03's and 14's lessons:
   - `S[:n]` is the first n characters, `S[n:]` the **last** n, `S[a:b]` positions a **through** b; positions start at 0. Python's slices are Python's. Letters compare by the alphabet.
   - `&&` binds before `||`, and the right side is not worked out when the left side decides, as in Python; no question depends on it. `/` is exact; a quotient is printed as a decimal that ends.
   - `S[a:b]` with b = a is one letter. `S[0:]` is the empty text, as the lesson says (892676fa meets it with every word of even length).
   - `math.sqrt` makes a float, printed as Python prints it.
   - **More faults of the draw:** a printed quotient that is whole or has more than three decimals (the lessons leave open whether ACSL prints `2` or `2.0`); a remainder of a number below 0, unless the program compares it at once with 0 by `==` or `!=`; a position, or either end of a piece, outside the text; `S[a:b]` with b below a; a fraction as a position, a bound or under `^`; the root of a number below 0; a printed root that is not whole; a printed line that is empty, or starts, ends or doubles up on a space; a text longer than 30.
   - **More defects:** comparing or adding a number and a text; `<` or `>` between texts that are not single capital letters; the wrong kind for a name.
   - Python's own slices never fail; an index outside the text is a fault of the draw.
   - No answer, run or rule of the items of sav-007 changes.
3. **Words** stand in `params["words"]`, one list per slot, written for this book by the active session and put in the packet, which also lists the sentences around each program. They are friendly nouns (animals, food, places, games): no brand, no person's name (HANNAH and ANNA stay in the authored question alone: `authored`), nothing rude in a word or in any piece that is printed. Each list holds the authored word only where it is no name. The strings of c604a077, a960a37a, c8e717c9, e9797ad7 and 73827ea2 are built by rule and need not be words. The content gate reads every version for rude pieces, those strings included.

   | List | Need | Least number |
   |---|---|---|
   | long words | 7 to 11 letters; at least 12 of up to 10 letters have an `A` among the first three and one at positions 2 to 5. An item leaves out the words that its own pieces would make rude | 78, and 58 at least in an item |
   | for 6200941c | 8 or 10 letters | 30 |
   | for 494f6d6e | the latest letter is not the first one; at least 15 have it twice; 6 to 11 letters | 50 |
   | for ac3b3788 | the first word holds an `S` and an `I`; the second has 4 to 7 letters, `RIVER` among them | 29 and 13 |
   | for e640753c | two lists, of 4 to 7 letters | 25 and 10 |
   | for 4bb2c8a5 | six different letters | 25 |
   | for b7462ec6 | `AN` none, once or twice, about evenly; 4 to 9 letters | 14, 18 and 9 |

4. **Items.** Every rule but the "often" ones was run against the authored questions. The versions were counted with the second method from 400 draws, after those rules and the own-answer guard, the authored question included; they are lower bounds, but for a74edd6f, db28ebbe and d6b8b0c8, which were counted in full, and for the items that need a word list, whose counts hold for the planner's own first list; the list above holds 78 words, and an item that varies one word of it has that many versions at most. "Often" and `weights` are those of sav-007 and of the earlier families: they steer the draw, and the authored question need not follow them.

   | Item | Varies | Rules besides `runs_cleanly` and `in_range` | Versions |
   |---|---|---|---|
   | 52d47c0a "First True Branch" | score 60–99 | often: the bonus lifts the sum from below 90 to 90 or more | 40 |
   | 0c40ee09 "Nested Decisions" | `x` −9 to 12, `y` −9 to 12, neither 0 | `branches`: each of the four is aimed for equally often | 232 |
   | 30181550 "Shuffled Digits" | 101–999 | no digit is 0; `branches`, equally | 252 |
   | b396abfe "Quotient and Leftover" | `a` 20–99, `b` 4–12 | `branches`: the first once, the others three times each | 281 |
   | f16600e9 "Counting the True Tests" | `a` −3 to 9, `b` −6 to 9, `c` 0–9 | `weights` over the nine lines, so that none is common; `c` is 0 in about a third of the draws | 329 |
   | 27f14698 "One IF After Another" | `x` 8–24, 3–9, 2–5; the 4 stays | reading the second `IF` as `ELSE IF` often changes the answer | 261 |
   | a74edd6f "Stepping Down" | start 14–30, end 1–4, step 3 or 5 | both parities; often "End" | 130 |
   | 35c9216d "Digit Sums Until One Digit" | 5 digits | 2 or 3 steps | 392 |
   | 0a2a8241 "Round Down, Even Below Zero" | `a` −60 to −5, `b` 2, 4, 5, 8 | the quotient is not whole | 144 |
   | 56c02bd7 "One Pass of Swaps" | six different values 1–9 | 2 to 4 swaps; a full sort would print other values | 302 |
   | ccbad0f3 "Checkerboard Total" | twelve values 0–9 | a value above 5 stands on a square that is not added | 380 |
   | db28ebbe "Filling a Grid" | the factor 2–9 | — | 8 |
   | d0ccc2d3 "Slices and Swaps" | a word of 7 to 10 letters with a capital first | two out of three have an `a` in the middle piece and in the code | 67 |
   | e640753c "Backwards and Pieces" | the two words; `S[5:7]` as `a` and a + 2, `a` 3 to 7 | the printed line has no space at an end and no two together | 289 |
   | d6b8b0c8 "Perfect Squares Only" | start 1–4, end 20–40, step 2–5, the constant 1–60 | the generator works out a constant that makes the root whole and above 0; two squares at least are met; `key`: the values of the loop and the constant | 457 |
   | 4bb2c8a5 "A Walk on the Grid" | a word of six different letters, factors 1–5 | at least four different letters are printed; often: leaving out `A(r, c) = v - 1` changes the answer | 154 |
   | u03t01 "Three Kinds of Division" | `m` 10–99, `n` 2, 4, 5, 8 | the quotient is not whole | 182 |
   | u03t02 "Stop at the First True" | `p` 5–30, `q` 5–30 | `branches`, equally; often: a later test is true too | 296 |
   | a54da589 "Three Pieces" | a word; the 4 and the 3, each 2 to 5; the 2 as `a`, 1 to 4, and the 5 as `b`, `a` + 2 or 3 and inside the word | reading `S[n:]` as Python does changes the answer, and so does reading `S[a:b]`, each alone | 300 |
   | 024cedca "Python's Own Slices" | a word; its two 4s, each on its own, 2 to 5; `a` and `b` as before | the same, with ACSL's rules | 300 |
   | a7c48e1b "From the Middle" | a word of 8 to 11 letters | — | 57 |
   | ac3b3788 "Esses and Eyes" | the two words | the count is 3 or more; both `S` and `I` occur | 70 |
   | 80d8b772 "Backwards, Then Pieces" | a word, two cuts 2–4 | reading `R[n:]` as Python does changes the answer | 270 |
   | c604a077 "Mirror Pairs" | a string of 6 to 11 letters | both counts are 1 or more; `weights`, so that no line is common | 195 |
   | 494f6d6e "The Latest Letter" | a word | the latest letter is not the first one; often it stands twice, so `>` and `>=` differ | 50 |
   | 892676fa "Chopping From the Front" | a word | odd and even lengths equally often | 73 |
   | b7462ec6 "Two-Letter Pieces" | the first and the last word; ` AND ` stays | `weights` over the counts 1 to 5, equally | 60 |
   | 8724e18e "Front or Back" | a word | — | 73 |
   | c8e717c9 "Front Equals Back" | a string of `A`, `B`, `C`, 6 to 9 long | the count is 1 or more; `weights` over the lines | 36 |
   | a960a37a "Closing In From Both Ends" | a string of 7 to 15 letters | 1 step or more, and it stops before the middle | 150 |
   | 6200941c "Pairs in Order" | a word of 8 or 10 letters | a pair is turned round; often: a pair is not | 33 |
   | e9797ad7 "Hidden Palindromes" | a string of 5 to 8 letters | `weights` over the counts 3 to 8 (0, 1 and 2 stand in the program) | 221 |
   | 73827ea2 "The Perfect Shuffle" | 6, 8 or 10 different letters | — | 401 |

   `count` is 10, and 8 for db28ebbe. `branches` is new: a draw first picks which `OUTPUT` or which branch of the named `IF` is to run, as `weights` does for answers.
   b7462ec6 declares `answer_in_prompt: {fixed: "small counts stand in the program"}` (design D3.1): 1 and 2 are possible answers and stand in `c + 1` and `len(S) - 2`. Without it only 3, 4 and 5 would be left.
   The numbers that a title or the text around the program names stay ("rows 1 to 3").
5. **No statement, title, hint or answer is changed.**

## Part 3: tests

- **Grammar:** a refusal for every rule of Parts 0 and 1, among them part of a word, part of a signed number, a sign alone, a slot over `AND` or over a compared text, two texts side by side, an escape, inputs in another order, a name too many or too few, each `None:` sentence in the other's place, an array filled twice or with a position left out, a way without `OUTPUT`. All 34 programs parse, the exempt one included.
- **Parity with the site** for the input of two names, the `**Input:**` form, a text input, the array above the program and a highlighted Python line with a text.
- **Second method** (`tests/acsl_second_method_wdtpd.py`, extended by the active session before the generator arrives; it gives the authored answer for all 34): every row, every boundary fixture, 200 accepted draws of each item. Its own fixtures, worked out by hand: a quotient below 0, `int(a / 10 * 3 * 10)` with `a = -1` (−3, where floats give −4), `S[0:]`, a piece of one letter, a divisibility test below 0, `&&` before `||`, two inputs in order, the array above the program, an `OUTPUT` in each branch.
- **Rules:** a second definition of each, a refused value for each, every fault and every defect; fixtures at the edges that the table names (a repeated latest letter, a replacement that does and does not happen, odd and even lengths). No safe guess: at most a third of an item's versions share an answer.
- **Sav-007 stays as it is:** a comparison of all built rows of Units 02, 06 and 10 before and after. Tests that pinned the new constructs as refused change: `tests/test_variants_programs_wdtpd.py` (`^`, texts, `!=`, `&&`, `||`, `ELSE IF`, `x = -3`, `/`, `and`, a negative input, and a numeral of five digits: six is refused now, and so is a slot, or a value for one, of five digits in a program), `DEFECTS` and the counts in `tests/test_variants_acsl_wdtpd.py`, the lexicon's units in `tests/test_variants_spec.py` (11). Each keeps a nearby malformed case. The sweep in `tests/test_variants_markdown.py` takes in both units.
- **Pinned counts:** 208 becomes 241 in `tests/test_site_answer_model.py` and `site/test/answer-variants.test.ts`; Unit 03 has 18, Unit 14 has 15 and one exempt.
- **Browser:** two items (a signed input of two names; a word), at 390 px too.

## Phases

As in sav-007: A mechanism and B generator at the same time; C content and tests; D site tests; E content gate with a blind solve of every version and boundary fixture, and the dispatch record; F verification and release: `scripts/ci-local.sh --all-books`, comparison with the deployed site, PR, guard, merge, redeploy, `e2e:live`, one version of each unit checked live.

## Out of scope

- Unit 00, the last unit. Changing an operator, a comparison or a name. New lessons on what ACSL prints for a whole quotient.

## Dispatch record

- Phase A (Parts 0 and 1 and their tests): an Opus 5.6 subagent, 2026-12-30, in this branch's worktree.
- Phase B, the packet: written by the active session, 2026-12-30, outside the repository, with the word lists; scanned, and no row holds its item's authored answer.
- Phase B, the generator: a fresh Opus 5.6 subagent, given only that folder. The module is split in three (`wdtpd.py`, `wdtpd_reading.py`, `wdtpd_running.py`). Its author listed the versions whose pieces might read as rude; the active session took 20 entries out of three items' lists.
- Phase C, the second method: the active session, before the generator arrived. It gives the authored answer for all 34 items.
- Phase C, the comparison (2026-12-30): on the first build every answer of the interpreter equalled the authored one, for all 33 items, with no finding. The second method agrees on all 361 rows and boundary fixtures. One change after it: the weights of "Mirror Pairs", whose authored line came up too often.
- Phases C and D, the remaining tests: an Opus 5.6 subagent, 2026-12-30.

## Plan Review

### Round 1 (v1, faf13592)

- [codex] gpt-6.3-astra: **REJECT** (6 Must Fix, 5 Should Fix, 1 Nit). [opus] Opus 5.6: **REJECT** (3 Must Fix, 8 Should Fix, 6 Nits). Both: the approach, the exemption and the other items hold.

Folded, by subject:
1. `[FIXED]` Five authored programs or inputs fell outside the grammar (10000, a word of 15 letters, `Panorama`, `len(grid[0])`, "the array is given above") → Part 0 and 1.
2. `[FIXED]` "Two-Letter Pieces" had three possible answers for ten versions → the `fixed` declaration of design D3.1, and even weights.
3. `[FIXED]` "Stepping Down" with step 4 keeps one parity → steps 3 and 5, counted in full.
4. `[FIXED]` Literals of texts and signed numbers were loose → which are slots, which are fixed.
5. `[FIXED]` Open cases without a class → listed; Python's `/` stays refused.
6. `[FIXED]` "All tests of sav-007 pass unchanged" → the tests that change, and a comparison of the versions.
7. `[FIXED]` Rules that test nothing or lose the point (a54da589, 024cedca, 494f6d6e, f16600e9, 4bb2c8a5, d6b8b0c8, u03t02) → as in the table.
8. `[FIXED]` One list of words could not serve all items → a list for each need.
9. `[FIXED]` Nits: names of texts, the cuts, `branches`, `swaps` without a variable (in the packet), `""`.

### Round 2 (v2, 8e6cca1e) — CONSENSUS

- [codex] gpt-6.3-astra: **APPROVE WITH NITS** (3 Should Fix, 1 Nit). [opus] Opus 5.6: **APPROVE WITH NITS** (3 Should Fix, 7 Nits); it works out all 34 authored answers. Both reach 130, 8 and 457 by their own full counts.
  1. `[FIXED]` The cuts of a54da589 and 024cedca had no ranges → given.
  2. `[FIXED]` "No brackets" in conditions would refuse cce0ac2b → said exactly.
  3. `[FIXED]` The width of a numeral among the tests that change; a fixture that floats get wrong, and exact division in the second method.
  4. `[FIXED]` Two counts above the size of the list → said.
  5. `[FIXED]` Nits: assignments outside blocks, the array's paragraph, a text input, comparing letters in Python, the needs of the word list, the packet.

## Content Review

### Round 1 (b2bfe2dd)

- **Blind solve 1,** every version and boundary fixture (361 rows): [codex] 361 of 361, [opus] 361 of 361.
- [codex] gpt-6.1-terra, three packets: generator **REJECT** (2 Must Fix), tooling **REJECT** (2 Must Fix), content **REJECT** (3 Must Fix, 3 Should Fix). [opus] Opus 5.6: **APPROVE WITH NITS** (4 Should Fix, 4 Nits); its own evaluator agrees on 14,883 draws and 8,781 random programs, and the versions of Units 02, 06 and 10 are the same as before.

By subject:
1. `[FIXED]` Both: an array above a program that reads input passed the mechanism → refused, with a test. `[WONTFIX]` A filling line for the same array: it would stand on the second line, where the grammar allows none.
2. `[WONTFIX]` [codex] Whole words compared with `<` through names → the mechanism lets names pass, because "The Latest Letter" compares `S[j] > big`; the interpreter raises when a name holds more than one letter.
3. `[FIXED]` [opus] The end of a piece could stand one past the word in "Python's Own Slices" → the rule asks that the other reading has an answer.
4. `[FIXED]` Words: ROCKET, CASTLE and others, which a script should have taken out already, and TELESCOPE, SEAHORSE, TREEHOUSE, BUTTERFLY, BUTTERCUP, for their pieces; SAVANNA, a name; HANNAH and ANNA are never drawn. Three words added to the second list of e640753c.
5. `[FIXED]` [opus]'s notes: "Backwards, Then Pieces" always tells the two dialects apart; the shipped versions of "Quotient and Leftover" and "Nested Decisions" meet every branch.
6. `[WONTFIX]` [codex] "Front Equals Back" prints `0 0` → no version does; its own blind solve has the right lines. The `key` of "Perfect Squares Only" holds the loop's values too (`key_counts`). "A Walk on the Grid" prints no space, so its letters are counted rightly.
7. `[WONTFIX]` Answers with a pattern ("Filling a Grid", "The Perfect Shuffle", the third value of "Slices and Swaps"), "word" for a string of letters, a space inside an answer, `.0` in "Perfect Squares Only", and dead tests in some versions → they come from the authored programs and texts, which do not change.
8. `[FIXED]` [opus] Nits: one code span for each box of the array; the limits of c8e717c9.

### Round 2 (950517dd)

- **Blind solve 2,** the 7 changed items (77 rows): [codex] 77 of 77, [opus] 77 of 77.
- [codex] gpt-6.1-terra: **REJECT** (1 Must Fix); it takes back `0 0` and accepts every other disposition.
  1. `[FIXED]` The first list of e640753c had 24 words, not 25 → three more.
  2. `[FIXED]` [opus]'s notes: SEAHORSE also leaves "Python's Own Slices". `[WONTFIX]` a fixture that repeats a version, a space inside an answer, two equal answers.

### Round 3 (97a9f8fa) — CONSENSUS

- **Blind solve 3,** the 2 changed items (22 rows): [opus] 22 of 22; [codex] 21 of 22. Its one difference is a slip in reversing ZEBRA PROGRAM, worked out again by hand.
- [codex] gpt-6.1-terra: **APPROVE**.
- [opus] Opus 5.6, on 950517dd: **APPROVE WITH NITS**. Its evaluator agrees on 8,943 more draws; Units 02, 06 and 10 are unchanged; it accepts every `[WONTFIX]`.
  1. `[FIXED]` `authored` was not checked against the example and the lists → it is. A comment stood in the wrong file.

**Content gate closed.** No `[OPEN]` items.

## Post-Execution Report

Branch `feature/sav-008-variants-units-03-14`, stacked on sav-007.

### What shipped

- **33 more short answers with variants** in ACSL Units 03 (18) and 14 (15); 1f485ade is exempt. Both units are complete; the book now has 241.
- **Mechanism:** texts, signed numbers, `ELSE IF`, `&&`, `||`, `^`, division, inputs of several names and an array above the program, in the two languages of sav-007 (design 018 v20).
- **Interpreter:** `acsl/variants/wdtpd.py`, now in three modules, written from a packet without answers. It matched every authored answer on the first build.
- **Words:** one list for each need; words whose pieces could read as rude were taken out of the items that cut them.
- **Tests:** the second method and a second definition of every rule, now for all 66 items of the family; two items in the browser test. No statement, title, hint or authored answer changed, and no production site file.

### Verification

- Before full CI: 1,019 tests of the family, 754 of the mechanism, the site answer model's audit of the 241 items, vitest (38 passed; the 13 checks of a built site run in CI), tsc. The versions of Units 02, 06 and 10 are the same as before, and a digest pins them.
- `scripts/ci-local.sh --all-books` (one run for sav-007, sav-008 and sav-009, on `e33967cf`, 2026-12-31 03:24 to 05:40): ALL GREEN.
  7,447 unit tests and 82 runner harness tests passed; vitest 773 and 43; browser 456, offline 26 (9 skipped) and hooks 10; solvers 1,682 cases with 0 mismatches.
  The first run, on `f5c9d71b`, failed in one outdated browser test (sav-009, deviation 3).
- Comparison with the deployed build: in the four Python and contest books, only `variants` on the 71 ACSL items of the three plans and the release fields (`pdfs`, `content_hash`, `tag`) differ.

### Deviations from the plan

1. The generator is split in three modules; the plan named one.
2. The content gate added `authored`, made one "often" rule firm and changed word lists. They are in Part 2.

### Follow-ups

- Two gaps that no item can reach: the interpreter lets the name of a text become the counter of a loop over numbers (the mechanism refuses it), and `check_params` accepts `apart` beside a slot that holds words.
