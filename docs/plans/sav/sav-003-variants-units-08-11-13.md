# Plan sav-003 — Short-answer variants for ACSL Units 08, 11 and 13

**v1** (2026-12-29) is the first draft.

**Origin:** the author's rollout choice of 2026-12-17, and the author's answer of 2026-12-29 that new versions may change the operators of Boolean expressions (Unit 08) and the wiring of circuits (Unit 13).
**Design:** design 018 D9.2, with the v15 amendment (operator slots, netlist fences).
**Base:** stacked on sav-002 (`2d4d37d2`), rebased onto `main` once sav-002 has merged. Nothing here ships before it.
**Autopilot** per AGENTS.md.

## Goal

A student on a short answer in ACSL Unit 08 (Boolean algebra), 11 (FSAs and regular expressions) or 13 (digital electronics) can press "Try other values", get the same question with other values, and check an answer to it.
It is practice only, as in Units 01, 04, 05, 09 and 12.

## Survey

58 short answers, Try-its included: 24 in Unit 08, 16 in Unit 11, 18 in Unit 13.
**44 are registered and 14 are exempt.** All three units get `complete: true`.

### Exemptions (14)

| Items | Reason |
|---|---|
| Unit 08 e-010, e-016; Unit 11 0927f401, 79f1b71d, 1228f477, 2359a6b6, cf8f9d3b; Unit 13 e-010, e-038, e-040 | The options are expressions, identities or circuits, each written to show one mistake. Generated options would lose that. |
| Unit 13 e-012 | The circuit is a text drawing, and the options are whole netlists. |
| Unit 13 e-016 | The options are the gates themselves, and the authored columns are the only two-gate case the title's question works for. |
| Unit 08 e-020, e-034 | The expression is typeset mathematics. Slots inside `$` stay illegal (design D3.1), and with the expression fixed e-020 has only two possible answers. |

An item that cannot meet a build rule in Phase C comes back to this plan as a recorded deviation. It is not quietly exempted.

## Part 1: mechanism

1. **Operator slots** (`tools/variants/spec.py`, `build.py`; design D2 v15): an optional `operators: [...]` on a binding.
   - It lists at least two different entries of the unit's lexicon, the bound text among them. `pattern` must accept exactly the listed operators.
   - The bound text must be a whole lexicon entry inside a code span. A slot over `~`, a bracket, part of an entry or text outside a code span FAILs.
   - `Lexicon.spans` still refuses an entry in every other slot, and an entry in fixed text that a slot overlaps in part.
2. **Netlist fences** (`tools/variants/netlists.py`, new, beside `commands.py`; `markdown.py` is unchanged): `netlist_fence: true`, exclusive with `command_fence`.
   - Exactly one `text` fence. Its lines match, in full: `INPUTS A B[ C[ D]]`, then `<signal> = <GATE>(<input>[, <input>])`, with `NOT` taking one input and the other six gates two.
   - A signal is a small letter or `out`, and is defined once. Each input is a circuit input or an earlier signal. `out` is the last line, and every other signal is used after its line.
   - A slot is one whole gate input. A slot anywhere else in the fence FAILs.
   - After substitution the fence is parsed again. The `INPUTS` line, signal names, gate names and input counts must equal the authored ones, and the set of circuit inputs in use must too.
3. **A plain fence as fixed text:** Unit 08 e-002 holds an arithmetic statement in a fence, with a `<` in it.
   - A third declaration, `comparison_fence: true`, allows one line of that item's grammar: whole numbers, `+ - *`, `< > =`, brackets and `AND OR NOT`. Slots are whole numbers only.
   - `<` is accepted only inside such a declared fence. The parity tests cover how the site shows it.
4. **Lexicon additions:** Unit 08 adds `*`, `⊙`, `(`, `)`, `<`, `>`, `=` and `-`. Unit 13 adds the keywords `NAND`, `NOR`, `XNOR`, `INPUTS` and `GATE`. Unit 11 adds none. The book-wide list stays as it is, so the five earlier units build byte-identically.
5. No schema, site or runner change.

## Part 2: content

1. **Who writes what** follows design D10, as in sav-002: a fresh Opus subagent writes the generators from a snapshot with no answers, no weights and no reachable-answer lists. The active session writes `variants.yaml` and the page of ACSL conventions (precedence `~`, `*`, `⊕` and `⊙`, `+` as the lesson states it; what counts as simplest form; the order of rows and tuples; `λ`; `U` as union).
2. **Generators:**
   - `acsl/variants/boolean.py`: `table`, `count`, `tuples`, `simplify` and `comparison`. `simplify` returns the minimal sum of products in the authored order, and `None` when two minimal forms tie.
   - `acsl/variants/automata.py`: `accepts`, `run`, `count_accepted`, `matches` and `count_matching`. Regular expressions are read by its own small matcher, not by Python's `re`, for the lesson's notation (`U`, `λ`); `re` is the second method in the tests.
   - `acsl/variants/circuits.py`: `evaluate`, `table`, `count`, `tuples` and `simplify`, over a netlist. It imports the truth-table and minimal-form code of `boolean.py`.
3. **Unit 08 (20 registered).** Letters and two-input operators vary; NOT signs and brackets stay.

   | Items | Rules |
   |---|---|
   | all | every letter of the authored statement matters to the value; the expression is neither always TRUE nor always FALSE; no bracket or operator is made pointless by equal operands (`A * A`) |
   | e-004, u08t01, e-022 (columns) | no constant column |
   | e-006, e-012, e-024, e-026, e-030, e-040, e-044, e-048, e-052 (simplify) | one minimal form; it is shorter than the statement |
   | e-008, e-032, e-042 (counts) | target answer first |
   | e-014, e-018, e-028, e-046 (tuples) | one to six tuples |
   | e-030, e-044, e-046, e-048 | the `⊕` or `⊙` the title or the item is about stays fixed; `A` in e-048 stays (its title holds that token) |
   | e-002 | target answer first (TRUE or FALSE, `choices`); each comparison is close (its sides differ by at most 3) |

   Operators offered: `*` and `+` in every item; `⊕` as well from the first item after the lesson teaches it; `⊙` likewise. The active session sets each list from the lesson's order, and the gate checks it.
4. **Unit 11 (11 registered).** Tables and regular expressions stay fixed; the strings vary.

   | Items | Rules |
   |---|---|
   | e2372bb7, 41d2c433, u11t01 (accepted strings) | two or more correct labels and at least one wrong; strings distinct, 2 to 5 symbols, over the FSA's alphabet; `λ` stays; a wrong string fails by its last state or a missing move, and both kinds occur where the table has a missing move |
   | f86170b6 (state after reading) | 4 to 7 symbols; the answer's state named by `choices`; every state occurs among the versions |
   | f9dc79c0, 3d25e5ee, e886b066, 5326950e, 6663196e (matching strings) | two or more correct labels and at least one wrong; each wrong string is one edit from a string that matches |
   | c9c144dc (count by length) | the length varies, 2 to 7, so `count` is 6 |
   | 4e3d07ae (count containing a pattern) | the three-letter pattern and the length (4 to 6) vary |
5. **Unit 13 (13 registered).** Gate inputs vary; gate names stay.

   | Items | Rules |
   |---|---|
   | all | every circuit input the authored circuit uses matters to the output; no gate has two equal inputs, except in e-032; the output is not constant |
   | e-002, u13t01 (one output) | the input values and the wiring vary; both answers occur, target first |
   | e-004 (column); e-008, e-018, e-026 (counts); e-006, e-028, e-034 (tuples) | as in Unit 08, one to eight tuples; e-018 keeps `C` unused (its title) |
   | e-014, e-030, e-032, e-042 (simplify) | as in Unit 08; e-032 keeps its two inverters (`NOR(A, A)`, `NOR(r, r)` in shape), and which inputs feed it varies |
6. **No statement, title, hint or answer is changed.**
7. Every rule about one draw is a named invariant, so it holds for the authored question too. A rule the authored question breaks is loosened in Phase C and recorded.

## Part 3: tests

- **Operator slots:** each FAILs: one operator listed; an operator outside the lexicon; the example not listed; a slot over `~`, a bracket or half an entry; a pattern wider than the list; an undeclared slot whose value is an operator. The operators outside slots are compared in place.
- **Netlists:** each FAILs: a slot over a gate name, a left side or the `INPUTS` line; an input used before its line; an unused signal; a missing `out`; `NOT` with two inputs; a second fence; both fence declarations; a change in the set of inputs in use. All the unit's registered fences parse.
- **Comparison fence:** `<` accepted there and refused everywhere else.
- **Parity with the site** for each new construct: `⊕`, `⊙`, `<` in a fence, a table with fixed text and `λ`.
- **Second method,** from the statement text alone and importing no generator (`tests/acsl_second_method.py`): Boolean expressions and netlists by a separate evaluator over all rows; minimal forms by exhaustive search over products; FSAs by direct tracing of the table; regular expressions by Python's `re` over all strings of the length. It must agree with every authored answer, every drawn row, every boundary fixture and at least 200 more draws per family.
- **Invariants and spread,** as in sav-002: a refused value for each invariant; each weighted answer appears; no item where most versions share one answer.
- **Existing pinned counts:** 97 registered items become 141, and the list of parsed units grows. A search of all pytest, vitest and Playwright files for the old counts comes first in Phase C.
- **Browser:** three items join `answer-variants.spec.ts`: one with operator slots, one FSA table and one netlist, each at 390 px too.

## Phases

- **A.** Mechanism and its tests (one Opus subagent).
- **B.** Generators from the snapshot (a fresh Opus subagent). A and B run at the same time.
- **C.** `variants.yaml`, the first comparison with the authored answers, the second method and the unit tests.
- **D.** Site tests.
- **E.** Content gate: both reviewers solve blind at least two drawn versions of every item and every boundary fixture, and read every prompt for concept closure and teaching point. They judge each operator list against the lesson, each exemption, and whether the versions of each item are worth having.
- **F. Verification:** `scripts/ci-local.sh --all-books`; comparison of the built site with the deployed one (only `variants` on 44 items and release stamps may differ); PR, guard, merge, redeploy, `e2e:live`, one version per unit checked live.

## Risks

- **Wrong answers** are the main one: the build checks the authored answer only. The second method, the ties rule and the blind solve cover the rest.
- **Precedence:** with operators varying, the lesson's order of `⊕` and `⊙` against `*` and `+` matters more than in the authored items. If the lesson leaves an order open, brackets already in the statement must settle it, or that draw is refused.
- **Ties in simplification:** a statement with two minimal forms has no unique answer and is always redrawn.

## Out of scope

- Units 02, 03, 06, 07, 10, 14 and 15 (interpreters: their own design amendment and plans) and Unit 00.
- Gate names as slots, slots in tables or in regular expressions, and slots in typeset mathematics.
- Clearer hints, and the stop signal (runner-001).

## Plan Review

## Content Review

## Post-Execution Report
