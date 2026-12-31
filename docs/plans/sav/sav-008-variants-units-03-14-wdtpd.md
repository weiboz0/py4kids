# Plan sav-008 — Short-answer variants for ACSL Units 03 and 14 (branching and strings)

**v1** (2026-12-30), the first draft.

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

- **Text literals.** A second kind of literal in the two languages: a **word** of a text in double quotes, 1 to 12 capital letters, whole. A text of several words has one literal per word, and its spaces stay. A text that the program compares with or puts in (`"S"`, `"a"`, `"@"`, `"A"`, `""`) is a literal only when it is the whole right side of an assignment to a name.
- **Signed literals.** Where a number is the whole right side of an assignment, or a number of the input, the literal includes its minus sign (`a = -17`, `y = -9`), so a value can change sign. Everywhere else a minus sign stays outside, as in v19.
- **The input** may give several names (`` `x = -4`, `y = -9` ``), a text (`` `S = "PROGRAMMING"` ``), and, in a Try-it, starts with `**Input:**`. For Python it may be one line that is one word.
- **The array above the program** (56c02bd7): one paragraph before the fence may fill the program's array in code spans, `` `A(1) = 4`, … ``, positions going up one by one. Its numbers are literals. It counts as the program's first line.
- The other rules of v19 hold: one place for each part, whole literals only, nothing else changes.

## Part 1: mechanism

1. **`wdtpd`** adds: `ELSE IF c THEN`; conditions with `&&` and `||`; `!=`; `^` with a whole exponent as a numeral; `/` outside `int( … )`; texts, `len(S)`, `S[e]`, `S[:e]`, `S[e:]`, `S[e:e]`, `+` between texts; `INPUT` of several names; an array filled above the program. A capital letter names an array where `(` follows and a text elsewhere, one or the other throughout a program. `OUTPUT` stands as the last line, or once in every branch of a last `IF` (b396abfe). `!` and ACSL's `sqrt` occur in no question and stay refused.
2. **`python`** adds: `elif`, `and`, `or`, `not`, `in`, `!=`, a negative numeral, texts, `S[e]`, `S[e:]`, `S[:e]`, `S[e:e]`, `+` between texts, `.upper()`, `.lower()`, `.replace(t, t)`, `len` of a text, `for ch in S`, `input()` as a whole text, `import math` as the first line with `math.sqrt` and `math.floor`.
3. **Lexicon:** Units 03 and 14 add the keywords, function names and operators of both languages except `-`. `AND` in `"HANNAH AND ANNA"` is a book keyword: it stays, and the word on each side is a slot.
4. **`markdown.py`, `build.py`:** the new forms of the input and the array above the program, checked together with the program as in sav-007.
5. No schema, runner or production site change.

## Part 2: content

1. **Who writes what** follows design D10: a packet without answers.
2. **Generator:** `acsl/variants/wdtpd.py` grows; the family stays `output`, with the interpreter's meanings of Unit 03's and 14's lessons:
   - `S[:n]` is the first n characters, `S[n:]` the **last** n, `S[a:b]` positions a **through** b; positions start at 0. Python's slices are Python's. Letters compare by the alphabet.
   - `&&` binds before `||`. `^` is a power. `/` is exact; a quotient is printed as a decimal that ends.
   - Python's `/` and `math.sqrt` make floats, printed as Python prints them. The one item with a float (d6b8b0c8) has a whole root.
   - **More faults of the draw:** a quotient that is whole or has more than three decimals, when it is printed (the lessons leave open whether ACSL prints `2` or `2.0`); a remainder of a number below 0 that is used for anything but a comparison with 0; a piece of a text past either end, or longer than the text; a printed text that is empty, or starts, ends or doubles up on a space; a text longer than 30.
   - **More defects:** comparing or adding a number and a text; a power that is not a whole numeral.
3. **Words** stand in `params["words"]`, a list per item, written for this book: about 70 friendly nouns of 7 to 11 letters (animals, food, places, games), no brand, no name of a person, no word whose piece is rude. The content gate reads the lists and every piece that a version prints.
4. **Items.** Every rule but the "often" ones was run against the authored questions. The versions were counted with the second method from 400 draws, after those rules and the own-answer guard, the authored question included; they are lower bounds. "Often" and `weights` are those of sav-007 and of the earlier families: they steer the draw, and the authored question need not follow them.

   | Item | Varies | Rules besides `runs_cleanly` and `in_range` | Versions |
   |---|---|---|---|
   | 52d47c0a "First True Branch" | score 60–99 | often: the bonus lifts the sum to 90 or more | 40 |
   | 0c40ee09 "Nested Decisions" | `x` −9 to 12, `y` −9 to 12, neither 0 | the four branches come up evenly | 232 |
   | 30181550 "Shuffled Digits" | 101–999 | no digit is 0; the branches come up evenly | 252 |
   | b396abfe "Quotient and Leftover" | `a` 20–99, `b` 4–12 | the last two branches three times as often as the first | 281 |
   | f16600e9 "Counting the True Tests" | `a` −3 to 9, `b` −6 to 9, `c` 0–9 | the fourth and the fifth test differ often, so the brackets matter | 329 |
   | 27f14698 "One IF After Another" | `x` 8–24, 3–9, 2–5; the 4 stays | reading the second `IF` as `ELSE IF` often changes the answer | 261 |
   | a74edd6f "Stepping Down" | start 14–30, end 1–4, step 3–5 | both parities; often "End" | 169 |
   | 35c9216d "Digit Sums Until One Digit" | 5 digits | 2 or 3 steps | 392 |
   | 0a2a8241 "Round Down, Even Below Zero" | `a` −60 to −5, `b` 2, 4, 5, 8 | the quotient is not whole | 144 |
   | 56c02bd7 "One Pass of Swaps" | six different values 1–9 | 2 to 4 swaps; a full sort would print other values | 302 |
   | ccbad0f3 "Checkerboard Total" | twelve values 0–9 | a value above 5 stands on a square that is not added | 380 |
   | db28ebbe "Filling a Grid" | the factor 2–9 | — | 8 |
   | d0ccc2d3 "Slices and Swaps" | a word of 7 to 10 letters with a capital first | often: an `a` in the middle piece and in the code | 67 |
   | e640753c "Backwards and Pieces" | the first word (4 to 7 letters), the second word, the cut | the printed line has no space at an end and no two together | 289 |
   | d6b8b0c8 "Perfect Squares Only" | start 1–4, end 20–40, step 2–5, the constant 1–60 | the root of the sum is whole (`choices` of the four numbers together, 1,196 of them); two squares at least are met | 1,196 |
   | 4bb2c8a5 "A Walk on the Grid" | a word of six different letters, factors 1–5 | at least four different letters are printed | 154 |
   | u03t01 "Three Kinds of Division" | `m` 10–99, `n` 2, 4, 5, 8 | the quotient is not whole | 182 |
   | u03t02 "Stop at the First True" | `p` 5–30, `q` 5–30 | often: a later test is true too | 296 |
   | a54da589 "Three Pieces" | a word, the three cuts | Python's slices would give another answer | 376 |
   | 024cedca "Python's Own Slices" | a word, the three cuts | ACSL's pieces would give another answer | 377 |
   | a7c48e1b "From the Middle" | a word of 8 to 11 letters | — | 57 |
   | ac3b3788 "Esses and Eyes" | the two words | the count is 3 or more | 73 |
   | 80d8b772 "Backwards, Then Pieces" | a word, two cuts 2–4 | — | 270 |
   | c604a077 "Mirror Pairs" | a string of 6 to 11 letters | both counts are 1 or more; `weights`, so that no line is common | 195 |
   | 494f6d6e "The Latest Letter" | a word | the latest letter is not the first one | 65 |
   | 892676fa "Chopping From the Front" | a word | — | 73 |
   | b7462ec6 "Two-Letter Pieces" | the first and the last word | `weights` over the counts 1 to 5, since most pairs of words give 3 | 65 |
   | 8724e18e "Front or Back" | a word | — | 73 |
   | c8e717c9 "Front Equals Back" | a string of `A`, `B`, `C`, 6 to 9 long | the count is 1 or more; `weights` over the lines | 36 |
   | a960a37a "Closing In From Both Ends" | a string of 7 to 15 letters | 1 step or more, and it stops before the middle | 150 |
   | 6200941c "Pairs in Order" | a word of 8 or 10 letters | a pair is turned round; often: a pair is not | 33 |
   | e9797ad7 "Hidden Palindromes" | a string of 5 to 8 letters | `weights` over the counts 3 to 8 (0, 1 and 2 stand in the program) | 221 |
   | 73827ea2 "The Perfect Shuffle" | 6, 8 or 10 different letters | — | 401 |

   `count` is 10, and 8 for db28ebbe.
   The strings of c604a077, a960a37a, c8e717c9, e9797ad7 and 73827ea2 need not be words; the authored ones are no words either, but for two.
   The numbers that a title or the text above the program names stay ("rows 1 to 3").
5. **No statement, title, hint or answer is changed.**

## Part 3: tests

As in sav-007: a refusal for every new rule of Parts 0 and 1; all 34 programs parse, the exempt one included; parity with the site for each new form of input; the **second method** (`tests/acsl_second_method_wdtpd.py`, extended by the active session before the generator arrives; it gives the authored answer for all 34) on every row, every boundary fixture and 200 draws of each item; a second definition of every rule; every fault and defect; no safe guess (at most a third of an item's versions share an answer); the import scan. All tests of sav-007 pass unchanged, and no version of Units 02, 06 and 10 changes.
**Pinned counts:** 208 becomes 241. **Browser:** two items (a signed input of two names; a word), at 390 px too.

## Phases

As in sav-007: A mechanism and B generator at the same time; C content and tests; D site tests; E content gate with a blind solve of every version and boundary fixture, and the dispatch record; F verification and release: `scripts/ci-local.sh --all-books`, comparison with the deployed site, PR, guard, merge, redeploy, `e2e:live`, one version of each unit checked live.

## Out of scope

- Unit 00, the last unit. Changing an operator, a comparison or a name. New lessons on what ACSL prints for a whole quotient.

## Dispatch record

## Plan Review

## Content Review

## Post-Execution Report
