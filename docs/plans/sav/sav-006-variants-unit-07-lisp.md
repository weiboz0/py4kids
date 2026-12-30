# Plan sav-006 — Short-answer variants for ACSL Unit 07 (LISP)

**v1** (2026-12-30) is the first draft.

**Origin:** the author's rollout choice of 2026-12-17 and answer of 2026-12-29 (small interpreters).
**Design:** design 018 D9.3 (a), with the v18 amendment (LISP and its fence).
**Base:** stacked on sav-005. **Autopilot** per AGENTS.md.

## Goal

A student on a short answer in ACSL Unit 07 can press "Try other values", get the same LISP statement or program with other numbers or words, and check an answer to it. It is practice only.

## Survey

18 short answers, the Try-it included. **15 are registered and 3 are exempt**; the unit gets `complete: true`.

| Exempt | Reason |
|---|---|
| fdbb272d "Moon and Stars", a390adc3 "The Third Item" | The answer is a list that stands in the question, so every version would show its own answer. |
| 01430bfd "Atom or List?" | Only the shape of the list decides the answer, and the shape does not vary. |

## Part 1: mechanism

1. **`lisp` in `tools/variants/programs.py`,** beside the other two, with the same four functions, and the info string `lisp` for its fence (`markdown.py`: a declared program fence must have its language's info string; every other fence is `text`, as before).
   - The grammar: one or more statements, each on its own line, with single spaces between items, none inside a bracket's edge, and brackets that close.
   - An item is a whole number `-?[0-9]{1,3}` with no leading zero and no `-0`; a word of capital letters; a list; or `'` and an item.
   - The first item of an unquoted list is a function the lessons teach (`ADD SUB MULT DIV SQUARE EXP + - * / EQ POS NEG ATOM CAR CDR CONS REVERSE SETQ SET EVAL DEF DEFUN` and the six shortcuts `CADR CDDR CADDR CAAR CDAR CDDAR`) or one that an earlier line defines, with the number of arguments it takes.
   - An unquoted word that is not a function is `NIL`, a parameter of the definition it stands in, or a variable that an earlier line sets. `DEF` takes a name, a list of parameters and one body.
   - The literals are the whole numbers, and the words inside quoted data that are neither a function, a variable, a parameter nor `NIL`. A slot is one of them, whole.
   - The second check of sav-004 applies: with the literals taken out, the two programs are equal. A longer literal moves only the rest of its line.
2. **Lexicon:** Unit 07 adds the function names as keywords, `NIL` and `true`, and the symbols `'`, `(`, `)`, `*` and `/`. The `-` is not listed: it is part of a number in most items, and the grammar guards the function `-`.
3. No schema, site or runner change. The site highlights `lisp` fences today; the parity tests cover the visible text.

## Part 2: content

1. **Who writes what** follows design D10. The packet: the 15 items without answers, the sampler, the interface, a page of the language's rules, the neutral rules of the items.
2. **Generator:** `acsl/variants/lisp.py`: the interpreter and one family, `value` (the value of the last statement, written as the book writes it).
   - Arithmetic is exact, with fractions. A number is written whole, or as a decimal that ends. A list has single spaces and no quote; the empty list is `NIL`; yes and no are `true` and `NIL`.
   - `runs_cleanly`: no division by 0, no decimal that never ends in the answer, no `EXP` with an exponent below 0 or not whole, no `CAR` or `CDR` of an atom or of `NIL`, no `EQ` on anything but numbers, no value beyond ±9,999, at most 1,000 steps. The lessons leave these open. The other rules are false on a run that is not clean.
   - A parameter with the name of a variable that is set, an unknown function and a malformed statement raise.
3. **Items.** Every rule was run against the authored questions, and the versions were counted by a program of the planner's own from 700 draws, after the own-answer guard; they are lower bounds. "Every step" means the value of every arithmetic statement along the way. Numbers are listed in the order of the text.

   | Item | Ranges | Rules besides `runs_cleanly` | Versions |
   |---|---|---|---|
   | 1547cc11 | 2–9, 2–9; 5–15, 1–9; 2–9 | every step within ±150 | 680 |
   | 4cb4ccdd "Symbols and Decimals" | 1–9; 2–9, 2–9; 1–9; 5–15, 1–9 | the answer is not whole and has at most three decimals; the divisor is above 1 | 180 |
   | 21b29780 "Powers and Negatives" | 1–9; 2–3, 2–4; 6–24; 1–9, 1–9; 2–5 | every step is whole and within ±300; one step is negative; the answer is not 0 | 130 |
   | f4178cbb "Equal or Not?" | 1–9, 1–9; 2–12, −9 to −1 | the two sides differ by at most 2; target answer first, `true` and `NIL` evenly | 210 |
   | 6f6abb00 "Is It Positive?" | 1–9, 1–9; ±1–9, 2–9 | the difference is not 0; target answer first | 600 |
   | e3da1150 "Is It Negative?" | 2–9; 2–90 | the difference is at most 5 in size; target answer first | 50 |
   | 3ae21c2c "One Left Over" | the two words of the list, from a list of 12 short words; the letter from `P` to `Z` but `Q` | the words differ | 370 |
   | cdfbb60d | five numbers 1–9 | the five differ | 690 |
   | d92ef6da "Stored, Then Worked Out" | 10–40; 2–9, 2–9 | `B` is 1 to 12 | 140 |
   | a62d6ba9 | 1–9, 1–9; 1–9 | every step within ±100; the answer is not 0 | 390 |
   | 5e1d6d7b "Resolved Twice" | 2–9; 2–9; 2–5 | the first two differ | 240 |
   | 68c7b70a "Rotate Twice" | four numbers 1–9 | the four differ | 650 |
   | 1c562367 "Four Shortcuts" | six numbers 1–9 | the numbers the four shortcuts pick differ from the two they skip | 690 |
   | d2c16617 "Sum of Squares, Halved" | 2–8; 1–9, 1–9; 2–9 | the answer has at most three decimals | 380 |
   | u07t01 "Inside Out" | 2–6; three numbers 1–9; 2–3 | every step within ±150; the answer is not 0 | 630 |

   `count` is 10 for all.
   The 2 of `TWICE` (its name) and the 2 of `(SQUARE 2)` in u07t01 (a larger exponent gives numbers no one works by hand) stay.
4. **`answer_in_prompt`:** `choices` for the three `true`/`NIL` items, with the hint's two words as its spans. The two answers are named in the hint of the authored item too.
5. **No statement, title, hint or answer is changed.**

## Part 3: tests

- **Grammar:** each refusal of Part 1.1; a slot over a function, a variable, a parameter, a quote, a bracket or half a number; a `lisp` fence without a declaration, a `lisp` declaration on a `text` fence and the reverse. All 18 programs of the unit parse, and those of the lesson that stay inside the grammar.
- **Parity with the site** for a `lisp` fence with a quote, a list and a negative number.
- **Second method** (`tests/acsl_second_method_lisp.py`), from the statement alone, written by the active session before the generator arrives, with only the standard library: it rewrites the text, replacing an innermost statement by its value until none is left; `DEF` by putting the arguments in place of the parameters, as the lesson does. It imports neither the generator nor `assets/verify/lisp_eval.py`. It must agree with every authored answer (the three exempt items included), every row and boundary fixture, and 200 more draws of each item.
- **The interpreter** (D9.3 a): the three exempt items; each function; each fault of `runs_cleanly` makes every rule false and raises nothing; `CONS` and `REVERSE` with a list as an item; a quote inside quoted data; `EVAL` of a stored name and of a stored statement.
- **Rules:** a second definition of each, a refused value for each, no safe guess (the three two-answer items in `TWO_ANSWERS`, at most two thirds for one answer), every weighted answer present, the tied-template test of sav-005.
- **Independence:** the import scan covers the new module and `lisp_eval.py`.
- **Pinned counts:** 161 registered items become 176.
- **Browser:** one item, at 390 px too.

## Phases

As in sav-004 and sav-005: A mechanism and B generator at the same time; C content and tests; D site tests; E content gate with a blind solve of every version; F `scripts/ci-local.sh --all-books`, comparison with the deployed site, PR, guard, merge, redeploy, `e2e:live`, one version checked live.

## Out of scope

- The Python and pseudocode units, and Unit 00.
- Function names, the shape of a list and the number of arguments as slots.

## Plan Review

## Content Review

## Post-Execution Report
