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

- **Opt-in:** `fixture-cases.yaml` gains `checkpoints: [ids]` (checkpoint directory names), validated like `converted:` (each a checkpoint of the book, listed once). `complete: true` then needs every unit **and every checkpoint** listed. `converted_units` keeps its meaning; a new `converted_checkpoints` reads the new key.
- **Program item:** `program_solver(item)` returns the judge solver of a unit exercise (`assets/ex<N>.py`) **or of a checkpoint question** (`assets/q<N>.py`, `answers.solver_stem`'s prefix). `is_converted` asks the list that fits the item's entry kind.
- **Fixture rule 9:** a program question of a listed checkpoint must be tagged `check-stdin-cases`; `check-stdin-cases` on an unlisted checkpoint, or on a short answer, still fails.
- **Export:** `answers.case_entry` builds the fixture entry for a converted checkpoint question as for a unit exercise (rules 1 and 8 raise); a checkpoint never takes a `cases.yaml` (it is a judge book: fixture rule 7 already applies).
- **Answer model:** `converted_items`, check 8 (`_stdin_cases_findings`) and the timing tie (`_tie_timings`) include converted checkpoint questions; the leak check covers `files/<checkpoint>/fixtures/q<N>/`.
- **Short-answer default:** unchanged (units only). A checkpoint short answer is attributed by its authored list; one without a list stays "unattributed", as today.
- **Site:** no site code assumes a case item is a unit item (the projection, scoring and `data-cases` are per item), which the tests below prove. Checkpoint events keep their kind (`checkpoint`).
- **Tests:**
  - pytest: the `checkpoints:` key's validity rules; `complete: true` needing every checkpoint; a converted checkpoint question exports `stdin-cases` with its cases and no fixture file; an unlisted checkpoint keeps `fixtures`; rule 9 both ways for a checkpoint; the answer model's check 8 and timing tie on a checkpoint item; the synthetic stdin test book gains a checkpoint question for these.
  - vitest: `stdin-cases-leak.ts` uses the item's solver stem (`ex<N>` or `q<N>`); `dist.test.ts`'s `data-cases` test covers checkpoint pages.
  - Playwright: `acsl-cases.spec.ts` finds solvers by entry kind (`units/<u>/assets/ex<N>.py` or `checkpoints/<c>/assets/q<N>.py`); the converted count is 72 (68 + 4); every reference solver, checkpoints included, scores N/N; the leak probe covers `fixtures/q<N>/`. `checks.spec.ts`'s acsl line-exact `fixtures` test has no real item left (no ACSL item keeps `fixtures`): it is retired, the judge's line rule staying covered by 001's `lines` equivalence corpus (`normalise`, both runtimes) and by `acsl-cases.spec.ts`'s wrong-output rows; the usaco token-based `fixtures` test stays.
- No schema change: `stdin-cases` items already allow any entry, and checkpoint items already carry `cases`-shaped data in the schema.

## Part 2: content

- **Checkpoint 04 `q9`:** two new inputs (cases 9 and 10), boundary-aware, original, within the statement's constraints; outputs written by `fixture-outputs`.
- **All four program questions:** listed under `checkpoints:`, retagged `check-stdin-cases`; `cases-check` rules 1–8 pass (an `unreachable.yaml` only where no allowed input reaches a line).
- **31 short answers:** an authored `metadata.concepts` list on each heading cell — the concepts the question actually tests (the code it traces, the representation it converts, the rule it applies), drawn from the registry; `concepts: []` only where it tests none. The full table (checkpoint, question, concepts, one-line reason) is committed as `docs/plans/acsl-cases/companions/acsl-cases-005-attribution.md` and reviewed in the content gate.
- **Teacher notes:** each checkpoint's `teacher-notes.md` gets the release note (the program question has at least ten test cases on the website; earlier passes show as "passed an earlier version"; short answers now count toward the concepts they test).
- **Timing cache:** only the four checkpoint entries are refreshed (no whole-cache `--measure` churn); the units' entries stay byte-identical.

## Global constraints

- Expected outputs are computed by the reference solvers, never typed; a solver bug found is an erratum (an `ERRATA.md` entry).
- Statements do not change; checkpoints stay strict (no borrowed tools, no hints added).
- The independent check: a fresh Opus session writes blind solutions to the four program questions from their statements alone, run on every case; every disagreement is triaged.
- Nothing in units 00–15, other books, `python-concepts/` or design 015 changes.

## Phases

- **Phase A: Part 1 tooling and its tests**, committed and verified before content.
- **Phase B: Part 2 content** (inputs, outputs, opt-in, tags, attribution table and metadata, teacher notes, timing entries).
- **Phase C: verification (the named verification phase).**
  - ACSL `cases-check` (no `FAIL:`), `judge-check`, `teaching-check`, `site-check` (the classification counts: answer 287, stdin-cases 72, fixtures 0), the slide audit and `build-pdf`.
  - The blind solutions agree with every `.out` of the four questions.
  - Revisions (merge base vs head): concepts are not check data (`revision.ts`), so **only the 4 program questions** change revision; every other ACSL item, the 31 short answers included, keeps its revision (shown by the Python revision implementation of acsl-cases-002).
  - Other books' bundles byte-identical once normalised (aio's three wall-clock timing lines excepted, as in 002).
  - The mastery projection: each attributed short answer appears under its concepts; a checkpoint's program question scores passes/N.
  - Browser budget: the blind solutions score N/N in the browser under the shipped budget.
  - `scripts/ci-local.sh --all-books` solo.
- **Phase D: content gate, report, PR, merge, redeploy** (`build-release.sh pdfs-2026-12-10`, then `deploy-pages.sh runner` **and** `site`, then `e2e:live`).

## Notes for the release

Students' earlier passes on the four program questions show as "passed an earlier version" (design 015 D5); the short answers keep their revisions, so earlier correct answers still count, now toward their concepts.

## Out of scope

- ACSL Try-its (the `acsl-tryit-…` plans, next).
- Statement rewrites; new checkpoint questions.

## Plan Review

## Content Review

## Post-Execution Report
