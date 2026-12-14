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

1. **The case store (fixture rule 7, refined).** Today a `judge` + `test_cases` book fails on any `cases.yaml`.
   Refined: a judge book's **unit** `cases.yaml` may hold only `try-its:` (and `try-its-complete`); an `exercises:` or `complete:` key still fails rule 7 (program exercises' cases stay their fixtures), and a checkpoint `cases.yaml` still fails.
   The `books.yaml` flag comment, `tools/cases.py`'s docstring and the `fixture-cases.yaml` header say so.
2. **Program Try-its: the stdin form for any concept in a judge book.** Design 015 D4's exact-stdin rule (`tools/teaching.py`: the concept is `input` iff the Try-it uses the stdin form, and no other Try-it reads stdin) is relaxed in a `judge` book, where reading stdin is the contest format, not a concept: there a Try-it of any concept may use the stdin form (the same recorded extension acsl-cases-001 made for fixture-built exercises).
   Every other D3 rule holds through `entry_rule_findings` (≥10 distinct cases, clean and stable runs, line coverage, not all identical, case 1 the worked sample), as do the starter rules and ordered closure.
   In a non-judge book the rule is unchanged (a test).
3. **Short-answer Try-its: a new single check `answer`, in a judge book only.**
   - `cases.yaml`: a `try-its:` entry may declare `check: answer` for any concept **only in a `judge` book**; D4's single-check list (`SINGLE_CHECK_TRYITS`) stays as it is for other books, and `answer` there fails.
   - **Lesson form:** the `try-it` cell (`#### Try it: <title>`, the question) is followed by the book's short-answer line, a markdown cell `**Your answer:** _(write your answer here)_` (as in `exercises.ipynb`), in place of a code starter. The enumerator accepts a markdown starter only for an `answer` Try-it, and a code starter only for the others.
   - **Solution form:** in `lesson-solutions.ipynb`, the `#### Try it: <title>` heading cell (metadata `tryit: <id>`) holds the worked reasoning and exactly one `**Answer:** `…`` line, followed by exactly one code cell tagged `verify` that asserts the answer (the book's short-answer solution form; the source policy already exempts `verify` cells).
   - **Export:** the Try-it item exports `check.kind: answer` with `hash` and `answer_format` derived exactly as for an ACSL short-answer exercise (`answers.canonical_text` → `answer_line` over the heading and solution cells), never shipping the answer text. The answer-model's leak scans cover the Try-it's answer like an exercise's.
   - **Verification:** the `verify` cell runs and passes in the notebook execution; the judge's short-answer check (`tools/judge.py`, "has no executed 'verify' cell") covers Try-it solutions.
4. **Rules kept.** Placement (after the concept's marker, before the next marker or band end), ordered closure on the task source (a program Try-it's starter and solution; an `answer` Try-it's verify cell is verification and not task source), the no-solution-in-starter rule (an `answer` starter holds no `**Answer:**`), the one-to-one match, and teacher-edition rendering.
5. **Completeness.** ACSL gets `try_its_complete: true` in `books.yaml` once all 19 exist (Phase B, last commit), so cases-check requires every introduced concept's Try-it in every unit.
6. **Site.** The Try-it panel renders its item through `PracticeItem`, which already renders an `answer` item as the practice page's typed box (`Correct.` / not). An `answer` Try-it scores 0 or 1, counts toward its concept, is never core and stays off the practice page and its counts (D4). Verified by vitest (the projection of an `answer` Try-it) and Playwright (below); no site code change is expected, and any found is made in Phase A.
7. **Editions.** Try-its are boxed in the student edition; the Teacher Edition shows an `answer` Try-it's worked reasoning and answer line (the heading cell), not its `verify` cell. The edition tests cover one of each.
8. **Tests (pytest, each rule both ways):**
   - a judge-book unit `cases.yaml` with only `try-its:` passes; with `exercises:` or `complete:` fails rule 7; a checkpoint `cases.yaml` fails;
   - a stdin-form Try-it of a non-`input` concept passes in a judge book and fails in a non-judge book;
   - `check: answer` passes in a judge book and fails in a non-judge book; an `answer` Try-it without a markdown answer-line starter, with a code starter, with zero or two `**Answer:**` lines, or without a `verify` cell fails;
   - a program Try-it with a markdown starter fails;
   - an `answer` Try-it exports `answer` with its hash and format and leaks no answer text (bundle scan);
   - `try_its_complete` on the synthetic judge book fails with one Try-it missing and passes when complete.
   The synthetic judge test book (`tests/fixtures/site/stdin_cases_book.py`) gains one program and one `answer` Try-it.

## Part 2: content (19 Try-its)

- **Authoring:** statements, starters, case sets and answers in one Opus session; solutions (program solvers, worked reasoning, `verify` cells) in a separate fresh Opus session that does not read the first session's outlines (AGENTS.md); teacher notes inline (each unit's teacher notes name its Try-its and where they sit).
- **Program Try-its (5):** small, original tasks on the concept just taught, sized for a few minutes in class, in the stdin form, with **at least 10** distinct, boundary-aware cases; case 1 is the statement's worked sample; expected outputs come from the solution, never typed.
- **Short-answer Try-its (14):** original questions in the style of the unit's own short answers and the band they follow, one exact answer each, verified by its `verify` cell; never a copy of an exercise or a past contest question.
- **Placement:** each in its concept's band, after the teaching and before the band ends; the band's existing cells are not changed.
- **Independent check:** a third session writes blind solutions (program) and blind answers (short answer) from the statements alone; every disagreement is triaged and an error is fixed in the content (before merge, not an erratum).

## Phases

- **Phase A: Part 1 tooling and its tests**, committed and verified before content. ACSL is unchanged by it (no Try-its, no flag), so its checks pass at this commit.
- **Phase B: Part 2 content**, committed unit by unit (lesson, `lesson-solutions.ipynb`, `cases.yaml`, teacher notes), then `try_its_complete: true` and the browser tests that need ACSL Try-its.
- **Phase C: verification (the named verification phase).**
  - ACSL `cases-check`, `teaching-check`, `judge-check`, `site-check`, the notebook checks (execution, hygiene, source policy), the slide audit, `build-pdf` and the editions (Try-its boxed; Teacher Edition shows solutions).
  - The blind solutions and answers agree with every case output and answer.
  - Revisions (merge base vs head, acsl-cases-002's independent Python implementation): **no existing item's revision changes**; the 19 Try-its are new items.
  - Other books' bundles byte-identical once normalised (aio's wall-clock timing lines excepted).
  - The mastery projection: each Try-it under its concept, never core, off the practice page.
  - Playwright: every program Try-it's solution scores N/N in its reading-view panel and a starter-only run does not; every `answer` Try-it accepts its answer and rejects a wrong one; the concept strip and the map move after a pass; no answer text or case output in the page before a Check; axe on one ACSL lesson with Try-its.
  - The negative tests of Part 1.
  - `scripts/ci-local.sh --all-books` solo.
- **Phase D: content gate, report, PR, `scripts/pre-merge-guard.sh --pr` (main's trusted guard), squash-merge, redeploy** (`build-release.sh pdfs-2026-12-10 --after-ci`, then `deploy-pages.sh runner` **and** `site`, then `e2e:live`).

## Notes for the release

Nothing existing changes revision, so no student progress is affected; the lessons gain Try-its.

## Out of scope

- Question variants (the author's 2026-12-08 request; its own design after ACSL).
- New exercises or checkpoint questions; statement rewrites; usaco-bronze Try-its (a separate decision: the book has no teaching markers).

## Plan Review

## Content Review

## Post-Execution Report
