# Plan sav-002 — Short-answer variants for ACSL Units 04, 09 and 12

**Plan gate CLOSED (consensus, round 6, 2026-12-22).**
**v6** (2026-12-22) folds plan-review round 5 ([codex] REJECT: two Must Fix, both in the list of existing tests).
**v5** (2026-12-22) folded plan-review round 4 ([codex] REJECT: one Must Fix, one Should Fix).
**v4** (2026-12-22) folded plan-review round 3 ([codex] REJECT, [opus] APPROVE WITH NITS).
**v3** (2026-12-22) folded plan-review round 2 ([codex] REJECT, [opus] APPROVE WITH NITS).
**v2** (2026-12-22) folded plan-review round 1 ([codex] REJECT, [opus] REJECT).
**v1** (2026-12-22) was the first draft.

**Origin:** the author's rollout choice of 2026-12-17 ("pilot, then roll out"). The pilot is sav-001 (PR #199, live).
**Design:** design 018, D9.2, with the six v14 amendments (Parts 1 and 2).
**Autopilot** per AGENTS.md.

## Goal

A student on a short answer in ACSL Unit 04 (prefix, infix, postfix), 09 (data structures) or 12 (graphs) can press "Try other values", get the same question with new values, and check an answer to it.
It is practice only, exactly as in the pilot.

## Survey (on `main` at `2187c82d`)

- **Items:** 61 short answers: 20 in Unit 04, 18 in Unit 09, 23 in Unit 12, Try-its included. The pilot registered 37.
- **54 statements parse today.** Trial bindings of these pass the slot, overlap, `keep` and title checks, once e-040 of Unit 04 keeps its `A` (the title "A Long Conversion" holds that token).
- **Seven need a new parser construct:** six Unit 09 items hold a `text` fence of PUSH and POP commands, and Unit 12 e-026 holds a table.
- **Five need an exception to the own-answer guard beyond `slots`:** Unit 12 e-008 and e-018 (`choices`: they answer `YES` or `NO`, which the prompt names), and e-026 (`fixed` with `slots`). e-024 and e-050 parse and could draw, but their fixed text holds their authored answer's number, so they take `fixed` too.
- **Site:** a variant's statement already goes through the statement's own renderer, fences and tables included. No schema or production site change is expected. The **test helper** that compares visible texts (`site/test/helpers/answer-variants-dist.ts:88`) throws on tables and highlighted fences, and the test that reads variant 1's statement from the page stops at the first `</div>`, which a table's wrapper supplies. Phase D fixes both.
- **Audit:** `_straddles` (`tools/export/answer_model.py:750`) counts a hidden answer that crosses a slot edge, comparing words and ignoring spacing. [opus] measured it on random draws: Unit 04 e-006, e-008, e-012, e-018, e-036 and e-038 would each fail in at least 96% of builds, because `- 5` reads as another item's `-5`.

## Exemption (1)

Unit 09 e-006, "Nobody Left". Reason in `variants.yaml`: "The order of the commands decides the answer, so other values never change it."

The other 60 are registered, and all three units get `complete: true`.
An item that cannot meet a build rule in Phase C is not quietly exempted: it goes back to the plan as a recorded deviation that the content gate reviews.

## Part 1: mechanism

1. **Command fences** (`tools/variants/markdown.py`, `spec.py`, `build.py`; design D3.1 v14): an entry may declare `command_fence: true`.
   - The parser places a `text` fence's content as one `Run`, with offsets from source lines `map[0]+1` to `map[1]-1`. The opening and closing delimiters must both start at column 0, and each content line must equal its source line. Otherwise the item FAILs.
   - Eligibility is a separate step in the builder. Without the declaration, a statement with a fence FAILs. With it, the statement must hold exactly one fence, and every line must match the command grammar in full: `PUSH\(([A-Z]|\d{1,2})( [-+*] ([A-Z]|\d{1,2}))?\)` or `[A-Z] = POP\(\)`. All six real fences do.
   - **What a slot may be:** a whole numeral, or the single letter of a `PUSH(X)` whose letter no line assigns. A slot over an operator, an assigned name or a reference to one FAILs. The substituted fence is checked against the grammar again, and its operators, names and references must equal the authored ones. So no program text can be bound before the author's D9.3 decision.
   - The parser's fence content ends with a line break, which the site strips before it highlights. The visible text leaves that last break out on both sides.
   - The source scan still refuses `$` and `<`, fences included. Any info string but `text` FAILs.
2. **Tables:** the table tokens become supported, with slots in cells.
   - All cells of a row report the same source line, so each cell gets its own offsets: the row is split at `|`, each cell is trimmed, and it must equal its inline token's content.
   - A row must have exactly as many cells as the header. A short row gets synthetic empty cells from the parser and a long one loses cells, so both FAIL. An empty cell written in the source is legal, but holds no slot. A `\|` FAILs.
   - In the visible text, cells are separated by a space and rows by a line break.
3. **`answer_in_prompt`** (`spec.py`, `build.py`): `slots`, `fixed`, both of these together, or `choices` alone, each with its reason (design D3.1 v14).
   - `fixed` allows a match that lies wholly in the statement's fixed text, and `slots` one wholly inside a slot. A match that crosses a slot edge is always refused.
   - `choices` also takes `choice_spans`: the option-list spans, by `text` and `at`, in the statement and in the hint. A match wholly inside a span is ignored. The same token anywhere else is refused.
   - The title never has an exception, and the hint has only `choices`.
   - Registered use: `slots` for Unit 09 e-002, e-004 and u09t01 (their answer is always a pushed value); `slots` with `fixed` for Unit 12 e-026; `fixed` for e-024 and e-050; `choices` for e-008 and e-018. Phase C may add one only with a reason, and the gate reviews each.
   - Added in Phase C, each `fixed` for a small number in the statement's own text: Unit 09 e-020 (`PUSH(X * 2)`) and e-030 ("the root at position 1"); Unit 12 e-028 (length 2), e-038 (`AB4` with weight 4) and e-044 (lengths 2, 3 and 4). [opus] found each justified.
4. **Lexicon per unit** (`spec.py`, `acsl/variants/lexicon.yaml`): an optional `units:` map from a unit's folder name to extra `keywords` and `symbols`, used together with the book's list. An unknown unit FAILs.
   - Unit 04 adds `*`, `/`, `-`, `↑`, `^`, `(` and `)`. Unit 09 adds the keywords `PUSH`, `POP` and `NIL` and the symbols `-`, `*`, `+` and `=`. Unit 12 adds none.
   - The book-wide list stays as it is, so Units 01 and 05 build byte-identically.
5. **Straddles are no longer counted** (`answer_model.py`; design D3.6 step 2, v14): `_straddles`, `_edge_crossings` and their use in check 2 are removed.
   - Step 1 already proves that each shipped statement is the authored text plus values regenerated from the seed and the reviewed `params`. So a match across a slot edge is a coincidence, and it tells the reader nothing about another item. sav-001 made the same narrowing for generated answers.
   - What still fails: any text added to a variant statement (equality), and any change in a field outside `variants`, except `book.json`'s `release` stamp (the variant-free projection, and check 2's baselines).
   - Two narrower rules were considered and refused. Allowing only rows of operands leaves `- 5`. A redraw would tie one item's variants to every other item's answer.
6. **Small answer spaces.** `_half_differ` needs at least half the variants to answer differently, and it never redraws. A family with few possible answers therefore draws its **target answer first**, from `weights` in `params`, and then a structure that has it. `check_params` requires the weights to name only reachable answers. The active session tunes the weights in Phase C until the build passes. The build is deterministic, so it then always passes.

## Part 2: content

1. **Snapshot** for the generator author (design D10): each registered item's id, title, statement and answer format; the sampler; the interface; and a page of **ACSL conventions** that the statements rely on without stating. The active session writes that page from the lessons' rules, without any worked answer:
   - Unit 04: the Elementary limits (single digits, division by 1 or 2 only, powers of 1 or 2), precedence, left-to-right order at one level, that powers are never chained without brackets, how a non-whole value is written, and that only the later exercises (e-036, e-038, e-044) may have non-whole values;
   - Unit 09: a duplicate goes left; the root has depth 0; internal and external path length; heap insertion and removal; the tree deletion rule; NIL on an empty structure; a deleted letter appears once in its word; a one-letter name given a value by `= POP()` stands for that value;
   - Unit 12: when a cycle counts once or once per direction, what a simple path is, when a path may repeat vertices, that a vertex with no edges does not matter to traversability, and that spanning trees need a connected graph.
   The snapshot also carries a **neutral specification**: each invariant's name and rule, and `weights` as a general parameter (answer → weight). It leaves out this plan, the chosen weights, the reachable answers, the two-answer notes and every remark that states or narrows an authored answer. A rule the generator needs stays, even though the authored example meets it too ("at least two correct labels", "not the path with the fewest edges"). The active session checks the snapshot for such hints before the dispatch, and sets the weights itself in Phase C.
2. **Generators,** by one fresh Opus subagent that sees only the snapshot:
   - `acsl/variants/expressions.py`: `evaluate` (prefix and postfix) and `convert`, with exact rational arithmetic;
   - `acsl/variants/structures.py`: `bst`, `heap` and `commands`;
   - `acsl/variants/graphs.py`: `paths`, `cycles`, `walks`, `degree`, `traversable`, `components`, `cheapest`, `spanning`, `acyclic` and `formula`, each with its named invariants from the snapshot's specification.
   - Each family has `sample`, `answer`, `check_params`, `boundaries` and named invariants. `boundaries` gives **at most three** fixtures per item, chosen at its edges.
3. **`variants.yaml`** for the three units, by the active session. Every rule about one draw is a **named invariant**, so it holds for the authored example, every drawn row and every kept boundary fixture. Rules about a list or a whole item (no shared word, "at least half of the list", both answers present, `count`) are checked by `check_params` or pytest. A comparison with the authored answer is always a pytest, so no authored answer enters `params`.

   **Unit 04**

   | Items | Invariants |
   |---|---|
   | e-002 to e-018, u04t01 | Elementary limits: single-digit numbers, division by 1 or 2 only, powers of 1 or 2 |
   | e-002, e-004, e-010, e-016, e-020, e-022, u04t01 | every division is exact and the answer is whole |
   | e-036, e-038, e-044 | every division terminates |
   | e-006, e-008, e-012, e-014, e-018 | no value along the way is negative |
   | every `evaluate` item | no division by 0; numbers stay small enough to work by hand; no two versions have the same numbers |
   | e-018 "Left to Right" | the right-to-left reading gives another value |
   | e-020 "Bigger Numbers" | at least one two-digit operand |
   | e-036 "A Non-Whole Answer" | the final answer is not whole, and terminates |
   | items with letters | letters distinct, and never `I` or `O`, which read as 1 and 0; e-040 keeps `A`, which is in its title |

   **Unit 09**

   | Items | Invariants |
   |---|---|
   | word items | words come from lists in `params`, written by the active session: real, familiar words. The lists share no word with each other, with any authored statement of the unit or with a word the lesson works as a tree or heap (`SHELVES`, `POSSIBLE` and `PARALLEL` occur in its prose only as ordinary words). The authored examples are exempt from this rule (e-022 and e-040 both use `ALGORITHM`). "The Library Tree" and "Castle Order" use words on their own theme. At least 12 words per item |
   | e-012 "Three of a Kind" | the word **and** the letter vary; the letter occurs exactly three times; about two thirds of the list, and never less than half, has another depth than the authored word |
   | e-010 | about two thirds of the list, and never less than half, has another number of leaves than the authored word |
   | e-030 | `15` stays fixed (title) and is unique; all numbers distinct |
   | e-036 "Pull Out the R" | `R` stays fixed (title); every word holds exactly one `R`, and its node has two children |
   | e-040 | the deleted letter varies, occurs exactly once, and its node has two children |
   | e-028 | at least one insertion swaps, and the bottom row has at least two letters |
   | e-038 | removing the root never chooses between equal children. The lesson picks the left one, but ACSL leaves it open, so such draws are avoided |
   | e-002, e-004, u09t01 | pushed values distinct; no pushed letter is a name that the commands use |
   | e-018, e-020 | no negative value is pushed; numbers stay below 100; e-020 pushes distinct numbers |

   **Unit 12** (edges are always distinct, and undirected edges keep their letters in order)

   | Items | Invariants |
   |---|---|
   | e-002, e-012, e-048 | one to eight answers in the list |
   | e-006 "The Busiest Corner" | `C` is the only vertex of highest degree; target first: 4 or 5 |
   | e-010 | no vertex count that the lesson's table prints |
   | e-020 | target first: 2 to 5 |
   | e-024 | target first: 0, 1 or 2 |
   | u12t01 | target first: 0, 2, 4 or 6 |
   | e-008, e-018 | target first; e-008 weights `NO` above one half, e-018 weights `YES` above one half. Both answers appear among the shipped variants |
   | e-018 "Two Triangles" | exactly two triangles and no other cycle: apart, or sharing one corner with the sixth vertex alone |
   | e-016 | the two cycles the text names become slots, so they are always on the list. Only five other graphs fit, so `count` is 6 |
   | e-026 | the cells vary freely off the diagonal, 6 to 9 edges in all; target first: 0 to 4 are reachable, and the weights leave out 4, which only six graphs give |
   | e-030 | target first: 4, 5 or 6 (5 and 6 need a cycle) |
   | e-038 | `F` is reachable; `AB4` stays; the cheapest path is not the one with the fewest edges, so the weights matter |
   | e-040 | at least two correct labels |
   | e-042 | the graph is connected; target first: 8, 9, 11 or 12 |
   | e-044 | target first: 4, 5, 7, 8 or 10 |
   | e-050 | `AD` and `DA` are not among the drawn edges |
   | cited edges stay fixed | e-004 `AB`, `AC`, `BC`; e-014 `AB`, `BC`; e-022 `AB`, `AE`, `BE`; e-028 `AB`; e-044 `AA` |

   **Two possible answers only.** e-004 (12 or 14) and e-022 (6 or 7) have seven edges on five vertices, which allows no other count. e-006, e-008 and e-018 also have two. They are guessable, but practice only, and the counting is the exercise. Target weights keep both answers present. The gate confirms each is worth having, or it becomes an exemption with that reason.
   In e-040, the answers `A, B` and `A, C` are always refused, since the text and the hint show them. That is intended.
4. **No statement, title, hint or answer is changed.** Every revision, check projection and PDF stays as it is.
5. **Fixed places, accepted knowingly:** in Unit 09 e-002, e-004 and u09t01 the answer is always the value pushed at the same place, since the order of the commands never varies. A student who has traced one version can see that. The items stay, because the trace is the exercise and nothing is scored.
6. **Thin practice, accepted knowingly:** a conversion item keeps its operators, so its answer has the same operator pattern in every variant. Moving operators is a non-goal of design 018. The gate is asked to confirm that these variants are still worth having.

## Part 3: tests

**pytest**
- **Fences:** a slot in a command; two equal lines told apart by `at`; each of these FAILs: an undeclared fence, a second fence, a program line in a declared fence, an indented fence whose content line is not indented, an unclosed fence, another info string, a `<`, a value that closes the fence, `PUSH(f(3))`, a slot over an operator, over an assigned name and over a reference to one.
- **Tables:** e-026's matrix with cells bound and the rule text's `1` in `keep`; empty and padded cells; a header cell; each of these FAILs: a short row, a long row, `\|`, a value with `|`.
- **Parity:** each new construct's visible text equals the site's, **line breaks and cell order included**, through direct fixtures.
- **`answer_in_prompt`:** a match in a matrix cell and one in "is 1 when", each allowed only by its own key; refused across a slot edge, in the title and in the hint; `Expected: YES` outside the span refused; a span that is not found FAILs; `choices` with another key FAILs.
- **Lexicon:** Unit 04's `-` refused in Unit 04 and still legal in Units 01 and 05; an unknown unit FAILs.
- **Straddles:** `9 - 5` beside a hidden `-5`, and `A + B` across a slot edge, both pass. The same hidden text appended to a variant statement, or planted in another item's hint, FAILs. sav-001's straddle fixtures are rewritten to this rule.
- **Answer spread:** for every item with `weights`, each weighted answer appears among the shipped variants; the reachable answers are listed by exhaustive search where the space allows it.
- **Invariants:** each one in the tables has a value it refuses.
- **Word lists:** no shared, authored or lesson word, but for the authored `ALGORITHM` pair.
- **Existing tests that assume the pilot,** found by a search of every pytest, vitest and Playwright file:
  - `tests/test_site_answer_model.py:635` expects 37 registered items. It expects 97, and keeps its equality and projection checks.
  - `tests/test_variants_markdown.py:121` parses every short answer of the two pilot units. It covers all five units and expects 98: the 97 registered items and the exempt Unit 09 e-006, which parses too.
  - `tests/test_variants_markdown.py:75` expects the parser to refuse a `text` fence and a table. Those two cases become accepted fixtures. A fence with another info string takes the fence's place there, and the builder's tests refuse an undeclared fence and an invalid command.
  - `tests/test_variants_spec.py:43` expects `fixed` to be unsupported. It becomes a refused combination (`choices` with another key).
  - `tests/test_variants_acsl.py:19` labels every item outside Unit 05 as Unit 01, so Unit 12's e-048 would overwrite Unit 01's. It is keyed by `(unit, item id)`, and its boundary check still covers every registered item.
  - `site/e2e/checks.spec.ts:186` uses Unit 04 e-024, and `answer-variants.spec.ts` names items without variants. Their selectors and choices are checked against registered items (sav-001 needed the same change for Units 01 and 05).
  - Phase A runs every pytest file that names `variants`, `answer_model` or an ACSL unit, and Phase D runs all of vitest and Playwright, before the content gate.
- **Unchanged pilot:** the variants of Units 01 and 05 are byte-identical to `main`'s.
- **Real units:** all three build with `complete: true`, and the unmodified ACSL bundle passes the audit.
- **Generators against brute force:** for each family, a second method written in the tests by the tooling subagent, not by the generator author, agrees on at least 200 seeded draws.

**vitest:** `answer-variants-dist.ts` learns the renderer's table wrapper, cells and highlighted code, and keeps line breaks. The dist comparison stops collapsing whitespace for fences and tables, and a mutation that turns a command's line break into a space must FAIL. The test that takes variant 1's statement from the page uses an extractor that counts nested tags and keeps the exact comparison. A regression fixture has a table with a paragraph after it. The test that expects a fence to throw changes to a construct that is still unsupported. sav-001's dist checks then cover the new items, with updated counts.

**Playwright:** in `answer-variants.spec.ts`, one item with a fence (Unit 09 e-018), one with a table (Unit 12 e-026) and one with `choices` (Unit 12 e-008): switch, a wrong answer, a right answer, Back. The test helper's solvers (`site/e2e/helpers/answer-variants.ts`) are keyed by unit and item id, since ids repeat across units. The three new solvers work the answer out from the displayed version. Axe in light and dark, and no horizontal page scroll at 390 px. Existing specs that use a short answer of these units as their "no variants" example move to another unit.

## Phases

- **Phase A:** Part 1 with its tests (an Opus subagent), and the design amendment (active session).
- **Phase B:** the snapshot (active session). Before the dispatch, a one-time scan of it looks for every canonical answer of more than one letter or token and for any weight, and the active session reads it for the small ones. The result goes in the Dispatch record. Then the generators (a separate fresh Opus subagent, from the snapshot only).
- **Phase C:** `variants.yaml` for the three units and the word lists (active session). The brute-force tests (the Phase A subagent).
- **Phase D:** the site's visible-text helper and tests (an Opus subagent).
- **Phase E: verification (the named verification phase).**
  - Against a build of the merge base: every item revision, check projection, answer file and `mastery.json` is byte-identical. The bundles differ only in the 60 new `variants` fields, the release stamps, and the wall-clock timings that three AI Olympiad lessons print.
  - The active session reads every drawn prompt against its lesson.
  - Phone-width screenshots, light and dark, of one item of each new shape.
- **Phase F:** the content gate.
- **Phase G:** `scripts/ci-local.sh --all-books`, alone; the post-execution report; the PR; `scripts/pre-merge-guard.sh --pr`; squash-merge; redeploy (`build-release.sh pdfs-2026-12-10 --after-ci`, `deploy-pages.sh runner` and `site`, `e2e:live`).

**The content gate** includes design D9's blind solve. Each reviewer solves at least two drawn variants of every item and every boundary fixture, from the prompts alone, and records the answers before the answers listing is opened. That is at most 120 drawn rows and 180 boundary rows. It runs one unit at a time, so each packet stays small.

## Out of scope

- Units 08, 11 and 13, which come next. Varying operators (08) and wiring (13) first needs the author's decision.
- Units 00, 02, 03, 06, 07, 10, 14 and 15 (design D9.2 and D9.3).
- The runner's lost stop signal, and the clearer hints for the pilot's four items (sav-001's follow-ups).
- New concepts, exercises or changed answers. This plan ships no new unit, project or checkpoint. Its verification phase is Phase E.

## Dispatch record

- Phase A (Part 1 and its tests): an Opus 5.6 subagent, 2026-12-22, in this branch's worktree.
- Phase B, the snapshot: written by the active session, 2026-12-22, in a scratch directory: `items.json` (id, title, statement, answer format of the 60 items), the sampler, the interface, the conventions page and the neutral specification.
  - The scan before the dispatch compared every canonical answer of the three units with the pages. Longer answers found: `YES` and `NO`, always named together as options, and `NIL`, which is a taught convention. The one-token numbers were read by hand: they are limits, positions and item ids.
- Phase B, the generators: a separate fresh Opus 5.6 subagent, 2026-12-22, given only that directory and told to read nothing outside it. Like the pilot's author, it also drafts the bindings and params; the active session writes `variants.yaml`, the word lists and the weights. It works while Phase A runs, since the generator interface does not change.
  - Its answers to all 60 authored questions matched the book's on the first comparison. It reports that it read nothing outside the directory.
  - After reading every drawn version, the active session asked it for three changes, stated as rules with no authored answer: an even chance of a cycle for each option of Unit 12 e-040, `weights` for e-014, and at least half as many edges as vertices in e-032. The computed answers did not change.
- Phase C, `variants.yaml`, word lists and weights: the active session. Unit 04 e-044 keeps its exponent at 2, since a drawn cube gave answers such as -511.
- Phase C tests (the Phase A subagent, resumed) and Phase D (a fresh Opus 5.6 subagent), 2026-12-22, in parallel on separate directories (`tests/`; `site/`).

## Plan Review

### Round 6 (803602f5) — CONSENSUS

- [codex] gpt-6.3-astra: **APPROVE**, no findings.
- [opus] Opus 5.6: **APPROVE WITH NITS** in round 3 (d62ce70d); every nit was folded in v4. The later versions change only the folds and the list of existing tests.

**Plan gate closed:** no `[OPEN]` items. The same gate covers design 018 v14.

### Round 5 (ce0901cb)

- [codex] gpt-6.3-astra: **REJECT** (2 Must Fix). Both round-4 findings close. Folded in v6:
  1. `[FIXED]` The Markdown pytest counts short answers, not registrations → all five units, 98.
  2. `[FIXED]` Two parser tests refuse what this plan supports → turned into accepted fixtures. The author's search found a third, on `fixed`.

### Round 4 (6a52494a)

- [codex] gpt-6.3-astra: **REJECT** (1 Must Fix, 1 Should Fix). All nine round-3 findings, of both reviewers, close. Folded in v5:
  1. `[FIXED]` A real-bundle pytest expects exactly 37 items → listed, with a second one that the author's search found.
  2. `[FIXED]` A pytest fixture overwrites items whose ids repeat across units → keyed by unit and id.
- [opus]: its round-3 APPROVE WITH NITS stands; its nits were folded in v4.

### Round 3 (d62ce70d)

- [codex] gpt-6.3-astra: **REJECT** (1 Must Fix, 1 Should Fix, 1 Nit). All round-2 findings close, and its enumeration finds no item that cannot meet the build rules. Folded in v4:
  1. `[FIXED]` A dist test cuts variant 1's statement at a table wrapper's `</div>` → an extractor that counts nested tags, with a regression fixture.
  2. `[FIXED]` The Playwright solvers are keyed by item id alone → by unit and id, with three new solvers.
  3. `[FIXED]` The projection's `release` exception is stated.
- [opus] Opus 5.6: **APPROVE WITH NITS** (3 Should Fix, 3 Nit). All round-2 findings close; words are plentiful under every rule. It did not re-read the site tests this round. Folded in v4:
  1. `[FIXED]` Whole answers were only implied, and u04t01's hint needs them → named per item, and on the conventions page.
  2. `[FIXED]` CI cannot scan a scratch snapshot → a one-time check before the dispatch.
  3. `[FIXED]` The per-unit lexicon and the larger snapshot were missing from the design → D3.4 and D10.
  4. `[FIXED]` Draw rules and list rules told apart; list sizes; which rules the specification keeps.

### Round 2 (aff6d0c9)

- [codex] gpt-6.3-astra: **REJECT** (2 Must Fix, 2 Should Fix, 2 Nit). It confirms the straddle removal, the guard exceptions, the exemption and the offsets. Folded in v3:
  1. `[FIXED]` Two authored items share `ALGORITHM`, so "no reused word" fails on them → the authored examples are exempt; the drawn lists stay disjoint.
  2. `[FIXED]` `PUSH(…)` left operators and references open → an exact grammar, what a slot may be, a second check after substitution, and the lexicon.
  3. `[FIXED]` e-026 can give 4, e-030 can give 6, and e-006 has two answers → corrected and weighted.
  4. `[FIXED]` The dist test collapses whitespace → compared with line breaks, with a mutation; the fence's last line break defined.
  5. `[FIXED]` The powers convention; the design's words on table maps.
- [opus] Opus 5.6: **APPROVE WITH NITS** (5 Should Fix, 4 Nit). It found no leak that the straddle removal lets through, and accepts the conversion items and the two-answer items as worth having. Folded in v3:
  1. `[FIXED]` e-006, u12t01 and e-024 need weights too.
  2. `[FIXED]` The generator author needs the invariants, but this plan's tables hint at answers → a neutral specification in the snapshot, checked for hints.
  3. `[FIXED]` e-036 keeps `R`; the command grammar; e-028 has no choice between children, so it gets an invariant that can refuse.
  4. `[FIXED]` The wording on who saw answers; e-010 and e-012 word lists; no `I` or `O`; e-038's fewest-edges path.

### Round 1 (ff187994)

- [codex] gpt-6.3-astra: **REJECT** (3 Must Fix, 4 Should Fix, 2 Nit). Folded in v2:
  1. `[FIXED]` "Two Triangles" can vary: two triangles that share a corner are traversable, and the lesson says a vertex with no edges does not matter → registered with `choices`; one exemption left.
  2. `[FIXED]` The design allows slots only in the Input fence → a designated, line-checked command fence (D3.1 v14), enforced apart from parsing.
  3. `[FIXED]` The site's visible-text test helper throws on tables and fences → Phase D extends it, line breaks included.
  4. `[FIXED]` e-026 could only answer 2 → free edge count, `slots` with `fixed`, target first.
  5. `[FIXED]` Title and domain rules → named invariants per item (Part 2.3).
  6. `[FIXED]` Fence indentation, short and long rows, `\|` → explicit rules and fixtures; design §3 amended.
  7. `[FIXED]` Edge sets do not show that every word lies in a slot → moot: straddles are not counted (Part 1.5).
  8. `[FIXED]` The heap tie reason. 9. `[FIXED]` The survey separates parsing from the guard.
- [opus] Opus 5.6: **REJECT** (2 Must Fix, 6 Should Fix, 3 Nit). It ran the real `_edge_crossings` and enumerated the graph items. Folded in v2:
  1. `[FIXED]` The first amendment left `- 5` counted, and six Unit 04 items would fail almost every build → straddles are not counted, since equality already proves the statement. It proposed the grader's matcher; removal also settles the rare `A + B` case.
  2. `[FIXED]` "At least half differ" fails for items with few answers → target answer first, with weights; the two-answer items are listed for the gate; Unit 09 e-012 varies its letter too.
  3. `[FIXED]` `slots` with `fixed`; the Elementary limits; pushed letters that are variable names; deletion items; titles; graph validity and cited edges per item.
  4. `[FIXED]` e-024 and e-050 take `fixed`; the refused answers of e-040 noted; the short-row fixture.
- The two reviewers disagreed on "Two Triangles". The lesson's traversability section settles it for [codex].

## Content Review

### Rounds 3 and 4 (5e9dc4a5, 9a5d9611) — CONSENSUS

- **Blind solve** of the redrawn Unit 04 e-044, all 11 rows: 11 of 11 match for each reviewer. The final versions and answers are byte-identical to the ones solved.
- [codex] gpt-6.1-terra on the generators: **REJECT** in round 3 (1 Must Fix), **APPROVE** in round 4.
  1. `[FIXED]` A drawn letter could equal a fixed assigned name → a letter with two values has no answer, so the build redraws.
- [opus] Opus 5.6: its round-2 **APPROVE WITH NITS** stands; its Should Fix was folded and solved again.

**Content gate closed:** [codex] APPROVE on every part, [opus] APPROVE WITH NITS; no `[OPEN]` items.

### Round 2 (108adb20)

- **Blind solve** of the 16 changed items, every drawn and boundary row: 176 of 176 match for [codex] gpt-6.1-terra and for [opus] Opus 5.6.
- [codex] gpt-6.1-terra: Unit 12 **APPROVE**, Units 04 and 09 **APPROVE**, the site tests **APPROVE**, the generators **REJECT** (1 Must Fix, 2 Should Fix, none reached by a registered item):
  1. `[FIXED]` One letter could be given two values → each assigned name is one letter, given a value once.
  2. `[FIXED]` `two_digit_operand` does not need values → left out of that check.
  3. `[FIXED]` A slot used in two matrix cells breaks the edge count → refused.
- [opus] Opus 5.6: **APPROVE WITH NITS** (1 Should Fix, 3 Nit). All round-1 findings close.
  1. `[FIXED]` Unit 04 e-044 shipped one sum twice under other letters → a new range, and a test over every `evaluate` item.
  2. `[FIXED]` The plan's tables lacked the round-1 rules; the round-1 tags.
  3. `[WONTFIX]` An unreached target gives empty values, and the build names the bad value, not the target. It fails loudly, and only an author sees it.

### Round 1 (0c3c7000)

- [codex] gpt-6.1-terra, six scoped sessions with the material pasted in: Unit 04, Unit 09 and the tooling **APPROVE WITH NITS**; Unit 12, the site tests and the generators **REJECT**.
  1. `[FIXED]` Unit 12 e-042 ships only 8 and 11 → `weights` over 8, 9, 11 and 12.
  2. `[FIXED]` Unit 12 e-044's answers are all odd → even targets too.
  3. `[FIXED]` The browser test compares only commands, cells or edges → the whole displayed statement.
  4. `[FIXED]` The axe test does not make sure of a wrong answer → derived and asserted.
  5. `[FIXED]` Generators: seven Must Fix and four Should Fix on inputs that no registered item has (a fixed loop, a fixed matrix cell, `^` in a template, one assigned letter, invalid word lists) → corrected or refused by `check_params`.
  6. `[FIXED]` Fixed answer places in three command items → accepted in Part 2.5.
  7. `[WONTFIX]` A pinned copy of Units 01 and 05: Phase A compared every field with main's (one sha256), and Phase E compares the bundle with the deployed one. A pin would block every later improvement of those units.
- [opus] Opus 5.6: **APPROVE WITH NITS** (5 Should Fix, 7 Nit). Its own solver matches all 238 rows it ran. It judges the two-answer items, the conversions, the exemption and the word lists worth keeping or right.
  1. `[FIXED]` Three versions of Unit 12 e-010 are printed in the lesson's table → `not_taught`.
  2. `[FIXED]` e-042, as above; e-020 answers 3 in six of nine → `weights`.
  3. `[FIXED]` No test sees a repetitive item without weights → a spread test over all 60 items, with the accepted two-answer items named.
  4. `[FIXED]` Five `fixed` exceptions were not in the plan → listed in Part 1.3.
  5. `[FIXED]` Nits: `distinct_pushed` in Unit 09 e-020; no negative values in the Elementary conversions; the word `PLAYGROUND`; exponents and divisors of 2 as fixed text; a table that opens a statement with an empty header cell.

### Blind solve (dc67dfe1; the changed items again at 0c3c7000)

- Each reviewer solved a different two drawn variants of every item, and all 120 boundary fixtures, from a folder that held only the questions, their answer formats and the conventions page. The answers were recorded before the listing with answers was written.
- [opus] Opus 5.6: 240 of 240 rows match. [codex] gpt-6.1-terra: 240 of 240 rows match. Neither found a false question or one with two correct answers.
- Changes that their notes led to (only drawn rows ship; boundary fixtures do not):
  1. `[FIXED]` Unit 04 e-010 and e-016 mostly drew the power 1 → always squares of 2 to 9.
  2. `[FIXED]` Unit 04 e-044 could square zero → the letters' ranges keep the base at 1 or more.
  3. `[FIXED]` Unit 12 e-044 drew a graph whose start leads nowhere → target answers first (3, 5, 7, 9 and 11; round 1 below replaced them with 4, 5, 7, 8 and 10, odd and even).
  - The four changed items were solved blind again, all 44 rows by each reviewer: 44 of 44 match, twice.
  4. `[WONTFIX]` Easy or repeated boundary fixtures: they test the edges of each generator and never ship.
  5. `[WONTFIX]` "A Queue of Sums" has no addition: an authored title, outside this plan.

## Post-Execution Report

Branch `feature/sav-002-variants-units-04-09-12`, from `2187c82d`.

### What shipped

- **60 more short answers with variants** in ACSL Units 04 (20), 09 (17) and 12 (23): 536 drawn versions. The book now has 97. One item is exempt, Unit 09 e-006.
- **Mechanism** (Phase A): command fences, tables, `fixed` and `choices`, lexicon entries per unit; hidden texts that cross a slot edge are no longer counted (design 018 v14).
- **Generators** (Phase B): `expressions.py`, `structures.py` and `graphs.py`, written from a snapshot without answers. They matched all 60 authored answers on the first comparison.
- **Tests:** a second method for every family, from the statement text alone, agrees with all 656 drawn and boundary rows and at least 200 more draws per family; a spread test over all 60 items; whole-statement checks in the browser.
- No statement, title, hint or authored answer changed, and no production site file.

### Verification (Phases E and G)

- `scripts/ci-local.sh --all-books`: ALL GREEN on the merged branch at `525b88c9`, 2026-12-30, 16:31 to 19:28 (2 h 57 min): 5,538 unit tests (2 skipped) and the 82 aio site-export tests; every notebook, curriculum check, PDF and edition; 765 and 33 vitest tests; 420 browser, 26 and 10 offline tests; 314 reference solvers, 1,682 cases, no mismatch. One run covers ci-003 and sav-002 to sav-006.
- Comparison with the deployed build: the site that CI built differs from the deployed one only in `variants` on 138 ACSL items (sav-002 to sav-006 together) and in the release fields; no other book's content differs.
- Phone-width screenshots (390 px, light and dark) of Unit 09 e-018, Unit 12 e-026 and Unit 12 e-008: read by the active session.

### Deviations from the plan

1. Phases A and B ran at the same time; the generator interface did not change.
2. The generators' author also drafted the bindings and params, as in the pilot. The active session set the word lists, weights and ranges.
3. The content gate ran before the full CI run, so that CI covers the reviewed content.
4. `weights` ended up on more items than Part 2.3 first listed: Unit 12 e-004, e-014, e-020, e-022, e-042 and e-044 too. Five `fixed` exceptions were added (Part 1.3).
5. The browser test covers all nine variants of its three items.

### Follow-ups

- Hints show their backticks as plain text (Unit 12 e-008: `` `YES` or `NO` ``), on authored questions too.
- "A Queue of Sums" (Unit 09 e-020) has no addition in its commands: an authored title.
- Units 08, 11 and 13 come next. Operators in 08 and wiring in 13 need the author's decision.
- From sav-001: the runner's lost stop signal, and four clearer hints.
