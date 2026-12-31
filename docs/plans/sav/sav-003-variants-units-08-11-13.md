# Plan sav-003 — Short-answer variants for ACSL Units 08, 11 and 13

**Plan gate CLOSED (consensus, round 3, 2026-12-30).**
**v3.1** (2026-12-30) folds the round-3 nit.
**v3** (2026-12-30) folded plan-review round 2 ([codex] REJECT, [opus] APPROVE WITH NITS): exact rules, versions recounted with the build's own guard, the `key` contract.
**v2** (2026-12-29) folded plan-review round 1 ([codex] REJECT, [opus] REJECT). Every rule below was run against the authored questions, and the versions were counted by enumeration.
**v1** (2026-12-29) was the first draft.

**Origin:** the author's rollout choice of 2026-12-17, and the author's answer of 2026-12-29 that new versions may change the operators of Boolean expressions (Unit 08) and the wiring of circuits (Unit 13).
**Design:** design 018 D9.2, with the v15 amendment (operator slots, netlist fences).
**Base:** stacked on sav-002 (`2d4d37d2`), rebased onto `main` once sav-002 has merged. Nothing here ships before it.
**Autopilot** per AGENTS.md.

## Goal

A student on a short answer in ACSL Unit 08 (Boolean algebra), 11 (FSAs and regular expressions) or 13 (digital electronics) can press "Try other values", get the same question with other values, and check an answer to it.
It is practice only, as in Units 01, 04, 05, 09 and 12.

## Survey

58 short answers, Try-its included: 24 in Unit 08, 16 in Unit 11, 18 in Unit 13.
**42 are registered and 16 are exempt** (19, 11 and 12 registered). All three units get `complete: true`.

### Exemptions (16)

| Items | Reason |
|---|---|
| Unit 08 e-010, e-016; Unit 11 0927f401, 79f1b71d, 1228f477, 2359a6b6, cf8f9d3b; Unit 13 e-010, e-038, e-040 | The options are expressions, identities or circuits, each written to show one mistake. Generated options would lose that. |
| Unit 13 e-012 | The circuit is a text drawing, and the options are whole netlists. |
| Unit 13 e-016 | The options are the gates themselves, and very few result columns leave a choice between gates. |
| Unit 13 e-018 | `C` stays unused (the title), so only two circuits remain, and both have the authored count. |
| Unit 08 e-002 | Its comparisons sit in a fence with a `<`, which the source scan refuses. It would need a grammar of its own, for one item. |
| Unit 08 e-020, e-034 | The expression is typeset mathematics, and any `$` in a statement is refused (design D3.1). For e-034 the expression is all there is to vary; e-020 would have only eight settings of one fixed expression. |

An item that cannot meet a build rule in Phase C comes back to this plan as a recorded deviation. It is not quietly exempted.

## Part 1: mechanism

1. **Operator slots** (`tools/variants/spec.py`, `build.py`; design D2 v15): `operators: [...]` on a binding, in place of `pattern`.
   - The list holds at least two of `*`, `+`, `⊕` and `⊙`, a constant of the module, with the bound text among them. The builder derives the pattern from the list.
   - The slot is one whole operator in a code span that parses as a Boolean expression, before and after substitution. A slot over `~`, a bracket or anything outside such a span FAILs.
   - `Lexicon.spans` still refuses an entry in every other slot.
2. **Netlist fences** (`tools/variants/netlists.py`, new, beside `commands.py`): `netlist_fence: true`, never together with `command_fence`.
   - Exactly one `text` fence. Its lines match, in full: `INPUTS A B[ C[ D]]`, then `<signal> = <GATE>(<input>[, <input>])`, with `NOT` taking one input and the other six gates two.
   - A signal is a small letter or `out`, defined once. Each input is a circuit input or an earlier signal. `out` is the last line, and every other signal is used after its line.
   - A slot is one whole gate input. A slot anywhere else in the fence FAILs. `p`, `q` and the input letters also stand on left sides and in the prose, so bindings list those places in `keep`.
   - After substitution the fence is parsed again. The `INPUTS` line, signal names, gate names and input counts must equal the authored ones, and so must the set of circuit inputs in use.
3. **`key`** (`tools/variants/child.py`, `build.py`; design D2 v15): a family's optional `key(values, params) -> str`.
   - The confined child computes it beside the answer, for the example and for every draw whose invariants hold, and returns it as `key`. A value that is not a string FAILs. A family without `key` returns none, and its items build as before.
   - The parent keeps the keys in a set of their own, apart from the displayed texts. A draw whose key is there is a duplicate.
   - The Boolean and circuit keys expand the netlist to an expression, flatten runs of one operator of `*`, `+`, `⊕` or `⊙`, and sort the operands. For Unit 13 e-002 and u13t01 the input values are part of the key.
4. **Lexicon additions:** Unit 08 adds `*`, `⊙`, `(` and `)`. Unit 13 adds the keywords `NAND`, `NOR`, `XNOR`, `INPUTS` and `GATE`. Unit 11 adds none. The book-wide list stays as it is, so the five earlier units build byte-identically.
5. No schema, site or runner change.

## Part 2: content

1. **Who writes what** follows design D10, as in sav-002: a fresh Opus subagent writes the generators from a snapshot with no answers, no weights and no reachable-answer lists. The active session writes `variants.yaml` and the page of ACSL conventions (precedence as Lessons 1 and 2 of Unit 08 state it: brackets, `~`, `*`, then `⊕` and `⊙` on one level from left to right, then `+`; what counts as simplest form; the order of rows and tuples; the order of letters and products that every simplify hint states, a plain letter before its `~` form; `λ`; `|` and `U` as union, `U` only outside square brackets; `*`, `+`, `?`, `.`, ranges and negated classes).
2. **Generators:**
   - `acsl/variants/boolean.py`: `table`, `count`, `tuples` and `simplify`. `simplify` returns the minimal sum of products in the authored order, and `None` when two minimal forms tie. Minimal means the fewest products, then the fewest letters.
   - `acsl/variants/automata.py`: `accepts`, `run`, `count_accepted`, `matches` and `count_matching`. Regular expressions are read by its own small matcher, not by Python's `re`, for the whole notation of the conventions page; `re` is the second method in the tests.
   - `acsl/variants/circuits.py`: `evaluate`, `table`, `count`, `tuples` and `simplify`, over a netlist. It imports the truth-table and minimal-form code of `boolean.py`.
3. **Unit 08 (19 registered).** Letters and two-input operators vary; NOT signs and brackets stay.

   | Items | Rules |
   |---|---|
   | all | the value is not constant; every letter of the authored statement appears; **`letters_that_matter`** (in `params`) is a minimum: 1 for u08t01, e-004, e-006, e-008, e-014 and e-018; 2 for e-012 and e-030; 4 for e-042 and e-052; 3 elsewhere. The authored question may have more than its minimum (e-004 and e-014) |
   | all | **no repeats:** in a run of `*`, or a run of `+`, no operand appears twice; no `⊕` or `⊙` joins two equal operands. Operands are equal when their keys are |
   | all but e-004 and e-014 | **no opposites:** the same, for an operand and its `~` form (double `~` cancelled) |
   | e-006 | draws its target answer first |
   | simplify: e-006, e-012, e-024, e-026, e-030, e-040, e-044, e-048, e-052 | one minimal form, with at most one product more than the authored one |
   | counts: e-008, e-032, e-042 | target answer first |
   | tuples: e-014, e-018, e-028, e-046 | one to eight tuples; for e-014 and e-018 one to three |
   | e-030, e-044, e-048 | the `⊕` stays; e-046 keeps its `⊙`; e-048 keeps its two `A`s (its title holds that token) |

   **Operators offered:** `*` and `+` only for the Elementary items (u08t01, e-004 to e-018), which use Lesson 1. `*`, `+`, `⊕` and `⊙` from e-022 on, which come after Lesson 2, but `*` and `+` only for e-024, e-026, e-040 and e-052 (content gate: their skill is De Morgan and absorption, and Lesson 2 never simplifies an XOR between longer pieces).
4. **Unit 11 (11 registered).** Tables stay fixed, and so do regular expressions but for one literal pattern; the strings vary.

   | Items | Rules |
   |---|---|
   | e2372bb7, 41d2c433, u11t01 (accepted strings) | two or more correct labels and at least one wrong; strings distinct, 2 to 5 symbols, over the FSA's alphabet; the option `λ` is fixed text and outside the length rule; in 41d2c433 "Missing Moves", at least one wrong string fails on a missing move |
   | f86170b6 (state after reading) | 4 to 7 symbols; every state occurs among the versions |
   | f9dc79c0, 3d25e5ee, e886b066, 5326950e, 6663196e (matching strings) | two or more correct labels and at least one wrong; strings distinct; **at least one** wrong string is one edit (a symbol added, removed or changed) from a string that matches |
   | f9dc79c0, 5326950e, e886b066, 6663196e | at least one option separates the expression from each usual misreading: `(a\|b)c*`; `h.t.*`; `[A-C]+[a-z]*[0-9]*`; `(ab)+c*[^abc]*` and `(ab)+c?.*` |
   | 5326950e "Any Middle Letter" | an option that matches has a letter in second place |
   | c9c144dc (count by length) | the length varies, 2 to 6, so `count` is 5 |
   | 4e3d07ae (count containing a pattern) | the length varies, 4 to 6, and the literal `aba` between the two `(a|b)*` becomes one slot of three letters `a` or `b` (24 combinations, `count` 10). No operator of the expression moves |
5. **Unit 13 (12 registered).** Gate inputs vary; gate names stay.

   | Items | Rules |
   |---|---|
   | all | the output is not constant; at least as many inputs matter as in the authored circuit (2 for e-002, all of them elsewhere), and in e-030 "Four Inputs, Fewer Letters" **exactly three**; no gate has two equal inputs, and the expanded expression has no repeats and no opposites, as in Unit 08; e-032, whose `NOR(x, x)` is itself a repeat, is exempt from both |
   | e-002, u13t01 (one output) | the input values and the wiring vary; target answer first, and both occur |
   | e-002 "Follow the Signal" | no single input value settles the output when the gates are followed one by one. Algebra on the whole circuit may still show that one does; ruling that out too would leave 30 of the 66 versions, all with the answer 0 |
   | e-004 (column); e-008, e-026 (counts, target first); e-006, e-028, e-034 (tuples, one to eight) | |
   | e-028 "The XNOR Chain" | each gate takes the signal before it, so the chain stays; the other input of each gate moves. The second input of `out` may be a circuit input, `p` or `q` |
   | simplify: e-014, e-030, e-032, e-042 | as in Unit 08 |
   | e-032 "Only NOR Gates" | `p = NOR(x, x)` and `out = NOR(r, r)` stay inverters: the two inputs of `p` are one slot, and `out` has none. The inputs of `q` and `r` vary |

**Versions available.** Each figure counts keys, the authored question included. Every letter and offered operator has its own slot, and the guard is the build's own `shown_answers` on the statement, title and hint. Spaces above 20,000 were sampled, so those figures are lower bounds.

| Item | Under the rules | After the guard | `count` |
|---|---|---|---|
| Unit 08 e-004 | 6 | 6 | 5 |
| Unit 08 e-006 | 24 | 7 | 6 |
| Unit 08 e-014 | 15 | 7 | 6 |
| Unit 08 e-018 | 12 | 10 | 9 |
| Unit 13 e-004 | 8 | 8 | 7 |
| Unit 13 e-032 | 9 | 9 | 8 |
| Unit 08 e-008, e-012, u08t01, e-048 | 12, 22, 16, 18 | 12, 16, 16, 18 | 10 |
| Unit 13 e-006, e-014, e-028 | 12, 12, 14 | the same | 10 |
| the other Boolean and circuit items | 24 or more | 22 or more | 10 |

- A `count` below ten is one less than what exists, so that the last draw never has to hit a single remaining version (design D1 allows fewer than ten where the space is small).
- In every item at least half the list can differ from the authored answer. e-006 draws its target answer first, because four of its seven versions share one answer. `A * B` cannot be a target: the hint shows it.
- A `count` that Phase C cannot reach goes down, to 4 at the lowest, as a recorded deviation.

**`answer_in_prompt`:** `slots` for Unit 13 e-002 and u13t01 (a digit of the answer is always an input value), and for Unit 11 c9c144dc and 4e3d07ae (a count can equal the length); `choices` for f86170b6, whose spans cover the state names in the table and the hint's `q0`.

**Two possible answers:** Unit 13 e-002, e-008 and u13t01. Three wirings in four of e-008 share one count, so 6 is drawn first twice as often as 5: with even weights fewer than half the versions differed from the authored answer. They join the tests' `TWO_ANSWERS` list with that reason. Unit 08 e-008 has three.
   **Rules the generators' author added,** accepted: `leaves_start` (f86170b6: the machine leaves q0), `one_dot` and `no_rude_words` (option strings), `given_bits`. The key of a Unit 11 option item is its set of strings, so the same strings under other labels count as the same question.
6. **No statement, title, hint or answer is changed.**
7. Every rule about one draw is a named invariant, so it holds for the authored question too. All of them were run against the authored questions while v2 was written; the build checks it again.

## Part 3: tests

- **Operator slots:** each FAILs: one operator listed; `~`, a bracket, `=`, `-` or `AND` listed; the example not listed; `pattern` and `operators` together; a slot over `~` or a bracket; an operator slot outside a Boolean expression; an undeclared slot whose value is an operator. The operators outside slots are compared in place.
- **Key:** `A * B` against `B * A`, and `NOR(A, B)` against `NOR(B, A)`, are duplicates, also against the authored question; `A * B` against `A + B` are not. No two shipped versions of an item share a key, by a separate normaliser in the tests.
- **Netlists:** each FAILs: a slot over a gate name, a left side or the `INPUTS` line; an input used before its line; an unused signal; a missing `out`; `NOT` with two inputs; a second fence; both fence declarations; a change in the set of inputs in use. All the unit's registered fences parse.
- **Parity with the site** for each new construct: `⊕` and `⊙`, a netlist fence, a table with fixed text and `λ`.
- **Titles:** the wiring of Unit 13 e-030 with `s = XNOR(A, B)`, where all four inputs matter, is refused.
- **Rules:** `A ⊕ B + A + A` (a repeat in a run), `A * ~A` where opposites are refused, and a draw that loses a letter are each refused.
- **The `key` round trip** through the confined child: a family with `key`, one without, and one that returns a list (FAIL).
- **Second method,** from the statement text alone and importing no generator (`tests/acsl_second_method.py`): Boolean expressions and netlists by a separate evaluator over all rows; minimal forms by exhaustive search over products, with fixtures for a tie, an equivalent but longer form, products in the wrong order and TRUE taken for FALSE; FSAs by direct tracing of the table; regular expressions by Python's `re` over all strings of the length. It must agree with every authored answer, every drawn row, every boundary fixture and at least 200 more draws per family.
- **Invariants and spread,** as in sav-002: a refused value for each invariant; each weighted answer appears; no item where most versions share one answer.
- **Existing pinned counts:** 97 registered items become 139, and the list of parsed units grows. A search of all pytest, vitest and Playwright files for the old counts comes first in Phase C.
- **Browser:** three items join `answer-variants.spec.ts`: one with operator slots, one FSA table and one netlist, each at 390 px too.

## Phases

- **A.** Mechanism and its tests (one Opus subagent).
- **B.** Generators from the snapshot (a fresh Opus subagent). A and B run at the same time.
- **C.** `variants.yaml`, the first comparison with the authored answers, the second method and the unit tests.
- **D.** Site tests.
- **E.** Content gate: both reviewers solve blind at least two drawn versions of every item and every boundary fixture, and read every prompt for concept closure and teaching point. They judge each operator list against the lesson, each exemption, and whether the versions of each item are worth having.
- **F. Verification:** `scripts/ci-local.sh --all-books`; comparison of the built site with the deployed one (only `variants` on 42 items and release stamps may differ); PR, guard, merge, redeploy, `e2e:live`, one version per unit checked live.

## Risks

- **Wrong answers** are the main one: the build checks the authored answer only. The second method, the ties rule and the blind solve cover the rest.
- **Precedence** matters more once operators vary. Unit 08 states the whole order (Lessons 1 and 2), equal levels from left to right included, so no expression is ambiguous.
- **Ties in simplification:** a statement with two minimal forms has no unique answer and is always redrawn.

## Out of scope

- Units 02, 03, 06, 07, 10, 14 and 15 (interpreters: their own design amendment and plans) and Unit 00.
- Gate names as slots, slots in tables, operators of regular expressions, comparison statements (Unit 08 e-002), and slots in typeset mathematics.
- Clearer hints, and the stop signal (runner-001).

## Dispatch record

- Phase A (Part 1 and its tests): an Opus 5.6 subagent, 2026-12-30, in this branch's worktree.
- Phase B, the packet: written by the active session, 2026-12-30, in a folder outside the repository: `items.json` (title, statement and answer format of the 42 items), the sampler, the interface, the conventions, the neutral rules, and `expressions.py` as a model of style.
  - The scan before the dispatch compared every canonical answer of the three units with the packet. The hits were words of a question's own statement or hint, and one constant in `expressions.py` that has nothing to do with the item. No page states an answer.
- Phase B, the generators: a separate fresh Opus 5.6 subagent, 2026-12-30, given only that folder and told to read nothing outside it.
- Phase C, the comparison (2026-12-30): on the first build every generator answer equalled the authored one, for all 42 items; the generators' author had seen none of them. The first build failed only on settings: binding positions, because the packet described the occurrence count wrongly, and two weights.
- Phase C, the second method (`tests/acsl_second_method_logic.py`): written by the active session from the statements, before the generators arrived. It gives the authored answer for all 42 items and agrees on all 437 rows and boundary fixtures.
- Phases C and D, the remaining tests: a separate Opus 5.6 subagent, 2026-12-30.

## Plan Review

### Round 1 (v1, f2e4026e)

- [codex] gpt-6.3-astra: **REJECT** (6 Must Fix, 4 Should Fix, 1 Nit).
- [opus] Opus 5.6: **REJECT** (3 Must Fix, 9 Should Fix, 6 Nits).

Folded, by subject:
1. `[FIXED]` Unit 13 e-018 has one possible count → exempt.
2. `[FIXED]` "Every letter matters" fails for six authored questions, and "one edit" for three → a number per item, and "at least one wrong string".
3. `[FIXED]` 4e3d07ae needs a slot inside its expression → a named exception.
4. `[FIXED]` Unit 08 e-004 is short of versions → its own rules and `count`; a table of the thin items.
5. `[FIXED]` The fence and operator rules contradicted D3.1 and D3.4, and the comparison fence was in no design → v15 names both exceptions; the comparison fence is dropped and e-002 is exempt.
6. `[FIXED]` Operator lists too wide, `pattern` not checkable → four operators only, pattern derived.
7. `[FIXED]` Swapped operands counted as new → `key`.
8. `[FIXED]` `answer_in_prompt`, two-answer items, the chain of e-028, the slots of e-032, the division of `⊕` and `⊙`, "minimal", the matcher's notation, a cap on products, the longest length of c9c144dc → stated.
9. `[FIXED]` Exemption reasons of e-020 and Unit 13 e-016; the precedence risk → corrected.

### Round 2 (v2, b1a51bc4)

- [codex] gpt-6.3-astra: **REJECT** (2 Must Fix, 2 Should Fix, 1 Nit).
  1. `[FIXED]` Must: a wiring of Unit 13 e-030 keeps all four letters, against its title → exactly three inputs matter; a negative fixture.
  2. `[FIXED]` Must: the rules and the version table disagreed → exact definitions, and a recount before and after the guard.
  3. `[FIXED]` Should: `key` crosses the confined child → the contract in Part 1.3, with a round-trip test.
  4. `[FIXED]` Should: reduced counts → ten wherever twelve or more versions exist, with the reason for the rest.
  5. `[FIXED]` Nit: `λ` and the length rule → stated.
- [opus] Opus 5.6: **APPROVE WITH NITS** (3 Should Fix, 4 Nits), all `[FIXED]`: repeats within a run; every letter appears; `key` in `child.py`, a string, with the input values; the table; a missing move in 41d2c433; `count` of 4e3d07ae; flattened runs.

### Round 3 (v3, 2508dad4) — CONSENSUS

- [codex] gpt-6.3-astra: **APPROVE WITH NITS**; every round-2 finding closed, and the counts reproduced independently.
  1. `[FIXED]` Nit: what the last gate of e-028 may take → stated.
- [opus] Opus 5.6: its round-2 **APPROVE WITH NITS** stands; its findings were folded in v3.

## Content Review

### Round 1 (342755e7..f8653a5d)

- **Blind solve 1:** 167 rows for each reviewer, two versions of each item and every boundary fixture. [opus] 167 of 167. [codex] 164 of 167; the three differences (rows 1186, 1566, 1573) were worked by hand, and the generated answer is right each time.
- **Blind solve 2,** of the two items its notes changed (22 rows): 22 of 22 for each.
- [codex] gpt-6.1-terra: tooling **APPROVE**, Unit 11 **APPROVE WITH NITS**, Units 08 and 13 **REJECT**.
  1. `[FIXED]` Must: Unit 08 e-006 and e-042 and Unit 13 e-026 had no weights → added.
  2. `[FIXED]` Must: Unit 13 e-008's weights are not even, as the plan says → the plan states the weights and why.
  3. `[WONTFIX]` Must: rows 751/754 and 752/753 are duplicates → they are not: `~(A * ~B) * (B * A)` and `~(B * ~A) * (B * A)` are different expressions.
  4. `[FIXED]` Should: digits in the middle of "Any Middle Letter" → a rule.
  5. `[WONTFIX]` Should: the option key ignores the labels → intended, and stated in Part 2.
  6. `[WONTFIX]` Should: boundary row 746 is easy → boundary fixtures do not ship.
- [opus] Opus 5.6: **APPROVE WITH NITS**, on condition that its four Should Fix items are resolved. Its own solver agrees with all 437 rows and with thousands of further draws.
  1. `[FIXED]` `⊕` and `⊙` displace the skill of Unit 08 e-024, e-026, e-040 and e-052 → `*` and `+` only.
  2. `[FIXED]` Three Unit 11 items do not catch the usual misreading → a rule for each.
  3. `[FIXED]` e-006 has no target answer → weights.
  4. `[FIXED]` Differences from the plan not recorded → recorded in Part 2.
  5. Nits: `[FIXED]` the reason of e-002's exemption, the word list, the count of e-028; `[WONTFIX]` a limit on the XORs of e-044, which stays within its title.

### Round 2 (b4f8eae6)

- **Blind solve 3,** every version of the eleven changed items (117 rows): [opus] 117 of 117; [codex] 117 of 117.
- [opus] Opus 5.6: **APPROVE WITH NITS**. All four Should Fix items are resolved, and its solver agrees with all 437 rows again.
  1. `[FIXED]` Nit: the plan and a docstring promise more than e-002's rule does → reworded.
- [codex] gpt-6.1-terra: **REJECT** (1 Must Fix); every other round-1 finding closed.
  1. `[FIXED]` Must: in rows 1486 and 1490 of Unit 13 e-002, algebra shows that one input settles the output → the rule is about following the gates, and now says so. The stricter rule was tried: 30 of the 66 versions pass it, and the answer to every one is 0, so the question would have a single answer.

### Round 3 (a2aaa3a8) — CONSENSUS

- [codex] gpt-6.1-terra: **APPROVE**, no findings.
- [opus] Opus 5.6: its round-2 **APPROVE WITH NITS** stands; its nit is folded.

**Content gate closed.** No `[OPEN]` items. Full CI and the remaining tests are conditions of merge.

## Post-Execution Report

Branch `feature/sav-003-variants-units-08-11-13`, stacked on sav-002.

### What shipped

- **42 more short answers with variants** in ACSL Units 08 (19), 11 (11) and 13 (12). The book now has 139. Sixteen are exempt, each with its reason.
- **Mechanism:** operator slots, netlist fences, and a family's `key`, by which the same question in another order is a duplicate (design 018 v15).
- **Generators:** `boolean.py`, `automata.py` and `circuits.py`, written from a packet without answers. They matched all 42 authored answers on the first comparison.
- **Tests:** a second method (`tests/acsl_second_method_logic.py`) that agrees with all 437 drawn and boundary rows and at least 200 more draws per family; a second definition of every rule; three items in the browser test.
- No statement, title, hint or authored answer changed, and no production site file.

### Verification

- Before full CI, on this branch: 365 tests of the new units, 879 of the mechanism at Phase A, 318 of the build, check and export modules, 761 site tests, and `answer-variants.spec.ts` with 64 passed.
- Bundle compared with the deployed one: only `variants` (on the 60 items of sav-002 and these 42) and release stamps differ.
- `scripts/ci-local.sh --all-books`: ALL GREEN on the merged branch at `525b88c9`, 2026-12-30, 16:31 to 19:28 (2 h 57 min): 5,538 unit tests (2 skipped) and the 82 aio site-export tests; every notebook, curriculum check, PDF and edition; 765 and 33 vitest tests; 420 browser, 26 and 10 offline tests; 314 reference solvers, 1,682 cases, no mismatch. One run covers ci-003 and sav-002 to sav-006.

### Deviations from the plan

1. The packet for the generators' author described how occurrences are counted wrongly. The positions were converted by script, and the build checks every one.
2. The content gate changed rules: the operators of four Unit 08 items, misreadings in four Unit 11 items, the middle letter of 5326950e, and the wiring of Unit 13 e-002. They are in Part 2.
3. The content gate ran before full CI, as in sav-002.

### Follow-ups

- The answer format of the authored truth-table items (Unit 08 e-004 and e-022, Unit 13 e-004) says only "a number". A leading 0 counts, and u08t01 already says so better. A hint is part of an item's revision, so the change resets saved results.
- Unit 08 e-006 has few versions, and three of its six share an answer.

