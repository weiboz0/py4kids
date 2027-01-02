# Plan fixes-001 — Printed indentation, eight tree statements, four answer hints, editor focus, leftovers

**v2.1** (2027-01-01; **plan gate CLOSED**, round 3) folds round 2 ([codex] REJECT, [opus] APPROVE WITH NITS): the root probe skips one-node trees; Exercises 5 and 9 define `root`.
**v2** (2027-01-01) folded plan-review round 1 ([codex] REJECT, [opus] REJECT): the publication baseline, tests that see the real print fault, errata for every unit, exact revision checks, fuller editor tests.
**v1** (2027-01-01) was the first draft.

**Origin:** the author, 2027-01-01: fix the open follow-ups, and add no new lessons.
**Sources:** the follow-ups of plans 102, 106, acsl-cases-005 and sav-001.
**Autopilot** per AGENTS.md.

## Goal

Five recorded defects are closed. No lesson, exercise, answer or concept is added.

## Diagnosis (on `main` at `a9e0828b`)

1. **Print loses indentation.** `_item_body` (`tools/publish.py`) splits a statement on every blank line, inside code fences too, and passes each piece to `markdown_blocks`, which strips it. A method after a blank line therefore prints at column 0.
   - Running the old and the fence-aware split over every non-aio notebook that is not a lesson or a solution finds three statements that differ in a non-blank line: python-concepts Unit 13 `u13e061`, `u13e064` and `u13e067` (Exercises 18, 19 and 20).
   - The printed code still compiles: the displaced method becomes a module-level function, so the class lacks it and the program behaves differently. Exercises 18 and 19 ask the student to find a *different* bug, so the false one misleads.
   - The fence-aware split also restores blank lines inside fences elsewhere, such as acsl Unit 02. That is harmless and expected.
   - The site is correct: the exporter already uses `keep_fences`.
2. **Tree input format.** usaco-bronze Unit 12 Exercises 1–4, 7 and 8 (`u12e0002/4/6/8/14/16`) never say what the input lines hold. Exercises 5 and 9 (`u12e0010`, `u12e0018`) give the first line but not the meaning of a node line. Exercise 6 has its own, complete format.
3. **Answer hints.** acsl Unit 05 `e-008`, `e-014`, `e-016` derive the hint "a number" for a bit string. Unit 01 `e-048` derives the same for a base-2 sum. The exercises' introduction does say to leave out the subscript; the hint beside the answer box does not repeat it.
   - Seven more items share the fault; see Follow-ups.
4. **Editor.** axe's `scrollable-region-focusable` flags CodeMirror's `.cm-scroller` when the code overflows, wide or tall. Keyboard use already works: `.cm-content` is contenteditable, takes focus, and the caret scrolls the box. axe does not count a contenteditable element without a `tabindex`.
   - A Chromium probe with the pinned versions: both shapes fail today and pass with `tabindex="0"` on `.cm-content`; the Tab order is the same.
5. **Leftovers.** `book1/` holds six tracked files written by old notebook runs. The book is `python-projects/` since plan 091, and nothing reads these. `TODO.md` still lists shipped units as open.

**Checked and dropped:** `u08e002` ("Seed with 4"). The exercises' introduction (`u08e001`) now says that each function calls `random.seed(4)` itself as its first step. The stop signal: fixed by runner-001.

## Phase A — Print (tooling)

- `_item_body` splits with `fenced_paragraphs(text.strip())` and passes `keep_fences=True` to `markdown_blocks`.
- Test first, in `tests/test_publication_editions.py`: a statement whose fence has a blank line followed by an indented method prints that method with its indentation, in the student, student-print and teacher editions. It fails before the change.
- A second test runs `render_items` on the real Unit 13 notebook, in the same three editions. It asserts that all three listings are found, that each printed fence equals the notebook's fence exactly, and, with `ast`, that `area`, `volume` and `increment` are methods of their classes.
- **Publication baseline** (`tests/test_publication_regression.py`): Phases A and B change `unit-13-objects.qmd` and `unit-12-binary-trees.qmd` in the student, student-print and teacher editions. These six files join the two allowed-diffs lists. The baselines do not change.
  - None of the accepted reasons is honest for an erratum, so `reason_ok` gains one rule: a reason that holds the literal `erratum fixes-001`. Its parametrised test gains an accepted case and two refused ones (`erratum` alone; `fixes-001` alone). The docstrings, the assertion message and the two lists' header comments state the new rule.
- `ERRATA.md` in python-concepts Unit 13 names the three exercises and the releases with the fault: `pdfs-2026-09-29`, `pdfs-2026-09-30` and `pdfs-2026-12-10`, each confirmed from its tagged source.

## Phase B — Statements and hints (content)

- Exercises 1–4, 7 and 8 gain, after the first paragraph:
  > The first line contains `N root`, where `root` is the index of the root node. Each of the next `N` lines describes one node, for nodes `0` through `N - 1` in order, as `value left right`: the node's value, then the indices of its left and right children. An index of `-1` means there is no child.
- Exercises 5 and 9 keep their first line (`N root target`) and gain the same definition of `root` and the second and third sentences.
- The wording is checked against every fixture and against the reference solvers' parsing. No fixture or solver changes.
- Every fixture has root `0`. A probe in Phase E renumbers the nodes of the 25 fixtures with `N > 1` so that the root is not `0`, and checks that the reference solver's answer stays the same. The nine one-node fixtures can only have root `0` and keep the ordinary check. Shipping such a fixture would change a judge item's check, so it is a follow-up.
- `ERRATA.md` in usaco-bronze Unit 12 and in acsl Units 01 and 05.
- Authored `answer_format` on the four acsl heading cells, `case: sensitive`:
  - `e-008`, `e-014`, `e-016`: the wording nine items already use, "A bit string at its full length, with the 0s on the left kept (`00110`, not `110`)."
  - `e-048`: "A base-2 number, with no base subscript and no leading zeros."
- If `variants-check` refuses a hint because a variant's answer equals its example, the example changes, not the check.
- **Cost:** an answer hint is part of a check's revision, so a student's saved result for these four items resets, and so do their saved variant passes. The author was told and asked for the fix. A statement is not part of a revision (`site/src/lib/revision.ts`), so the eight tree items keep their results.

## Phase C — Editor (site)

- `contentAttributes` in `site/src/scripts/editor.ts` gains `tabindex: '0'`, with a comment that says why.
- `site/e2e/pager.spec.ts` stops excluding `.code-editor` at phone width; that test fails before the change. 
- New browser tests, each asserting first that CodeMirror mounted (`data-editor="codemirror"`) and that the scroller really overflows:
  - axe on a wide and on a tall program;
  - Tab enters the editor once; Escape, then Tab, leaves it.
- `acsl-cases.spec.ts` gains an axe check on a checkpoint item with its solver pasted, the case that was avoided. Its comment is corrected.

## Phase D — Leftovers

- `git rm` the six files of `book1/`. The `TRANSITION` map in `tools/guard.py` and its tests stay.
- `TODO.md` marks the shipped *Python by Projects* work, each line checked against the folders and the log.

## Phase E — Verification

1. The print tests, the axe tests and the accepted `reason_ok` case fail on `main`'s code and pass on the branch. The keyboard test passes on both: it is a regression guard.
2. Each edition of python-concepts, usaco-bronze and acsl builds, and `publish-audit` passes. The three printed listings are read in the built PDF.
3. Solutions execute, judge fixtures pass, and `variants-check`, `cases-check`, hygiene, prereq, coverage and stretch checks pass.
4. Exported bundles before and after differ only in the twelve items, release stamps and timings. Exactly four check revisions change, those of the hint items; the eight tree items keep theirs. The four items' generated variant questions and answers are the same, or the report lists each that was redrawn.
5. The nonzero-root probe of Phase B passes.
6. `scripts/ci-local.sh --all-books` is green.

## Out of scope

New lessons, exercises, units, projects or checkpoints; the PDF release and the site deploy, which are separate steps after merge; the iPad prototype; the progress viewer and mixed review.

## Follow-ups

- **Seven more "a number" hints:** acsl Unit 01 `e-044`, `e-050`, `e-060`, `e-064` (base 7 or 8), Unit 08 `e-004`, `e-022` and Unit 13 `e-004` (truth-table columns). Unit 08 `e-022` and Unit 13 `e-004` come first: their variants can have answers that start with 0, which "a number" invites a student to drop. Each fix resets saved results, and the author agreed to four resets, so the author decides.
- A nonzero-root fixture for the eight tree exercises.

## Errata diagnosis (2-way)

- Claude, inline: the Diagnosis above.
- [codex] gpt-6.3-astra, in plan-review round 1: reproduced the print fault in all three editions and corrected its effect (the code compiles); confirmed the tree and hint faults.

## Plan Review

**Plan gate closed:** [codex] APPROVE (round 3), [opus] APPROVE WITH NITS (round 2, nits folded); no `[OPEN]` items.

### Round 3 (cf3f53d5)

- [codex] `-m gpt-6.3-astra`: **APPROVE**. Both round-2 findings close; it re-ran the probe on all 34 fixtures.

### Round 2 (9222a37c)

- [codex] `-m gpt-6.3-astra`: **REJECT** (1 Must Fix, 1 Should Fix). All other round-1 findings close; both WONTFIX reasons hold.
  1. `[FIXED]` A one-node tree has only root `0` → the probe covers the 25 fixtures with `N > 1`.
  2. `[FIXED]` Exercises 5 and 9 lacked the definition of `root` → added.
- [opus] Opus 5.6: **APPROVE WITH NITS** (3 Nit). It applied Phases A and B to a scratch copy: exactly the six named files leave the baseline, exactly four revisions change, and no variant is redrawn.
  1. `[FIXED]` The keyboard test cannot fail first → stated.
  2. `[FIXED]` Two follow-up hints matter most → listed first.
  3. `[FIXED]` The text around `reason_ok` → included.

### Round 1 (a5205fde)

- [codex] `-m gpt-6.3-astra`: **REJECT** (2 Must Fix, 4 Should Fix).
  1. `[FIXED]` The listings compile, so a compile test proves nothing → exact and `ast` comparison (Phase A).
  2. `[FIXED]` Errata missing for the tree and hint units → added (Phase B).
  3. `[WONTFIX]` Four more base hints → recorded as a follow-up, because each resets saved results.
  4. `[FIXED]` Revision and variant checks were loose → exact counts (Phase E.4).
  5. `[FIXED]` Editor tests → overflow, tall, keyboard and mount assertions (Phase C).
  6. `[FIXED]` Root never defined, nor tested off `0` → defined; probe now, fixture as a follow-up.
- [opus] Opus 5.6: **REJECT** (1 Must Fix, 4 Should Fix, 2 Nit).
  1. `[FIXED]` The publication baseline breaks → six listed files and a stated reason rule (Phase A).
  2. `[WONTFIX]` Three truth-table hints → the same follow-up.
  3. `[FIXED]` `e-048` diagnosis restated; its siblings are in the follow-up.
  4. `[FIXED]` Statements are not in revisions → cost restated.
  5. `[FIXED]` Editor tests, and the avoided checkpoint case → Phase C.
  6. `[FIXED]` Three releases, not one.
  7. `[FIXED]` acsl Unit 02's blank lines → in the diagnosis.

## Content Review

**Content gate closed:** [codex] APPROVE WITH NITS, [opus] APPROVE WITH NITS; no `[OPEN]` items. Both approvals came before the browser tests ran; the report gives those results.

### Review 1 — [codex] gpt-6.1-terra (2027-01-01, 97a8f4ff)
- **Verdict**: APPROVE WITH NITS. Blind solve: all 34 fixtures of the eight tree exercises and all four acsl answers match.
1. `[FIXED]` Unit 01's erratum covers one exercise but says "these questions". Nice to Have. → Response: "this question".

### Review 1 — [opus] Opus 5.6 (2027-01-01, 97a8f4ff)
- **Verdict**: APPROVE WITH NITS. Blind solve: all 34 fixtures and all four acsl answers match. It rendered four books before and after: only the three notebooks that the plan names change.
1. `[FIXED]` The same wording in Unit 01's erratum. Nice to Have.
2. `[FIXED]` The keyboard test checks a single stop only backwards. Nice to Have. → Response: it now checks forwards too.

## Post-Execution Report

**Shipped (2027-01-01).**
All four phases, as planned:

- **Print:** listings in exercise items keep their indentation in every edition (`tools/publish.py`).
  In python-concepts Unit 13, `area`, `volume` and `increment` are back inside their classes; this was read in the built student, student-print and teacher PDFs.
- **Content:** input formats for eight usaco-bronze Unit 12 exercises, answer hints for four acsl items, and four `ERRATA.md` notes.
- **Editor:** a long program's editor is a keyboard stop that axe accepts. Keyboard scrolling already worked before.
- **Leftovers:** the six `book1/` files are gone and `TODO.md` is current.

**Verification.**

| Check | Result |
|---|---|
| Print tests | 7 failed before the fix; afterwards both publication test files pass (51) |
| Editor tests | the 5 axe tests failed on the old editor; all 8 pass on the new one |
| Export before and after (acsl, usaco-bronze) | only the 12 intended items differ; 4 check revisions change; variant questions and answers are the same |
| Nonzero-root probe | 25 fixtures probed, 0 wrong; 9 single-node fixtures skipped |
| Python tests | 7908 passed, 2 skipped; the second group, 85 passed |
| Notebooks, curriculum checks, PDFs and audits of all books | pass; one soft warning, a student-print edition of 439 pages against a target of 400 |
| Site and runner unit tests | 1017 and 144 passed |
| Browser tests, with Lighthouse | 532 passed, 2 skipped |
| Offline site, then its hook tests | 40 passed, 9 skipped; 10 passed |
| Reference solvers in the browser | 5 passed |
| Pre-merge guard | OK |

**Deviations.**

- **`ci-local.sh --all-books` was not green in one run.**
  At `8bc9b171` it passed steps 1 to 5 and the site's unit tests, then stopped in step 6 with 4 browser tests failed, 4 not run and 524 passed.
  The failures were `isolation.spec.ts:75`, `:288` and `:314` (the last two with service workers on) and `math-split.spec.ts:132`.
  They failed again when run alone on the system's Chromium 134, and passed on the same build with Chromium 153, the version that the locked Playwright installs.
  The rest of the script then ran on Chromium 153 at the same commit, with the script's own commands: the whole `e2e`, `e2e:solvers` and the guard, all passing.
  A machine without Playwright's browser needs `pnpm -C site exec playwright install chromium` first.
- The content gate closed before the browser tests and the full CI ran. Nothing but this report changed after CI.

**Follow-ups.**
Those listed under `## Follow-ups`.
In addition, `chromiumPath()` silently falls back to any system Chromium, however old; a version check would report this at once.
The PDF release and the site deploy are separate steps.
