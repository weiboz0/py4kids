# Plan fixes-001 — Printed indentation, eight tree statements, four answer hints, editor focus, leftovers

**v1** (2027-01-01) is the first draft.

**Origin:** the author, 2027-01-01: fix the open follow-ups, and add no new lessons.
**Sources:** the follow-ups of plans 102, 106, acsl-cases-005 and sav-001.
**Autopilot** per AGENTS.md.

## Goal

Five recorded defects are closed. No lesson, exercise, answer or concept is added.

## Diagnosis (on `main` at `a9e0828b`)

1. **Print loses indentation.** `_item_body` (`tools/publish.py`) splits a statement on every blank line, inside code fences too, and passes each piece to `markdown_blocks`, which strips it. A method after a blank line therefore prints at column 0.
   - Running the old and the fence-aware split over every non-aio notebook that is not a lesson or a solution finds three statements that differ in a non-blank line: python-concepts Unit 13 `u13e061`, `u13e064` and `u13e067` (Exercises 18, 19 and 20).
   - The printed code of each is not valid Python. Exercises 18 and 19 ask the student to find a *different* bug, so the false one misleads.
   - The site is correct: the exporter already uses `keep_fences`.
2. **Tree input format.** usaco-bronze Unit 12 Exercises 1–4, 7 and 8 (`u12e0002/4/6/8/14/16`) never say what the input lines hold. Exercises 5 and 9 (`u12e0010`, `u12e0018`) give the first line but not the meaning of a node line.
3. **Answer hints.** acsl Unit 05 `e-008`, `e-014`, `e-016` derive the hint "a number" for a bit string. Unit 01 `e-048` derives the same for a base-2 sum and does not say whether to write the subscript.
4. **Editor.** axe's `scrollable-region-focusable` flags CodeMirror's `.cm-scroller` when the code overflows, wide or tall. Keyboard use already works: `.cm-content` is contenteditable, takes focus, and the caret scrolls the box. axe does not count a contenteditable element without a `tabindex`.
   - A Chromium probe with the pinned versions: both shapes fail today and pass with `tabindex="0"` on `.cm-content`; the Tab order is the same.
5. **Leftovers.** `book1/` holds six tracked files written by old notebook runs. The book is `python-projects/` since plan 091, and nothing reads these. `TODO.md` still lists shipped units as open.

**Checked and dropped:** `u08e002` ("Seed with 4"). The exercises' introduction (`u08e001`) now says that each function calls `random.seed(4)` itself as its first step. The stop signal: fixed by runner-001.

## Phase A — Print (tooling)

- `_item_body` splits with `fenced_paragraphs(text.strip())` and passes `keep_fences=True` to `markdown_blocks`.
- Test first, in `tests/test_publication_editions.py`: a statement whose fence has a blank line followed by an indented method prints that method with its indentation, in the student, student-print and teacher editions. It fails before the change.
- A second test runs `render_items` on the real Unit 13 notebook and compiles each statement's ` ```python ` fence.
- `ERRATA.md` in python-concepts Unit 13 names the three exercises and the PDF release that holds the fault.

## Phase B — Statements and hints (content)

- Exercises 1–4, 7 and 8 gain, after the first paragraph:
  > The first line contains `N root`. Each of the next `N` lines describes one node, for nodes `0` through `N - 1` in order, as `value left right`: the node's value, then the indices of its left and right children. An index of `-1` means there is no child.
- Exercises 5 and 9 gain the second and third sentences, fitted to their first line.
- The wording is checked against every fixture and against the reference solvers' parsing. No fixture or solver changes.
- Authored `answer_format` on the four acsl heading cells, `case: sensitive`:
  - `e-008`, `e-014`, `e-016`: the wording nine items already use, "A bit string at its full length, with the 0s on the left kept (`00110`, not `110`)."
  - `e-048`: "A base-2 number, with no base subscript and no leading zeros."
- If `variants-check` refuses a hint because a variant's answer equals its example, the example changes, not the check.
- **Cost:** a hint is part of an item's revision, so a student's saved result for these four items resets. The author was told and asked for the fix. Any other item whose revision changes (the eight statements) is listed in the report.

## Phase C — Editor (site)

- `contentAttributes` in `site/src/scripts/editor.ts` gains `tabindex: '0'`, with a comment that says why.
- `site/e2e/pager.spec.ts` stops excluding `.code-editor` at phone width; that test fails before the change. The note in `acsl-cases.spec.ts` is corrected.

## Phase D — Leftovers

- `git rm` the six files of `book1/`. The `TRANSITION` map in `tools/guard.py` and its tests stay.
- `TODO.md` marks the shipped *Python by Projects* work, each line checked against the folders and the log.

## Phase E — Verification

1. The new tests fail on `main`'s code and pass on the branch.
2. Each edition of python-concepts, usaco-bronze and acsl builds, and `publish-audit` passes. The three printed listings are read in the built PDF.
3. Solutions execute, judge fixtures pass, and `variants-check`, `cases-check`, hygiene, prereq, coverage and stretch checks pass.
4. Exported bundles before and after differ only in the twelve items, release stamps and timings.
5. `scripts/ci-local.sh --all-books` is green.

## Out of scope

New lessons, exercises, units, projects or checkpoints; the PDF release and the site deploy, which are separate steps after merge; the iPad prototype; the progress viewer and mixed review.

## Plan Review

## Content Review

## Post-Execution Report
