# Plan acsl-cases-001 — Design 015 for ACSL: the flags, fixtures exported as ten-case items, teaching markers, and units 00–03

**Goal:** bring design 015 to *Contest Python: ACSL* (`acsl/`) with the rules python-concepts uses.
This plan:
- turns on the flags;
- splits the lessons' embedded headings and marks every introduced concept;
- gives every short answer a concept;
- adds an **opt-in, per-unit conversion** that turns a unit's judge fixtures into design 015 ten-case items;
- converts units 00–03.

Later plans:
- `acsl-cases-002`… convert the remaining units; the last one makes conversion book-complete;
- `acsl-cases-005` decides the checkpoints;
- `acsl-tryit-…` add the Try-its after `tryit-001` is on `main`.

**Spec:** `docs/designs/015-test-cases-and-try-its.md` (**v7.3**), the mechanism of plan `cases-001` (merged as #177), and the author's ACSL decisions below.

## The author's decisions (2026-12-08)

Design 015 names only python-concepts' check kinds, so three questions went to the author by `AskUserQuestion`:

| Question | Answer |
|---|---|
| ACSL's program exercises already run 3–13 judge fixtures each. How does "10 cases, a % score" apply? | **Exactly 10 each.** Add or trim fixtures so every program exercise has 10 stdin cases, case 1 the statement's sample, scored passed/10. New expected outputs are computed from the reference solver, never written by hand. |
| ACSL's 287 short-answer items are checked by one typed answer. How do they count toward "unit done"? | **Single check, and it counts:** 0% or 100%, like `check-self` and `check-predict` (design 015 D1). Every core short answer must be correct for the unit to be done. |
| A Try-it for a pencil-and-paper concept? | **Match the concept:** a program concept gets a 10-case program Try-it, and a pencil-and-paper concept gets a single short-answer Try-it (the `acsl-tryit` plans). |

**Recorded extension of design 015 (not an edit to it).** Design 015 §5 lists "changing the contest books' fixtures judge" as a non-goal, and its first book is python-concepts. The author's 2026-12-08 decisions extend the design's *rules* to ACSL's program exercises.
This plan does not change the judge's verdicts or its fixture files' meaning. It adds the design 015 rules on top for converted units, and exports converted items through design 015's own hashed-case path (D3: "the client receives a hash and never an expected text").
The brief forbids editing design 015, so this section is the record. A later design-015 amendment by its owner may cite it.

## Survey (measured on `main` at `2ad8c575`)

- **16 units** (`unit-00` to `unit-15`; the brief said 15) and **4 checkpoints**.
- **Items:**
  - **287 `answer`** (typed short answer): 256 in units, 31 in checkpoints;
  - **72 `fixtures`** (program exercises judged on stdin fixtures): **68 unit exercises** and **4 checkpoint questions**;
  - no other kinds.
- **Fixture pairs per unit program exercise, units 00–03** (all in this plan):
  - unit-00: ex2 4, ex4 4, ex5 4, ex7 4, ex8 4, ex10 4, ex11 5, ex13 6, ex14 6, ex15 5;
  - unit-01: ex15 5, ex16 4, ex17 5;
  - unit-02: ex5 5, ex8 5, ex9 5, ex11 5, ex14 4, ex16 5;
  - unit-03: ex6 8, ex16 8.

  That is 21 items with 105 pairs today, so **105 new cases** to reach 210.
- **Fixture pairs elsewhere:**
  - three unit items have more than 10: unit-07 ex4 13, unit-09 ex21 12, unit-15 ex17 11;
  - checkpoints: q8/q9 have 10, 10, 10 and 8.
- **Fixture facts ([opus], measured):**
  - `1.in`/`1.out` already equal the statement's `### Sample Input`/`### Sample Output` on all 72 items;
  - no item has two samples;
  - no unit 00–03 fixture set repeats an input;
  - every solver in units 00–03 reads with `input()` only.
- **Short answers:** all 256 unit short answers export with `concepts == []` (`solution_concepts` skips `verify` cells, and no heading carries authored concepts). So the concept strip and mastery map would move only on cards and program items.
- **Lessons:** `teaching-check` (`tools/teaching.py:106-115`) fails any `###` line that does not open its cell. With the flag on, **69** such lines exist in 11 units: unit-00 5, unit-01 3, unit-02 5, unit-04 6, unit-05 8, unit-07 2, unit-08 6, unit-09 9, unit-11 1, unit-12 12, unit-13 12. Some sit in the opening hooks' problem statements.
- **Introduced concepts:** 19 across the book. Units 06, 10 and 14 introduce none.
- **Today's site and bundle:**
  - fixtures items ship their `.out` files as text (`tools/export/answers.py:505-512`) and the browser fetches them;
  - a hidden case reports pass/fail only;
  - a fixtures item scores single-check;
  - a fixtures revision hashes paths, not contents (`site/src/lib/revision.ts:66-69`);
  - the bundle's book `flags` carry only `acsl` and `judge` (`tools/export/bundle.py:361-365`; a closed schema object).

## Decision: converted fixtures export as design 015 `cases` items

**Per-unit opt-in.** `acsl/curriculum/fixture-cases.yaml` lists the converted units: `converted: [unit-00-…, …]`.
- The last conversion plan sets `complete: true`, after which every unit must be listed.
- Valid only in a book carrying both `judge` and `test_cases`.
- The list, never a pair count, decides everything below. Unlisted units and every checkpoint keep today's judge contract (at least 2 pairs) and today's `fixtures` export and scoring unchanged.

**For a converted unit's program exercise (`ex<N>.py`):**
- **CI, the *fixture case rules*:**
  1. exactly 10 pairs `1..10.in|.out`, whose inputs are distinct after the judge's line normalisation (lines right-stripped, trailing blank lines dropped);
  2. the reference solver's output matches each `.out` under the judge's `match` rule on **two** runs (hash seeds 0 and 1);
  3. the 10 expected outputs are not all identical (same normalisation);
  4. **coverage:** the 10 runs together execute every executable line of the solver file (`co_lines`, recursively over nested code objects, trace events filtered to that file, isolated and time-bounded runs), less `unreachable:` lines with reasons in `assets/<stem>/unreachable.yaml`, which the content gate must accept. The run reuses `answers.case_runs` with a stdin entry built from the fixtures, so the tracer and the `input` override are the ones `cases-001` uses;
  5. `1.in`/`1.out` equal the statement's sample blocks: `answers.sample_input` (the first fence of `### Sample Input`) and a matching `sample_output` helper, compared under the judge's normalisation. unit-15 ex17 has prose before its fence;
  6. **no case is over the site's fixture budget** (`fixture_budget_kb`), so all 10 always run in the browser;
  7. a `cases.yaml` in a `judge` + `test_cases` book fails: fixtures are the only case store there.
- **Export:** the item ships as check kind **`cases`**, stdin form (the existing schema field), with:
  - each case's input lines and the **hash** of its expected observation, computed from the reference solver's run and asserted equal to the committed `.out` under the judge rule;
  - **no `.out` text** for cases 1–10. Case 1's expected output is already in the statement;
  - the existing provenance-scoped leak check, extended to these items (a case k ≥ 2 expected text must not appear in the item's pages unless it is in its statement), tested on the built `dist/` files and projections.
- **The observation:**
  - a **new whitespace mode `lines`** in the shared normaliser (`tools/export/normalise.py`, `site/src/lib/normalise.ts`, the case module): right-strip every line and drop trailing blank lines, exactly the judge's line-exact rule (`tools/judge.py` `_output_lines`);
  - converted items use `answer_format: {case: sensitive, whitespace: lines}`;
  - token-match books are not converted by this plan;
  - shared hash vectors pin `lines` in Python and TypeScript;
  - **an equivalence test:** for every converted fixture and a mutation corpus of near-misses (a joined line, an extra blank line inside, trailing spaces, one changed character), judge `outputs_match` and observation-hash equality agree.
- **What follows from the `cases` kind, from cases-001 unchanged:**
  - the revision covers the case inputs and hashes, so a changed `.in` or `.out` changes it and old passes stop counting;
  - scoring is passes/10 over current-revision events with exactly 10 results, used by every reader (`mastery.ts`, `mastery-score.ts`, `pager.ts`, `practice-pager.ts`, `practice.ts`);
  - the result rows show a failed case's input lines and what the program printed, and cases 2–10 never show the expected output.

  Without this, every one of those readers would need a second, fixtures-specific rule.
- **The timing cache** (`tools/export/timings/acsl.json`) is refreshed for changed fixtures. A stale entry already fails the export.
- **Schema:** if the `cases` stdin projection needs any new field (for example, the `lines` mode in `answer_format`'s whitespace enum), the bundle schema takes a minor step, **2.3.0**, with its readers. Other books' bundles stay byte-identical **apart from the schema version string**, as cases-001 measured. No book flag is added to the bundle: the per-item check kind carries everything.

## Global constraints

- **Keyed on the book flags and the opt-in list, never on the book id.**
  - usaco-bronze (`judge`, no `test_cases`) keeps fixtures, verdicts and site behaviour.
  - python-concepts' `cases-check` findings are unchanged.
  - Tests prove both.
- **Short answers stay single-check**, scored 0 or 1 (`answer` is already single-check in `mastery-score.ts`).
  `answer` joins `SINGLE_CHECK_KINDS` in `tools/cases.py` only for consistency; python-concepts has no `answer` items.
- **Short-answer concepts, keyed on `test_cases`:**
  - a short-answer item whose detected concepts are empty is attributed, at export, to its unit's `introduces:` concepts;
  - in a unit that introduces none, it goes to the unit's `practices:` concepts that the book itself owns in `acsl/curriculum/concepts.yaml`: the WDTPD units give `code-tracing` and `acsl-pseudocode`, and unit 10 adds `grid-2d`;
  - checkpoint short answers use the concepts their question's checkpoint covers (`season.yaml`), or fall back to the unit rule. The exact rule is listed in the post-execution report with its per-concept item counts;
  - authored `concepts:` metadata on a heading still wins.
- **Expected outputs are computed, never typed.** A helper writes missing `.out` files from the reference solver and refuses to overwrite an existing `.out` that differs.
- **Content law:**
  - new inputs are original test data, never ACSL contest text;
  - statements do not change, and new inputs respect each statement's constraints;
  - a solver bug exposed by a new case is an erratum, recorded in the plan with an `ERRATA.md` entry.
- **No edits** to `python-concepts/` or design 015.

## Phases

- **Phase A: flags, heading splits, markers and concepts.**
  1. **Flags.** `books.yaml`: `acsl` gains `teaching_markers: true` and `test_cases: true`. The `test_cases` comment gains the fixtures meaning.
     `acsl-check` and the design 009 season structure are unaffected: `tools/acsl.py` reads only `season.yaml`, the manifest `acsl:` block, the heading-cell ladder tags and the checkpoint shape. The judge's at-least-2 rule stays for unlisted units.
  2. **Heading splits** (text-preserving, design 015 D7's migration as site-ux-001 did it):
     - every embedded `###` line in the 11 units' `lesson.ipynb` opens its own markdown cell, 69 lines in all, the opening-hook problem statements included;
     - new cells get stable new ids, and split cells keep theirs;
     - any id retired or moved is reconciled for the site (progress, deep links), with design 015's retired-ID rule followed;
     - a split changes no character of text, proved by a test that joins the cells back;
     - the slide audit and the PDF build pass after the splits.
  3. **Teaching markers:** one `teaches: [id]` per `introduces:` id (19), on the heading cell that opens the concept's teaching section, after the hook. `teaching-check` passes with no `FAIL:`. Each `WARN:` is reviewed and listed in the report.
  4. **Short-answer concepts** (the rule above), with a test of its per-unit attribution.
- **Phase B: tooling (an Opus subagent).**
  1. The opt-in list, its loader and its validity rule (both flags present, listed units exist, `complete: true` requires every unit).
  2. Fixture case rules 1–7 in `tools/cases.py` (`cases-check`, so ci-local runs them where it runs `cases-check`), each failing on its own test fixture.
  3. The `.out` writer.
  4. The `lines` whitespace mode in the shared normaliser (Python, TypeScript, the case module) with hash vectors, and the judge-equivalence test.
- **Phase C: export and site (an Opus subagent).**
  1. Converted items export as `cases` stdin items, with no `.out` shipped for them. Unconverted fixtures items are unchanged.
  2. The leak check extended and tested on `dist/`.
  3. The schema step, only if needed, with every reader. Other books are byte-identical apart from the version string, and a test proves it.
  4. Any place that still decides by check kind treats these items as `cases`. Nothing new is needed if they are `cases`; vitest proves each reader: the mastery map, the concept strip, the pager glyph, the result rows.
- **Phase D: units 00–03 to ten cases (content).**
  1. A fresh Opus subagent writes the 105 new `.in` files, boundary-aware: each constraint's edges, the smallest and largest sizes, each branch of the statement.
  2. The `.out` files are written by the reference solvers.
  3. Units 00–03 are added to the opt-in list.
  4. The fixture case rules pass on all 21 items. Each `unreachable.yaml` is justified.
  5. The timing cache is refreshed.
- **Phase E: verification (the named verification phase).**
  - **Unit tests:**
    - each fixture case rule failing on its own fixture;
    - the opt-in validity rules;
    - unlisted units and checkpoints keeping the at-least-2 judge rule and the `fixtures` export;
    - `lines` normalisation vectors and the judge-equivalence corpus;
    - the `.out` writer refusing a differing overwrite;
    - short-answer concept attribution;
    - the heading-split text-preservation test;
    - python-concepts' findings and usaco-bronze's fixtures and export unchanged.
  - **Revision stability:**
    - changing one `.in` or one `.out` of a converted item changes its revision;
    - an unconverted ACSL item, a short answer and a usaco-bronze item keep theirs byte-for-byte.
  - **Site (vitest and Playwright, on an ACSL converted exercise):**
    - a wrong program shows "k of 10" and the percentage, a failed case's input and the student's output, and no expected output for cases 2–10;
    - the hidden `.out` texts are absent from `dist/`;
    - a usaco-bronze exercise still shows today's sample-only rows;
    - **the 80% rule:** 7/10 on a core program exercise blocks "done"; 8/10 satisfies it; a wrong core short answer blocks it; a stretch item never blocks it;
    - the concept strip and mastery map move after a passing check and after a correct short answer;
    - axe on the result rows.
  - `teaching-check`, the slide audit and the PDF build pass for `acsl`.
  - `scripts/ci-local.sh` solo on the final commit, once `pgrep -f ci-local.sh` is empty.
- **Phase F: content gate, report, PR, merge, redeploy.**
  - Both reviewers solve a sample of the converted exercises blind and check the new cases against the statements' constraints.
  - After the merge, redeploy from an up-to-date `main` (the brief's standing authorisation), once `pgrep -f "build-release|deploy-pages"` is empty:
    1. `bash scripts/build-release.sh pdfs-2026-09-30`
    2. `bash scripts/deploy-pages.sh site`
    3. `pnpm -C site e2e:live`

## Out of scope

- Units 04–15 and the book-complete switch (`acsl-cases-002…`).
- Checkpoint conversion (`acsl-cases-005`).
- Try-its (`acsl-tryit-…`, after `tryit-001`).
- Variant/drill practice: the author's 2026-12-08 question; a separate design, 016, if wanted.
- Statement rewrites. ACSL's program exercises already read input, so design 015's no-input rewrites do not arise. A small domain with fewer than 10 distinct valid inputs is raised with the author by the plan that meets it.

## Plan Review

### Round 1 (f62da068)

- `[codex]` **REJECT** (gpt-6.2-sol). Folded:
  - BLOCKER, the book-wide rule contradicted the staged rollout → the per-unit opt-in list.
  - MUST:
    - fixture revisions ignored contents;
    - the `.out` files leaked hidden expected text;
    - the flag did not reach the site and scoring was decided in several readers;
    - over-budget cases left fewer than ten runnable.

    All four → converted items export as design 015 `cases` items with hashed observations, plus fixture rule 6.
  - MUST, the 69 embedded headings → Phase A.2 splits.
  - MUST, the 80% acceptance test → Phase E's 7/10, 8/10 and short-answer cases.
  - NITs folded: rule 5's sample-output extraction and the coverage execution details (rules 4–5); design v7.3.
- `[opus]` **REJECT** (Opus 5.5). Folded:
  - BLOCKER, no partial conversion and checkpoints already at 10 → the opt-in list, which never counts pairs.
  - BLOCKER, teaching-check → Phase A.2.
  - MUST, short answers had no concepts → the attribution rule (Global constraints, A.4).
  - MUST, the flag was absent from the bundle; MUST, revisions ignored contents; MUST, the scoring readers → the `cases` export.
  - MUST, over-budget cases → rule 6.
  - MUST, unrecorded departures from design 015 → "Recorded extension of design 015" above, and the hashed export.
  - NITs folded:
    - 72 = 68 + 4;
    - a `cases.yaml` is rejected in a fixtures book (rule 7), and the books.yaml comment is updated;
    - "distinct" defined, two runs, and `case_runs` reused;
    - `sample_input` plus a sample-output helper for rule 5;
    - Phase E gains the slide audit, PDF build, revision stability, the unconverted-path test, the schema readers and the budget rule.

## Content Review

## Post-Execution Report
