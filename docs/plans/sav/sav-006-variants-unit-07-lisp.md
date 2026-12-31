# Plan sav-006 — Short-answer variants for ACSL Unit 07 (LISP)

**Plan gate CLOSED (consensus, round 2, 2026-12-30).** v2.1 folds the last nits.
**v2** (2026-12-30) folded plan-review round 1 ([codex] REJECT, [opus] APPROVE WITH NITS): the grammar of definitions, the open cases, a stated second method, "Halved", the hint's spans, the site's test helper.
**v1** (2026-12-30) was the first draft.

**Origin:** the author's rollout choice of 2026-12-17 and answer of 2026-12-29 (small interpreters).
**Design:** design 018 D9.3 (a), with the v18 amendment (LISP and its fence).
**Base:** stacked on sav-005. **Autopilot** per AGENTS.md.

## Goal

A student on a short answer in ACSL Unit 07 can press "Try other values", get the same LISP statement or program with other numbers or words, and check an answer to it. It is practice only.

## Survey

18 short answers, the Try-it included. **14 are registered and 4 are exempt**; the unit gets `complete: true`.

| Exempt | Reason |
|---|---|
| fdbb272d "Moon and Stars", a390adc3 "The Third Item" | The answer is a list that stands in the question, so every version would show its own answer. |
| 3ae21c2c "One Left Over" | The answer is always the quoted letter in brackets, whatever the words (content gate: such versions practise nothing). |
| 01430bfd "Atom or List?" | Only the shape of the list decides the answer, and the shape does not vary. |

## Part 1: mechanism

1. **`lisp` in `tools/variants/programs.py`,** beside the other two (whose findings speak of numbers only, and must speak of literals), with the same four functions, and the info string `lisp` for its fence (`markdown.py`: a declared program fence must have its language's info string; every other fence is `text`, as before).
   - The grammar: one or more statements, each on its own line, with single spaces between items, none inside a bracket's edge, and brackets that close.
   - An item is a whole number `-?[0-9]{1,3}` with no leading zero and no `-0`; a word of capital letters; a list; or `'` and an item.
   - A **statement** is one of:
     - a call: a list whose first item is a function the lessons teach (`ADD SUB MULT DIV SQUARE EXP + - * / EQ POS NEG ATOM CAR CDR CONS REVERSE EVAL` and the six shortcuts `CADR CDDR CADDR CAAR CDAR CDDAR`) or one that an earlier line defines, and whose other items are statements, as many as it takes. `ADD`, `MULT`, `+` and `*` take two or more;
     - a whole number, `NIL`, a parameter of the definition it stands in, or a variable that an earlier line sets;
     - `'` and any item, which is **data**. Data holds no further quote.
   - `(SETQ name statement)` and `(SET 'name statement)` stand only as a whole line. They bring `name` into scope from the next line on.
   - `(DEF name (parameters) statement)` and `(DEFUN …)` stand only as a whole line. The parameters, one or more different words, are in scope in the body alone, which uses no variable. The function is in scope from the next line on.
   - A name is a word that is not a function of the lessons, `NIL` or `T`. No name is used twice, for a variable, a function or a parameter of the same definition.
   - The literals are the whole numbers, and the words inside quoted data that are neither a function, `NIL`, nor a name that any line brings into scope. So the `X` of `'(X 7)` in 5e1d6d7b is a variable and stays, and the `'X` of 3ae21c2c is a literal. A slot is one of them, whole.
   - The second check of sav-004 applies: with the literals taken out, the two programs are equal. A longer literal moves only the rest of its line.
2. **Lexicon:** Unit 07 adds the function names as keywords, `NIL` and `true`, and the symbols `'`, `(`, `)`, `*` and `/`. The `-` is not listed: it is part of a number in most items, and the grammar guards the function `-`.
3. No schema, runner or production site change. The site highlights `lisp` fences today. One **test helper** changes in Phase D: `visibleText` in `site/test/helpers/answer-variants-dist.ts` takes one token span in each line of a fence, and a highlighted LISP line has several.

## Part 2: content

1. **Who writes what** follows design D10. The packet: the 15 items without answers, the sampler, the interface, a page of the language's rules, the neutral rules of the items.
2. **Generator:** `acsl/variants/lisp.py`: the interpreter and one family, `value` (the value of the last statement, written as the book writes it).
   - Arithmetic is exact, with fractions. A number is written whole, or as a decimal that ends. A list has single spaces and no quote; the empty list is `NIL`; yes and no are `true` and `NIL`.
   - `runs_cleanly` is false for each case that the lessons leave open, and for a fault of the values: a division by 0; an answer whose decimals never end; `EXP` with an exponent below 0 or not whole, or `(EXP 0 0)`; arithmetic, `EQ`, `POS` or `NEG` on anything but numbers; `ATOM` of `NIL`, which the lesson calls both an atom and a list; `CAR` or `CDR` of an atom or of `NIL`; `CONS` onto anything but a list, `NIL` included as the empty one; `REVERSE` of an atom; `EVAL` of a word without a value or of a list that is no statement; a value beyond ±9,999; more than 1,000 steps. The other rules are false on such a run.
   - Text outside the grammar raises, in the interpreter too: a name set twice, a definition or an assignment inside a statement, a use before its line.
   - `()` is refused in the fence: the book writes the empty list as `NIL`.
   - The language page of the packet lists the same cases as "not defined, so never used".
3. **Items.** Every rule was run against the authored questions, and the versions were counted by a program of the planner's own from 700 draws, after the own-answer guard; they are lower bounds. "Every step" means the value of every arithmetic statement along the way. Numbers are listed in the order of the text.

   | Item | Ranges | Rules besides `runs_cleanly` | Versions |
   |---|---|---|---|
   | 1547cc11 | 2–9, 2–9; 5–15, 1–9; 2–9 | every step within ±150 | 680 |
   | 4cb4ccdd "Symbols and Decimals" | 1–9; 2–9, 2–9; 1–9; 5–15, 1–9 | the answer is not whole and has at most three decimals; the divisor is above 1 | 180 |
   | 21b29780 "Powers and Negatives" | 1–9; 2–3, 2–4; 6–24; 1–9, 1–9; 2–5 | every step is whole and within ±300; one step is negative; the answer is not 0; for each `(EXP a n)`, a to the n differs from n to the a; the quotient has size 2 or more | 290 |
   | f4178cbb "Equal or Not?" | 1–9, 1–9; 2–12, −9 to −1 | reading `(SUB a -b)` as a − b gives the opposite verdict; target answer first, `true` and `NIL` evenly | 240 |
   | 6f6abb00 "Is It Positive?" | 1–9, 1–9; ±1–9, 2–9 | the difference is not 0; the number above or the number below in the division is negative; target answer first | 280 |
   | e3da1150 "Is It Negative?" | 2–9; 2–90 | the difference is at most 5 in size; target answer first, `true` three times as often, since the authored answer is `NIL` | 50 |
   | cdfbb60d | five numbers 1–9 | the five differ | 690 |
   | d92ef6da "Stored, Then Worked Out" | 10–40; 2–9, 2–9 | `B` is 1 to 12 | 140 |
   | a62d6ba9 | 1–9, 1–9; 1–9 | every step within ±100; the answer is not 0; the first two arguments differ | 230 |
   | 5e1d6d7b "Resolved Twice" | 2–9; 2–9; 2–5 | the first two differ | 190 |
   | 68c7b70a "Rotate Twice" | four numbers 1–9 | the four differ | 650 |
   | 1c562367 "Four Shortcuts" | six numbers 1–9 | all six differ | 290 |
   | d2c16617 "Sum of Squares, Halved" | the 2 stays; 1–9, 1–9; 3–9 | the two inner numbers differ | 500 |
   | u07t01 "Inside Out" | 2–6; three numbers 1–9 | every step within ±150; the answer is not 0 | 280 |

   `count` is 10 for all.
   The 2 of `TWICE` (its name), the 2 that halves in d2c16617 (its title) and the `(EXP 3 (SQUARE 2))` of u07t01 stay. There a larger exponent gives numbers no one works by hand, and with base 2 a student who swaps base and exponent is still right.
   A boundary fixture of e3da1150 has the difference 0, because 0 is not negative.
4. **`answer_in_prompt`:** `choices` for the three `true`/`NIL` items, with the hint's words as its spans. Each word stands twice in the hint, so each span lists both places (`at: [1, 2]`).
5. **No statement, title, hint or answer is changed.**

## Part 3: tests

- **Grammar:** each refusal of Part 1.1; a slot over a function, a variable, a parameter, a quote, a bracket or half a number; a `lisp` fence without a declaration, a `lisp` declaration on a `text` fence and the reverse. a name set twice; a definition inside a statement; a use before its line; a quote inside data. All 18 programs of the unit parse (the test passes `lisp` for the four exempt ones, which declare nothing), and those of the lesson that stay inside the grammar.
- **Parity with the site** for a `lisp` fence with a quote, a list and a negative number, and a test of the changed helper on a line of several tokens.
- **Second method** (`tests/acsl_second_method_lisp.py`), from the statement alone, written by the active session before the generator arrives, with only the standard library: it rewrites the text of a line, step by step, by these rules:
  - It reduces the innermost call that stands outside every quote. Nothing inside a quote is reduced or replaced.
  - A value that is a list or a word is written back with a quote, so it can never be taken for a call or a variable.
  - A variable outside quotes is replaced by its stored value, except as the name in `SETQ`.
  - `DEF` lines are stored as text. A call of the function becomes its body, with all parameters replaced at once, outside quotes only.
  - `EVAL` takes one quote off its argument, and the result is reduced further with the values that the variables have **then**.
  - Fixtures of its own: a quoted statement stored before the variable it names has a value, and evaluated after; an argument that holds another parameter's name; a list value that begins with a function's name.
  - It imports neither the generator nor `assets/verify/lisp_eval.py`. It must agree with every authored answer (the four exempt items included), every row and boundary fixture, and 200 more draws of each item.
- **The interpreter** (D9.3 a): the four exempt items; each function; each open case and fault of `runs_cleanly` makes every rule false and raises nothing; `CONS` and `REVERSE` with a list as an item; `EVAL` of a stored name and of a stored statement.
- **Rules:** a second definition of each, a refused value for each, no safe guess (the three two-answer items in `TWO_ANSWERS`, at most two thirds for one answer), every weighted answer present, the tied-template test of sav-005.
- **Independence:** the import scan covers the new module and `lisp_eval.py`.
- **Pinned counts:** 161 registered items become 175.
- **Browser:** one item, at 390 px too.

## Phases

As in sav-004 and sav-005: A mechanism and B generator at the same time; C content and tests; D site tests; E content gate with a blind solve of every version; F `scripts/ci-local.sh --all-books`, comparison with the deployed site, PR, guard, merge, redeploy, `e2e:live`, one version checked live.

## Out of scope

- The Python and pseudocode units, and Unit 00.
- Function names, the shape of a list and the number of arguments as slots.

## Dispatch record

- Phase A (Part 1 and its tests): an Opus 5.6 subagent, 2026-12-30, in this branch's worktree.
- Phase B, the packet: written by the active session, 2026-12-30, outside the repository, as in sav-005, without weights.
- Phase B, the generator: the Opus 5.6 subagent that wrote the interpreters of sav-004 and sav-005, given only that folder. It has seen no answer of Unit 07.
- Phase C, the second method: the active session, before the generator arrived. It gives the authored answer for all 18 items, the exempt ones included.
- The packet scan before the dispatch: the hits were `true` and `NIL`, always named together, and one two-digit number that stands for a range.
- Phase C, the comparison (2026-12-30): on the first build every answer of the interpreter equalled the authored one, for all 15 items. One item failed the build only because fewer than half its versions had another answer; its weights are now 3 to 1 for `true`, and even for the other two. The second method agrees on all 166 rows and boundary fixtures.
- Phases C and D, the remaining tests: the Opus 5.6 subagent that wrote the earlier ones, 2026-12-30.

## Plan Review

### Round 1 (v1, f34826f8)

- [codex] gpt-6.3-astra: **REJECT** (3 Must Fix, 3 Should Fix, 1 Nit). [opus] Opus 5.6: **APPROVE WITH NITS** (4 Should Fix, 6 Nits). Both ran the programs: every rule holds on the authored questions, and the three exemptions are right.

Folded, by subject:
1. `[FIXED]` d2c16617 stopped being "Halved" → its 2 stays.
2. `[FIXED]` The grammar refused a first assignment and a definition → productions for each, with scope.
3. `[FIXED]` Each word stands twice in the hint → both places are spans.
4. `[FIXED]` Open cases of the language → listed as faults, on the language page too.
5. `[FIXED]` The second method would reduce quoted data → rules and fixtures.
6. `[FIXED]` 3ae21c2c and 5e1d6d7b have fewer versions than stated → a key, more letters, corrected counts.
7. `[FIXED]` The site's test helper cannot read a highlighted LISP line → named in Phase D.
8. `[FIXED]` Nits: the design's opening sentence and status line; the least number of arguments; `(EXP 0 0)`; the exempt items in the parser test; a difference of 0.

### Round 2 (v2, c4324d66) — CONSENSUS

- [codex] gpt-6.3-astra: **APPROVE WITH NITS**; every round-1 finding closed.
  1. `[FIXED]` Nits: the fixture of deferred evaluation; findings that speak of numbers only.
- [opus] Opus 5.6: its round-1 **APPROVE WITH NITS** stands; its findings were folded in v2.

## Content Review

### Round 1 (e2eeb8f2~1..9a9e27c2)

- **Blind solve 1,** every version and boundary fixture (166 rows): [codex] 166 of 166, [opus] 166 of 166.
- [codex] gpt-6.1-terra: **REJECT** (3 Must Fix).
  1. `[WONTFIX]` The tooling refuses the name `TWICE` because it contains a digit → it contains none; the item builds, and all 18 programs of the unit parse in the tests.
  2. `[FIXED]` The interpreter accepts a name set twice, an assignment inside a call, a use before its line → it raises. The build's own grammar refused them already.
  3. `[WONTFIX]` `'()` is refused → intended, and stated in Part 2.
- [opus] Opus 5.6: **APPROVE WITH NITS**, on condition that the first item is fixed and its rows are solved again. Its own evaluator agrees with all 166 rows and with thousands of further draws, and 56 bad programs were refused.
  1. `[FIXED]` Should: three versions of d2c16617 do not catch the usual mistakes → its rule.
  2. `[FIXED]` Nit: 3ae21c2c gives little new practice → exempt.
  3. `[WONTFIX]` Nit: the grammar alone would let a word slot hold a number → each slot's `pattern` prevents it.
- From the blind solvers' notes: `[FIXED]` versions in which the mistake that the question is about goes unnoticed, in f4178cbb, 6f6abb00, 21b29780, u07t01, a62d6ba9 and 1c562367. `[WONTFIX]` "Rotate Twice" does not show the direction of the rotation, because the book's list has four items.

### Round 2 (96db2beb) — CONSENSUS

- **Blind solve 2,** every version of the seven changed items (77 rows): [codex] 77 of 77, [opus] 77 of 77. [opus] had seen about half of its rows with their answers in round 1.
- [codex] gpt-6.1-terra: **APPROVE**, no findings.
- [opus] Opus 5.6: **APPROVE**, no findings; its evaluator agrees with all 155 rows.

**Content gate closed.** No `[OPEN]` items. The remaining tests and full CI are conditions of merge.

## Post-Execution Report

Branch `feature/sav-006-variants-unit-07`, stacked on sav-005.

### What shipped

- **14 more short answers with variants** in ACSL Unit 07. The book now has 175. Four are exempt.
- **Mechanism:** ACSL LISP as a program fence with its own info string (design 018 v18).
- **Interpreter:** `acsl/variants/lisp.py`, written from a packet without answers. It matched every authored answer on the first build.
- **Tests:** a second method that rewrites the program's text by hand's rules; a second definition of every rule; 31 open cases and faults, each against a clean twin and by both methods; one item in the browser test.
- `visibleText` in the site's test helper reads a highlighted LISP line. No statement, title, hint or authored answer changed, and no production site file.

### Verification

- Before full CI: 2,355 tests of `tests/test_variants_*.py`, 9 of the answer model, the vitest file (30 passed; the 13 checks of a built site run in CI). In a one-off check the site and Python showed the same text for all 1,708 statements of the 175 items.
- `scripts/ci-local.sh --all-books`: ALL GREEN on the merged branch at `525b88c9`, 2026-12-30, 16:31 to 19:28 (2 h 57 min): 5,538 unit tests (2 skipped) and the 82 aio site-export tests; every notebook, curriculum check, PDF and edition; 765 and 33 vitest tests; 420 browser, 26 and 10 offline tests; 314 reference solvers, 1,682 cases, no mismatch. One run covers ci-003 and sav-002 to sav-006.
- Comparison with the deployed build: the site that CI built differs from the deployed one only in `variants` on 138 ACSL items (sav-002 to sav-006 together) and in the release fields; no other book's content differs.

### Deviations from the plan

1. The content gate exempted 3ae21c2c and gave seven items rules by which every version catches the mistake its question is about. They are in Part 2.
2. After the gate, one line changed: a program that gives a variable and a function the same name raises, instead of counting as a fault of the values. The tests found it. The build's grammar refuses such a program already, so no version could change, and none did.

