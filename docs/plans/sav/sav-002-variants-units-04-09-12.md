# Plan sav-002 — Short-answer variants for ACSL Units 04, 09 and 12

**v1** (2026-12-22): first draft.

**Origin:** the author's rollout choice of 2026-12-17 ("pilot, then roll out"). The pilot is sav-001 (PR #199, live).
**Design:** design 018, D9.2, with one amendment to D3.6 (Part 1.5 below).
**Autopilot** per AGENTS.md.

## Goal

A student on a short answer in ACSL Unit 04 (prefix, infix, postfix), 09 (data structures) or 12 (graphs) can press "Try other values", get the same question with new values, and check an answer to it.
It is practice only, exactly as in the pilot.

## Survey (on `main` at `2187c82d`)

- **Items:** 61 short answers: 20 in Unit 04, 18 in Unit 09, 23 in Unit 12, Try-its included. The pilot registered 37.
- **52 statements parse today.** Trial bindings of these pass the slot, overlap, `keep` and title checks, once e-040 of Unit 04 keeps its `A` (the title "A Long Conversion" holds that token).
- **The rest need tooling:**
  - six Unit 09 items hold a `text` fence of PUSH and POP commands;
  - Unit 12 e-026 holds a table, and its fixed text names small counts;
  - Unit 12 e-008 answers `YES` or `NO`, which its statement and hint name.
- **Site:** a variant's statement already goes through the statement's own renderer, fences and tables included. No schema or site-code change is expected; Phase D proves it.
- **Audit:** `_straddles` (`tools/export/answer_model.py:750`) counts a hidden answer that crosses a slot edge. Forty hidden ACSL answers are only two or more numbers, so two neighbouring operands (`3 4`) can equal one by chance.

## Exemptions (2)

| Item | Reason shown in `variants.yaml` |
|---|---|
| Unit 09 e-006, "Nobody Left" | The order of the commands decides the answer, so other values never change it. |
| Unit 12 e-018, "Two Triangles" | The title fixes the shape of the graph, so other vertex letters never change the answer. |

The other 59 are registered, and all three units get `complete: true`.
An item that cannot meet a build rule in Phase C is not quietly exempted: it goes back to the plan as a recorded deviation that the content gate reviews.

## Part 1: mechanism

1. **Fences** (`tools/variants/markdown.py`): a `fence` token whose info string is exactly `text` becomes supported.
   - Its content is one `Run`, with each character's source offset taken from source lines `map[0]+1` to `map[1]-1`. Each content line must equal its source line, or the item FAILs. So an indented fence FAILs.
   - The delimiters and the info string stay fixed. The re-parse check already compares them.
   - The source scan still refuses `$` and `<` everywhere, fences included. No item of these units needs them.
   - Any other info string FAILs. Unit 00's `**Input**` selector stays with Unit 00's plan.
2. **Tables:** the table tokens become supported, with slots in body and header cells.
   - Every cell of a row reports the same source line, so each cell gets its own offsets: the row is split at its unescaped `|`, the cell is trimmed, and it must equal the inline token's content. A `\|` anywhere in a table FAILs.
   - In the visible text, cells are separated by a space and rows by a line break.
   - A value that adds a `|` changes the token sequence, so the re-parse check FAILs it.
3. **`answer_in_prompt`** (`spec.py`, `build.py`): exactly one of `slots`, `fixed` or `choices`, each with a reason, as design D3.1 defines them.
   - `fixed` allows a match that lies wholly in fixed text of the statement. A match in or across a slot is still refused.
   - `choices` also takes `choice_spans`: the option-list spans, by `text` and `at`, in the statement and in the hint. A match wholly inside a span is ignored. The same token anywhere else is still refused.
   - The title never has an exception, and the hint has only `choices`.
4. **Lexicon per unit** (`spec.py`, `acsl/variants/lexicon.yaml`): an optional `units:` map from a unit's folder name to extra `keywords` and `symbols`, used together with the book's list. An unknown unit FAILs.
   - Unit 04 adds `*`, `/`, `-`, `↑`, `^`, `(` and `)`. Unit 09 adds the keywords `PUSH`, `POP` and `NIL`. Unit 12 adds none.
   - The book-wide list stays as it is, so Units 01 and 05 build byte-identically.
5. **The straddle rule** (`answer_model.py`; amends design 018 D3.6 step 2):
   - An occurrence that crosses slot edges is allowed when **every word of it lies inside a slot**. It is then a row of operands, and the statement already equals its reconstruction from the seed. So the match is a coincidence, which tells the reader nothing about another item.
   - An occurrence that holds any fixed word (an operator, a label) is counted as today, and FAILs the audit.
   - A redraw was considered and refused: the draw would then depend on every other item's answer, so correcting one answer could change another item's variants.
   - If a counted straddle does occur, the build FAILs. It is settled by an invariant on that item, never by widening this rule.

## Part 2: content

1. **Snapshot** for the generator author (design D10): each registered item's id, title, statement and answer format; the sampler; the interface; and a page of **ACSL conventions** that the statements rely on without stating. The active session writes that page from the lessons' rules, without any worked answer:
   - Unit 04: precedence, left-to-right order at one level, right-to-left powers, and how a non-whole value is written;
   - Unit 09: a duplicate goes left; the root has depth 0; internal and external path length; heap insertion and removal; the tree deletion rule; NIL on an empty structure;
   - Unit 12: when a cycle counts once or once per direction, what a simple path is, and when a path may repeat vertices.
2. **Generators,** by one fresh Opus subagent that sees only the snapshot:
   - `acsl/variants/expressions.py`: `evaluate` (prefix and postfix) and `convert`, with exact rational arithmetic;
   - `acsl/variants/structures.py`: `bst`, `heap` and `commands`;
   - `acsl/variants/graphs.py`: `paths`, `cycles`, `walks`, `degree`, `traversable`, `components`, `cheapest`, `spanning`, `acyclic` and `formula`.
   - Each family has `sample`, `answer`, `check_params`, `boundaries` and named invariants. `boundaries` gives **at most three** fixtures per item, chosen at its edges.
3. **`variants.yaml`** for the three units, by the active session. Rules that hold across items:
   - **Expressions:** every division is exact, or terminates where the lesson allows that. Powers stay small. Letters are distinct. Where a title states a point ("Left to Right"), an invariant makes it matter: the other reading gives another answer.
   - **Words:** drawn from lists in `params`, written by the active session: real, familiar words, none of them worked in the lesson or used by another item. "The Library Tree" and "Castle Order" draw words on their own theme, so the titles stay true.
   - **Heaps:** a draw in which removal must choose between equal children has no unique answer, and is redrawn.
   - **Pop-only command items** (Unit 09 e-002, e-004, u09t01) always ask for the same position. Their values are distinct, so the answer changes with them.
   - **Graphs:** edges are distinct, and undirected edges keep their letters in order. An edge that the text cites stays fixed (`AB4`; the triangle behind `ABC`). Listed answers stay short enough to write, at most eight entries.
   - **Unit 12 e-016** names two sample cycles in its text. They become slots, so they are always true of the drawn graph. Only five other graphs fit, so its `count` is 6.
   - **Unit 12 e-008** chooses `YES` or `NO` with equal chance before it draws a graph. A test requires both among its shipped variants.
   - **"Which of these" items** (Unit 12 e-040) keep at least two correct labels.
4. **No statement, title, hint or answer is changed.** Every revision, check projection and PDF stays as it is.
5. **Thin practice, accepted knowingly:** a conversion item keeps its operators, so its answer has the same operator pattern in every variant. Moving operators is a non-goal of design 018. The gate is asked to confirm that these variants are still worth having.

## Part 3: tests

**pytest**
- **Fences:** a slot in a command; two equal lines told apart by `at`; an indented fence, another info string and a `<` inside a fence (each FAILs); a value that closes the fence (FAILs).
- **Tables:** the matrix of e-026 with one cell bound, its `1` also in the rule text (`keep`); empty and padded cells; a header cell; `\|` (FAILs); a value with `|` (FAILs).
- **Parity:** each new construct's visible text equals the site's rendering, through the shared vector file that sav-001 added.
- **`fixed` and `choices`:** allowed inside the declared place; refused in the title, in another place and across a slot; `Expected: YES` outside the span refused; a span that is not found FAILs.
- **Lexicon:** Unit 04's `-` refused in Unit 04 and still legal in Units 01 and 05; an unknown unit FAILs.
- **Straddles:** a row of operands equal to a hidden answer is allowed; the same with a fixed operator inside it is counted; a hidden answer planted in fixed text still FAILs. sav-001's own straddle fixtures stay as they are.
- **Unchanged pilot:** the variants of Units 01 and 05 are byte-identical to `main`'s.
- **Real units:** all three build with `complete: true`, and the unmodified ACSL bundle passes the audit.
- **Generators against brute force:** for each family, a second method written in the tests by the tooling subagent, not by the generator author, agrees on at least 200 seeded draws.

**vitest:** sav-001's dist checks cover every registered item, so they extend to the new ones. The expected counts are updated.

**Playwright:** in `answer-variants.spec.ts`, one item with a fence (Unit 09 e-018), one with a table (Unit 12 e-026) and one with `choices` (Unit 12 e-008): switch, a wrong answer, a right answer, Back. Axe in light and dark, and no horizontal page scroll at 390 px. Existing specs that use a short answer of these units as their "no variants" example move to another unit.

## Phases

- **Phase A:** Part 1 with its tests (an Opus subagent), and the design amendment (active session).
- **Phase B:** the snapshot (active session), then the generators (a separate fresh Opus subagent, from the snapshot only).
- **Phase C:** `variants.yaml` for the three units and the word lists (active session). The brute-force tests (the Phase A subagent).
- **Phase D:** the site's tests (an Opus subagent).
- **Phase E: verification (the named verification phase).**
  - Against a build of the merge base: every item revision, check projection, answer file and `mastery.json` is byte-identical. The bundles differ only in the 59 new `variants` fields, the release stamps, and the wall-clock timings that three AI Olympiad lessons print.
  - The active session reads every drawn prompt against its lesson.
  - Phone-width screenshots, light and dark, of one item of each new shape.
- **Phase F:** the content gate.
- **Phase G:** `scripts/ci-local.sh --all-books`, alone; the post-execution report; the PR; `scripts/pre-merge-guard.sh --pr`; squash-merge; redeploy (`build-release.sh pdfs-2026-12-10 --after-ci`, `deploy-pages.sh runner` and `site`, `e2e:live`).

**The content gate** includes design D9's blind solve. Each reviewer solves at least two drawn variants of every item and every boundary fixture, from the prompts alone, and records the answers before the answers listing is opened. That is at most 118 drawn rows and 177 boundary rows. It runs one unit at a time, so each packet stays small.

## Out of scope

- Units 08, 11 and 13, which come next. Varying operators (08) and wiring (13) first needs the author's decision.
- Units 00, 02, 03, 06, 07, 10, 14 and 15 (design D9.2 and D9.3).
- The runner's lost stop signal, and the clearer hints for the pilot's four items (sav-001's follow-ups).
- New concepts, exercises or changed answers. This plan ships no new unit, project or checkpoint. Its verification phase is Phase E.

## Dispatch record

## Plan Review

## Content Review

## Post-Execution Report
