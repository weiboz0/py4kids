# Plan acsl-tryit-001 — In-class Try-its for *Contest Python: ACSL*: the judge-book mechanism and all 19

**Goal:** design 015 D4's in-class Try-its for the ACSL book, completing ACSL's design 015 rollout (after acsl-cases-001, -002 and -005).
A student reading an ACSL lesson meets a Try-it right after each concept is taught: a boxed exercise in the reading view, checked in place, counting toward that concept.

**Author decisions in force.**
- Design 015 §1a (2026-12-06): at least one Try-it per concept a unit introduces; Try-its are practice, never assessment.
- ACSL (2026-12-08, plan acsl-cases-001): "**Match the concept:** a program concept gets a 10-case program Try-it, and a pencil-and-paper concept gets a single short-answer Try-it."
- 2026-12-12: ten cases is a minimum, not an exact count.
- 2026-12-13 ("all acsl content update"): finish every ACSL design 015 item.

**Spec:** design 015 D4/D5 (v7.3); plan tryit-001 (the notebook form, the one enumerator `tools/tryits.py`, `cases.yaml` `try-its:`, placement, ordered closure and exact-stdin rules in `tools/teaching.py`, the `lesson-solutions.ipynb` policy, export, the site's Try-it panel); plan tryit-004 Phase 0 (the `try_its_complete` book flag); plans acsl-cases-001/002/005.

## Survey (on `main` at `05953a04`)

ACSL units introduce 19 concepts, each with one `teaches:` marker; units 06, 10 and 14 introduce none.
ACSL has no Try-it today, no unit `cases.yaml` (fixture rule 7 forbids one in a `judge` book), and no `try_its_complete` flag.

| Unit | Concept (marker band) | Form |
|---|---|---|
| 00 | `input-parse` (L2), `str-split` (L2), `tuple` (L3), `complete-search` (L3) | program ×4 |
| 01 | `base-conversion` (L1) | short answer |
| 02 | `recursion` (L1) | short answer |
| 03 | `acsl-pseudocode` (L1), `code-tracing` (L2) | short answer ×2 |
| 03 | `grid-2d` (L3) | program |
| 04 | `postfix-eval` (L1) | short answer |
| 05 | `bitwise-ops` (L1) | short answer |
| 07 | `lisp-eval` (L1) | short answer |
| 08 | `boolean-algebra` (L1) | short answer |
| 09 | `acsl-data-structures` (L1), `tree-traversal` (L2) | short answer ×2 |
| 11 | `fsa-regex` (L1) | short answer |
| 12 | `acsl-graph-theory` (L1) | short answer |
| 13 | `logic-gates` (L1) | short answer |
| 15 | `acsl-assembly` (L1) | short answer |

**5 program Try-its, 14 short-answer Try-its.** The split follows the contest: categories 01–15 are its pencil-and-paper short-answer section, while unit 00's reading, splitting, tuples and search and unit 03's 2D grids are programming techniques (their units' program exercises use them).

## Part 1: the mechanism in a judge book (tooling)

1. **One book-aware loader for a judge book's unit `cases.yaml`.** Today `parse_cases` requires `complete:` and `exercises:`, knows no book, and `unit_tryits` drops its findings. Rule 7 is also enforced a second time in `answers.case_entry`, which `items.py` and `answer_model.case_exports` call.
   - `load_cases`, `unit_cases` and `parse_cases` take the book's judge flag, and every caller passes it: `tryits.unit_tryits`, `cases._unit_findings` / `cases_findings`, `answers.case_entry` and the answer model.
   - In a `judge` book a **unit** `cases.yaml` may hold only `try-its:` (and `try-its-complete`). `complete:` and `exercises:` must be **absent**, judged by key presence. Either one fails rule 7 there, and so does any checkpoint `cases.yaml`.
   - `answers.case_entry` raises only for those keys. A judge unit's fixture-backed exercises keep exporting beside its Try-its.
   - `unit_tryits` propagates the loader's findings instead of dropping them.
   - **Export always validates a judge unit's `cases.yaml`:** whenever the file exists, the export loads it and raises on any finding, even with `try-its: []` and no Try-it notebook material (where `has_tryits()` is false and `unit_tryits` is never reached). A test puts such a malformed file beside a fixture-backed exercise.
   - `books.yaml`'s flag comment, `tools/cases.py`'s docstring and the `fixture-cases.yaml` header say so.
2. **Program Try-its: the stdin form for any concept in a judge book, at both gates.** The `input` rule lives in two places, and both are relaxed for a Try-it item of a `judge` book (ACSL's registry has no `input` concept):
   - `teaching.py`'s exact-stdin rule: there a Try-it of any concept may use the stdin form;
   - `cases.entry_rule_findings`: a non-fixture stdin entry no longer needs `input` among its concepts.

   This is the same recorded extension acsl-cases-001 made for fixture-built exercises.
   - The other half of the rule holds: a Try-it that does not use the stdin form never reads stdin.
   - The python-concepts notebook form holds too: the starter that reads stdin is tagged `no-exec`, and the solution cell is tagged `stdin-case`.
   - Every other D3 rule holds: at least 10 distinct cases, clean and stable runs, line coverage, not all identical, and case 1 is the worked sample.
   - **The check representation: `stdin-cases`, as ACSL's program exercises use.**
     - A judge book's program Try-it exports `check.kind: stdin-cases` (`match: line`, `answer_format: LINES_FORMAT`, `cpu_ms` from the timing cache), not the `self-check` wrapper python-concepts' `input` Try-its use. `self-check` cannot carry a format, and the browser would collapse whitespace.
     - **One source helper** (`stdin_case_source(root, book, item)`) returns, for a converted fixture item, its solver file and fixture pairs, as today. For a judge-book program Try-it it returns the solution program (the `stdin-case` cell's text) and its `cases.yaml` stdin inputs, with expected outputs from the reference run.
       - `answers.stdin_cases_check`, check 8's `_stdin_cases_findings` membership test (which today FAILs any `stdin-cases` item outside `converted_items`), check 7's re-derivation and `_tie_timings`' item set all go through it.
       - A judge-book Try-it is therefore never "unconverted", and its `cpu_ms` is tied like an exercise's.
       - Check 8 keeps its shared shape, format and case checks for both sources. Its fixture-path leak scan (`files/<entry>/fixtures/<stem>/`, through `program_solver`) runs only for fixture-backed items. A test exports a mixed bundle, with a converted exercise and a program Try-it in one unit, and passes check 8.
     - **Timing:**
       - A Try-it's fingerprint is sha256 over a length-framed record, with the same framing as the fixture fingerprint: the solution program text, then each case's number and canonical stdin (`stdin_text`), in case order. So `[["a"], ["b", "c"]]` and `[["a", "b"], ["c"]]` differ. The cache entry and the timing audit both use it, and a test pins the two-split example.
       - `export --measure` measures the solution on those inputs as it measures a fixture solver: max CPython ms, rounded up to 100.
       - **`export --measure-missing`** (new, Phase A): it measures only the keys with no entry or a stale fingerprint and keeps every other entry byte for byte. Today's `--measure` re-measures every item and rewrites each `measured_ms`. A pytest shows that an unchanged entry survives a measure-missing run byte for byte.
       - Phase B runs `py4kids-tools --book acsl export --measure-missing` after the program Try-its land and commits the five new entries of `tools/export/timings/acsl.json`. A plain export with a missing entry FAILs, as today.
       - Phase C checks that no existing entry of that cache, and no other book's cache, changes.
     - One helper (`case_format_for(root, book, item)`) gives `LINES_FORMAT` for a judge-book stdin Try-it. Case uniqueness (rule 2), the sample guard, hash derivation, the starter no-solution comparison and check 7's re-derivation all use it, so no path falls back to the default format.
     - The browser scores it as any `stdin-cases` item, line-exact.
     - Tests: a pytest where ` 7` and `7` differ and `7 ` and `7` match (`LINES_FORMAT` strips trailing spaces only), and a Playwright test where `7` is rejected when the expected output is ` 7`.
   - **The published sample is checked:** the stdin wrapper skips today's case-1 export guard (`items.py` returns early for kinds other than `expected-output`).
     - A Try-it statement writes its sample under `##### Sample Input` and `##### Sample Output`. `answers.sample_input` / `sample_output` accept that level, and a `###` inside a Try-it cell would fail teaching-check.
     - The new guard compares the sample input with `stdin_text(case 1)` **exactly**, after newline canonicalisation only, so the page shows exactly what the panel's sample Run feeds. It compares the reference run with the sample output under the judge's line normalisation.
     - Hidden cases' outputs stay out of the page.
   - Outside a judge book both rules are unchanged (tests).
3. **Short-answer Try-its: a new single check `answer`, in a judge book only.**
   - **`cases.yaml`:** a `try-its:` entry may declare `check: answer` for any concept, but only in a `judge` book. D4's single-check list stays as it is for other books, where `answer` fails.
   - **Lesson form:** the `try-it` cell (`#### Try it: <title>`, the question) is followed by the book's short-answer line, the markdown cell `**Your answer:** _(write your answer here)_` (exactly that text, as in `exercises.ipynb`), not by a code starter.
     - `lesson_tryits` accepts a markdown starter only when it is that line (compared after `.strip()`), and the entry must be `check: answer`. The "more than one starter" rule applies only to code starters, so a lesson code cell after an answer line is not mis-flagged.
     - A code starter pairs only with the other checks.
     - `starter_findings` branches: an `answer` starter is not parsed or run, and it must not hold `**Answer:**`.
   - **Answer format:** authored as `answer_format` metadata on the `try-it` cell (where `answers.answer_format` reads it), matched to the unit's own exercises for notation: case-insensitive hex, exact whitespace and so on.
     - **No disclosure:** a Try-it's format takes **no aliases**, since an alias's key or value would ship an accepted answer.
     - Its hint, if any, must not contain the canonical answer: the export compares the normalised answer token by token against each run of normalised hint tokens, so a hint that only describes the notation passes, for example answer `A` (case-insensitive format) with the hint "one letter". A hint holding the answer as a standalone token fails, for example answer `A` with the hint "like A or B".
     - A negative export test covers an alias and a revealing hint.
   - **Solution form:** in `lesson-solutions.ipynb`, the `#### Try it: <title>` heading cell (metadata `tryit: <id>`) holds the worked reasoning and exactly one `**Answer:** `…`` line. It is followed by exactly one code cell tagged `verify`.
   - **The verify cell is bound to the answer:** the judge's short-answer rule (`judge.py`: a non-vacuous top-level assert comparing a computation with the answer literal) is shared and applied to every `answer` Try-it. A verify cell that is missing, vacuous, asserts a different literal, or carries an execution-skipping tag (`no-exec`, `error-demo`) fails.
     - A computation that is only a copy of the answer also fails: the compared side may not be a literal, nor a name whose only binding in the cell is a literal (`result = "7"; assert str(result) == "7"`).
     - The content gate confirms that each verify cell computes the answer from the question's inputs.
   - **The verify cell is not task source:** `TryIt.task_sources()` leaves it out, so neither ordered closure nor the exported concepts (`tryit_items`) see it. `concept_scan`'s separate pass, which today exempts `verify` only in `solutions.ipynb`, exempts it in `lesson-solutions.ipynb` too.
   - **Export:**
     - The item exports `check.kind: answer` with `hash` and `answer_format` derived as for an ACSL short-answer exercise. `answer_line` reads the matched solution heading, since `TryIt.item` puts the heading cell in the solution group for `answer`.
     - The answer text is never shipped, and the leak scans cover it.
     - The panel's `code` and the item's `starter` are `""` (`lesson.tryit_panel`), so the typed control is the only prompt.
4. **Editions** (`tools/publish.py`, `tools/publish_audit.py`).
   - Student edition: `tryit_box` renders an `answer` Try-it's starter as prose, not as a code block, and the edition omits the solution heading and verify cell.
   - Teacher Edition: `tryit_solutions` renders an `answer` Try-it's heading body (the reasoning and the answer line), never the `verify` cell.
   - The audit inventory's `try-it starter` kind accepts the answer line.
   - Edition tests cover one Try-it of each kind.
5. **Site.**
   - Scoring needs no change: `scoringOf('answer')` is `check`, so the Try-it scores 0 or 1, counts toward its concept, is never core and stays off the practice page.
   - Rendering: with an empty `starter`, `entry.ts` shows no "Starter (read-only)" block.
   - Any site change the tests show is needed is made in Phase A.
   - Tests: vitest (the projection of an `answer` Try-it; no starter block) and Playwright (Phase C).
6. **Completeness:** ACSL gets `try_its_complete: true` in `books.yaml` once all 19 exist (Phase B's last commit).
7. **Tests (pytest, each rule both ways):**
   - **The case store:** a judge unit `cases.yaml` with only `try-its:` loads with no findings. With `exercises:` or `complete:` it fails rule 7, and a checkpoint `cases.yaml` fails. That unit's fixture-backed program exercise and its short-answer exercise still export beside both Try-it kinds.
   - **Stdin:** a stdin Try-it of a non-`input` concept passes cases-check, teaching-check and the notebook policy in a judge book, and fails in a non-judge book. It exports `stdin-cases` with `LINES_FORMAT`: ` 7` fails against `7`, and `7 ` passes. A wrong published sample fails, and so does a sample input that differs from case 1 only in trailing spaces.
   - **The `answer` check:** `check: answer` fails in a non-judge book. An `answer` Try-it with a code starter, a different markdown starter, zero or two `**Answer:**` lines, no verify cell, a vacuous verify cell, a mismatched literal, a copied literal or a `no-exec` verify cell fails. An authored alias or a revealing hint fails. A program Try-it with a markdown starter fails.
   - **Export and editions:** an `answer` Try-it exports `answer` with its authored format, an empty `starter`, and no answer text anywhere in the bundle. A verify cell's concepts are not credited. Both editions render as above.
   - **Completeness:** `try_its_complete` fails on the synthetic judge book with one Try-it missing.

   The synthetic judge test book (`tests/fixtures/site/stdin_cases_book.py`) gains one program and one `answer` Try-it.

## Part 2: content (19 Try-its)

- **Markers move to the teaching section (a content change).** teaching-check ends a lesson-heading marker's window at its first `###` (design 015 D4: a Try-it there "sits in the opening"). Thirteen ACSL markers sit on `## Lesson N` headings, before the teaching, so each moves to the `###` section that teaches the concept, and the Try-it goes at that section's end:

  | Unit | Concept | Marker moves to | Try-it before |
  |---|---|---|---|
  | 00 | `input-parse` | `### Several lines` | `### Reading a fixed count` |
  | 00 | `str-split`, `tuple`, `complete-search` | (already on `###`) | the next `###` |
  | 01 | `base-conversion` | `### Any base to base 10: expanded notation` | `### Base 10 to base 2: take away powers of 2` |
  | 02 | `recursion` | `### The call-table method` | `### Solving the opening problem` |
  | 03 | `acsl-pseudocode` | `### Real division and the remainder` | `### Powers` |
  | 03 | `code-tracing` | `### Only the first true branch runs` | `### Separate IFs all get tested` |
  | 03 | `grid-2d` | (already on `###`) | `### Strings` |
  | 04 | `postfix-eval` | (already on `###`) | `### Evaluating prefix` |
  | 05 | `bitwise-ops` | `### AND, OR and XOR` | `### Strings of different lengths` |
  | 07 | `lisp-eval` | `### The arithmetic functions` | `### Division and exact answers` |
  | 08 | `boolean-algebra` | `### Truth tables` | `### Ordered pairs that make an expression TRUE or FALSE` |
  | 09 | `acsl-data-structures` | `### Tracing a stack` | `### Tracing a queue` |
  | 09 | `tree-traversal` | (already on `###`) | `### Traversals in Python` |
  | 11 | `fsa-regex` | `### Running an FSA by hand` | `### An FSA in Python` |
  | 12 | `acsl-graph-theory` | `### Degree` | `### Paths and simple paths` |
  | 13 | `logic-gates` | `### The output for given inputs` | `### Truth tables, tuples and counts` |
  | 15 | `acsl-assembly` | `### Tracing a program` | `### Assembly in Python` |

  - A marker only anchors the concept in the reading view; no item's revision depends on it.
  - teaching-check's "first found before its marker" warnings are compared before and after (today 14 `WARN:`), and any new one is justified or the placement is changed.
  - `input-parse` now follows `str-split`, so its Try-it (read a name line and a numbers line) may split: closure allows the earlier marker.
- **Authoring** (AGENTS.md): statements, starters, case sets and answers come from one Opus session. Solutions (program solutions, worked reasoning, verify cells) come from a separate fresh Opus session that does not read the first session's outlines. The teacher notes are written inline: each unit's notes name its Try-its and where they sit.
- **Program Try-its (5):**
  - small, original tasks on the concept just taught, sized for a few minutes in class;
  - in the stdin form, using only what is taught up to that point;
  - **at least 10** distinct, boundary-aware cases, with case 1 the statement's worked sample;
  - expected outputs come from the solution, never typed.
- **Short-answer Try-its (14):**
  - original questions in the style of the unit's own short answers on the section just taught;
  - one exact answer each, with an authored answer format, verified by its verify cell;
  - never a copy of an exercise or a past contest question.
- **Independent check:** a third session writes blind solutions to the program Try-its and blind answers to the short-answer ones, from the statements alone. Every disagreement is triaged, and an error is fixed in the content before merge.

## Phases

- **Phase A: Part 1 tooling and its tests**, committed and verified before content. ACSL is unchanged by it (no Try-its, no flag), so its checks pass at this commit.
- **Phase B: Part 2 content**, the marker moves first, then committed unit by unit (lesson, `lesson-solutions.ipynb`, `cases.yaml`, teacher notes), then `export --measure-missing` for the five program Try-its (committing only their new `acsl.json` timing entries), then `try_its_complete: true` and the browser tests that need ACSL Try-its.
- **Phase C: verification (the named verification phase).**
  - ACSL `cases-check`, `teaching-check`, `judge-check`, `site-check`, the notebook checks (execution, hygiene, source policy), the slide audit, `build-pdf` and the editions (Try-its boxed; Teacher Edition shows solutions).
  - The blind solutions and answers agree with every case output and answer.
  - Revisions (merge base vs head, acsl-cases-002's independent Python implementation): **no existing item's revision changes**; the 19 Try-its are new items.
  - Other books' bundles byte-identical once normalised (aio's wall-clock timing lines excepted).
  - The mastery projection: each Try-it under its concept, never core, off the practice page; the moved markers' reading-view anchors are on their new sections.
  - teaching-check `WARN:` lines before and after the marker moves (no unexplained new one).
  - Playwright: every program Try-it's solution scores N/N in its reading-view panel and a starter-only run does not; each program Try-it rejects an output with an extra leading space; every `answer` Try-it shows a typed box and no starter block, accepts its answer and rejects a wrong one; a program Try-it's page shows its public sample and no hidden case output before a Check; the concept strip and the map move after a pass; no answer text or case output in the page before a Check; axe on one ACSL lesson with Try-its.
  - The negative tests of Part 1.
  - `scripts/ci-local.sh --all-books` solo.
- **Phase D: content gate, report, PR, `scripts/pre-merge-guard.sh --pr` (main's trusted guard), squash-merge, redeploy** (`build-release.sh pdfs-2026-12-10 --after-ci`, then `deploy-pages.sh runner` **and** `site`, then `e2e:live`).

## Notes for the release

Nothing existing changes revision, so no student progress is affected; the lessons gain Try-its.

## Out of scope

- Question variants (the author's 2026-12-08 request; its own design after ACSL).
- New exercises or checkpoint questions; statement rewrites; usaco-bronze Try-its (a separate decision: the book has no teaching markers).

## Plan Review

### Round 1 (4aa9d326)

- [codex] gpt-6.2-sol: **REJECT** (5 Must Fix, 1 Should Fix). Folded in v2:
  1. `[FIXED]` The try-its-only `cases.yaml` fails `parse_cases`, and export rejects any judge `cases.yaml` → one book-aware loader, key-presence rule 7, `case_entry` refined, findings propagated (Part 1.1).
  2. `[FIXED]` `entry_rule_findings` also enforces `input` → relaxed at both gates; `no-exec` starter, `stdin-case` solution (Part 1.2).
  3. `[FIXED]` Lesson-heading markers leave no placement window → markers move to their teaching `###` sections, unit by unit (Part 2 table).
  4. `[FIXED]` The verify cell is not bound to the answer → the judge's matching-assert rule is shared; skip tags fail; heading fed to `answer_line`; verify excluded from attribution and concept_scan (Part 1.3).
  5. `[FIXED]` The markdown starter is treated as code in the editions, export and site → empty `starter`/`code`, editions render prose, audit inventory (Part 1.3–1.5).
  6. `[FIXED]` The stdin sample is unverified → a sample guard and a Playwright check (Part 1.2, Phase C).
- [opus] Opus 5.5: **REJECT** (4 Must Fix, 3 Should Fix, 1 Nit), overlapping. Folded in v2:
  1. `[FIXED]` Placement (as codex 3); remedy (b), the markers move, stated as content.
  2. `[FIXED]` The loader (as codex 1).
  3. `[FIXED]` `answers.case_entry` enforces rule 7 too (Part 1.1, plus an export test).
  4. `[FIXED]` `entry_rule_findings`' `input` rule (as codex 2).
  5. `[FIXED]` The markdown starter downstream (as codex 5), with `starter_findings` and `tryit_solutions` named.
  6. `[FIXED]` The verify cell earns concept credit → excluded in `task_sources()`.
  7. `[FIXED]` The answer format is authored on the `try-it` cell's metadata, with a test.
  8. `[FIXED]` A mismatched or vacuous verify cell is tested; judge-book stdin Try-its use `LINES_FORMAT`.

### Round 2 (2b277ad1)

- [opus] Opus 5.5: **APPROVE WITH NITS**. Round-1 findings 1–7 closed, and 8 partly. It checked the marker table against all 13 lessons. Folded in v3:
  1. `[FIXED]` `LINES_FORMAT` was not wired (the export, the starter comparison and check 7 would use the default) → one helper used everywhere; the `stdin-cases` representation.
  2. `[FIXED]` The sample guard reuses `answers.sample_input`/`sample_output` and the line comparison of rule 5.
  3. `[FIXED]` The answer line is compared after `.strip()`, and the more-than-one-starter rule applies to code starters only.
- [codex] gpt-6.2-sol: **REJECT** (3 Must Fix, 1 Should Fix, 1 Nit). Round-1 findings 2, 3, 5 and 6 closed. Folded in v3:
  1. `[FIXED]` Line-exact scoring through export, audit and the browser → judge-book program Try-its export `stdin-cases` (`match: line`, `LINES_FORMAT`, `cpu_ms`); the builder, timing cache and checks 7–8 accept a `cases.yaml` source; one format helper; a pytest and a Playwright test with ` 7` vs `7`.
  2. `[FIXED]` A malformed judge `cases.yaml` with no Try-it material → export always loads and validates it; a test.
  3. `[FIXED]` A format that reveals the answer → Try-it formats take no aliases, and hints must not contain the answer; a negative test.
  4. `[FIXED]` An answer copied into a variable → the compared side may not be a literal or a literal-only name; content-gate duty.
  5. `[FIXED]` Exact successor headings for units 01 and 08.

### Round 3 (3110aa00)

- [opus] Opus 5.5: **APPROVE WITH NITS**. It confirms the `stdin-cases` representation against the schema, `checks.ts`, `entry.ts`, mastery and `revision.ts` (no site change). Folded in v4:
  1. `[FIXED]` The solver-file and fixture assumptions in `stdin_cases_check`, check 8 and `_tie_timings` → one source helper; the Try-it fingerprint and measurement; a Phase B `export --measure` step; a Phase C check that no other cache entry changes.
  2. `[FIXED]` Hint false positives → token-run comparison, with the `A` / "a letter" test.
- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix, 1 Should Fix). Folded in v4:
  1. `[FIXED]` Timing generation and audit → as opus 1.
  2. `[FIXED]` Sample headings and the exact stdin → `#####` sample headings; the sample input is compared with `stdin_text(case 1)` exactly, and stdout under the judge's line rule.
  3. `[FIXED]` The whitespace test → ` 7` ≠ `7` and `7 ` = `7`.

### Round 4 (3a41f681)

- [opus] Opus 5.5: **APPROVE WITH NITS**. It confirmed the v4 folds (the `#####` samples already parse, the `LINES_FORMAT` tests, the source helper, the hint check). Folded in v5:
  1. `[FIXED]` `--measure` re-measures and rewrites every entry → a new `export --measure-missing` that keeps other entries byte for byte; a pytest; Phase B uses it.
- [codex] gpt-6.2-sol: **REJECT** (1 Must Fix, 3 Should Fix). Round-3 findings 2 and 3 closed. Folded in v5:
  1. `[FIXED]` Check 8's fixture-only tail → shared checks for both sources, and the fixture-path scan only for fixture-backed items; a mixed-bundle test.
  2. `[FIXED]` Fingerprint case boundaries → length-framed per case, as the fixture fingerprint; a test pins the two-split example.
  3. `[FIXED]` `--measure` rewrites the cache → `--measure-missing` (as opus 1).
  4. `[FIXED]` The hint example under a case-insensitive format → "one letter" passes, and "like A or B" fails.

### Round 5 (a9ea32c3) — CONSENSUS

- [codex] gpt-6.2-sol: **APPROVE**. All round-4 findings closed; no new defect.
- [opus] Opus 5.5: **APPROVE**. All findings from rounds 1–4 closed; no new finding.

**Plan gate closed:** [codex] APPROVE, [opus] APPROVE; no `[OPEN]` items.

## Content Review

### Round 1 (07fb3d5a) — CONSENSUS

Both reviewers solved every Try-it blind, from the lesson text up to its position, before reading `lesson-solutions.ipynb`.

- [codex] gpt-6.1-terra: **APPROVE**. Its 14 short answers equal the authored answers. It wrote its own 5 programs; run afterwards against every case, they match the reference solutions on all 60 cases (0 mismatches). No finding.
- [opus] Opus 5.5: **APPROVE WITH NITS**. Its 14 short answers equal the authored answers, and its 5 programs match the references on all 60 cases. 30 of 32 mutants are killed; the 2 survivors are correct within the stated constraints. Every verify cell computes its answer; the 13 moved markers sit on their teaching sections; no hint discloses its answer; the Try-its are original. Folded in `b0fec956`:
  1. `[FIXED]` (Nice to Have) u00t02's Input said "separated by spaces", but case 11 has a run of spaces → "separated by one or more spaces".
  2. `[FIXED]` (Nice to Have) u15t01's title "The Old Value" pointed at a trap the program does not have → retitled *Toward Zero* (its real trap is `DIV` rounding toward zero), and the solution row no longer says "`M` is still the old 9".

**Content gate closed:** [codex] APPROVE, [opus] APPROVE WITH NITS; both nits fixed; no `[OPEN]` items.

## Post-Execution Report

**Shipped: every concept the ACSL book introduces has a Try-it at the end of the section that teaches it.**
There are 19: 5 program Try-its (stdin, 12 cases each) and 14 short-answer Try-its, per the author's 2026-12-08 rule.
ACSL now carries `try_its_complete: true`, and no existing item changes revision.

### Part 1: the mechanism (Phase A, `b0bb579b`, tests `4d815169`)

- A judge book's `cases.yaml` may hold only `try-its:`. The loader always validates it (even with no Try-it cells), and rule 7 now forbids exercise cases there, not the file.
- A stdin program Try-it exports as `stdin-cases` with `LINES_FORMAT`, its cases from `cases.yaml` and its solver from the `stdin-case` cell of `lesson-solutions.ipynb`. A shared source helper serves check 8, the timing fingerprint (length-framed per case, as the fixture fingerprint) and the audit; the fixture-path scan runs only for fixture-backed items.
- The `##### Sample Input` / `##### Sample Output` of a program Try-it must equal case 1: the input exactly, the output under the judge's line rule.
- A short-answer Try-it (`check: answer`) has the markdown starter `**Your answer:** _(write your answer here)_` and an authored `answer_format` on its cell: no aliases, and no hint token-run that holds the answer. Its solution is a `lesson-solutions.ipynb` heading with a worked answer and one `**Answer:**` line, then a `verify` cell `assert str(<computed>) == "<answer>"`; strict mode rejects a copied literal.
- `export --measure-missing` measures only items without a timing entry and keeps every other entry byte for byte.
- The site's Try-it panel shows an answer Try-it's typed box with no starter block or editor.
- Tests: `tests/test_judge_tryits.py` (56), the synthetic book's stdin and answer Try-its, `test_publication_tryit.py`, and vitest `tryit-site.test.ts`.

### Part 2: content (Phase B, `4bb63926`, `2615335e`; content gate folds `b0fec956`)

- The 19 Try-its sit before the planned successor headings. The 13 teaches markers moved to the sections that teach their concepts, as the Part 2 table says.
- Each converted unit's teacher notes name its Try-its and their sections.
- `try_its_complete: true` for acsl, and five new `cpu_ms` 100 timing entries in `tools/export/timings/acsl.json` (30 lines added; no existing line changed).
- **Deviation:** Phase B was committed in two commits (all content, then the flag and timings), not unit by unit. The integration script applied the units together and every check ran on the whole.

### Verification (Phase C)

- **`scripts/ci-local.sh --all-books`** on `56ba8e19`: **ALL GREEN**.
  - Registry and lint; 3100 unit tests passed, 2 skipped; the routed aio suite (1873 passed); notebook execution; the curriculum checks, including the fail-closed aio overlap scan and the register (437/437); PDFs and editions.
  - Site: vitest 693, runner 33, Playwright 317, the offline site 25 (9 skipped), its hooks 10, the browser solver parity shards 5 (1682 cases, 0 mismatches); `pre-merge-guard` OK.
  - Two earlier runs failed and were fixed before this one: ruff ISC004 in the new tests (`07fb3d5a`), then two stale tests (`56ba8e19`): `test_books` did not expect acsl's `try_its_complete`, and the heading-split join did not skip the Try-its that now close three split sections (u08t01, u09t01, u09t02).
- **Revisions** (merge base `05953a04` vs head, acsl-cases-002's independent Python implementation): all **359 existing ACSL items keep their revision**; the 19 Try-its are the only new items (5 `stdin-cases`, 14 `answer`); nothing is removed.
- **Other books:** python-concepts and usaco-bronze are byte-identical. python-projects differs only in two unit-02 lesson blocks' `probe` (`standalone` vs `prelude`), a pre-existing nondeterminism (follow-ups). aio-ml and aio-dl differ only in four lesson outputs that print wall-clock timings (`0.0605 seconds`, `speedup ~44x`, `10.03 ms`, the `'seconds'` field) and so in `release.content_hash`.
- **The mastery projection** (`site/dist/acsl/mastery.json`): each Try-it lists its own concept (plus, for four program Try-its, the tools their programs use, such as `str-split`, as python-concepts' Try-its do), is `core: false`, scores `cases` (12) or `check`, and appears on no practice page. All 19 introduced concepts' "Where it is taught" links point at the marker's new section.
- **teaching-check `WARN:`** lines: 14 before, 13 after. The one removed is unit 03's acsl-pseudocode detection-outside-its-section warning; none is new.
- **Three-way agreement:** the author's key, the separate Opus solutions session and a blind check agree on all 14 answers and all 60 program case outputs. In the content gate both reviewers solved all 19 blind and agreed; codex's programs, run afterwards, match on all 60 cases; opus's 32 mutants were killed except 2 that are correct within the constraints.
- **Playwright `acsl-tryits.spec.ts`** (30 tests): each program Try-it's solution scores 12/12 in its panel and the starter does not; an extra leading space scores 0/12; the public sample shows and no hidden output is in the page or the check projection before a Check; each answer Try-it has a typed box and no starter, accepts its answer and rejects a wrong one; the strip and the map move after a pass; axe on unit 03 (light and dark) is clean. The existing ACSL inventories (68 + 4), the N/N loop and the offline spec pass unchanged, because `allItems()` leaves Try-its out unless asked.
- **Editions:** the student editions box all 19 Try-its with no answers; the Teacher's Edition shows each worked solution and its `Answer:` line.
- The Part 1 negative tests are in the pytest suite above.

### Follow-ups (not in this plan)

- **Export nondeterminism (pre-existing):** the standalone probe runs python-projects unit 02's unseeded `random` cells (`f262cac4`, a die roll; `790cafe0`, a 1–10 secret) alone, and they match their stored output by chance (1 in 6, 1 in 10). So their `probe` flips between exports, and with it the bundle's content hash. A fix (treat a cell that imports unseeded `random` as never standalone, or run the probe twice) belongs in a site plan.
- u15t01 *Toward Zero* and unit 15's Exercise 2 *Rounding Toward Zero* share a theme on purpose (the Try-it previews it); retitle if the author finds them too alike.
- Question variants (the author's 2026-12-08 request): its own design, next.
