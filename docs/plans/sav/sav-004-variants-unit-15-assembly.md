# Plan sav-004 — Short-answer variants for ACSL Unit 15 (assembly language)

**v1** (2026-12-30) is the first draft.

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
| 7b738935, 9c30192d | The question is which descriptions fit a fixed program that works for every input. Its few numbers are what the descriptions are about. |

## Part 1: mechanism

1. **`tools/variants/programs.py`** (new, beside `commands.py` and `netlists.py`, with the same four functions), and `program_fence: assembly` in `spec.py` and `build.py`, never together with another fence kind.
   - A line is a label of 1 to 5 capital letters or spaces, padded to column 7; an opcode of `DC LOAD STORE ADD SUB MULT DIV BE BG BL BU READ PRINT END`, padded to 6; and an operand. `END` has none. `DC` needs a label and takes a number. `LOAD ADD SUB MULT DIV` take a name or `=` and a number. The others take a name.
   - A number is `-?[0-9]{1,3}` with no leading zero and no `-0`.
   - The program must hold: one `END`, on the last line; labels defined once; each branch goes to a label of a line that is not a `DC`; each name read is defined by a `DC`, a `STORE` or a `READ` somewhere.
   - A slot in the fence is one whole number, with its sign. Any other slot in the fence FAILs.
   - Substitution keeps the spacing, since a number ends its line.
2. **Numbers in the prose:** 40bc78e9, e9a45b95 and 31700519 list the input numbers in the statement. Their digits are slots. The sign there is `−` (U+2212), a lexicon symbol, so signs stay.
3. **Lexicon:** Unit 15 adds the opcodes as keywords. A slot holds a number, so no value can contain one.
4. No schema, site or runner change.

## Part 2: content

1. **Who writes what** follows design D10, as in sav-003. The packet holds the 12 items without answers, the sampler, the interface, the neutral rules, and a page of the language's rules: `ACC` starts at 0; `DC` lines are done before the program starts; `DIV` drops the fraction toward zero; a branch looks at `ACC`; `READ` takes the next input; printed numbers stand on one line with single spaces.
2. **Generator:** `acsl/variants/assembly.py`: the interpreter and two families, `location` (the number in a named location at the end) and `printed`. It raises on: a name without a value, input that runs out, division by zero, a value beyond ±999,999, and more than 2,000 steps. The lesson's rule for larger numbers is a convention of the book, so no draw may need it.
3. **Items.** Every rule was run against the authored questions, and the versions were counted by a program of the planner's own.

   | Item | What varies | Rules | Versions (at least) |
   |---|---|---|---|
   | 83de04e8 | the three data numbers | no value beyond ±200; the answer is not 0 | 2,000 |
   | 891dbd65 "Rounding Toward Zero" | the data, both `=` numbers | every division leaves a remainder, and one has a negative quotient; the answer is not 0 | 800 |
   | u15t01 "Toward Zero" | the data, both `=` numbers | a division with a negative quotient leaves a remainder; the answer is not 0 | 1,000 |
   | 518903aa | `A`, both `=` numbers | `B` is never 0 when it divides; no value beyond ±200 | 1,600 |
   | 40bc78e9 "Which Way?" | the sizes of the first and last input, the three `=` numbers of the branches | three different outputs; the inputs stay negative, 0, positive | 3,000 |
   | 987a91ab "Odd Squares" | the start, an odd number up to 7, and the limit | 3 to 6 passes; the step stays 2 | 28 |
   | a8bb3f09 "Countdown" | the start, the step | 4 to 7 numbers are printed | 140 |
   | e9a45b95 "Read Until Zero" | the inputs but the 0 | the average is negative, not whole, and does not round to 0 | 1,000 |
   | 06930b7c "Subtract and Swap" | both numbers | 3 to 7 passes, at least one swap; the final number is above 1 | 300 |
   | 31700519 "Halving" | the input, 16 to 63 | both digits occur in the output | 46 |
   | ff71d45c "Loop Inside a Loop" | the limit, 3 to 8 | — | 6: `count` 5 |
   | c5ddc410 "Trial by Division" | the start, the limit up to 40 | 3 to 6 numbers are printed | 270 |

   `count` is 10 but for ff71d45c.
   The numbers that end a loop by 1 (`SUB =1`, `ADD =1`), the zeros of counters, and the 2 of "Halving" and of the trial divisor stay, because they are the program's idea.
4. **`answer_in_prompt`:** none planned. A location's answer that equals a number in the program is redrawn. If Phase C needs an exception, it is recorded with its reason.
5. **No statement, title, hint or answer is changed.**

## Part 3: tests

- **Program fence:** each FAILs: an undeclared fence; two fence kinds; another language; a line out of its columns; an unknown opcode; `STORE =5`; a `DC` without a label or number; a branch to a `DC` or to no line; a second `END`; a label defined twice; a slot over a label, an opcode, a name, the `=` or part of a number; a value with a leading zero, `-0` or four digits. All 14 programs of the unit parse.
- **Parity with the site** for an assembly fence, its columns included.
- **Second method** (`tests/acsl_second_method_assembly.py`), from the statement alone: each line becomes a Python function on a state, run through a table of jumps. It imports neither the generator nor `assets/verify/asm_eval.py`. It must agree with every authored answer, every drawn row, every boundary fixture, and at least 200 more draws per family.
- **The interpreter's refusals:** each case of Part 2.2 raises, and `DIV` is tested on all four sign pairs, exact and not.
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

## Plan Review

## Content Review

## Post-Execution Report
