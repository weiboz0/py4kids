# Plan sav-004 — Short-answer variants for ACSL Unit 15 (assembly language)

**Plan gate CLOSED (consensus, round 2, 2026-12-30).** v2.1 folds the last nit.
**v2** (2026-12-30) folded plan-review round 1 ([codex] REJECT, [opus] APPROVE WITH NITS): exact ranges, the error contract, a stricter grammar, the exempt programs in the tests.
**v1** (2026-12-30) was the first draft.

**Origin:** the author's rollout choice of 2026-12-17, and the author's answer of 2026-12-29: build small interpreters for the units with pseudocode, LISP and assembly.
**Design:** design 018 D9.3 (a), with the v16 amendment (program fences).
**Base:** stacked on sav-003, rebased onto `main` once sav-003 has merged. Nothing here ships before it.
**Autopilot** per AGENTS.md.

## Goal

A student on a short answer in ACSL Unit 15 can press "Try other values", get the same program with other numbers, and check an answer to it.
It is practice only, as in the other units.

This is the first interpreter unit, chosen because its language is the smallest: every construct its questions use is defined by its lessons, and every value is a whole number.
The later plans take, in this order: Unit 02 (recursive definitions), Unit 07 (LISP), Units 06 and 10, then Units 03 and 14 (pseudocode and Python).

## Survey

14 short answers, the Try-it included. **12 are registered and 2 are exempt**; the unit gets `complete: true`.

| Exempt | Reason |
|---|---|
| 7b738935, 9c30192d | The question is which descriptions fit one fixed program for every input. |

## Part 1: mechanism

1. **`tools/variants/programs.py`** (new, beside `commands.py` and `netlists.py`, with the same four functions), and `program_fence: assembly` in `spec.py` and `build.py`, never together with another fence kind.
   - The declaration names the language: `spec.py` accepts `program_fence: assembly` and no other value yet, and refuses an entry with more than one of the three fence kinds. The builder passes the language to the module's functions.
   - A line is a label of 1 to 5 capital letters, or spaces, padded to column 7; then an opcode of `DC LOAD STORE ADD SUB MULT DIV BE BG BL BU READ PRINT END`, padded to 6; then an operand. `END` ends right after the opcode. `DC` needs a label and takes a number. `LOAD ADD SUB MULT DIV` take a name or `=` and a number. The others take a name.
   - A label or a name is never an opcode, as the lesson says.
   - A number is `-?[0-9]{1,3}` with no leading zero and no `-0`.
   - The program must hold: one `END`, on the last line; labels defined once; each branch goes to the label of a line that is not a `DC`; each name that is read is defined by a `DC`, a `STORE` or a `READ` somewhere; no `STORE` or `READ` into the label of an instruction, which the lessons do not define.
   - A slot in the fence is one whole number, with its sign. Any other slot in the fence FAILs.
2. **Numbers in the prose:** 40bc78e9, e9a45b95 and 31700519 list the input numbers in the statement. Their digits are slots. The sign there is `−` (U+2212), a lexicon symbol, so signs stay. `params` gives each input as its sign and its slot, and `check_params` compares them with the prose, U+2212 included.
3. **Lexicon:** Unit 15 adds the opcodes as keywords. A slot holds a number, so no value can contain one.
4. No schema, site or runner change.

## Part 2: content

1. **Who writes what** follows design D10, as in sav-003. The packet holds the 12 items without answers, the sampler, the interface, the neutral rules, and a page of the language's rules: `ACC` starts at 0; `DC` lines are done before the program starts; `DIV` drops the fraction toward zero; `BE` jumps when `ACC` is 0, `BG` when it is above 0, `BL` when it is below 0, and `BU` always; `STORE`, `READ`, `PRINT` and the branches leave `ACC` as it is; a `STORE` or `READ` into a new name makes that location; `READ` takes the next input; printed numbers stand on one line with single spaces.
2. **Generator:** `acsl/variants/assembly.py`: the interpreter and two families, `location` (the number in a named location at the end) and `printed`. An unknown construct raises. Every item has the invariant `runs_cleanly`: no division by zero, no input that runs out, no name without a value, no value beyond ±999,999 (the lesson's rule for larger numbers is the book's own convention, so no draw may need it), and at most 2,000 steps. The other rules are false, and never raise, on a run that is not clean.
3. **Items.** Every rule was run against the authored questions, and the versions were counted by a program of the planner's own.

   Ranges are inclusive. "±2 to 12" is a number of that size with either sign. Counts include the authored question and are taken after the own-answer guard; those above 100 are lower bounds from 3,000 draws.

   | Item | Ranges | Rules besides `runs_cleanly` | Versions |
   |---|---|---|---|
   | 83de04e8 | `X`, `Y` ±2 to 12; `Z` ±2 to 9 | no value of `ACC` beyond ±200; the answer is not 0 | 2,300 |
   | 891dbd65 "Rounding Toward Zero" | `P` ±11 to 60; `Q` ±2 to 9; `W` ±2 to 6; `ADD =` 1 to 9; `DIV =` 2 to 5 | both divisions leave a remainder, and one has a negative quotient; rounding down instead gives another answer; the answer is not 0 | 900 |
   | u15t01 "Toward Zero" | `M` 5 to 15; `N` ±2 to 9; `LOAD =` 1 to 9; `DIV =` ±2 to 9 | the division has a negative quotient and leaves a remainder; the answer is not 0 | 900 |
   | 518903aa | `A` 2 to 9; `LOAD =` 6 to 20; `MULT =` ±2 to 9 | no value of `ACC` beyond ±200; the number divided by is not ±1 | 1,300 |
   | 40bc78e9 "Which Way?" | first and last input, sizes 2 to 15; `MULT =2` 2 to 6; `MULT =-3` −6 to −2; `LOAD =100` 1 to 200 | three different numbers are printed | 2,800 |
   | 987a91ab "Odd Squares" | `I` 1, 3, 5 or 7; `SUB =9` 6 to 20 | the line `TOP` runs 3 to 6 times | 16 |
   | a8bb3f09 "Countdown" | `N` 10 to 40; `SUB =6` 3 to 9 | 4 to 7 numbers are printed; about one draw in four ends exactly on 0, where `BG` does not jump | 140 |
   | e9a45b95 "Read Until Zero" | first and third input 1 to 10; second and fourth, sizes 6 to 20; the last 1 to 20 | the average is negative, not whole, and does not round to 0 | 800 |
   | 06930b7c "Subtract and Swap" | `A` 20 to 99; `B` 10 to 60 | the line `LOOP` runs 3 to 7 times, the last time included; the line `SWAP` runs at least once; the final `A` is above 1 | 280 |
   | 31700519 "Halving" | the input, 16 to 63 | both digits are printed | 46 |
   | ff71d45c "Loop Inside a Loop" | `SUB =5` 3 to 8 | — | 6 |
   | c5ddc410 "Trial by Division" | `N` 4 to 24; `LIM` 15 to 40 | 3 to 6 numbers are printed | 25 |

   - `count` is 10, but 5 for ff71d45c.
   - 987a91ab and c5ddc410 have a `key` that is their answer, because many settings give the same answer, often by the same run. Their counts above are counts of answers.
   The numbers that end a loop by 1 (`SUB =1`, `ADD =1`), the zeros of counters, and the 2 of "Halving" and of the trial divisor stay, because they are the program's idea.
4. **`answer_in_prompt`:** none planned. A location's answer that equals a number in the program is redrawn. If Phase C needs an exception, it is recorded with its reason.
5. **No statement, title, hint or answer is changed.**

## Part 3: tests

- **Program fence:** each FAILs: an undeclared fence; two fence kinds; another language; a line out of its columns; an unknown opcode; `STORE =5`; a `DC` without a label or number; a branch to a `DC` or to no line; a second `END`; a label defined twice; a slot over a label, an opcode, a name, the `=` or part of a number; a value with a leading zero, `-0` or four digits. an opcode as a label or a name; a `STORE` into the label of an instruction. All 14 programs of the unit parse.
- **Parity with the site** for an assembly fence, its columns included.
- **Second method** (`tests/acsl_second_method_assembly.py`), from the statement alone: each line becomes a Python function on a state, run through a table of jumps. It is written by the active session, before it reads the generator. A test checks that it imports only the standard library, so neither the generator nor `assets/verify/asm_eval.py`. It must agree with every authored answer, every drawn row, every boundary fixture, and 200 more draws of **each item**, or every version where there are fewer.
- **The two exempt programs** (D9.3 a): the interpreter and the second method run them over a grid of inputs, and agree with the arithmetic each correct description states. For 7b738935 the grid has equal inputs, both orders, negative numbers and the ends of the range; for 9c30192d it is all 20 inputs. Each wrong description has an input that refutes it.
- **The interpreter:** an unknown construct raises; each fault of `runs_cleanly` makes every rule false and raises nothing; `DIV` on all four sign pairs, exact and not; `STORE`, `READ`, `PRINT` and each branch leave `ACC` alone; each branch at −1, 0 and 1; a location made by `STORE` and by `READ`.
- **Rules:** a second definition of each, a refused value for each, and no answer that is a safe guess.
- **Independence:** the import scan of design D10 covers the new modules and `asm_eval.py`.
- **Pinned counts:** 139 registered items become 151.
- **Browser:** one item with a program, at 390 px too.

## Phases

- **A.** Mechanism and its tests (an Opus subagent). **B.** The generator from the packet (a fresh Opus subagent). They run at the same time.
- **C.** `variants.yaml`, the first comparison with the authored answers, the second method, the unit tests. **D.** Site tests.
- **E.** Content gate: both reviewers solve blind two versions of every item and every boundary fixture, and read every version.
- **F. Verification:** `scripts/ci-local.sh --all-books`, comparison of the built site with the deployed one, PR, guard, merge, redeploy, `e2e:live`, one version checked live.

## Out of scope

- The other interpreter units, and Unit 00.
- Labels, opcodes or the order of lines as slots; the signs of the listed inputs.
- Clearer hints.

## Dispatch record

- Phase A (Part 1 and its tests): an Opus 5.6 subagent, 2026-12-30, in this branch's worktree.
- Phase B, the packet: written by the active session, 2026-12-30, outside the repository: `items.json` (title, statement and answer format of the 12 items), the sampler, the interface, the language page and the neutral rules, with `expressions.py` as a model of style. The scan of every canonical answer against the pages found one two-digit number, the end of an unrelated range; no page states an answer.
- Phase B, the generator: a separate fresh Opus 5.6 subagent, 2026-12-30, given only that folder.
- Phase C, the comparison (2026-12-30): on the first build every answer of the interpreter equalled the authored one, for all 12 items, with no change to its settings. The second method, written before the generator arrived, gives the authored answer for all 12 and agrees on all 127 rows and boundary fixtures.
- Phases C and D, the remaining tests: the Opus 5.6 subagent that wrote sav-003's, 2026-12-30.

## Plan Review

### Round 1 (v1, 6815a668)

- [codex] gpt-6.3-astra: **REJECT** (2 Must Fix, 3 Should Fix, 3 Nits). [opus] Opus 5.6: **APPROVE WITH NITS** (5 Should Fix, 6 Nits). Both ran their own interpreter: the authored questions pass every rule, and the grammar takes all 14 programs.

Folded, by subject:
1. `[FIXED]` Opcodes as labels or names, and `STORE` into an instruction's label → refused.
2. `[FIXED]` The two exempt programs had no agreement test → tests over a grid of inputs.
3. `[FIXED]` A raise fails the item instead of redrawing → an unknown construct raises; faults of the values go through `runs_cleanly`.
4. `[FIXED]` Ranges → stated for every slot, with no 0 and no ±1 as a multiplier, no start below 4 in c5ddc410 and no early 0 in e9a45b95.
5. `[FIXED]` 891dbd65 could lose its point → rounding down must give another answer.
6. `[FIXED]` The language page lacked branches, implicit locations and what keeps `ACC` → added, with tests.
7. `[FIXED]` The second method's independence and author, and 200 draws per item → stated.
8. `[FIXED]` Nits: the language value of `program_fence`; keys for two items; what a pass is; U+2212; what the counts include; the step limit; the slot list of D3.1.

### Round 2 (v2, d8c1a04f) — CONSENSUS

- [codex] gpt-6.3-astra: **APPROVE WITH NITS**; every round-1 finding closed.
  1. `[FIXED]` Nit: the grid for the exempt programs → stated.
- [opus] Opus 5.6: its round-1 **APPROVE WITH NITS** stands; its findings were folded in v2.

## Content Review

### Round 1 (744fdd7a..3338acff)

- **Blind solve 1,** every version and boundary fixture (127 rows): [codex] 127 of 127, [opus] 127 of 127.
- [codex] gpt-6.1-terra: **APPROVE WITH NITS**.
  1. `[FIXED]` Should: `negative_quotient` accepts a quotient that truncates to 0 → it tests the integer quotient.
  2. `[FIXED]` Nit: the reason for the answer keys → reworded.
- [opus] Opus 5.6: **APPROVE WITH NITS**, on condition that the first item is fixed and its rows are solved again. Its own interpreter agrees with all 127 rows and with every legal setting of seven items and thousands of the others.
  1. `[FIXED]` Should: five of the nine versions of e9a45b95 share an answer → new ranges.
  2. `[FIXED]` Nits: a Countdown that ends on 0; the exemption's wording; the dispatch record.
- From the blind solvers' notes: `[FIXED]` a division by 1 in 518903aa. `[WONTFIX]` the order of the inputs in 40bc78e9 and the count of inputs in e9a45b95 (the program's structure stays); the six versions of ff71d45c; the title "Subtract and Swap", which is the book's.

### Round 2 (8b6b9072) — CONSENSUS

- **Blind solve 2,** every version of the three changed items (33 rows): [codex] 33 of 33, [opus] 33 of 33. [opus] had seen 12 of its 33 rows with their answers in round 1.
- [codex] gpt-6.1-terra: **APPROVE**, no findings.
- [opus] Opus 5.6: **APPROVE**, no findings; its interpreter agrees with all 127 rows again.

**Content gate closed.** No `[OPEN]` items. The remaining tests and full CI are conditions of merge.

## Post-Execution Report

Branch `feature/sav-004-variants-unit-15`, stacked on sav-003. The two are verified and merged together, by one full CI run on this branch.

### What shipped

- **12 more short answers with variants** in ACSL Unit 15. The book now has 151. Two are exempt.
- **Mechanism:** program fences, whose literals alone are slots, with the assembly grammar (design 018 v16).
- **Interpreter:** `acsl/variants/assembly.py`, written from a packet without answers. It matched all 12 authored answers on the first build.
- **Tests:** a second method written before the generator arrived; 183 tests of the unit, with 200 more draws of each item and a second definition of every rule; the two exempt programs over a grid of inputs; one item in the browser test.
- No statement, title, hint or authored answer changed, and no production site file.

### Verification

- Before full CI: 1,538 tests of `tests/test_variants_*.py`, 183 of the unit after the last rule change, 9 of the answer model, and the vitest file (27 passed; the 13 checks of a built site run in CI).
- `scripts/ci-local.sh --all-books`: ALL GREEN on the merged branch at `525b88c9`, 2026-12-30, 16:31 to 19:28 (2 h 57 min): 5,538 unit tests (2 skipped) and the 82 aio site-export tests; every notebook, curriculum check, PDF and edition; 765 and 33 vitest tests; 420 browser, 26 and 10 offline tests; 314 reference solvers, 1,682 cases, no mismatch. One run covers ci-003 and sav-002 to sav-006.
- Comparison with the deployed build: the site that CI built differs from the deployed one only in `variants` on 138 ACSL items (sav-002 to sav-006 together) and in the release fields; no other book's content differs.

### Deviations from the plan

1. The content gate changed the ranges of e9a45b95, added a rule to 518903aa and a share of runs that end on 0 to a8bb3f09. They are in Part 2.
2. The content gate ran before the remaining tests and full CI, as in sav-002 and sav-003.

