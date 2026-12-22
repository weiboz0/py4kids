# Plan sav-002 — Short-answer variants for ACSL Units 04, 09 and 12

**v2** (2026-12-22) folds plan-review round 1 ([codex] REJECT, [opus] REJECT).
**v1** (2026-12-22) was the first draft.

**Origin:** the author's rollout choice of 2026-12-17 ("pilot, then roll out"). The pilot is sav-001 (PR #199, live).
**Design:** design 018, D9.2, with the four v14 amendments (Part 1).
**Autopilot** per AGENTS.md.

## Goal

A student on a short answer in ACSL Unit 04 (prefix, infix, postfix), 09 (data structures) or 12 (graphs) can press "Try other values", get the same question with new values, and check an answer to it.
It is practice only, exactly as in the pilot.

## Survey (on `main` at `2187c82d`)

- **Items:** 61 short answers: 20 in Unit 04, 18 in Unit 09, 23 in Unit 12, Try-its included. The pilot registered 37.
- **54 statements parse today.** Trial bindings of these pass the slot, overlap, `keep` and title checks, once e-040 of Unit 04 keeps its `A` (the title "A Long Conversion" holds that token).
- **Seven need a new parser construct:** six Unit 09 items hold a `text` fence of PUSH and POP commands, and Unit 12 e-026 holds a table.
- **Five need an exception to the own-answer guard beyond `slots`:** Unit 12 e-008 and e-018 (`choices`: they answer `YES` or `NO`, which the prompt names), and e-026 (`fixed` with `slots`). e-024 and e-050 parse and could draw, but their fixed text holds their authored answer's number, so they take `fixed` too.
- **Site:** a variant's statement already goes through the statement's own renderer, fences and tables included. No schema or production site change is expected. The **test helper** that compares visible texts (`site/test/helpers/answer-variants-dist.ts:88`) throws on tables and highlighted fences, so Phase D extends it.
- **Audit:** `_straddles` (`tools/export/answer_model.py:750`) counts a hidden answer that crosses a slot edge, comparing words and ignoring spacing. [opus] measured it on random draws: Unit 04 e-006, e-008, e-012, e-018, e-036 and e-038 would each fail in at least 96% of builds, because `- 5` reads as another item's `-5`.

## Exemption (1)

Unit 09 e-006, "Nobody Left". Reason in `variants.yaml`: "The order of the commands decides the answer, so other values never change it."

The other 60 are registered, and all three units get `complete: true`.
An item that cannot meet a build rule in Phase C is not quietly exempted: it goes back to the plan as a recorded deviation that the content gate reviews.

## Part 1: mechanism

1. **Command fences** (`tools/variants/markdown.py`, `spec.py`, `build.py`; design D3.1 v14): an entry may declare `command_fence: true`.
   - The parser places a `text` fence's content as one `Run`, with offsets from source lines `map[0]+1` to `map[1]-1`. The opening and closing delimiters must both start at column 0, and each content line must equal its source line. Otherwise the item FAILs.
   - Eligibility is a separate step in the builder. Without the declaration, a statement with a fence FAILs. With it, the statement must hold exactly one fence, and every line must be `PUSH(…)` or `NAME = POP()`. So no program text can be bound before the author's D9.3 decision.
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
4. **Lexicon per unit** (`spec.py`, `acsl/variants/lexicon.yaml`): an optional `units:` map from a unit's folder name to extra `keywords` and `symbols`, used together with the book's list. An unknown unit FAILs.
   - Unit 04 adds `*`, `/`, `-`, `↑`, `^`, `(` and `)`. Unit 09 adds the keywords `PUSH`, `POP` and `NIL`. Unit 12 adds none.
   - The book-wide list stays as it is, so Units 01 and 05 build byte-identically.
5. **Straddles are no longer counted** (`answer_model.py`; design D3.6 step 2, v14): `_straddles`, `_edge_crossings` and their use in check 2 are removed.
   - Step 1 already proves that each shipped statement is the authored text plus values regenerated from the seed. The generator's author saw no answers. So a match across a slot edge is a coincidence, and it tells the reader nothing about another item. sav-001 made the same narrowing for generated answers.
   - What still fails: any text added to a variant statement (equality), and any change in a field outside `variants` (the variant-free projection, and check 2's baselines).
   - Two narrower rules were considered and refused. Allowing only rows of operands leaves `- 5`. A redraw would tie one item's variants to every other item's answer.
6. **Small answer spaces.** `_half_differ` needs at least half the variants to answer differently, and it never redraws. A family with few possible answers therefore draws its **target answer first**, from `weights` in `params`, and then a structure that has it. `check_params` requires the weights to name only reachable answers.

## Part 2: content

1. **Snapshot** for the generator author (design D10): each registered item's id, title, statement and answer format; the sampler; the interface; and a page of **ACSL conventions** that the statements rely on without stating. The active session writes that page from the lessons' rules, without any worked answer:
   - Unit 04: the Elementary limits (single digits, division by 1 or 2 only, powers of 1 or 2), precedence, left-to-right order at one level, right-to-left powers, and how a non-whole value is written;
   - Unit 09: a duplicate goes left; the root has depth 0; internal and external path length; heap insertion and removal; the tree deletion rule; NIL on an empty structure; a deleted letter appears once in its word; a one-letter name given a value by `= POP()` stands for that value;
   - Unit 12: when a cycle counts once or once per direction, what a simple path is, when a path may repeat vertices, that a vertex with no edges does not matter to traversability, and that spanning trees need a connected graph.
2. **Generators,** by one fresh Opus subagent that sees only the snapshot:
   - `acsl/variants/expressions.py`: `evaluate` (prefix and postfix) and `convert`, with exact rational arithmetic;
   - `acsl/variants/structures.py`: `bst`, `heap` and `commands`;
   - `acsl/variants/graphs.py`: `paths`, `cycles`, `walks`, `degree`, `traversable`, `components`, `cheapest`, `spanning`, `acyclic` and `formula`, each with its named invariants from the tables below.
   - Each family has `sample`, `answer`, `check_params`, `boundaries` and named invariants. `boundaries` gives **at most three** fixtures per item, chosen at its edges.
3. **`variants.yaml`** for the three units, by the active session. Every rule below is a **named invariant**, so it holds for the authored example, every drawn row and every kept boundary fixture.

   **Unit 04**

   | Items | Invariants |
   |---|---|
   | e-002 to e-018, u04t01 | Elementary limits: single-digit numbers, division by 1 or 2 only, powers of 1 or 2 |
   | every `evaluate` item | each division is exact, or terminates where the lesson allows it; no division by 0; numbers stay small enough to work by hand |
   | e-018 "Left to Right" | the right-to-left reading gives another value |
   | e-020 "Bigger Numbers" | at least one two-digit operand |
   | e-036 "A Non-Whole Answer" | the final answer is not whole, and terminates |
   | items with letters | letters distinct; e-040 keeps `A`, which is in its title |

   **Unit 09**

   | Items | Invariants |
   |---|---|
   | word items | words come from lists in `params`, written by the active session: real, familiar words, none worked in the lesson or used by another item. "The Library Tree" and "Castle Order" use words on their own theme |
   | e-012 "Three of a Kind" | the word **and** the letter vary; the letter occurs exactly three times; the third copy's depth takes at least three values over the list |
   | e-030 | `15` stays fixed (title) and is unique; all numbers distinct |
   | e-036, e-040 | the deleted letter occurs exactly once, and its node has two children |
   | e-028, e-038 | no choice between equal children. The lesson picks the left one, but ACSL leaves it open, so such draws are avoided |
   | e-002, e-004, u09t01 | pushed values distinct; no pushed letter is a name that the commands use |
   | e-018, e-020 | no negative value is pushed; numbers stay below 100 |

   **Unit 12** (edges are always distinct, and undirected edges keep their letters in order)

   | Items | Invariants |
   |---|---|
   | e-002, e-012, e-048 | one to eight answers in the list |
   | e-006 "The Busiest Corner" | `C` is the only vertex of highest degree |
   | e-008, e-018 | target first; e-008 weights `NO` above one half, e-018 weights `YES` above one half. Both answers appear among the shipped variants |
   | e-018 "Two Triangles" | exactly two triangles and no other cycle: apart, or sharing one corner with the sixth vertex alone |
   | e-016 | the two cycles the text names become slots, so they are always on the list. Only five other graphs fit, so `count` is 6 |
   | e-026 | the cells vary freely off the diagonal, 6 to 9 edges in all, so 0, 1, 2 and 3 are all reachable; target first |
   | e-030 | target first: 4 or 5 components (5 needs a cycle) |
   | e-038 | `F` is reachable; `AB4` stays |
   | e-040 | at least two correct labels |
   | e-042 | the graph is connected |
   | e-050 | `AD` and `DA` are not among the drawn edges |
   | cited edges stay fixed | e-004 `AB`, `AC`, `BC`; e-014 `AB`, `BC`; e-022 `AB`, `AE`, `BE`; e-028 `AB`; e-044 `AA` |

   **Two possible answers only.** e-004 (12 or 14) and e-022 (6 or 7) have seven edges on five vertices, which allows no other count. e-008, e-018 and e-030 also have two. They are guessable, but practice only, and the counting is the exercise. Target weights keep both answers present. The gate confirms each is worth having, or it becomes an exemption with that reason.
   In e-040, the answers `A, B` and `A, C` are always refused, since the text and the hint show them. That is intended.
4. **No statement, title, hint or answer is changed.** Every revision, check projection and PDF stays as it is.
5. **Thin practice, accepted knowingly:** a conversion item keeps its operators, so its answer has the same operator pattern in every variant. Moving operators is a non-goal of design 018. The gate is asked to confirm that these variants are still worth having.

## Part 3: tests

**pytest**
- **Fences:** a slot in a command; two equal lines told apart by `at`; each of these FAILs: an undeclared fence, a second fence, a program line in a declared fence, an indented fence whose content line is not indented, an unclosed fence, another info string, a `<`, a value that closes the fence.
- **Tables:** e-026's matrix with cells bound and the rule text's `1` in `keep`; empty and padded cells; a header cell; each of these FAILs: a short row, a long row, `\|`, a value with `|`.
- **Parity:** each new construct's visible text equals the site's, **line breaks and cell order included**, through direct fixtures.
- **`answer_in_prompt`:** a match in a matrix cell and one in "is 1 when", each allowed only by its own key; refused across a slot edge, in the title and in the hint; `Expected: YES` outside the span refused; a span that is not found FAILs; `choices` with another key FAILs.
- **Lexicon:** Unit 04's `-` refused in Unit 04 and still legal in Units 01 and 05; an unknown unit FAILs.
- **Straddles:** `9 - 5` beside a hidden `-5`, and `A + B` across a slot edge, both pass. The same hidden text appended to a variant statement, or planted in another item's hint, FAILs. sav-001's straddle fixtures are rewritten to this rule.
- **Answer spread:** for every item with `weights`, each weighted answer appears among the shipped variants; the reachable answers are listed by exhaustive search where the space allows it.
- **Invariants:** each one in the tables has a value it refuses.
- **Unchanged pilot:** the variants of Units 01 and 05 are byte-identical to `main`'s.
- **Real units:** all three build with `complete: true`, and the unmodified ACSL bundle passes the audit.
- **Generators against brute force:** for each family, a second method written in the tests by the tooling subagent, not by the generator author, agrees on at least 200 seeded draws.

**vitest:** `answer-variants-dist.ts` learns the renderer's table wrapper, cells and highlighted code, and keeps line breaks. The test that expects a fence to throw changes to a construct that is still unsupported. sav-001's dist checks then cover the new items, with updated counts.

**Playwright:** in `answer-variants.spec.ts`, one item with a fence (Unit 09 e-018), one with a table (Unit 12 e-026) and one with `choices` (Unit 12 e-008): switch, a wrong answer, a right answer, Back. Axe in light and dark, and no horizontal page scroll at 390 px. Existing specs that use a short answer of these units as their "no variants" example move to another unit.

## Phases

- **Phase A:** Part 1 with its tests (an Opus subagent), and the design amendment (active session).
- **Phase B:** the snapshot (active session), then the generators (a separate fresh Opus subagent, from the snapshot only).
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

## Plan Review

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

## Post-Execution Report
