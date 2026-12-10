# Plan tryit-001 — In-class Try-its: the mechanism, and three pilots

**v2.3** (2026-12-07), plan gate closed. v2 folded plan-review round 1 ([codex] REJECT, 7 MUST and 1 SHOULD; [opus] REJECT, 3 MUST, 5 SHOULD and 2 NIT); v2.1 folded [opus] round 2; v2.2 folded [codex] round 2; v2.3 folds round 3's nit.

**Design:** `docs/designs/015-test-cases-and-try-its.md` (v7.3), §4 row **tryit-001**: D4 (Try-its, teaching markers, ordered closure, notebook and site forms, editions), D6 step **3.0.0**, D5 (Try-its count toward their declared concept, and the map links them), D7 (the Try-it panel), D8 (the TOC lists Try-its).
**Precondition:** cases-005 merged (the case mechanism, schema 2.2.0, all case sets).
**Autopilot** per AGENTS.md and design 015 §1a.

## Goal

A student reading a lesson meets a **Try-it** right after a concept is taught: a boxed exercise in the reading view with an inline editor, Run and a 10-case Check, scored in place, counting toward that concept on the device.
The printed Student Edition shows it boxed, and the Teacher Edition adds its solution.
Three pilots prove the forms:
- **unit 3's Try-its**, one per introduced concept (4);
- **the unit-1 `input` Try-it**, in the stdin form;
- **one unit-6 turtle Try-it**, observing `turtle_segments()`.

## Global constraints

- **Names.** The block type `tryit` already exists: the "Try it yourself" panel for `no-exec` `input()` cells (`tools/export/lesson.py` `ROUTE_TYPES`, `site/src/lib/entry.ts`, `slides.ts`). So the new item kind is **`try-it`**, its block type is **`tryit-panel`**, and the old `tryit` type is unchanged.
- **Try-it consumption comes first.** In both the exporter (`lesson.py`) and the publisher (`publish.render_chapter`), a `try-it` markdown cell and its starter are consumed **before** `route_code` / `tryit_run_asset`. The old `tryit`/`tryit-stdin` route therefore never sees a Try-it starter, even a `no-exec` one that reads `input()`. A test covers both.
- **Try-its are practice, not assessment** (D4). In detail:
  - they never gate progress and are excluded from checkpoints;
  - they are excluded from the practice page and its exercise **counts** (`practiceView`, `practicePaths`, `readingView.practiceCount`, the map's exercise counts);
  - they are never core for the unit's done rule;
  - they **do** count in concept mastery (the unit strip and the book map, D5) under their concepts;
  - the map links each Try-it, by its reading-view anchor, beside the exercise links (D5).
- **One case mechanism.** A Try-it reuses cases-001's machinery: `answers.case_runs`, the browser case run, and expected results computed by the exporter. A single **Try-it enumerator** (Phase A.2) is the only source of Try-its for the checks, the exporter and the answer model.
- **Separate sessions.** Statements, starters and case sets come from one Opus session; solutions come from a separate fresh session (AGENTS.md). **Teacher notes are written by the active session inline** (AGENTS.md).
- **Strict CSP, local-only progress, axe clean and phone width,** as before.

## Keys and identity

- **Try-it id:** the `try-it` markdown cell's id.
- **Item key:** `item_key(book, entry, "lesson", <id>)`, giving `…/lesson/<id>`.
- **Panel block key:** `…/lesson/<id>#panel`, a new suffix.
  - `ids.py` documents it;
  - `answer_model._valid_key` and `_tie_keys` accept it;
  - the duplicate-key checks (`bundle.py` `_keys_of`, and the check at :416) see two distinct keys;
  - a check verifies that every `try-it` item's `block` names an existing `#panel` block in the same entry, and that the reverse holds too.
- **Starter:** its cell is part of the panel and gets no block key of its own.
- **Disappearing keys:** every key that disappears (a starter's former block key, converted "Try it yourself" cells) is mapped in `site/ids/python-concepts-retired.yaml` (`ids.py` retirement ledger), not just dropped by `--update-ledger`.
- **Revision stability (D5):** every existing item's check revision is unchanged across the 2.2.0 → 3.0.0 step, so earlier passes still count. A test compares all revisions against the merge base.

## Phases

### Phase A — the Try-it in notebooks, `cases.yaml` and the checks (Opus subagent)

1. **Notebook form** (D4):
   - **`lesson.ipynb`:** a markdown cell tagged `try-it` that begins `#### Try it: <title>` and holds the statement and worked sample, followed by exactly one starter code cell. A starter:
     - carries no outputs and no `execution_count`;
     - never feeds a later cell's probe prelude and never takes one (the enumerator identifies starters, so no new tag is needed);
     - is excluded from `exec-lessons`, so it cannot rebind later demos' names.
   - **`lesson-solutions.ipynb`:** per Try-it, a markdown cell `#### Try it: <title>` with metadata `tryit: <id>`, followed by the solution code cell.
   - **Turtle Try-its:** the solution program lives in `assets/solutions_tryit_<id>.py`. The solution cell installs the stub and calls `run_path` on it, the same way `solutions.ipynb` does.
2. **The Try-it enumerator** (`tools/cases.py` or a new `tools/tryits.py`): one function returns each unit's Try-its (id, title, statement cell, starter cell, solution cell, asset, `cases.yaml` entry). It requires a **one-to-one match** among tagged statements, starters, solutions and `try-its:` entries in every unit, complete or not. Missing, duplicate and orphan ids fail.
   It is consumed by:
   - `cases-check`;
   - `teaching-check`;
   - the notebook checks;
   - the exporter (`lesson.py`, `bundle.py`);
   - the answer model (`answer_model.case_exports` / `_case_findings`, which today walk only `entry_items(..., "unit")`).
3. **`cases.yaml` `try-its:`:** entries keyed by Try-it id. Each has `concept:` (one id) and either:
   - a case form: given-values, expression, or stdin; or
   - for D4's single-check concepts only (`print`, `string-literal`, `run-program`, `comment`, `naming`), `check:` set to `expected-output` or `self-check` (the schema's names), with no cases.

   **Check contract.** A case-backed Try-it exports `check.kind: cases` with its 10 hashed cases; its underlying `expected-output` confirmation is computed the way cases-001 does it for exercises, without exposing reference asserts. A single-check Try-it goes through the existing classifier unchanged. A stdin Try-it is verified only through its 10 stdin cases; `answers.py:344–350`'s rejection of stdin programs as expected-output checks stays, and a stdin Try-it never takes that path.
4. **CI rules** (in `cases-check` and `teaching-check`):
   - **D3 rules 1–8** for every case-able Try-it.
   - **Placement.** A Try-it sits after its concept's `teaches:` marker and before whichever comes first: the next marker, or the end of the marker's `## Lesson N` band.
   - **Ordered closure** (`tools/teaching.py`, after the marker indices):
     - The Try-it's **actual task source** (the starter, the solution, and for turtle Try-its the `solutions_tryit_<id>.py` asset) may use only the unit's `requires:`, earlier units' concepts, and concepts whose marker precedes the Try-it cell.
     - `MANUAL_ONLY` ids are exempt from automation. Unit 1's Lesson-1 exception covers `run-program`, `print` and `comment` (D4).
     - **stdin is exact** (D4): a Try-it's declared `concept:` is `input` **if and only if** it uses the stdin form. A Try-it of any other concept never reads `input()` anywhere in its task source.
   - **No teaching credit.** Try-it cells never earn it, so the detection cross-check skips them.
   - **Starter runs clean** (D4). Every starter except an `error-demo` one passes `ast.parse`, `no-exec` starters included. Every starter not tagged `no-exec` or `error-demo` also runs clean on its own: a case-backed starter with case 1's givens, a single-check starter as it stands. Fixtures with a broken starter and with an unparsable `no-exec` starter must fail this check.
   - **No solution in the starter.**
     - A case-backed starter, run through the case machinery, fails at least one case.
     - An `expected-output` starter's output differs from its solution's.
     - A `self-check` starter holds only comments and the lines its statement gives, none of the solution's other lines.
     - A fixture for each form must fail.
   - **Staged completeness.** In a unit whose `cases.yaml` sets `try-its-complete: true`, every introduced concept has its Try-it. This plan sets it for unit 3 only. The units in tryit-002… set it as they land, and the last plan adds the book-wide rule.
5. **`lesson-solutions.ipynb` policy** (`tools/notebooks.py`, stated explicitly, not inherited by name):
   - **Assert floor.** Each case-backed Try-it solution has at least one top-level assert. `self-check` Try-its have none.
   - **Execution.** `exec-solutions` runs it, dropping cells tagged `stdin-case` as well as `no-exec`.
   - **`stdin-case` exemption.** A solution cell tagged `stdin-case` may read `input()`, but only when `cases.yaml` declares the stdin form for that Try-it. The case machinery verifies it on all 10 cases.
   - **Structure.** Its `#### Try it:` headings mirror the lesson's, in order, with matching `tryit:` ids.
   - **Assets.** `_assets_reference_findings` (`notebooks.py:574`) includes it in its notebook list.
   - **Hygiene.** It is covered as a solution notebook. `lesson.ipynb` starter hygiene is covered by A.1 and A.4.
6. **Leak guards.** Every guard that knows only `solutions.ipynb` or `solutions_ex*` now also covers `lesson-solutions.ipynb` and `assets/solutions_tryit_*.py`:
   - `answers.solution_code_cells` and `solution_markdown_paragraphs`;
   - `answers.solution_asset_files` (the hidden-code corpus), plus `case_solution` and `_printed_in_answer` (their `solutions_ex` patterns);
   - `bundle._shippable_source` (today `startswith("solutions")` misses `lesson-solutions`);
   - the shared source-exclusion predicate used by both `publish.allowed_source` (`publish.py:175–197`) and `probe.py:234–238`. It names both files explicitly, and a `solutions_tryit_*` asset is never admitted.
   - `source_policy.py`;
   - `concept_scan.entry_notebooks`;
   - `answer_model`'s released-answer filter.

   Each guard gets **one test for notebook text and one for asset text**; each test injects its text and expects failure.
7. **Tests:** a fixture for each rule:
   - the enumerator's one-to-one match;
   - placement, closure, the Lesson-1 exception, and exact stdin;
   - staged completeness;
   - the starter rules (no outputs, kept out of preludes, runs clean, no solution: one fixture per check form);
   - the `stdin-case` exemption, the turtle asset, and the structure mirror;
   - each leak guard.

### Phase B — export and schema 3.0.0 (Opus subagent, after A)

1. **`tools/export/lesson.py`.** Before routing, as the global constraint requires, a `try-it` cell and its starter become:
   - one **`tryit-panel`** block (`#panel` key) holding the statement and starter;
   - one `Item(mode="try-it", kind="try-it", notebook="lesson")` with the item key.

   Both are returned in a new `Lesson.tryits` field. Probe preludes skip Try-it starters.
2. **`tools/export/bundle.py`:**
   - Try-it items come after the entry's exercises in `items`. Their labels start with "Try it: ", so they cannot collide with exercise labels. `itemAnchors` is computed once over the full list, so check routes and page anchors agree;
   - exports each Try-it through `export_item`, adding the field `block` (the panel key) and its `cases`/`given`;
   - the keys join the duplicate-key and ledger checks;
   - new keys go into `site/ids/python-concepts.json`, and retirements into the retired ledger.
3. **`items.py`.** A Try-it's `concepts` are its declared `concept:` plus whatever detection finds (D4). Try-its never enter `entry_content`, so `classify.apply_proposals` is untouched.
4. **`answers.py` and `answer_model.py`:**
   - a `lesson-solutions.ipynb` loader keyed by `tryit:` id;
   - `case_entry` reads `try-its:` through the enumerator;
   - `is_released` gives `none`, so no answer is published;
   - `case_exports` and `_case_findings` cover Try-its;
   - `_valid_key` / `_tie_keys` accept `#panel`;
   - a test builds and runs the answer model over unit 3.
5. **Schema 3.0.0** (D6):
   - item `kind` gains `try-it`, and block `type` gains `tryit-panel` with its `md` and `code` conditionals;
   - a `try-it` item requires `block` and has `answer_visibility: none`;
   - it keeps `before: []` and a `number` (its order within the entry), because current consumers dereference both (`entry.ts:537,583`, `bundle.py:193,330`);
   - `$id`, the consts, and `SCHEMA_VERSION` in `tools/export/__init__.py`.
6. **Every consumer, named:**
   - `site/src/lib/bundle.ts`;
   - `types.ts` (`ItemKind`, `BlockType`) and `check-model.ts` (its duplicate `ItemKind`);
   - `checks.ts` (`shipsAnswer`, `itemRoutes`, `bundleFiles`);
   - `tools/export/check.py`;
   - `site/scripts/offline-manifest.ts`;
   - the runner harness version literal;
   - `tools/aio/site_export.py`'s import;
   - fixtures and version literals.
7. **Tests:**
   - schema and producer tests;
   - key association and retirement;
   - the revision-stability test against the merge base;
   - the bundle comparison: only units 1, 3 and 6 change, plus the schema version.

### Phase C — the site (Opus subagent, after B)

1. **Reading view** (`entry.ts` `renderBlock`, `sections.ts`):
   - a `tryit-panel` renders as a D7 Try-it panel (its own colour token, labelled "Try it") inside its concept card, with an anchor id;
   - inside the panel sits a `section.practice-item` (the `PracticeItem` view model: the Given panel, the editor, Run, Check and the result rows);
   - the lesson page imports `practice.ts` beside `lesson-run.ts` and `toc.ts`.
2. **Practice page and counts.** `practiceView`, `practicePaths`, `readingView.practiceCount` and the map's exercise counts exclude `try-it` items. `checks.ts` keeps their check route and files.
3. **Mastery:**
   - `projectedItem.core` is false for `try-it`, and the unit done rule ignores Try-its;
   - `unitItems` and the strip include them, under their concepts;
   - book-map mastery includes them, and the map's attribution links each Try-it by its reading-view anchor (D5);
   - the TOC lists each Try-it with its best score (D8).
4. **Slides** (`slides.ts`). A `tryit-panel` gets its own slide kind, holding the statement only (no editor), always on a fresh slide.
5. **Tests:**
   - **vitest:** the panel view model, the exclusions, mastery and map links, and slides.
   - **e2e, unit-3 Try-it:**
     - it runs and checks inline in the reading view: 10/10 for a correct answer, lower for a hard-coded one;
     - the strip moves;
     - the map link resolves to the panel;
     - the practice page does not list it.
   - **e2e, unit-1 stdin Try-it:** 10/10 with a correct `input()` program.
   - **e2e, unit-6 turtle Try-it:** 10/10 with a correct drawing, and lower with a wrong side.
   - **browser/export parity** for all three forms;
   - **axe** on a lesson with a Try-it, in both themes, plus a phone-width check.

### Phase D — editions (Opus subagent, after B)

- **Rendering.** In `tools/publish.py` `render_chapter`, a `try-it` cell and its starter are consumed before `route_code` and emitted as `panel('tryitbox', …)`, styled in `publish_theme/panels.lua` and `theme.tex`.
- **Teacher vs Student Edition.** The Teacher Edition appends the solution from `lesson-solutions.ipynb` (`render_solution_code`); a turtle solution shows its asset source. The Student Edition shows the statement and starter only. Cases are site-only.
- **Inventory and audit.** The publication inventory records the cells, and the publish audit passes.
- **Re-baseline.** The python-concepts publication baseline is re-baselined for the units whose output changes, after verifying that the diff is only the Try-it boxes (and unit 6's removed "Try it yourself" section).

### Phase E — pilot content (Opus: statements, starters, case sets; a separate Opus session: solutions; teacher notes inline)

1. **Unit 3: all four introduced concepts.** In marker order these are `if-statement` (marker cell 7), `elif-else` (16), `logical-ops` (27) and `conditional-nesting` (65).
   - one case-backed Try-it each, placed by the rule after its marker;
   - each a short task (one to eight lines) that duplicates or varies an existing exercise;
   - given-values form with 10 cases;
   - `try-its-complete: true`.
2. **Unit 1: the `input` Try-it.**
   - **Form:** stdin; the starter is `no-exec` and reads `input()`, and the solution cell is tagged `stdin-case`; 10 stdin cases.
   - **Placement:** after the `input` marker (cell 68), before `string-concat` (cell 78).
   - **Closure limit (state it in the brief):** the starter and solution may use only `print`, string literals, variables, comments and `input`. No `+` on strings, no f-strings (taught later in the unit), and no `int()` (unit 2). For example: read a name, then print it on its own line after a fixed greeting line.
3. **Unit 6: one turtle Try-it.**
   - **What it replaces:** the Lesson-1 "Try it yourself" (`u06l1try1`–`3`) sits under the `turtle-drawing` marker (`u06l008`, `penup`/`pendown`). It is rewritten as a D4 Try-it for `turtle-drawing` whose task uses `penup`/`pendown`: given `side` and `gap`, move forward `gap` with the pen up, then draw a square of side `side`.
   - **Form:** given-values, observing `turtle_segments()`. The starter is `no-exec` (the unit-6 convention), and the solution is `assets/solutions_tryit_<id>.py` via the stub.
   - **Removed:** the Notice cell `u06l1try3` and `assets/l1_square_input.py`.
   - **Ledger:** `u06l1try1`–`3` keys get retired-ledger mappings.
   - **The page:** the `### Try it yourself` card disappears from that lesson band; the TOC and structure report change accordingly, and the report records it.
   - **Out of this plan:** the other two unit-6 "Try it yourself" sections are converted in unit 6's Try-it plan.
4. **Coverage and teaching.**
   - Each pilot's `cases.yaml` entry passes D3's rules (coverage complete), and the placement and closure checks pass.
   - `teacher-notes.md` pacing gains the Try-it minutes for units 1, 3 and 6, written by the active session inline. Unit 6's note that cites `assets/l1_square_input.py` (line 73) is rewritten.

### Phase F — verification (named)

1. **Tooling:**
   - Phase A and B tests, and the leak-guard tests (notebook and asset);
   - `cases-check`, `teaching-check` (placement, closure, exact stdin), the notebook checks including `lesson-solutions.ipynb`, and site-check;
   - the revision-stability test;
   - the bundle comparison: only units 1, 3 and 6 gain Try-its, plus the schema version.
2. **Site:** vitest and e2e (Phase C.5, all three forms and parity).
3. **Editions:** the Student and Teacher Editions of units 1, 3 and 6 build with the boxes; the publish audit passes; the baseline is re-baselined as Phase D states.
4. **Content gate:**
   - **blind solving:** both reviewers solve all 6 pilot Try-its from their statements and run them against the cases;
   - **boundary coverage** of each case set;
   - **fairness:** no case lies outside a stated domain.
5. **CI, merge and deploy:** `TMPDIR=/dev/shm bash scripts/ci-local.sh` green; `pre-merge-guard.sh --pr` OK; then redeploy learn.futurespark.cc (standing authorisation).
6. **The report records:**
   - the pilots and the per-Try-it coverage;
   - the placement and closure results;
   - the revision-stability result;
   - the bundle comparison and re-baseline;
   - the retired keys;
   - a screenshot-free description of the reading-view behaviour.

## Out of scope

- Try-its for units 2 and 4–13, apart from the unit-6 pilot (tryit-002…).
- The book-wide completeness rule (the last tryit plan).

This plan ships content, so Phase F is its named verification phase.

## Plan Review

### Round 1 — [codex] gpt-6.2-sol (2026-12-07)
- **Verdict**: REJECT.
1. `[FIXED]` MUST: the case checks and the answer model see only exercises. → A shared Try-it enumerator with a one-to-one match, consumed by every check, the exporter and the answer model (A.2, B.4).
2. `[FIXED]` MUST: the check-kind contract was incomplete (`check-self` vs `self-check`, the stdin path). → The A.3 check contract, using the schema's names.
3. `[FIXED]` MUST: turtle solution assets could leak. → `assets/solutions_tryit_<id>.py` in the hidden corpus and the shared exclusion predicate (publish and probe), with notebook and asset tests (A.1, A.6).
4. `[FIXED]` MUST: closure missed the asset, and stdin was not exact. → The closure scans the actual task source; stdin is used if and only if the declared concept is `input` (A.4).
5. `[FIXED]` MUST: key identity and retirement were underspecified. → The "Keys and identity" section.
6. `[FIXED]` MUST: the D5 map links were missing. → C.3 and its e2e.
7. `[FIXED]` MUST: the verification missed the pilot forms, revision stability and blind solving. → C.5, the revision test, and F.4.
8. `[FIXED]` SHOULD: the consumer inventory, and `before: []`. → B.5–B.6.

### Round 1 — [opus] Opus 5.5 (2026-12-07)
- **Verdict**: REJECT.
1. `[FIXED]` MUST: keys collided, and the answer model was not covered. → Distinct keys plus `#panel`, `_valid_key`, `case_exports`, and an answer-model test (Keys, B.4).
2. `[FIXED]` MUST: the turtle asset could leak. → A named asset in the corpus and the guards (A.1, A.6).
3. `[FIXED]` MUST: nothing checked that the lesson holds no solution. → Starter hygiene, and the starter must fail a case (A.1, A.4).
4. `[FIXED]` SHOULD: probe preludes and starters. → Starters are `standalone`, excluded from preludes and `exec-lessons` (A.1, B.1).
5. `[FIXED]` SHOULD: the unit-6 concept mismatch and loose ends. → A `penup`/`pendown` task, the Notice cell and asset removed, retired mappings, and the card change recorded (E.3).
6. `[FIXED]` SHOULD: the unit-1 closure limit. → Stated in E.2.
7. `[FIXED]` SHOULD: blind solving, and the named readers. → F.4 and B.6.
8. `[FIXED]` SHOULD: C.2 was ambiguous for the map. → Global constraints and C.3.
9. `[FIXED]` NIT: the old route could catch new starters. → The "consumption comes first" constraint, with tests.
10. `[FIXED]` NIT: who writes the teacher notes. → The active session, inline (constraints and E.4).

### Round 2 — [opus] Opus 5.5 (2026-12-07)
- **Verdict**: APPROVE WITH NITS. All 10 of its round-1 findings are CLOSED.
11. `[FIXED]` SHOULD: dropping starters from `exec-lessons` lost D4's "starters run clean". → An A.4 rule with a broken-starter fixture.
12. `[FIXED]` NIT: item order and anchors were unspecified. → Try-its come after the exercises, their labels start with "Try it: ", and anchors are computed once (B.2).
13. `[FIXED]` NIT: unit 6's teacher note cites the removed asset. → Rewritten in E.4.
14. `[FIXED]` NIT: the undefined `standalone` tag. → Dropped; the enumerator identifies starters (A.1).

### Round 2 — [codex] gpt-6.2-sol (2026-12-07)
- **Verdict**: REJECT. Findings 1–3 and 5–8 are CLOSED.
4. `[FIXED]` MUST, still open: the stdin rule used "or", so an `input` Try-it could read `input()` while declaring given-values cases. → Split in A.4: the concept is `input` if and only if the form is stdin, and no other Try-it reads `input()`.
9. `[FIXED]` MUST (new): the starter checks needed cases, which single-check Try-its lack. → In A.4, a single-check starter runs as it stands, and a "no solution" rule is defined for each check form, each with a fixture.

### Round 3 — [codex] gpt-6.2-sol (2026-12-07)
- **Verdict**: APPROVE. Findings 4 and 9 are CLOSED; no new defects.

### Round 3 — [opus] Opus 5.5 (2026-12-07)
- **Verdict**: APPROVE WITH NITS. Findings 11–14 are CLOSED.
15. `[FIXED]` NIT: `no-exec` starters (the stdin and turtle pilots) escaped the parse check. → Every starter except `error-demo` passes `ast.parse`, with an unparsable-`no-exec` fixture (A.4).

**Consensus:** [codex] APPROVE and [opus] APPROVE WITH NITS (round 3), no open blockers. The plan gate is closed.

## Content Review

### Review 1 — [codex] gpt-6.1-terra (2026-12-07)
- **Verdict**: APPROVE.
- **Blind solve:** 6/6 agree with the references on all 10 cases.
- No open findings. (The prompt lost the literal `teaches:` word to shell quoting; placement was still checked, and [opus] covered markers in full.)

### Review 1 — [opus] Opus 5.5 (2026-12-07)
- **Verdict**: APPROVE WITH NITS.
- **Blind solve:** 6/6 agree, 10/10 cases each; wrong variants score lower.
- **Leak injection** into the real bundle is caught three ways. The new tests pass (113 pytest, 16 vitest).
1. `[FIXED]` u03t01 copied the lesson demo `u03l008` word for word. → Rewritten as Sunscreen Reminder, with new cases. `0cf8719b`.
2. `[FIXED]` u03t01's solution used a sentinel variable to assert. → The natural single-`if` answer, asserting the stated range. `02b008c4`.
3. `[FIXED]` Unit-1 teacher notes used "try-it" for two things. → The old cells are now "Try it yourself". `be0a3f5d`.
4. `[FIXED]` Orphan Try-it material passed the export in a book whose unit has no lesson. → `items.tryit_items` runs the enumerator whenever any Try-it material exists, with tests (structure-check already caught it). `bd702b8e`.

### Review 2 — [opus] Opus 5.5 (2026-12-07)
- **Verdict**: APPROVE. Blind solve of the new u03t01 agrees on 10/10 cases. Findings 1–4 are CLOSED; no new findings. The four Try-it test files pass (125).

### Review 2 — [codex] gpt-6.1-terra (2026-12-07)
- **Verdict**: REJECT. Blind solve of the new u03t01 agrees.
1. `[FIXED]` `has_tryits` ignored `cases.yaml` `try-its:`, so an orphan case entry in a unit with a lesson but no other Try-it material bypassed export validation (a regression from `bd702b8e`). → A non-empty `try-its:` counts as Try-it material, with the regression test `test_an_orphan_cases_entry_fails_the_export` (it fails without the fix). `dec08a4d`.

### Review 3 — [codex] gpt-6.1-terra (2026-12-07)
- **Verdict**: APPROVE. Finding 1 is CLOSED.

**Consensus:** [opus] APPROVE (round 2) and [codex] APPROVE (round 3). The content gate is closed.

**Note on the Codex stalls in this plan's gates:** `codex exec` run in the background waited on stdin ("Reading additional input from stdin…"), which was the cause of the earlier timeouts. Runs with `< /dev/null` complete normally.

### Review 4 — fixes from the combined M0 CI (2026-12-09)

The combined M0 integration run (all queued branches, `integration/m0-stack`) passed steps 1–5 and failed in step 6.
Three faults belonged to this plan:
- `site/test/dist.test.ts` and `site/e2e/pager.spec.ts` looked for Try-its on the practice page;
- the concept strip did not move after a Try-it's Check in the reading view (it re-read the store only on load and after an import), which `site/e2e/tryit.spec.ts` asserts (design 015 D8).

Fixes:
- the strip now also refreshes on `CHECK_EVENT` and `CHECKLIST_EVENT` (`site/src/scripts/concept-strip.ts`);
- the dist test checks each Try-it on its reading view, and its hashes stay off the practice page;
- `allItems` (e2e) leaves out Try-its unless asked.

Verification: `tryit.spec.ts` and `pager.spec.ts` pass, 47/47, and `dist.test.ts` passes, 30/30.

- **[codex] gpt-6.1-terra — APPROVE WITH NITS.** `[FIXED]` `sections.spec.ts` and the generic `allItems` picks could select a Try-it → `allItems` leaves Try-its out unless `tryits` is set.
- **[opus] Opus 5.5 — APPROVE WITH NITS.**
  - `[FIXED]` `allItems` page for Try-its (as above).
  - `[FIXED]` "practice page exists" counted Try-its → it counts non-Try-it items.
  - `[FIXED]` the Try-it hash scan now also covers the practice page.
  - `[WONTFIX]` skipping the refresh on an unsaved Check: the extra read is harmless and equals the stored state.
  - `[WONTFIX]` moving the listeners into `bindIsland` for unit coverage: e2e covers them, and `toc.ts` uses the same pattern.

## Post-Execution Report

**Status:** all phases implemented on `feature/tryit-001` (stacked on cases-005).
**Gates:** the content gate is closed (Reviews 1–4 below the plan review). The CI result is in Verification.

### What changed
- **Phase A** (`4fdae3ae`, `78083b3c`, `9ab8b6db`):
  - `tools/tryits.py` is the single Try-it enumerator, with a one-to-one match among statements, starters, solutions, assets and `cases.yaml` entries.
  - `cases.yaml` `try-its:` and the check contract.
  - **CI rules:**
    - cases-check: D3 rules 1–8, the starter rules, and `try-its-complete`;
    - teaching-check: placement, ordered closure over the task source, exact stdin, and no teaching credit for Try-it cells.
  - **`lesson-solutions.ipynb` policy:** structure-check and exec-solutions (`stdin-case` cells are dropped).
  - **Leak guards:** a shared `publish.is_hidden_solution_file`, plus the answer and source guards, each tested with notebook text and with asset text.
  - **Tests:** 84 new (`tests/test_tryits.py`, `tests/test_tryit_leak_guards.py`).
- **Phase B** (`35107516`, `4c6f1e37`, `96425fef`, `75ce758a`):
  - **Export:** the `tryit-panel` block (`#panel` key) and the `try-it` item, consumed before `route_code`; probe preludes skip starters.
  - **Bundle:** items after the exercises, labelled "Try it: …"; the item↔panel association is checked both ways; keys go into the ledger.
  - **Answer model:** a `tryit panel` tie, `#panel` keys, and `case_exports` over Try-its.
  - **Schema 3.0.0** and every consumer; the site-check cache version is 5.
  - **Tests:** 19 in `tests/test_tryit_export.py`; vitest `tryit-schema` and the revision 2.2.0→3.0.0 step.
- **Phase C** (`f9fd9b68`, `6cd87958`, `a66b8290`):
  - **Reading view:** the Try-it panel inside its concept card, with an inline practice item (Given panel, editor, Run, Check). `practice.ts` loads on lesson pages, with no inline script.
  - **Mastery:** Try-its are never core; the strip, the map (with links to the Try-it anchors) and the TOC (best %) include them.
  - **Slides:** a `try-it` slide kind (statement only, always a fresh slide).
  - **Tests:** vitest `tryit-site` (12); e2e `site/e2e/tryit.spec.ts` (9).
- **Phase D** (`ea6ba711`, `dbb7ef86`):
  - **Rendering:** `tryitbox` in all editions; the Teacher Edition adds a `tryitsolution` box (a turtle Try-it shows its asset source).
  - **Audit:** `tryit_findings`, plus a leak guard for Try-it solutions in student editions.
  - `publication.yaml` `turtle_tryits` for unit 6 goes from 3 to 2.
  - **Tests:** 10 in `tests/test_publication_tryit.py`; a fixture PDF renders cleanly.
- **Phase E** (`9065273b` statements, starters and case sets; `4cd79470` solutions from a separate session; `d200d218` teacher notes inline):

  | Id | Unit | Concept | Title | Form |
  |---|---|---|---|---|
  | `u03t01` | 3 | `if-statement` | Sunscreen Reminder | given-values |
  | `u03t02` | 3 | `elif-else` | Ticket Type | given-values |
  | `u03t03` | 3 | `logical-ops` | Ride Check | given-values |
  | `u03t04` | 3 | `conditional-nesting` | Library Checkout | given-values |
  | `u01t01` | 1 | `input` | Welcome Reply | stdin |
  | `u06t01` | 6 | `turtle-drawing` | Gap, Then Square | turtle, `turtle_segments()` |

  - **Unit 3** sets `try-its-complete: true`.
  - **Unit 6:** Lesson 1's "Try it yourself" (`u06l1try1`–`3`) and `assets/l1_square_input.py` are removed; the three keys are retired in `site/ids/python-concepts-retired.yaml`.
- **Re-baseline** (`5761574e`): 11 python-concepts publication digests for units 1, 3 and 6 plus the inventories.
  - A branch-vs-base diff shows only the Try-it boxes, the Teacher Edition solutions, the Try-it inventory records, and unit 6's removed section.
  - The allowed-diff entries are left differing.
- **Content review round 1 fixes:**
  - `0cf8719b`: u03t01 is rewritten as **Sunscreen Reminder** (`uv_index` 0–11, threshold 6), so it no longer repeats the lesson demo.
  - `02b008c4`: its solution comes from a separate session, with no sentinel.
  - `be0a3f5d`: unit-1 teacher-note naming.
  - `bd702b8e` and `dec08a4d`: orphan Try-it material (including a `cases.yaml` entry) now refuses the export in any book.
  - The publication digests for unit 3 (and the unit-1 Teacher Edition) are re-baselined after a diff showed only these changes.

### Verification
- **Checks:** cases-check, teaching-check (placement, closure, exact stdin), structure-check, hygiene-check, exec-solutions and site-check all PASS on the real book (391/391 items classified).
- **Coverage:** every pilot case set passes D3 rules 1–8: 10 distinct cases, full coverage, givens read, results not all identical. Every starter fails at least one case.
- **Bundle comparison (B.7):** all six site books, base `57ab04cc` against Phase B, differ only in `schema_version`. aio-dl's B2-024 also shows two wall-clock timing outputs, which vary from run to run.
- **Revision stability:** 0 of 1300 item revisions changed, base against HEAD.
- **Site:** tsc is clean; vitest 521 passed. e2e `tryit.spec.ts` passes 9/9 on the real pilots:
  - unit 3: 10/10 for the reference and lower for a hard-coded answer; the strip and the TOC best move; the map link resolves; the practice page omits the Try-it;
  - unit 1 stdin: 10/10; unit 6 turtle: 10/10, and lower with a wrong side;
  - axe passes in both themes, with no horizontal scroll at 360 px.
- **Editions:** `test_publication_tryit.py` 10/10; `test_publication_regression.py` 17/17 after the re-baseline.
- **Full CI:** run once, combined, on `integration/m0-stack` (all queued M0 branches on `main`; the author's decision of 2026-12-09):
  - `ci-local.sh` steps 1–5 passed at `aabcc67e`.
  - Step 6 failed on this plan's Try-it faults; they were fixed (Content Review, Review 4).
  - Steps 6–7 were re-run in full at `d58a3b46` and passed: site vitest 625/625, runner 33/33, Playwright e2e, PWA and solver e2e, and the pre-merge guard.
  - The author chose to re-run steps 6–7 only, since the fixes touch nothing steps 1–5 read.

### Reading-view behaviour
- **Placement:** a Try-it appears as a teal-accented "Try it" panel inside the concept card it follows. Its heading is "Try it: <title>", followed by the statement and the inline exercise.
- **Checking:** the student edits the starter in the Given-aware editor. Run shows the output for the given values, and Check runs all 10 cases and shows a percentage and per-case rows. A failed case after case 1 shows its inputs and the student's output, never the expected value.
- **Progress:** the score feeds that concept's strip under the unit title and the book map, which links back to the panel. The left TOC lists the Try-it with "best N%". It is not on the practice page and never counts toward the unit's done rule.

### Deviations from the plan (accepted)
1. **A.4 assert floor:** a `stdin-case` solution cell is exempt. It is never run in the notebook, and its 10 stdin cases verify it.
2. **A.4 closure for turtle Try-its:** scans the starter plus `assets/solutions_tryit_<id>.py`, not the stub-installing harness cell.
3. **A.4 single-check `check:`:** must match D4's mapping (`print` and `string-literal` take `expected-output`; `run-program`, `comment` and `naming` take `self-check`).
4. **A.5 hygiene:** `lesson-solutions.ipynb` is covered by the solution policy under structure-check and exec-solutions. The repo's `solutions.ipynb` files keep outputs, so no outputs rule applies to them.
5. **B.2 check object:** the bundle has no `check.kind: cases`. A case-backed Try-it's `cases` are its check; its `check` is the export-time guard, `expected-output` or `self-check`, never `asserts`.
6. **B, fail-closed export:** Try-its in a book without the `test_cases` flag fail the export. They are listed in `report["tryits"]`, outside the classification counts.
7. **B.6 version literals:** `runner/` and `offline-manifest.ts` hold no bundle-version literal, so neither needed a change.
8. **C.1 placement:** the practice section is placed by the Astro page at a placeholder, reusing `PracticeItem.astro`. Its anchor is on the practice section inside the panel.
9. **D, panel contents:** the starter is a plain code frame inside the box (a nested `starter` panel would break the student-print equivalence count). The statement prints as plain Markdown. No turtle figure prints.
