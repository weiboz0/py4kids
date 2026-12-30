# Plan aio-007 — Teaching markers and in-class Try-its for the AI Olympiad books: the mechanism, and three pilot units

**Status:** draft v1, for the plan gate.
**Spec:** design 019 v6 D7, D8, D11; design 015 D4; the concept rows of plan aio-004's audit (`concept`, `notebook`, `cell`, `shares_cell_with`, `tryit`, `task`).
**Repositories:** `tools/aio/` and the books start in py4aio and are mirrored; export and site are py4kids only.
**Needs first:** aio-006 (cases), aio-009 (errata), and the mirrors of both.
**Autopilot** per AGENTS.md.

## Goal

A student reading a lesson meets a short exercise right after each concept is taught: a boxed Try-it, run and checked in place, which counts toward that concept.
The concept strip under a unit's title links to the section that teaches each concept.
The printed Student Edition has the same box, and the Teacher's Edition adds its solution.

**Counts from the audit:** 186 concepts, 108 with a program Try-it (102 in `aio-ml`, 6 in `aio-dl`) and 78 with a short answer (47 and 31). Ten concept rows share a teaching cell with another.

## Phase A — markers

- The `teaches: [concept, …]` metadata goes on the cells the audit names; `--write-markers` puts it there from the table, so the two never disagree. The text of the lessons does not change.
- `teaching_markers` becomes legal on an aio book. The check is `py4kids-tools aio … teaching-check`: every `concepts_taught` id is marked exactly once, on a cell that opens with a heading, in the notebook and cell the table names; ordered over the lesson's parts with the one shared `ordered_lesson`.
- Export: a block's `teaches`, as in the Python books; the strip's links and the chips on part sections.

## Phase B — the Try-it form

The notebook form of plans tryit-001 and acsl-tryit-001, over an aio lesson:

- In the lesson part: a markdown cell tagged `try-it`, first line `#### Try it: <title>`, then one starter code cell, or the short-answer line `**Your answer:** _(write your answer here)_`.
- In a new `lesson-solutions.ipynb` per unit: the same heading with metadata `tryit: <id>`, then the solution cell. A short answer has worked reasoning, one `**Answer:**` line, and a cell tagged `verify` that computes the answer.
- In the unit's `cases.yaml`, under `try-its:`: the concept, and either cases (the `expression` or `program` form, at least ten) or `check: answer`.
- **Placement:** after its concept's marker and before the next marker in reading order, in the same lesson part. Concepts that share a cell have their Try-its one after another, in the table's order, before the next marker.
- **Ordered closure:** a Try-it uses only concepts and library calls taught before it: earlier units, or markers above it. Calls are checked with `api-comments-check`'s first-use index; the rest is a reviewer duty.
- **Size:** three to six minutes; at most ten lines of student code; one idea.
- **A short answer must need the concept** and have one accepted form, stated in its `answer_format` hint without giving the answer away. Shapes are written `(a, b)`; numbers state their rounding.
- No Try-it repeats or gives away a practice or mock-test problem. The overlap scan covers Try-its too, against the corpus and against the unit's own Sets B and C.

`tools/tryits.py` and `tools/teaching.py` read one `lesson.ipynb` and py4kids headings. The aio readers go in `tools/aio/tryits.py` and reuse their cell-level functions; the Python books' code paths do not change.

## Phase C — checks that must learn the new notebook

| Check | Change |
|---|---|
| execution (`ci-local.sh` step 3) | runs `lesson-solutions.ipynb`; lessons still run, starters included, unless tagged `no-exec` |
| hygiene | a lesson holds no Try-it solution or `**Answer:**` line; `lesson-solutions.ipynb` stores no outputs |
| prereq, coverage | a Try-it counts as practice **on top of** the three-problem floor, never toward it |
| overlap, api-comments, tolerance | read Try-its and their solutions |
| schedule and minutes | below |
| publish, audit | the box, and its solution in the Teacher's Edition only |
| site export, leak guard | Try-its export with cases or an answer hash; `lesson-solutions.ipynb` is a hidden source except where the sister books show an answer after an attempt |

**Minutes.** Sessions are 60 to 90 minutes and many are already at 90. Try-its get their own manifest field, `estimated_minutes.try_its`, outside the session band.
`front-matter/for-teachers.md` says how to use them: one or two in class, the rest as the start of the practice hour. No session is lengthened or shortened by this plan.

## Phase D — editions and site

- **Editions:** the Student Edition (full and print) prints each box where it sits; the Teacher's Edition adds the solution. The answer key is unchanged. The aio theme gets the box style the Python books have.
- **Site:** the Try-it panel of the sister books, in the aio reading view, with aio-006's Given panel, bans, per-part rows and "Try other values"; one slide with the statement in the slide view; the table of contents lists it under its section; the strip and map count it (design 015 D5).
  An answer Try-it shows its worked answer as the sister books do.

## Phase E — pilot

F1 (9 concepts), C4 (7, all with pandas or scikit-learn) and B2-019 (11, torch and numpy).
Fresh Opus subagents write statements from the audit's `task` lines and the lesson; **separate** fresh ones write the solutions and cases from the statements alone. Independent solutions run through every case.

## Phase F — verification (named)

- Failing fixtures for each new rule: a marker missing, doubled or in a wrong part; a Try-it before its marker, after the next, or in another part; a library call not yet taught; a solution in a lesson; a verify cell that only repeats its literal; an overlap in a later lesson part.
- `cases-check` and the two-runtime run over the pilot's program Try-its; mutants and authored mistakes as in aio-006.
- Both reviewers solve every pilot Try-it blind, from the page's text alone, and say for each whether a student without the concept could answer it.
- Playwright: solve one program and one short-answer Try-it in the reading view; the strip moves; the slide view; phone width; offline.
- Editions build and pass the audit; page counts are recorded; the box is checked by eye in all three PDFs.
- The Python books' bundles and editions are byte-identical except version and release stamps.
- `ci-local.sh --all-books` in both repositories; deploy; one live check.

## Out of scope

- The other 22 units (aio-008), short-answer variants (their own plan), `try_its_complete` (set when the last unit lands).
- Changing any lesson's text beyond adding Try-its.

## Plan Review

## Content Review

## Post-Execution Report
