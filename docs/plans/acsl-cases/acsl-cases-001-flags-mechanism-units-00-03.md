# Plan acsl-cases-001 — Design 015 for ACSL: the flags, the fixtures-as-cases rule, teaching markers, and units 00–03

**Goal:** bring design 015 to *Contest Python: ACSL* (`acsl/`) with exactly the rules python-concepts uses.
This plan turns on the flags, adapts the shared mechanism to a judge-fixtures book, marks every introduced concept, and converts units 00–03 to ten test cases per program exercise.
Later plans `acsl-cases-002`… convert the remaining units; `acsl-tryit-001`… add the Try-its once `tryit-001` is on `main`.

**Spec:** `docs/designs/015-test-cases-and-try-its.md` (v7.2), the mechanism of plan `cases-001` (merged as #177), and the author's ACSL decisions below.

## The author's decisions (2026-12-08)

The brief asked to settle, citing design 015, how the 10-case and 80% rules apply to ACSL's two kinds of item. Design 015 names only python-concepts' check kinds, so three questions went to the author by `AskUserQuestion`:

| Question | Answer |
|---|---|
| ACSL's 72 program exercises already run 3–13 judge fixtures each. How does "10 cases, a % score" apply? | **Exactly 10 each.** Add cases, or trim the three items with 11–13, so every program exercise has 10 stdin cases, case 1 the statement's sample, scored passed/10. New expected outputs are computed from the reference solver, never written by hand. |
| ACSL's 287 short-answer items are checked by one typed answer. How do they count toward "unit done"? | **Single check, and it counts.** 0% or 100%, like `check-self` and `check-predict` in design 015 D1; every core short answer must be correct for the unit to be done. |
| A Try-it for a pencil-and-paper concept? | **Match the concept:** a program concept gets a 10-case program Try-it, and a pencil-and-paper concept gets a single short-answer Try-it (the `acsl-tryit` plans). |

## Survey (measured on `main` at `2ad8c575`)

- **16 units** (`unit-00` to `unit-15`; the brief said 15) and **4 checkpoints**.
- Exercises by check kind (the site bundle): **287 `answer`** (typed short answer) and **72 `fixtures`** (program exercises judged on stdin fixtures). No `asserts`, `expected-output`, `predict` or `self-check` items.
- Fixture pairs per program item (`assets/<stem>/<k>.in|.out`), units 00–03:
  - unit-00: ex2 4, ex4 4, ex5 4, ex7 4, ex8 4, ex10 4, ex11 5, ex13 6, ex14 6, ex15 5
  - unit-01: ex15 5, ex16 4, ex17 5
  - unit-02: ex5 5, ex8 5, ex9 5, ex11 5, ex14 4, ex16 5
  - unit-03: ex6 8, ex16 8

  So 21 items need **105 new cases**. Every other unit and checkpoint is listed in `acsl-cases-002…`. Three items have more than 10 (unit-07 ex4 13, unit-09 ex21 12, unit-15 ex17 11) and checkpoint-04 q9 has 8.
- **Introduced concepts:** 19 across the book (units 06, 10 and 14 introduce none), so 19 teaching markers.
- **Today's fixtures UI** (`site/src/scripts/practice.ts`) shows only the sample's input and output; a hidden case reports pass or fail only. Design 015 D3 requires a failed case to show its input and what the student printed.
- **Today's scoring** (`site/src/lib/mastery-score.ts`): a `fixtures` item is single-check (1 only when every case passes). A `cases` item scores passes/10 over events with exactly 10 case results.

## Decision: ACSL's ten cases are its judge fixtures, not `cases.yaml`

The program exercises read stdin and are judged by `tools/judge.py` against committed fixture pairs, run against the reference solver `assets/<stem>.py`, which mirrors the solution cell.
`cases.yaml`'s stdin form is allowed only where the exercise's concepts include `input` (design 015 D3), and it would duplicate the fixtures.
So for a book carrying `test_cases` **and** `judge`, the **fixture pairs are the ten cases**.
The same design 015 rules are enforced on them, and the site scores and shows them as cases.
`cases.yaml` is not used in ACSL. Every rule below is keyed on the book flags, never on the book id.

## Global constraints

- **Same rules as python-concepts** (design 015), applied to fixtures. For every exercise solver (`ex<N>.py`) of a `test_cases` + `judge` book, CI enforces (the *fixture case rules*):
  1. exactly **10** fixture pairs, `1.in` … `10.in`, with **distinct** inputs;
  2. the reference solver produces each `.out`, the same on two runs (the existing judge run, now required to match on all 10);
  3. the 10 expected outputs are **not all identical**;
  4. **coverage:** the 10 runs together execute every executable line of the solver (`co_lines`, traced with `sys.settrace`, as `cases.py` does), less lines listed with a reason in an `unreachable:` file `assets/<stem>/unreachable.yaml`, which the content gate must accept;
  5. **case 1 is the statement's sample:** `1.in` and `1.out` equal the exercise's `### Sample Input` / `### Sample Output` blocks.

  Boundary values (a shift by the full length, an empty operator list, the largest and smallest bases) are a reviewer duty, as in design 015.
  Lesson solvers (`l<N>.py`) and checkpoint solvers (`q<N>.py`) are not exercises and keep today's judge rule (at least 2 pairs) in this plan; checkpoints are decided in `acsl-cases-005`.
- **Short answers stay single-check:** `answer` joins `predict` and `self-check` as a single-check kind in `tools/cases.py` (`SINGLE_CHECK_KINDS`).
  python-concepts has no `answer` items, so nothing there changes; a test proves that.
- **Expected outputs are computed, never typed:** new `.out` files are written by running the reference solver, through a `tools/judge.py --write-missing`-style helper or the equivalent. Only `.in` files are authored.
- **Provenance and content law:**
  - New inputs are original test data. No past ACSL contest text.
  - Statements do not change in this plan: case 1 already is the sample, and the constraints sections already bound the inputs. A new case must satisfy the statement's stated constraints.
  - If a case set exposes a solver bug, the fix is an erratum recorded in the plan.
- **Book-agnostic tooling, keyed on flags.** Every change to `tools/`, `site/` or the export reads `test_cases` and `judge` from `books.yaml`, never the id `acsl`. usaco-bronze (`judge` without `test_cases`) must be byte-identical in its export and unchanged on the site; a test proves it.
- **No edits** to `python-concepts/` or to design 015.

## Phases

- **Phase A: flags and teaching markers.**
  1. `books.yaml`: `acsl` gains `teaching_markers: true` and `test_cases: true`.
     Confirm `acsl: true` (design 009, the season structure: `acsl-check`) and `judge: true` still pass: `tools/acsl.py` and `tools/judge.py` are read and any interaction is listed in the post-execution report.
  2. **Teaching markers** on every unit's `lesson.ipynb`: one `teaches: [id]` cell-metadata marker per `introduces:` id (19 in all), on the heading cell (`## Lesson N —` or `###`) that opens the concept's teaching section, after the opening hook. `teaching-check` must pass with no `FAIL:`. Any `WARN:` (detection disagrees) is reviewed in the plan.
  3. Check the site: the left TOC and section bands already apply to every site book (site-ux-001). Confirm the concept strip under each unit title and the book mastery map render for ACSL, and that 287 short-answer items attribute to concepts. Fix any book-gated reader by flag, not by id.
- **Phase B: the fixture case rules (tooling).**
  1. `tools/judge.py` (or a new `tools/fixture_cases.py` called from `cases-check`): for a `test_cases` + `judge` book, enforce fixture case rules 1–5 on every exercise solver, with `unreachable.yaml` support. Each rule has a failing-fixture test, as `cases-001` tested its rules.
  2. `tools/cases.py`: `answer` becomes a single-check kind, with a test that python-concepts' findings are unchanged.
  3. The helper that writes missing `.out` files from the reference solver, refusing to overwrite an existing `.out` that differs (a solver change would show up as a diff, not a silent rewrite).
- **Phase C: the site (book-agnostic, keyed on the `test_cases` flag, which the export carries per book).**
  1. **Scoring:** a `fixtures` item of a `test_cases` book with exactly 10 cases scores as a case item: passes/10 over current-revision events with exactly 10 case results (`mastery-score.ts` `Scoring = 'cases'`). Today's single-check rule stays for every other fixtures item, including usaco-bronze.
  2. **The result rows:** in a `test_cases` book, a failed fixture case shows its input lines and what the student's program printed. Case 1 also shows its expected output, as today. Cases 2–10 never show the expected output. The rows read "Case k" (not "Hidden case"), and the score shows as a percentage ("7 of 10 cases, 70%").
     usaco-bronze keeps today's sample-only rows.
  3. **The progress event** records the 10 per-case results (`detail.cases`, already present) with the item's revision, so the mastery map and the concept strip use it.
  4. The export ships the new fixture files; the leak rule for fixtures is unchanged (hidden `.out` text never ships in a page; outputs are fetched per case, as today).
- **Phase D: units 00–03 to ten cases (content).**
  1. An Opus subagent (statements are not changed; this is test-case authoring) writes the 105 new `.in` files for the 21 program exercises listed in the Survey. Inputs are boundary-aware: the edges of each constraint, the smallest and largest sizes, and each branch of the statement.
  2. The `.out` files come from the reference solvers (Phase B.3).
  3. The fixture case rules pass on all 21, including coverage, with any `unreachable.yaml` entry justified.
- **Phase E: verification (the named verification phase).**
  - Unit tests:
    - each fixture case rule failing on its own fixture;
    - `answer` as single-check;
    - python-concepts and usaco-bronze findings unchanged;
    - the `.out` writer refusing a differing overwrite.
  - Site tests:
    - vitest: fixtures scoring as cases only in a `test_cases` book; a stopped check (fewer than 10 results) never scored;
    - Playwright, an ACSL program exercise: a wrong program shows "k of 10" and a percentage, a failed case's input and the student's output, and no expected output for cases 2–10;
    - a usaco-bronze exercise shows today's sample-only rows;
    - the ACSL concept strip and mastery map move after a passing check, and the unit stays "in progress" until every core item passes, short answers included;
    - axe on the result rows.
  - The export byte-identity test for usaco-bronze, python-projects and python-concepts.
  - `scripts/ci-local.sh` solo on the final commit, with `pgrep -f ci-local.sh` empty before it starts.
- **Phase F: content-review gate, report, PR, merge, redeploy.** Both reviewers solve a sample of the converted exercises blind and check the new cases against the statements' constraints.
  After merge, redeploy from an up-to-date `main` (the brief's standing authorisation):
  1. `bash scripts/build-release.sh pdfs-2026-09-30`
  2. `bash scripts/deploy-pages.sh site`
  3. `pnpm -C site e2e:live`

  Check first that `pgrep -f "build-release|deploy-pages"` is empty.

## Out of scope

- Units 04–15 and the checkpoints (`acsl-cases-002…`), Try-its (`acsl-tryit-…`, after `tryit-001`).
- Variant/drill practice (the author's 2026-12-08 question; a separate design, 016, if wanted).
- Any statement rewrite: ACSL's program exercises already read input, so design 015's no-input rewrites do not arise. If a small domain admits fewer than 10 distinct valid inputs, the plan that meets it says so and asks.

## Plan Review

## Content Review

## Post-Execution Report
