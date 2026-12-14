# Plan acsl-cases-005 — ACSL checkpoints: program questions to cases, short answers attributed

**Goal:** finish design 015 for *Contest Python: ACSL*'s four checkpoints, the last ACSL entries on the old checks.
- Each checkpoint's one program question (checkpoint 01 `q8`, checkpoints 02–04 `q9`) becomes a `stdin-cases` item, as the units' program exercises did in acsl-cases-001/002: at least 10 stdin cases, scored passed/N.
- Each of the 31 checkpoint short answers gets an authored concept list, so it counts toward the concepts it tests.

**Author decision (AskUserQuestion, 2026-12-13): "Convert to cases"** — the checkpoints work like the units; python-concepts' checkpoints, which kept their checks, are not a precedent this book follows.
Plan acsl-cases-001 deferred this ("`acsl-cases-005` decides the checkpoints").

**Spec:** design 015 (v7.3), plans acsl-cases-001 and 002 (the author's 2026-12-08 decisions, the ten-case minimum of 2026-12-12, the fixture case rules), AGENTS.md ("checkpoints stay strict": no borrowed tools; a checkpoint is assessment, never practice).

## Survey (on `main` at `f965d3cf`)

| Checkpoint | Program question | Cases | Short answers |
|---|---|---|---|
| 01 contest-1-practice | `q8` | 10 | 7 (none attributed) |
| 02 contest-2-practice | `q9` | 10 | 8 (none attributed) |
| 03 contest-3-practice | `q9` | 10 | 8 (none attributed) |
| 04 contest-4-practice | `q9` | 8 | 8 (none attributed) |

- `q8` of checkpoint 01 carries an authored `concepts: [base-conversion, complete-search]`; the other three are attributed by the solver scan.
- The checkpoints' `introduces:` are empty and their `practices:` lists hold about 30 concepts each, so acsl-cases-001's unit default (a unit's `introduces:`, else its book-owned `practices:`) would credit every short answer with dozens of concepts. Checkpoint short answers therefore get **authored** lists (heading `metadata.concepts`), one per question, as 001 did for 54 unit items.
- The conversion mechanism is unit-only today: `tools.cases.program_solver` recognises only a unit's `assets/ex<N>.py`; `fixture-cases.yaml` lists units; fixture rule 9 says "a checkpoint keeps check-fixtures"; `answers.case_entry` returns nothing for a non-unit item; the answer model's converted-item set, check 8 and the timing tie walk units only; the dist leak helper and the e2e spec build `fixtures/ex<N>` and `units/<u>/assets/ex<N>.py` paths.

## Part 1: the mechanism for checkpoint program questions (tooling)

**Opt-in and rollout (no interim breakage).**
- `fixture-cases.yaml` gains an optional `checkpoints: [ids]` (checkpoint directory names). A missing key means `[]` and today's meaning, so the file as it stands (`complete: true`, units only) stays valid at every commit.
- Validity: each listed id is a checkpoint of the book, listed once, and **has a program question** (an `assets/q<N>.py` solver); otherwise FAIL.
- `complete: true` keeps requiring every unit; when the `checkpoints:` key is present it also requires every checkpoint **that has a program question** (a book whose checkpoints have none is never forced to list them).
- A new `converted_checkpoints(root, book)` reads the key; `converted_units` keeps its meaning.

**The program item** (`tools/cases.py`).
- `program_solver(item)` returns a unit exercise's `assets/ex<N>.py` or a checkpoint **question**'s `assets/q<N>.py` (the mode gate accepts `question` for a checkpoint; `answers.solver_stem`'s prefixes).
- `is_converted` asks the list that fits the item's entry kind; `_fixture_scope` says "question N" for a checkpoint.
- **`cases_findings` runs the fixture rules (1–6 and 8) on listed checkpoints** too (walking `checkpoint_dirs` with `entry_items(..., "checkpoint")`), not only rule 9; rule 7 (no `cases.yaml`) applies to a checkpoint as to a unit.
- **Rule 9:** a program question of a listed checkpoint must be `check-stdin-cases`; `check-stdin-cases` on an unlisted checkpoint or a short answer FAILs; `check-fixtures` on a listed checkpoint FAILs.
- **`write_fixture_outputs`** walks checkpoints too; the CLI accepts a checkpoint id for `fixture-outputs` and `cases-check` (`--unit checkpoint-…`, today refused for `fixture-outputs`), resolved through `checkpoint_dirs` (`unit_dirs` rejects a non-unit id); with a checkpoint selected, `cases_findings` runs that checkpoint's fixture rules **and** its rule 9 (`stdin_tag_findings` takes it; today checkpoints reach rule 9 only when no unit is selected). A pytest runs `cases-check --unit checkpoint-…` and sees the fixture rules run.

**Export and answer model** (`tools/export/`).
- `answers.case_entry` builds the fixture entry for a converted checkpoint question (its entry-kind and mode gates opened for `checkpoint`/`question`); `fixtures_check`'s refusal text names "a unit or checkpoint in fixture-cases.yaml".
- Answer model: **check 7** (`case_exports` / `_case_findings`: re-derive every case hash independently) walks converted checkpoints; check 8 (`converted_items`, `_stdin_cases_findings`, including the leak scan of `files/<checkpoint>/fixtures/q<N>/`) and the timing tie (`_tie_timings`) include them.

**Authored concepts: taught before assessed.**
- A new check (in `cases-check` for a `test_cases` book, and a pytest): every authored `metadata.concepts` id on a **checkpoint** item must be registered in the book **and introduced by a unit that comes before the checkpoint**, so a checkpoint never credits a concept it could not have taught. The order is `acsl/curriculum/season.yaml`'s: checkpoint N (contest N's practice) comes after contest N's last unit, so its concepts must be introduced by a unit of contests 0..N. Python-book (cross-book) ids cannot be authored: the registry validator already rejects them, and the plan says so.
- Checkpoint 01 `q8`'s existing authored `complete-search` passes it (taught in unit 00).
- The unit short-answer default is unchanged (units only); a checkpoint short answer without an authored list stays unattributed.

**Site:** no site code assumes a case item is a unit item (projection, scoring, `data-cases` and the checkpoint event kind are per item; `mastery-score.ts`'s `CHECK_KINDS` includes `checkpoint`), which the tests below prove.

**Comments and docstrings** that say "every checkpoint keeps the judge contract" follow the new rule: `tools/cases.py` (module docstring, `program_solver`, `is_converted`), the `fixture-cases.yaml` header, `answers.py`'s refusal text.

**Tests.**
- pytest:
  - the `checkpoints:` key: validity (unknown id, twice, a checkpoint without a program question), the missing key meaning `[]`, `complete: true` with and without the key;
  - a converted checkpoint question: exports `stdin-cases` with its cases and no fixture file; `cases-check` FAILs a broken checkpoint fixture (a rule-5 sample mismatch, and fewer than 10 pairs); the answer model's check 7 FAILs a tampered checkpoint case hash and check 8 a shipped checkpoint fixture file;
  - `fixture-outputs` on a checkpoint writes a missing `q<N>` `.out`;
  - rule 9 both ways on a checkpoint;
  - the taught-before check: an authored checkpoint concept introduced only after the checkpoint FAILs;
  - the synthetic stdin test book's checkpoint question grows to at least 10 pairs; the existing tests that assert "checkpoints keep fixtures" (`tests/test_site_stdin_cases.py` around lines 503–516, 550, 641–662, 880) become "an unlisted checkpoint keeps fixtures; a listed one is stdin-cases";
  - the judge-equivalence corpus (`_mutations`) gains the "split a multi-token line into one token per line" mutation.
- vitest: `stdin-cases-leak.ts` uses the item's solver stem (`ex<N>` or `q<N>`); `dist.test.ts`'s `data-cases` test covers checkpoint pages.
- Playwright:
  - `acsl-cases.spec.ts` routes every solver read and fixture URL through one helper keyed on the entry kind (`units/<u>/assets/ex<N>.py` or `checkpoints/<c>/assets/q<N>.py`; `fixtures/ex<N>` or `fixtures/q<N>`), and separates the unit inventory (16 units, 68 items) from the checkpoint inventory (4 checkpoints, 4 items), landed with the content;
  - every reference solver, checkpoints included, scores N/N; the leak probe covers `fixtures/q<N>/`; a partial `checkpoint` event is recorded and scored (k/N, the jump-list glyph);
  - **the line rule:** `checks.spec.ts`'s ACSL `fixtures` line-exact test is retired (no ACSL item keeps `fixtures`) and **replaced** by a `stdin-cases` test on checkpoint 01 `q8` (its outputs have several tokens on a line): the correct output passes, and the same tokens printed one per line fail exactly the cases whose expected output has a multi-token line;
  - `checks.spec.ts`'s "a 10-case fixture check (timing)" loses its only qualifying item (the usaco fixture sets have at most 9 cases): it takes the largest usaco `fixtures` item instead (its title and the annotation name the case count), so the `fixtures` timing path stays measured; the usaco token-based `fixtures` test stays.
- No schema change: `stdin-cases` items already carry `cases` in any entry.

## Part 2: content

- **Checkpoint 04 `q9`:** two new inputs (cases 9 and 10), boundary-aware, original, within the statement's constraints; outputs written by `fixture-outputs`.
- **All four program questions:** listed under `checkpoints:`, retagged `check-stdin-cases`; `cases-check` rules 1–8 pass (an `unreachable.yaml` only where no allowed input reaches a line).
- **31 short answers:** an authored `metadata.concepts` list on each heading cell — the concepts the question actually tests (the code it traces, the representation it converts, the rule it applies), drawn from the book's registry (19 concepts) and taught before the checkpoint (the Part 1 check); `concepts: []` only where it tests none. The full table (checkpoint, question, concepts, one-line reason) is committed as `docs/plans/acsl-cases/companions/acsl-cases-005-attribution.md` and reviewed in the content gate.
- **Teacher notes:** each checkpoint's `teacher-notes.md` gets the release note (the program question has at least ten test cases on the website; earlier passes show as "passed an earlier version"; short answers now count toward the concepts they test).
- **Timing cache:** checkpoints 01–03's solvers and pairs do not change, so their entries stay byte-identical; only checkpoint 04's entry is re-measured (its two new pairs change the fingerprint). No whole-cache `--measure`: the entry is computed for that item alone and the rest of the file is kept byte for byte.

## Global constraints

- Expected outputs are computed by the reference solvers, never typed; a solver bug found is an erratum (an `ERRATA.md` entry).
- Statements do not change; checkpoints stay strict (no borrowed tools, no hints added).
- The independent check: a fresh Opus session writes blind solutions to the four program questions from their statements alone, run on every case; every disagreement is triaged.
- Nothing in units 00–15, other books, `python-concepts/` or design 015 changes.

## Phases

- **Phase A: Part 1 tooling and its tests**, committed and verified before content. The ACSL book is unchanged by it (no `checkpoints:` key yet), so its checks pass at this commit. The browser tests that need converted ACSL checkpoints land **in Phase B with the retags**, not here: the split-token line-rule test on checkpoint 01 `q8` (the legacy `checks.spec.ts` ACSL `fixtures` line-exact test stays until then and is retired in the same commit), the partial `checkpoint` event test, the checkpoint inventory, and the usaco move of the 10-case timing test.
- **Phase B: Part 2 content** (inputs, outputs, opt-in, tags, attribution table and metadata, teacher notes, timing entries).
- **Phase C: verification (the named verification phase).**
  - ACSL `cases-check` (no `FAIL:`), `judge-check`, `teaching-check`, `site-check` (the classification counts: answer 287, stdin-cases 72, fixtures 0), the slide audit and `build-pdf`.
  - The blind solutions agree with every `.out` of the four questions.
  - Revisions (merge base vs head): concepts are not check data (`revision.ts`), so **only the 4 program questions** change revision; every other ACSL item, the 31 short answers included, keeps its revision (shown by the Python revision implementation of acsl-cases-002).
  - Other books' bundles byte-identical once normalised (aio's three wall-clock timing lines excepted, as in 002).
  - The mastery projection: each attributed short answer appears under its concepts; a checkpoint's program question scores passes/N.
  - Browser budget: the blind solutions score N/N in the browser under the shipped budget.
  - The negative tests of Part 1 (a broken checkpoint fixture fails `cases-check`; a tampered checkpoint case hash fails the answer model; an authored concept taught after its checkpoint fails).
  - The content gate checks each of the 31 attributions against its question (the companion table) and the taught-before rule.
  - `scripts/ci-local.sh --all-books` solo.
- **Phase D: content gate, report, PR, `scripts/pre-merge-guard.sh --pr` (main's trusted guard), squash-merge, redeploy** (`build-release.sh pdfs-2026-12-10`, then `deploy-pages.sh runner` **and** `site`, then `e2e:live`).

## Notes for the release

Students' earlier passes on the four program questions show as "passed an earlier version" (design 015 D5); the short answers keep their revisions, so earlier correct answers still count, now toward their concepts.

## Out of scope

- ACSL Try-its (the `acsl-tryit-…` plans, next).
- Statement rewrites; new checkpoint questions.

## Plan Review

### Round 1 (e82f8ad5)

- [codex] gpt-6.2-sol: **REJECT** (1 Blocker, 3 Must Fix, 2 Should Fix), all folded in v2:
  1. `[FIXED]` Check 7 skipped checkpoints → `case_exports`/`_case_findings` walk them; a tampered-hash test.
  2. `[FIXED]` `fixture-outputs` and the full fixture rules did not reach checkpoints → both do, with the CLI and tests.
  3. `[FIXED]` Rollout → a missing `checkpoints:` key keeps today's meaning; `complete: true` needs the checkpoints only when the key is present.
  4. `[FIXED]` The 10-case fixture timing test lost its item → it takes the largest usaco `fixtures` item; the ACSL inventories split by entry kind through one path helper.
  5. `[FIXED]` The line rule → a `stdin-cases` split-token browser test on checkpoint 01 `q8`.
  6. `[FIXED]` Acceptance → the taught-before check, the scoped timing refresh, a partial `checkpoint` event test, `pre-merge-guard --pr`.
- [opus] Opus 5.5: **REJECT** (2 Blocker, 3 Must Fix, 3 Should Fix, 2 Nice to Have), all folded in v2:
  1. `[FIXED]` Fixture rules never ran on checkpoints (same as [codex] 2).
  2. `[FIXED]` `fixture-outputs` (same as [codex] 2).
  3. `[FIXED]` Check 7 (same as [codex] 1).
  4. `[FIXED]` Phase A would break ACSL → the missing-key rule; `complete: true` needs only checkpoints with a program question; a listed checkpoint without one fails.
  5. `[FIXED]` Attribution validation → the taught-before check on authored checkpoint concepts; cross-book ids stated as impossible.
  6. `[FIXED]` The retired test's replacement → the split-token `stdin-cases` test, and the split mutation in the equivalence corpus.
  7. `[FIXED]` e2e unit-path assumptions → one entry-kind path helper; unit and checkpoint inventories.
  8. `[FIXED]` Tests asserting "checkpoints keep fixtures" and stale docstrings → named.
  9. `[FIXED]` `program_solver`'s mode gate accepts `question`.
  10. `[FIXED]` Timing → only checkpoint 04's entry changes.
  - (11: the revision reasoning confirmed.)

### Round 2 (808b0cbd)

- [opus] Opus 5.5: **APPROVE WITH NITS**. All ten round-1 findings verified resolved against the code. Nits folded in v3:
  1. `[FIXED]` The taught-before order source is named: `season.yaml` (checkpoint N after contest N's last unit).
  2. `[FIXED]` The CLI checkpoint scope resolves through `checkpoint_dirs` and runs the fixture rules and rule 9 for the selected checkpoint, with a pytest.

- [codex] gpt-6.2-sol: **REJECT** (1 Must Fix); all six round-1 folds confirmed. Folded in v3:
  1. `[FIXED]` Phase A's browser tests needed Phase B content → the checkpoint-dependent browser tests (and the legacy test's retirement) land in Phase B with the retags.

### Round 3 (bdc20db6) — CONSENSUS

- [codex] gpt-6.2-sol: **APPROVE**. The round-2 finding is closed; no new blockers.
- [opus] Opus 5.5: APPROVE WITH NITS at round 2; v3 folds its two nits.

**Plan gate closed:** [codex] APPROVE, [opus] APPROVE WITH NITS; no open blockers.

## Content Review

### Review 1 (8ef38a12)

- [codex] gpt-6.1-terra: **REJECT** (1 Must Fix, 2 Should Fix). Blind-solved checkpoint 01 `q8` and 02 `q9`: 10/10 each. Checkpoint 04's new inputs within the constraints; all 31 attributions correct. Folded:
  1. `[FIXED]` A checkpoint `cases.yaml` escaped fixture rule 7 → every visited checkpoint of a judge book is checked, listed or not, scoped or book-wide; a test.
  2. `[FIXED]` `checkpoints: null` read as absent → key presence decides; null is an invalid list; a test.
  3. `[FIXED]` Taught-before ran only in judge books → it runs in every `test_cases` book; a non-judge test.
- [opus] Opus 5.5: **APPROVE WITH NITS**. Blind-solved checkpoint 03 and 04 `q9`: 10/10 each; all ten checkpoint 04 inputs validated by script; all 31 attributions correct and taught before. Nits folded:
  1. `[FIXED]` `--unit project-… fixture-outputs` is a usage error again (exit 2).
  2. `[FIXED]` The taught-before docstring names its scope (books with `test_cases`; usaco-bronze is not checked).
  3. `[FIXED]` "unit"/"exercise" messages → "unit or checkpoint"/"program item" (`classify.py`, `answer_model.py`, `FixtureSource`).
  4. `[FIXED]` Checkpoint 04 Q4 keeps `boolean-algebra` beside `logic-gates`; the reason (it asks for the SOP simplification explicitly) is in the companion table.
  5. `[FIXED]` `stdin_tag_findings` reads the opt-in lists once.


### Review 2 (79354226) — CONSENSUS

- [codex] gpt-6.1-terra: **APPROVE**. All three review-1 findings closed; no new blocking problem.
- [opus] Opus 5.5: APPROVE WITH NITS at review 1; its nits are folded (79354226).

**Content gate closed:** [codex] APPROVE, [opus] APPROVE WITH NITS; no `[OPEN]` items.

## Post-Execution Report

**Shipped: every ACSL checkpoint's program question is a design 015 case item, and every checkpoint short answer counts toward the concepts it tests.** With acsl-cases-002 this leaves no ACSL item on `fixtures` (site-check: answer 287, stdin-cases 72).

### Part 1: the mechanism (Phase A, `fac69d1b`; Content Review 1 folds, `79354226`)

- `fixture-cases.yaml` takes an optional `checkpoints:` list. The key's presence decides: absent means `[]`, null or a non-list is invalid. Each listed id must be a checkpoint of the book, listed once, with a program question (`assets/q<N>.py`). `complete: true` with the key requires every checkpoint that has a program question.
- `tools/cases.py`:
  - `program_solver` covers a checkpoint question (`q<N>.py`), and `converted_entries` and `is_converted` ask the list that fits the entry kind;
  - `cases_findings` runs fixture rules 1–6 and 8 on listed checkpoints and rule 7 (no `cases.yaml` in a judge book) on every checkpoint;
  - rule 9 is applied both ways to checkpoints;
  - `write_fixture_outputs` and the CLI's `fixture-outputs` / `cases-check --unit` accept a checkpoint id, and a project id is still a usage error.
- **Taught before assessed:** in every `test_cases` book, an authored `metadata.concepts` id on a checkpoint item must be registered and introduced by a unit before the checkpoint (coverage-map order).
- Export and the answer model: a converted checkpoint question exports `stdin-cases` with its cases and ships no fixture file. Check 7 re-derives its case hashes, and check 8 and the leak scan cover `fixtures/q<N>/`.
- Tests:
  - pytest: about 15 new checkpoint tests, `tests/test_site_stdin_cases.py` 126 passed. They include the split-token mutation in the judge-equivalence corpus.
  - vitest: the leak helper takes the item's solver stem.
  - Playwright `acsl-cases.spec.ts`:
    - inventory of 68 unit items and 4 checkpoint items;
    - N/N for every reference solver, checkpoints included;
    - leak URLs under `fixtures/q<N>/`;
    - a partial checkpoint Check (k/N, the jump-list glyph);
    - the line rule on checkpoint 02 (the same tokens split one per line fail exactly the multi-token cases).

    In `checks.spec.ts`, the ACSL `fixtures` line-exact test is retired, and the timing test takes the largest remaining `fixtures` item.

### Part 2: content (Phase B, `b9c5cdad`)

- Checkpoint 04 `q9` gains two original inputs (cases 9 and 10: a five-vertex graph with a 30-letter walk and a revisit, and the smallest two-vertex graph with one query). The reference solver wrote their outputs. Checkpoints 01–03 already had ten pairs.
- The four program questions are listed under `checkpoints:` and retagged `check-stdin-cases`, and `cases-check` passes book-wide. No `unreachable.yaml` was needed.
- The 31 short answers carry authored `metadata.concepts`, each matching its row of `companions/acsl-cases-005-attribution.md`. Every id is taught before its checkpoint.
- Each checkpoint's teacher notes get a **Website:** line.
- Only checkpoint 04's timing entry changed (`cpu_ms` 100, as before).

### Verification (Phase C)

- **`scripts/ci-local.sh --all-books`** on `79354226`:
  - Steps 1–5 were green: registry and lint; 3040 unit tests passed, 2 skipped; the routed aio suite (1873 passed); notebook execution; the curriculum checks including the fail-closed aio overlap scan; PDFs and editions.
  - Step 6 failed on one test, `e2e-pwa/offline.spec.ts`. It read the first `stdin-cases` item's solver as `units/<entry>/assets/ex<N>.py` with 10 cases, and that item is now checkpoint 01 `q8`. The spec now takes `checkpoints/<entry>/assets/q<N>.py` for a checkpoint and the item's own case count.
  - The only later change is that spec file, so steps 1–5 stand. **Steps 6 and 7 were re-run verbatim** (`scripts/ci-local.sh`'s own commands) on the fixed tree: vitest 691, runner 33, Playwright 287 passed, the offline site 25 (9 skipped), its hooks 10, the browser solver shards 5, and `pre-merge-guard` OK. The re-run is **green**.
- **Revisions** (merge base `f965d3cf` vs the head's bundles, computed by acsl-cases-002's independent Python implementation): of ACSL's 359 items, exactly the **4 checkpoint program questions** change revision. The other 355 keep theirs, the 31 newly attributed short answers included, because concepts are not check data.
- **Other books:** the python-projects, python-concepts and usaco-bronze bundles are byte-identical once `release.content_hash` is normalised. aio-ml and aio-dl differ only in four lesson outputs that print wall-clock timings (`0.0084 seconds`, `speedup ~31x`, `6.67 ms`, the `'seconds'` column), which differ between any two exports. ACSL's bundle drops from 97 to 21 files, because the 76 checkpoint fixture files no longer ship.
- **The mastery projection** (`site/dist/acsl/mastery.json`): each of the 31 short answers lists exactly its companion-table concepts (0 mismatches). Each program question carries `cases: 10` and scores passes/N.
- **Independent check:**
  - A separate Opus session wrote blind solutions to the four program questions from their statements alone. They agree with all 40 expected outputs, the 2 new ones included.
  - In the content gate, the two reviewers blind-solved the four questions again, two each, all 10/10.
- **Browser budget:** the four blind solutions were run through the practice page's Check on the built site under the shipped budget (`cpu_ms` 100, 1 s per case), and **4/4 scored 10/10**. A Check took 17.4–18.6 s, the per-case worker start as in 002.
- ACSL `cases-check`, `judge-check`, `teaching-check`, `site-check` (359/359 classified: answer 287, stdin-cases 72) and `build-pdf` pass.
- The Part 1 negative tests are among the pytest suite above: a broken checkpoint fixture, a tampered case hash, a shipped checkpoint fixture, a concept taught after its checkpoint, a checkpoint `cases.yaml` and `checkpoints: null`.

### Follow-ups (not in this plan)

- **Editor accessibility:** axe flags `scrollable-region-focusable` on CodeMirror's `.cm-scroller` when a solution has lines too long for the editor (seen on a checkpoint's practice page with a solver pasted). This is pre-existing editor behaviour, not content. The axe test stays on a unit item, and the fix belongs in a site plan.
- ACSL Try-its: plan acsl-tryit-001, next.

