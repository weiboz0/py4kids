# Browser and unit tests of the site and the runner, sorted (sep-020)

Read from `wt-sep20` at 348d5779. Nothing was run: the places come from reading the code.
The unit tests without real books were sorted by what they load, not by reading each body; the tests that read `site/content` or `site/dist` were read in full. Of the browser tests, the helpers were read, and in every spec how each test picks its items and pages; the whole body only where that left the place open.

**Places:** K = py4kids, A = py4aio, S = py4base on a demo book, W = the website's release run. A `?` marks an unsure place.

**Counting:** a row is one test in the source. A test in a loop or `.each` is one row, with its loop named; the runs are more. Four tests loop over books of both repositories and have a K row and an A row, so 1,215 tests give 1,219 rows.

**"Also on real books"**: the test belongs to the shared code, but today it also checks the real books or the real build. Its run on the demo book does not replace that. K, A = the contract suite of the book repository; W = the release run.

| | S | K | A | W | rows |
|---|---|---|---|---|---|
| browser (`site/e2e`, `site/e2e-pwa`) | 266 | 25 | 9 | 3 | 303 |
| live smoke (`site/e2e-live`) | 0 | 0 | 0 | 1 | 1 |
| unit, `site/test` | 764 | 6 | 3 | 2 | 775 |
| unit, `runner/test` | 140 | 0 | 0 | 0 | 140 |
| **together** | 1170 | 31 | 12 | 6 | 1219 |

## Files that hold more than one place

| File | S | K | A | W |
|---|---|---|---|---|
| `site/e2e/acsl-cases.spec.ts` | 12 | 3 | 0 | 0 |
| `site/e2e/acsl-tryits.spec.ts` | 2 | 5 | 0 | 0 |
| `site/e2e/aio-foundations.spec.ts` | 0 | 0 | 2 | 0 |
| `site/e2e/aio-tryits.spec.ts` | 9 | 0 | 1 | 0 |
| `site/e2e/answer-variants.spec.ts` | 12 | 6 | 0 | 0 |
| `site/e2e/build-audit.spec.ts` | 1 | 0 | 0 | 1 |
| `site/e2e/checks.spec.ts` | 21 | 1 | 0 | 0 |
| `site/e2e/math-split.spec.ts` | 2 | 0 | 3 | 0 |
| `site/e2e/phone-width.spec.ts` | 0 | 3 | 3 | 0 |
| `site/e2e/solvers.setup.ts` | 0 | 1 | 0 | 0 |
| `site/e2e/solvers.spec.ts` | 0 | 1 | 0 | 0 |
| `site/e2e/tryit.spec.ts` | 8 | 5 | 0 | 0 |
| `site/e2e-pwa/packages.spec.ts` | 8 | 0 | 0 | 2 |
| `site/e2e-live/smoke.spec.ts` | 0 | 0 | 0 | 1 |
| `site/test/answer-variants.test.ts` | 40 | 1 | 0 | 0 |
| `site/test/dist.test.ts` | 33 | 0 | 1 | 0 |
| `site/test/leak.test.ts` | 9 | 0 | 0 | 1 |
| `site/test/math-split.test.ts` | 19 | 0 | 1 | 0 |
| `site/test/scores.test.ts` | 20 | 1 | 0 | 0 |
| `site/test/site-files.test.ts` | 5 | 0 | 0 | 1 |
| `site/test/slides.test.ts` | 24 | 1 | 1 | 0 |
| `site/test/structure.test.ts` | 2 | 2 | 0 | 0 |
| `site/test/variants.test.ts` | 24 | 1 | 0 | 0 |

## What the demo books need

**A Python demo book** (today python-projects and python-concepts)
1. Unit, checkpoint and project (4 milestones); concept registry with `teaches` markers, step badges, and one concept with no card and no item; glossary, reference.
2. Lesson: turtle figure, block with a mounted `.py` file, prelude block with known output, independent block, block that reads `input()`, code slide that overflows, block that splits into 4 slides, MathML.
3. Cards: typed predict and choice concept cards in one unit, 12 or more.
4. Items: asserts (odd with an answer, even without, one on a checkpoint), expected-output, predict, self-check (odd with an answer, one with a turtle figure), `also_check`, files, a stretch item.
5. Items with 10 cases in each form: given values (a grade ladder, and one with a longer Given block), expression, `observe:`, turtle, stdin, exact whitespace. Try-its of the given, stdin and turtle forms with solution notebooks.
6. Practice pages: one of 12 items, one of about 37, a group whose first item has two `before` blocks (in the middle and at the end), a word found nowhere else, a title too long for 320 px.

**A judged demo book** (today usaco-bronze and acsl)
7. Fixtures items: token-matched, 3 or more cases, a sample and hidden cases, small files.
8. stdin-cases items with solvers: 10 cases, more than 10, and a checkpoint question with several tokens on a line.
9. Short answers: an alias; variants (list, fence and table, a Try-it, an odd exercise with an answer) with `variant-text`; a checkpoint answer; one without variants.
10. A unit with a core program, a core short answer and a stretch item (the 80% rule); a checkpoint with a short intro.

**An aio demo book** (today aio-ml and aio-dl)
11. Lesson in 4 or more parts with preludes; numpy, scikit-learn, one-plot and two-figure blocks; data files read from the root and from two folders; a torch-only block with output; an output image.
12. Practice Sets A, B, C: multiple choice, read-only self-check with an answer, an item with a data file, one without packages.
13. Program cases: bans, required answers, input sets, function arguments, one set with three cases.
14. Try-its: numpy program, plain program in a torch lesson, tuple answer, plot.
15. Review page, mock tests of one and two days, notation page, a page with more than 20 split formulas (also in an answer, a self-check label and cards).

**Builds:** hook build; a book with packages and one without; a PDF release; a demo `books.yaml` and `site.yaml`; the old releases as fixtures.

## Tests that can shrink without a failure

**They read `site/content` or `site/dist` when they load, and skip or pass when it is missing**
- `site/test`: `describe.skipIf` / `it.skipIf` in answer-variants, book-page, cards, checks, dist, leak, mastery, math-split, release, revision, schema-keys, scores, site-files, slides, structure, variants. Without content and builds, 84 of the tests in the table are skipped (`normalise.test.ts:213` skips for another reason: no Python 3.12).
- Worse: book-page, leak, schema-keys, slides and structure catch every error of `loadBooks` and then skip. A **broken** bundle also skips them.
- `scores.test.ts:319` returns, and `structure.test.ts:46` and the last line of `:59` check nothing, when python-concepts is missing.
- `slides.test.ts:322` compares only the books that are there. `dist.test.ts` loses `:176` without an aio item with cases, and `:188`, `:212` without any case item. `leak.test.ts` needs every kind of hidden field (`:270` guards this).
- `variants.test.ts:153-181` skip as a group if one of the four K books is missing.

**Browser tests that skip themselves when an item is not found**
- `aio-foundations.spec.ts:22`, `aio-tryits.spec.ts:25`, `program-cases.spec.ts:22` (whole file), `cases.spec.ts` (all 8), `tryit.spec.ts` (all 13; every unit's Try-it is `?? null`). For K and A these skips should become failures.

**Lists of cases made at load time**
- `acsl-cases.spec.ts:91` (one test for each entry; `:52` guards the numbers), `acsl-tryits.spec.ts:115, 139, 196` (`:98` guards), `phone-width.spec.ts:66` (not made when a deck has no formula or is missing; `:60` guards the aio books).
- No guard of the number: `acsl-cases.spec.ts:436`, `aio-tryits.spec.ts:192`, `headers.spec.ts:26`, `build-audit.spec.ts:143` (they walk what is there), `unit-switcher.spec.ts:125` (longest title), `solvers.setup.ts:12` (checks the two book ids, not the number of solvers).
- `offline.spec.ts:198` checks the kinds that a book has: a kind that is gone is not missed.

**Another test than before, not fewer.** `findItem(...)` and `allItems().find(...)` take the first match in any Python or contest book. Without acsl, "an answer item" is another item or an error. `allItems()` leaves out aio books and Try-its unless asked.

## Old clients built from git (`git archive`)

| Where | Commit | What it takes |
|---|---|---|
| `runner/test/main.test.ts:149` | 8d669409, 2187c82d | `runner-client.ts`, `envelope.ts`, `deploy/` |
| `site/test/helpers/sw-origin.ts:23`, used by `offline-workers.test.ts` (`register(true)`) | 2187c82d | `runner/src`, `site/src` |
| `site/e2e-pwa/packages.spec.ts:97` | 2187c82d | all of `site`, `runner`, `deploy`, the export schema, `books.yaml`; then builds it on **today's** content, lowered to schema 3.3.0 by `deployed-content.ts` |

The third needs more than source fixtures: a demo book that the old site can still build. `deployed-content.ts` knows aio books by the prefix `aio-`.

## Helpers that read book sources or Python tools

| Helper | Reads |
|---|---|
| `e2e/helpers/aio-tryits.ts` | `tools/aio/tests/independent/*.py`; `<book>/units/*/lesson-solutions.ipynb` |
| `e2e/helpers/solver_verdicts.py`, `solvers.setup.ts`, `solvers.spec.ts` | `tools.judge`; solvers and fixtures of the judged books |
| `e2e/helpers/answer-variants.ts` | `site/variant-text/acsl.json`; hand-written solver functions for 20 real items: goes with K, but S tests use its item picker |
| `e2e/helpers/content.ts` | `site/content`; `tools.judge` (`judgeMatch`); `cpython()` in the repository root |
| `e2e/helpers/site.ts` | real ids in BOOKS, AIO_BOOKS, TEMPLATES: has to become data of the repository that runs it |
| `e2e/helpers/aio.ts` | real unit prefixes (`01-F1`, `19-C12`), label `C4-p05`, `beans.csv` with 90 rows |
| in the spec files | `acsl-cases`, `acsl-tryits`, `tryit`, `variants`, `offline`: solvers in `assets/` and solution notebooks; `acsl-cases` also runs `tools.export` |
| `site/test/fixtures/make_aio_cases.py` | makes `fixtures/aio-cases` from the real aio-ml; `tests/test_aio_cases_fixture.py` compares them. In py4base the fixture stays, its maker and that test cannot |

`site/test/fixtures/aio-cases` and `fixtures/revisions` hold copied text of real items: the scan before py4base is public has to cover them.
`site/test/fixtures/structure-allow.json` and the EXPECTED counts of `slides.test.ts` are data about real books inside shared tests.

No TypeScript test imports a helper from `tests/`. `hash_vectors.json`, the export schemas and `case_program_vectors.json` are read from `tools/`.

## Unsure

| Test | Place | Why unsure |
|---|---|---|
| `site/e2e/acsl-cases.spec.ts:436` no fixture file of a converted item is served, and its projection carries no expected fiel | K | the rule is shared, the walk is about real items |
| `site/e2e/acsl-tryits.spec.ts:139` an output with one extra leading space is rejected (line-exact), and the exact output pass | K | one demo Try-it shows the rule |
| `site/e2e/acsl-tryits.spec.ts:154` a program Try-it shows its public sample, and no hidden case output is in the page or its  | K | one demo Try-it shows the rule |
| `site/e2e/answer-variants.spec.ts:160` controls: on each shape of short answer and on a Try-it; none on a checkpoint question or  | K | the "none on a checkpoint/exempt" half is shared |
| `site/e2e/answer-variants.spec.ts:665` ${named(f)} (${f.item.kind === 'try-it' ? 'the reading view' : 'its practice page'}) with  | K | one demo item per markup shape would do |
| `site/e2e/lighthouse.spec.ts:78` Lighthouse: ${name} (${path}) | S | the scores depend on the weight of the real pages |
| `site/e2e/math-split.spec.ts:176` the hidden formulas of a slide that scrolls stay in the slide | A | one demo slide shows the rule |
| `site/e2e/tryit.spec.ts:274` the reference scores 10/10, and a loop that never stops scores lower | K | the time limit is shared behaviour |
| `site/e2e/unit-switcher.spec.ts:125` at 320 px, on the longest-titled entry of the longest-titled book, the open panel stays in | S | the real longest title matters too |
| `site/e2e-pwa/packages.spec.ts:512` the deployed release confirms books after this one has scanned: this one, activated by the | W | two demo books would show it in py4base too |
| `site/e2e-pwa/packages.spec.ts:572` an update cut off between the origins: the new pages beside the old runner still run a Pyt | W | two demo books would show it in py4base too |
| `site/test/leak.test.ts:277` poisons the full set of site books (every `site: true` book in books.yaml) | W | also true of a demo books.yaml |
| `site/test/math-split.test.ts:144` the pieces of every formula in the bundles, joined, are the old row | A | it reads the formulas of all six books |
| `site/test/scores.test.ts:319` shows full bars under unit 3’s title when every unit-3 item is at 100% and every unit-3 ca | K | a demo unit can show the 80% and 100% rule |
| `site/test/structure.test.ts:35` names a book, an entry and a reason on every row, and never python-concepts | K | the allow list (empty today) could be split by book |
| `site/test/structure.test.ts:51` allows every other flat lesson with a reason, and has no stale allow row | S | the same allow list |
| `site/test/variants.test.ts:181` every item offering variants is a case exercise or Try-it with an editor, in python-concep | K | the first half is a shared rule |
| `runner/test/harness-programs.test.ts:125` writes the golden values as CPython does | S | the vectors have to come to the base, not go with aio_tools |

## Every test

### `site/e2e/a11y.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 17 | the gate blocks every WCAG 2.2 AA violation, minor and moderate included | S | tests the gate itself | none | - |
| 27 | axe, ${scheme} > ${name} (${path}) [loop: ['light', 'dark'] as const; Object.entries(TEMPLATES)] | S | template check | one page of every template (TEMPLATES in helpers/site.ts: 22 pages of python-projects, usaco-bronze, acsl, aio-ml, aio-dl) | K, A |
| 46 | axe, ${scheme} > the unit switcher, open (${TEMPLATES.practice}) [loop: ['light', 'dark'] as const] | S | unit switcher | practice page; python-projects/unit-03-turtle-art-studio | - |
| 57 | the math lesson exposes its MathML to the accessibility tree | S | MathML reaches the accessibility tree | lesson with MathML; acsl/unit-08 | - |

### `site/e2e/acceptance.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 35 | §3 short-answer hashing and normalisation: every hash_vectors.json vector, typed and checked through the UI | S | shared behaviour | short-answer item (the first of any book); hash_vectors.json moves with the exporter | - |
| 88 | §3 function-assert isolation: one failing assert does not stop the others, and no assert source reaches the DOM | S | shared behaviour | asserts item without files (first of any book) | - |
| 117 | §3 turtle directives: a closed path passes; open-path allows an open one; no pen-down move and too many moves fail | S | shared behaviour | expected-output item without files, patched into a turtle item | - |
| 163 | §3 mounted asset files: a lesson block runs with its file mounted, and a cell reads the mounted file | S | shared behaviour | turtle lesson block with a mounted .py file (found at run time in python-projects, python-concepts) | - |
| 203 | §3 cumulative lesson state: a prelude block replays its prelude, and again after a forced worker restart | S | shared behaviour | lesson block with a prelude and known output, plus an independent block (found at run time) | - |
| 253 | §3 process state: fixture case 1 mutates modules and seeds random; case 2 of the same item sees none of it | S | shared behaviour | fixtures item with 3+ cases; usaco-bronze | - |

### `site/e2e/acsl-cases.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 52 | every unit 00-15 and checkpoint 01-04 is converted: 68 + 4 stdin-cases items, at least ten stdin cases each | K | counts 68 + 4 converted items of acsl | - | - |
| 91 | every converted reference solver of ${unit} scores N/N in the browser [loop: entries] | K | runs every real solver | - | - |
| 106 | an item with more than ten cases shows N/N and turns its jump-list glyph to passed | S | shared behaviour | stdin-cases item with more than 10 cases, and its solver; acsl/unit-07-lisp ex4 (13) | - |
| 165 | a wrong program on ${target.item.key} shows k/10, the failed inputs and its own output, never the expected one | S | shared behaviour | stdin-cases item with 10 cases, and its solver; first such acsl exercise | - |
| 197 | a partial Check of a checkpoint question is recorded as k/N and shows its percentage in the jump list | S | shared behaviour | checkpoint stdin-cases item, and its solver; acsl checkpoints | - |
| 209 | the line rule on a checkpoint question: tokens split one per line fail exactly the cases with a multi-token line | S | line rule | checkpoint stdin-cases item whose output has several tokens on a line; acsl checkpoint | - |
| 230 | Run on the sample runs a converted item on case 1 and says so | S | shared behaviour | stdin-cases item, and its solver; acsl | - |
| 246 | axe on an ACSL converted exercise's case rows, ${scheme} > the case rows and the verdict pass WCAG 2.2 AA [loop: ['light', 'dark'] as const] | S | shared behaviour | stdin-cases item; acsl | - |
| 261 | a usaco-bronze fixtures exercise still shows the sample-only rows | S | shared behaviour | fixtures item with 3+ short cases; usaco-bronze | - |
| 348 | the 80% rule on ACSL unit 00 (the rendered unit status) > the unit has a core program, a core short answer and a stretch item | S | guards the input of the next three | unit with a core program, a core short answer and a stretch item; acsl/unit-00 | - |
| 354 | the 80% rule on ACSL unit 00 (the rendered unit status) > 7/10 on a core program exercise blocks done | S | 80% rule | the same unit | - |
| 359 | the 80% rule on ACSL unit 00 (the rendered unit status) > 8/10 on it satisfies the rule: done, with the stretch item failed | S | 80% rule | the same unit | - |
| 369 | the 80% rule on ACSL unit 00 (the rendered unit status) > a wrong core short answer blocks done | S | 80% rule | the same unit | - |
| 398 | a passing Check and a correct short answer move the concept strip and the mastery map | S | strip and map; concepts are read with tools.export, so use literals or keep the tools in the base | the same unit, its program and answer attributed to concepts | - |
| 436 | no fixture file of a converted item is served, and its projection carries no expected field | K ? | walks every converted item and its old fixture addresses | one converted item would show the rule | - |

### `site/e2e/acsl-tryits.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 98 | ACSL ships 19 Try-its: 5 program Try-its of 12 line-exact cases and 14 answer Try-its | K | counts the 19 Try-its of acsl | - | - |
| 115 | the program Try-it ${tryitId(f)} (${f.entry}) > its reference solution scores N/N in the reading-view panel, and its starter alone does not [loop: programs] | K | runs every real program Try-it | - | - |
| 139 | the program Try-it ${tryitId(f)} (${f.entry}) > an output with one extra leading space is rejected (line-exact), and the exact output passes [loop: programs] | K ? | runs every real program Try-it against the line rule | the rule itself: a line-exact stdin Try-it | - |
| 154 | a program Try-it shows its public sample, and no hidden case output is in the page or its projection before a Check | K ? | walks all 5 real program Try-its for leaks | stdin Try-it with a public sample | - |
| 196 | the answer Try-it ${tryitId(f)} (${f.entry}): a typed box, no starter block; its answer passes, a wrong one fails [loop: answers] | K | the worked answer of each of 14 real Try-its | - | - |
| 229 | passing ${what} moves the concept strip and the mastery map [loop: [ ['a program Try-it', () => programs.find((f) => f.item.concepts.length > 0)!], ['an answ] | S | strip and map move | stdin Try-it and answer Try-it, each with a concept; acsl | - |
| 263 | axe on an ACSL lesson with Try-its, ${scheme} > the lesson, a program Try-it after a Check and an answer Try-it after a wrong answer pass WCAG 2.2 AA [loop: ['light', 'dark'] as const] | S | axe | lesson with a program Try-it and an answer Try-it; acsl | - |

### `site/e2e/aio-foundations.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 39 | unit > the ${kind}: a program that sets nothing is not passed, a right one is [loop: Object.entries(UNITS); ['Try-it', 'scored item'] as const] | A | items and Try-its of units F2 to F5 with their independent solutions | - | - |
| 58 | the slowest item's Check: the first one on a new page, and two warm ones (design 019 D11) | A | times the slowest real item | - | - |

### `site/e2e/aio-runs.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 17 | a numpy block, a scikit-learn fit, a plot and a file-reading item run on their pages, with no CSP violation | S | the four kinds of run (aioCodeRuns) | aio lesson blocks: numpy, scikit-learn fit, one plot; item that reads a data file; aio-ml F1, C12, C4-p05 | A |
| 24 | data files are found from the book root, and by two relative paths from two folders | S | working folders | aio data file read from the book root and by relative paths from two folders; aio-ml C4, C11 | - |
| 40 | each lesson part is a session of its own: part 2, part 4, then part 2 again; and a dependent block straight after Reset | S | shared behaviour | aio lesson with 4+ parts whose blocks have preludes; aio-ml/12-F6 | - |
| 72 | a two-figure plot is drawn on labelled canvases; the note on plots beyond the limit and a warning are not called errors | S | shared behaviour | runnable aio item with matplotlib; aio-ml | - |
| 93 | what the page says while the first Python loads: words, a bar and the seconds; Stop does not wait for it | S | shared behaviour | runnable aio block with packages; aio-ml | - |
| 123 | packages that cannot be loaded: the page says so at once, and what to do; the next Run tries again | S | shared behaviour | aio numpy block; aio-ml/01-F1 | - |
| 136 | every run says its packages, even none; an undeclared one is named; code for torch says why it is read-only | S | shared behaviour | aio item with no package, a numpy item, a torch-only (read-only) block; aio-ml, aio-dl | - |
| 159 | an earlier block that never ends: the page says so and runs nothing on its half; the next Run tries it again | S | shared behaviour | aio block with a prelude; aio-ml | - |
| 176 | scratch work from before an exercise could run is shown beside its editor, until an attempt of their own or its button removes it | S | shared behaviour | runnable aio item with an old scratch draft; aio-ml | - |
| 210 | Stop, pressed while the data files are on their way, stops the run | S | shared behaviour | aio item with a data file; aio-ml C4-p05 | - |
| 235 | a check file of a later release, of a kind this page does not know: Run still works, with its packages and files | S | shared behaviour | aio item with a data file; aio-ml C4-p05 | - |
| 242 | Check on such a file asks for a reload and records nothing, for a program and for a typed answer | S | shared behaviour | asserts item without cases and a short-answer item (allItems() without the aio books: today of a Python/contest book) | - |

### `site/e2e/aio-tryits.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 39 | a program: its data in view, partly right, then right; the strip and the contents move, and no solution is asked for | S | shared behaviour | aio program Try-it with several answers, data, and a partly right program; f1-try-broadcasting | - |
| 82 | other values: the changed lines are marked, and the example comes back with its data still open | S | shared behaviour | aio Try-it with input sets; f1-try-broadcasting | - |
| 95 | a short answer: the form beside the field, wrong, then right with or without its spaces, and no Python | S | shared behaviour | aio short-answer Try-it (tuple, free spacing); c7-try-torch-tensors | - |
| 114 | a lesson whose code needs PyTorch: a plain program still runs, and the page does not say otherwise | S | shared behaviour | aio lesson that needs torch, with a plain program Try-it; c7-try-python-inheritance | - |
| 124 | a plot is graded by what was drawn | S | shared behaviour | aio Try-it graded by its plot; f1-try-matplotlib-basics | - |
| 131 | the map opens the box, and the practice page has none of them | S | shared behaviour | aio unit with Try-its and practice items | - |
| 152 | the slides hold each statement, and no code of a starter | S | shared behaviour | aio slides of a lesson with Try-its | - |
| 163 | without JavaScript > the statement, the data, the starter and the form can be read | S | shared behaviour | aio program and answer Try-its, without script | - |
| 177 | scheme > ${scheme}: axe finds nothing in a lesson with a checked program and a checked answer [loop: ['light', 'dark'] as const] | S | axe | aio program and answer Try-its | - |
| 192 | phone > at ${width} px no lesson with Try-its is wider than the screen, before a Check and after [loop: [360, 390]] | A | walks every aio lesson with Try-its at phone width | the last step only: one aio Try-it at 360 and 390 px | - |

### `site/e2e/aio.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 66 | an aio-ml lesson reads as titled parts, its code shown with Run | S | shared behaviour | aio lesson in titled parts with runnable code; aio-ml/06-C1 | - |
| 92 | the slides step across a part boundary, and a reload resumes on the same slide | S | shared behaviour | aio deck across a part boundary; aio-ml/06-C1 | - |
| 130 | a Set A multiple-choice item: a wrong letter, then the right one, and its answer after the attempt | S | shared behaviour | aio Set A multiple-choice item with an after-attempt answer; aio-ml | - |
| 161 | a Set A self-check item unlocks its answer on its checklist alone (no Run) | S | shared behaviour | aio Set A read-only self-check item with an answer; aio-ml | - |
| 182 | a Set B item never offers an answer | S | shared behaviour | aio Set B item; aio-ml | - |
| 194 | an aio-dl torch block shows its output with no Run button, and an output image shows where a block has one | S | shared behaviour | read-only torch block with output; block with an output image; aio-dl | - |
| 232 | a review page keeps its "Self-quiz answers" collapsed until opened | S | shared behaviour | aio review page with "Self-quiz answers"; either aio book | - |
| 260 | mock test ${test_}: points, grouped by day, attemptable as self-check, with no answer [loop: [['aio-ml', 'r1-001'], ['aio-dl', 'r2-001']] as const] | S | mock-test template | aio mock tests with points, one and two days; aio-ml/r1-001, aio-dl/r2-001 | A |
| 302 | the notation page, linked from the book page | S | notation template | notation page linked from the book page; both aio books | A |

### `site/e2e/answer-variants.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 160 | controls: on each shape of short answer and on a Try-it; none on a checkpoint question or an exempt short answer | K ? | controls on 20 named real items | each shape of short answer; a checkpoint answer; an exempt answer | - |
| 187 | the switch replaces the whole statement and the wrap restores it: ${named(f)} [loop: [CODE, LIST, COLOUR, TRYIT, FENCE, TABLE, CHOICES, OPERATORS, MACHINE, NETLIST, PROGRAM, C] | K | each of 19 real items | - | - |
| 226 | a list stays a list: Which Is Largest? keeps its three bullets in their own context | S | shared behaviour | variants statement with a bullet list; acsl/unit-01 e-052 | - |
| 268 | ${what}, ${named(f)}: switch, a wrong and a right answer to what is shown, Back [loop: SHAPES] | K | 18 real shapes, answered by solver functions for these items | - | - |
| 301 | checking: a wrong and a right answer to every variant, ${named(f)} [loop: [CODE, LIST, COLOUR, TRYIT, FENCE, TABLE, CHOICES, OPERATORS, MACHINE, NETLIST, PROGRAM, C] | K | each variant of 19 real items, answered by solver functions | - | - |
| 316 | by keyboard: Tab to "Check these values", Enter; focus stays on the pressed button; Enter in the box is a new line | S | keyboard | short answer with variants; acsl/unit-05 e-012 | - |
| 341 | an empty answer is asked for; every switch clears the box and the verdict | S | shared behaviour | short answer with variants; acsl/unit-05 e-012 | - |
| 365 | the first fetch locks switching and submission; nothing is recorded | S | fetch lock | short answer with variants; acsl/unit-05 e-012 | - |
| 386 | a pending check locks the switch: the verdict belongs to the version it was typed for | S | shared behaviour | short answer with variants; acsl/unit-05 e-012 | - |
| 434 | a failed fetch (${what}) keeps the question and the typed answer, and the next press tries again [loop: [ ['a server error', (r: Route) => r.fulfill({ status: 503, body: 'down' })], ['no network] | S | failed fetch | short answer with variants; acsl/unit-05 e-012 | - |
| 462 | a variants file that is not this page's (${what}) shows the reload note, keeps variant 1 and records nothing [loop: [ ['a 404', (r: Route) => r.fulfill({ status: 404, contentType: 'text/plain', body: 'not f] | S | stale variants file | short answer with variants; acsl/unit-05 e-012 | - |
| 508 | practice only: variant answers move no event, attempt, status, score or export; the authored Check does | S | practice only | short answer with variants; acsl/unit-05 e-012; and a Try-it with variants (u01t01) | - |
| 547 | no answer request: a locked odd exercise stays locked through variants, and its own Check still unlocks it | S | shared behaviour | odd exercise with variants and an after-attempt answer; acsl/unit-01 e-040 | - |
| 581 | a reveal that lands while a variant is shown stays hidden until variant 1 returns | S | shared behaviour | odd exercise with variants and an after-attempt answer | - |
| 598 | the "also check" boxes are hidden and record nothing on a variant, and work on variant 1 | S | shared behaviour | short answer with variants, patched with also_check | - |
| 631 | the feedback line survives a reload before any fetch, and a new version starts it again | S | shared behaviour | short answer with variants; acsl/unit-05 e-012 | - |
| 665 | axe with a variant shown, ${scheme} > ${named(f)} (${f.item.kind === 'try-it' ? 'the reading view' : 'its practice page'}) with each verdict passes WCAG 2.2 AA [loop: ['light', 'dark'] as const; [LIST, TRYIT, FENCE, TABLE, CHOICES, OPERATORS, MACHINE, NETLIST, PROGRAM, CASES, LISP, PS] | K ? | axe on 17 real items | axe on one statement with a fence, table and list | - |
| 683 | at phone width > ${what}, ${named(f)}: no version makes the page scroll sideways [loop: SHAPES] | K | phone width of every shape of real statement | - | - |

### `site/e2e/build-audit.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 143 | build audit of dist/ > no absolute URL in any load context; only allowlisted hyperlinks; no style attribute | W | audits every file of the real build (design 020 section 5); also run it on the demo site | none | - |
| 188 | build audit of dist/ > the scanner catches each kind of load it looks for | S | tests the scanner | none | - |

### `site/e2e/cases.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 83 | Medal Ladder (unit 3, Exercise 5): ten test cases > the Given panel is locked and labelled, and the editor holds only the body | S | case rows and the Given panel | given-values exercise with 10 cases (Medal Ladder: one integer, four grades); python-concepts/unit-03-decisions | - |
| 97 | Medal Ladder (unit 3, Exercise 5): ten test cases > a correct ladder scores 10/10 and print("Gold") only its Gold cases, one row per case | S | case rows and the Given panel | given-values exercise with 10 cases (Medal Ladder: one integer, four grades); python-concepts/unit-03-decisions | - |
| 114 | Medal Ladder (unit 3, Exercise 5): ten test cases > re-assigning score is reported, not scored | S | case rows and the Given panel | given-values exercise with 10 cases (Medal Ladder: one integer, four grades); python-concepts/unit-03-decisions | - |
| 122 | Medal Ladder (unit 3, Exercise 5): ten test cases > a timed-out case fails alone; the other nine are scored | S | case rows and the Given panel | given-values exercise with 10 cases (Medal Ladder: one integer, four grades); python-concepts/unit-03-decisions | - |
| 132 | Medal Ladder (unit 3, Exercise 5): ten test cases > Stop records no score: the event has fewer than 10 case results | S | case rows and the Given panel | given-values exercise with 10 cases (Medal Ladder: one integer, four grades); python-concepts/unit-03-decisions | - |
| 151 | progress on the current check revision > an imported pre-cases pass shows "passed an earlier version" and is not counted | S | progress file from before the cases | given-values exercise with 10 cases (Medal Ladder: one integer, four grades); python-concepts/unit-03-decisions | - |
| 200 | Medal Ladder progress after a Check > the strip, the map and the practice list move after a Check and survive a reload | S | strip, map and list | given-values exercise with 10 cases (Medal Ladder: one integer, four grades); python-concepts/unit-03-decisions | - |
| 239 | axe on the practice page with case results, ${scheme} > the Given panel, the case rows and the verdict pass WCAG 2.2 AA [loop: ['light', 'dark'] as const] | S | axe | given-values exercise with 10 cases (Medal Ladder: one integer, four grades); python-concepts/unit-03-decisions | - |

### `site/e2e/checks.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 31 | fixtures, token-based (usaco): the same reflowed output is accepted, as tools/judge.py rules | S | shared behaviour | token-matched fixtures item with several tokens on a line; usaco-bronze (also runs tools/judge.py) | - |
| 54 | the sample runs first with its input and expected output shown; no hidden case's output reaches the DOM | S | shared behaviour | fixtures item with a sample and 2+ hidden cases; usaco-bronze | - |
| 83 | a case over budget is listed as skipped, never run, and left out of the event's cases | S | shared behaviour | fixtures item with 3+ cases; usaco-bronze | - |
| 104 | Stop ends a long fixture check: the running case stops and the rest are listed as not run | S | shared behaviour | fixtures item with 3+ cases; usaco-bronze | - |
| 122 | the largest fixture check (timing) | K | times the largest real fixture check | - | - |
| 144 | expected-output: the program runs and its stdout is compared by hash (pass and fail) | S | shared behaviour | expected-output item | - |
| 159 | predict: the real program's output, typed, passes; a wrong prediction fails | S | shared behaviour | predict item | - |
| 184 | answer with aliases (acsl unit 4 e-024): `^` typed for `↑` is accepted | S | shared behaviour | short answer with an alias; acsl/unit-04 e-024 | - |
| 203 | expected-output with whitespace: exact (python-concepts u01e14a): printing a real tab passes; a literal backslash-t or spaces fail | S | shared behaviour | exact-whitespace cases item with Given names; python-concepts/unit-01 u01e14a | - |
| 227 | answer with whitespace: exact — Tab types a tab, spacing counts, Escape then Tab leaves the box | S | shared behaviour | short-answer item (patched to exact whitespace) | - |
| 266 | asserts: a verdict per test, never the source | S | shared behaviour | asserts item with 2+ lines | - |
| 283 | self-check: a checklist with no automatic verdict, and the "cannot check this" notice | S | shared behaviour | unit self-check item | - |
| 296 | also_check: the requirements the check cannot see are listed beside the automatic check | S | shared behaviour | automatic item with also_check | - |
| 305 | the turtle rule: three verdicts and the drawing; an open path fails "closed path" | S | shared behaviour | expected-output item, patched into a turtle item | - |
| 323 | an odd exercise's answer: absent before an attempt and after opening the editor, shown after a FAILED Check (${variant}) [loop: [['an asserts Check', false], ['a 10-case Check', true]] as const] | S | shared behaviour | odd exercise with an after-attempt answer: one with asserts, one with 10 cases | - |
| 362 | an even exercise never shows an answer, even after a Check | S | shared behaviour | even asserts exercise | - |
| 377 | an odd self-check exercise's answer shows after a Run plus the checklist marked done, not before | S | shared behaviour | odd self-check exercise with an answer | - |
| 406 | the code editor raises zero CSP violations while it is opened, typed in, scrolled and highlighted | S | shared behaviour | asserts item with a starter | - |
| 436 | a Check writes an event with its cases and keeps the code only in the attempt store | S | shared behaviour | checkpoint asserts item | - |
| 459 | the reading view: Run shows output, a prelude block replays its prelude, Reset clears, input() reads the box | S | shared behaviour | lesson with a prelude block; lesson block that reads input(); python book found at run time, usaco-bronze/unit-01 | - |
| 504 | a check that runs out of time says so (expected-output and asserts), not "stopped with an error" | S | shared behaviour | single expected-output item and single asserts item; python-concepts | - |
| 525 | asserts: a program that defines the function and then raises does not pass ([sol] content review) | S | shared behaviour | asserts item | - |

### `site/e2e/concept-strip.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 67 | the strip under unit 3’s title lists every concept the unit introduces | S | shared behaviour | unit that introduces and practises concepts; python-concepts/unit-03-decisions | - |
| 94 | a card review moves unit 3’s strip and the book map, and both survive a reload | S | shared behaviour | unit with cards attributed to its concepts; python-concepts/unit-03-decisions | - |
| 122 | a fresh device requests no mastery.json on the unit and book pages; after a review both do | S | shared behaviour | the same unit | - |
| 143 | the map lists a concept with no attributed evidence as "no practice yet" | S | shared behaviour | registry concept with no card and no item (found at run time in 3 books) | - |
| 161 | every concept of the registry is on the map | S | shared behaviour | book with a concept registry; python-concepts | K, A |
| 169 | axe on the strip and the map, ${scheme} [loop: ['light', 'dark'] as const] | S | axe | the same unit | - |

### `site/e2e/envelope-version.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 13 | the runner answers versions 2 to 5 each in its own (runs, Checks, cases, Reset, Stop, offline messages), and any other with version-mismatch | S | runner protocol | none (any site page) | - |

### `site/e2e/headers.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 26 | every HTML page is served with the CSP and the other _headers headers | S | server and _headers | any build; walks all its pages | W |
| 73 | zero CSP violations and no style attribute: ${name} (${path}) [loop: Object.entries(PAGES)] | S | template check | one page of every template, a reference page, slides with MathML | K, A |
| 117 | the CSP listener reports a deliberately injected inline script and inline style | S | tests the listener | none (home page) | - |

### `site/e2e/isolation.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 75 | the runner iframe cannot read the site's IndexedDB or localStorage | S | shared behaviour | none (home page) | - |
| 125 | the runner ignores a message from a wrong origin, and a valid-looking one from another window on the site origin | S | shared behaviour | none (home page) | - |
| 162 | the site drops a reply from a wrong origin, from another runner-origin window, with an unknown id, and an invalid envelope | S | shared behaviour | none (home page) | - |
| 235 | name [loop: [false, true]] | S | shared behaviour | lesson with a runnable block; python-projects/unit-03-turtle-art-studio | - |
| 277 | zero CSP violations on the runner page while Pyodide loads and runs (a lesson run, a check, turtle) | S | shared behaviour | fixtures item, short answer, turtle lesson; usaco-bronze and python-projects/unit-03-turtle-art-studio | - |

### `site/e2e/journey.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 31 | ${book}: catalog, lesson, slides, cards, checklist, search, persistence, no network [loop: Object.entries(BOOKS)] | S | user journey, one test for each of 4 books | a demo book with turtle figures and checklists; a judged demo book without them; a MathML lesson; typed predict and choice concept cards in one unit | K |

### `site/e2e/lighthouse.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 78 | Lighthouse: ${name} (${path}) [loop: Object.entries(PAGES)] | S ? | page budgets | catalog, book page, turtle lesson, card deck; python-projects | W |

### `site/e2e/math-split.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 117 | without script > on a wide line nothing moves: every page of the aio books, with its answers | A | every page of both aio books; needs more than 600 split formulas | - | - |
| 132 | without script > a screen reader and a copy get each formula once | S | shared behaviour | aio pages with split formulas in text, in an answer and in a self-check label; aio-ml/12-F6, aio-dl/B2-023 | - |
| 164 | on a wide line nothing moves in a card, front or back | A | every card with a formula of both aio books | - | - |
| 176 | the hidden formulas of a slide that scrolls stay in the slide | A ? | more than 20 slides of two real decks | deck with a scrolling slide that holds a split formula | - |
| 203 | axe finds nothing on a page with many split formulas at phone width | S | axe | page with more than 20 split formulas; aio-ml/12-F6 | - |

### `site/e2e/packages.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 79 | wheels load from their own folder, only for a page that asks, and the figures come back as images | S | runner and packages | none (home page; the runner with its packages) | - |
| 109 | a wrong sha256 is refused, and so are a missing wheel and a missing lockfile; the next request tries again | S | runner and packages | none (home page; the runner with its packages) | - |
| 149 | the network is sealed once the packages are loaded | S | runner and packages | none (home page; the runner with its packages) | - |
| 176 | a slow load outlasts the limit while bytes arrive; a stalled one ends at it | S | runner and packages | none (home page; the runner with its packages) | - |
| 210 | Stop answers at once while packages load, and the worker is ready for the next Run | S | runner and packages | none (home page; the runner with its packages) | - |
| 235 | the page prewarms its set; a worker is chosen by its set, at most two with pandas | S | runner and packages | none (home page; the runner with its packages) | - |
| 261 | a cases check streams its cases, and the first timeout ends it | S | runner and packages | none (home page; the runner with its packages) | - |
| 284 | Stop ends a cases check, and so does a program that ignores the interrupt | S | runner and packages | none (home page; the runner with its packages) | - |
| 304 | warm latencies (design 019 D11): ten cases, and a second practice Run | S | runner and packages | none (home page; the runner with its packages) | - |

### `site/e2e/pager.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 118 | one item is visible on load (the first); #<anchor> and #<anchor>-h deep links show that item | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 144 | a jump-list choice pushes history (Back, Forward); Previous / Next replace it | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 164 | after Next ×3 from a fresh visit, one Back leaves the page | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 177 | focus moves to the item heading on a control or a list choice; the heading reads "4 of 12" | S | shared behaviour | practice page with 12 items; python-projects/unit-03-turtle-art-studio | - |
| 208 | a Check passed on item 2 survives a jump to item 5 and back; the list shows ✓, kept after a failed re-check | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 236 | a check started on item 2, then a jump to item 5: "checking…" in the list, then the live region announces it | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 255 | Stop pressed on item 2 after a jump away and back: "checking…" clears and the outcome is said | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 286 | a runner failure (its origin blocked) on a hidden item: "checking…" clears and "Could not check" is announced | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 299 | "Skip to the exercise", the list's first link, takes the keyboard past the list to the item heading | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 317 | the skip link on item 5 (#main) keeps item 5 shown | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 331 | a passing check whose save fails: no ✓, the not-saved note on the item, and "Passed, but not saved" when hidden | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 361 | a correct typed answer whose save fails: "checking…" clears, no ✓, the not-saved note | S | shared behaviour | short answer on a page with 2+ items (first of any book) | - |
| 384 | a self-check ticked to done shows ✓; an also_check list ticked on a failed automatic item shows • | S | shared behaviour | page with a self-check item; automatic item with also_check | - |
| 416 | a group whose first item has two before blocks: one group, both blocks with the first item, the next item's kicker from the heading | S | shared behaviour | group whose first item has two before blocks, once in the middle and once at the end; python-projects unit-04, unit-05 | - |
| 443 | group kickers: an item in the middle of a group shows its group heading; the list shows the groups | S | shared behaviour | group "Challenge" with a stretch item; project with 4 milestones; python-concepts unit-12, project-01 | - |
| 466 | the intro: above the first item; on later items "About these exercises", open for short checkpoint rules | S | shared behaviour | checkpoint with a short intro; usaco-bronze/checkpoint-04 | - |
| 480 | resume: item 3 reached by Next is saved and "Continue" lands on it | S | resume | practice page with 5+ items; python-concepts/unit-01 | - |
| 515 | a search for words unique to a later exercise links to that exercise and lands on it | S | search | item after the third with a word found nowhere else (searched at run time in all books) | - |
| 540 | print shows every item and hides the pager chrome | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 553 | two checks ending on hidden items at once are both announced | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 570 | phone width: the list is a collapsed <details>, no horizontal scroll | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 586 | wide width: the side list is open, sticky and scrolls on its own | S | shared behaviour | long practice page (37 items); python-concepts/unit-10 | - |
| 608 | without JavaScript > every item is visible and no pager chrome shows | S | without script | practice page with 5+ items; python-concepts/unit-01 | - |
| 620 | axe on the pager (${scheme}): the list open and closed, wide and phone width [loop: ['light', 'dark'] as const] | S | axe | the long page and a project page; python-concepts | - |
| 646 | the pager raises zero CSP violations | S | CSP | practice page with 5+ items; python-concepts/unit-01 | - |

### `site/e2e/phone-width.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 40 | book > ${book}: every page fits [loop: Object.entries(BOOKS)] | K | every page of 4 books | one narrow-page check is in other tests | - |
| 40 | book > ${book}: every page fits [loop: Object.entries(BOOKS)] | A | every page of 2 books | - | - |
| 60 | ${book}: ${least.cards} or more cards have a formula [loop: Object.entries(BOOKS)] | K | number of cards with a formula, 4 books | - | - |
| 60 | ${book}: ${least.cards} or more cards have a formula [loop: Object.entries(BOOKS)] | A | number of cards with a formula, 2 books | - | - |
| 66 | ${book}: every card with a formula fits, front and back [loop: Object.entries(BOOKS)] | K | every card with a formula; today no K book has one, so no test is made | - | - |
| 66 | ${book}: every card with a formula fits, front and back [loop: Object.entries(BOOKS)] | A | every card with a formula, 2 books | - | - |

### `site/e2e/program-cases.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 91 | Set B: the bans before any Check, then every case, the required answers and the checklist decide "passed" | S | program cases with our own right and wrong programs, not every item | aio item (Set B) with bans, required answers and a checklist; F1-p03 | - |
| 142 | every box ticked with a required answer missing is not passed | S | program cases with our own right and wrong programs, not every item | aio item with required answers (presence); F1-p03 | - |
| 152 | a banned tool scores zero; a reassigned input is not scored at all; each says why | S | program cases with our own right and wrong programs, not every item | aio item with a ban and Given names; F1-p03 | - |
| 164 | Set A: not set yet, not reached and a wrong value in words; the solution only after an attempt | S | program cases with our own right and wrong programs, not every item | aio Set A item with several answers and a solution; F1-p01 | - |
| 192 | Try other values steps over the sets; Run and "Check these values" on one record nothing | S | program cases with our own right and wrong programs, not every item | aio item with several input sets; F1-p03 | - |
| 227 | a function item: its arguments in a panel of their own, every set in one Check | S | program cases with our own right and wrong programs, not every item | aio function item with arguments; C1-p10 | - |
| 242 | an item with one input set and three cases reaches "passed", and offers no other values | S | program cases with our own right and wrong programs, not every item | aio item with one input set, three cases and a file; C4-p16 | - |
| 254 | Stop midway keeps what was answered and is never scored; a loop that never ends costs one time limit | S | program cases with our own right and wrong programs, not every item | aio item with several sets; F1-p03 | - |
| 283 | scheme > ${scheme}: axe finds nothing, with a partly right Check and a set's values shown; the keyboard is enough [loop: ['light', 'dark'] as const] | S | program cases with our own right and wrong programs, not every item | aio item with sets and checklist | - |
| 307 | phone > at phone width nothing is wider than the screen | S | program cases with our own right and wrong programs, not every item | aio items at phone width | - |
| 322 | pictures ${size} > ${size}: the states of an item [loop: [['desktop', { width: 1280, height: 900 }], ['phone', { width: 375, height: 740 }]] as con] | S | program cases with our own right and wrong programs, not every item | pictures, only with PY4KIDS_SHOTS | - |

### `site/e2e/progress-io.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 88 | export, clear storage, import: the mastery map and the resume link come back | S | shared behaviour | deck, cards (12+) and a resume link; python-projects/unit-03-turtle-art-studio | - |
| 159 | export through the save-file picker, with code attempts only when ticked; cancelling saves nothing | S | shared behaviour | deck; python-projects/unit-03-turtle-art-studio | - |
| 232 | a malformed, unknown-schema or oversized file is refused with a message, and nothing changes | S | shared behaviour | deck; python-projects/unit-03-turtle-art-studio | - |
| 272 | axe on the catalog with the export and import controls (${scheme}) [loop: ['light', 'dark'] as const] | S | axe | none (home page) | - |

### `site/e2e/recorder.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 21 | a clean page passes, and each kind of leak fails the no-network assertions | S | tests the recorder | none (home page) | - |

### `site/e2e/review-fixes.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 14 | each slide of a split block has its own key, in the page and in its slide event | S | shared behaviour | lesson block that splits into 4 slides; acsl/unit-12 | - |
| 32 | a code slide that overflows shows a scroll cue until it is scrolled to the end; a short one shows none | S | shared behaviour | code slide that overflows, and a short one; python-projects/unit-05 | - |
| 63 | the mastery map is collapsed on a fresh book page and opens once a card is reviewed | S | shared behaviour | book with cards; python-projects | - |
| 90 | the resume link names the kind of page it returns to | S | shared behaviour | practice page; python-projects/unit-03-turtle-art-studio | - |

### `site/e2e/runner-unisolated.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 14 | §3 interrupt, isolation disabled: without cross-origin isolation a hang is stopped by restarting the worker | S | runner | none (home page) | - |

### `site/e2e/runner.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 22 | the runner loads under the site COEP; the site, runner page and worker are cross-origin isolated | S | runner | none (home page) | - |
| 66 | a run prints its output; a lesson session keeps its state | S | runner | none (home page) | - |
| 74 | input() reads stdin, and at the end of input raises EOFError as in CPython | S | runner | none (home page) | - |
| 84 | a hang is stopped by the SharedArrayBuffer interrupt, and the session survives | S | runner | none (home page) | - |
| 106 | a loop that swallows the interrupt is stopped by the grace restart | S | runner | none (home page) | - |
| 122 | the Stop button interrupts a running check | S | runner | none (home page) | - |
| 134 | reset clears a lesson session | S | runner | none (home page) | - |
| 144 | two checks share no process state (module globals, builtins, sys.path, random) | S | runner | none (home page) | - |
| 165 | checks grade fixtures (line-exact and token), asserts and the turtle rule | S | runner | none (home page) | - |
| 191 | at most three Python workers exist while checks and a lesson run | S | runner | none (home page) | - |
| 240 | §3 recursion depth and float formatting match CPython (20 fixed expressions, CPython run at test time) | S | runner | none (home page) | - |
| 253 | cold and warm Pyodide boot under Chromium CPU throttling x4 (recorded) | S | runner | none (home page) | - |

### `site/e2e/sections.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 58 | ${book}: the sampled lesson shows its opening, bands and cards [loop: Object.entries(SAMPLES)] | S | one sampled lesson for each of 6 books | sectioned lesson of a Python, a judged and an aio demo book | K, A |
| 85 | python-concepts unit 3: concept chips with registry names, and step badges | S | shared behaviour | sectioned lesson with concept cards and steps; python-concepts/unit-03-decisions (teaches markers, step badges) | - |
| 106 | the contents list every band and titled card; every anchor resolves; it sits on the left | S | shared behaviour | sectioned lesson with concept cards and steps; python-concepts/unit-03-decisions | - |
| 130 | scrolling marks the card in view (aria-current="location") and opens its band | S | shared behaviour | sectioned lesson with concept cards and steps; python-concepts/unit-03-decisions (4+ cards) | - |
| 146 | a band collapses to its cards and opens again | S | shared behaviour | sectioned lesson with concept cards and steps; python-concepts/unit-03-decisions | - |
| 163 | at 360 px the contents are a "Contents" disclosure above the article, with no horizontal scroll | S | phone width | sectioned lesson with concept cards and steps; python-concepts/unit-03-decisions; then the sampled lessons of all 6 books | K, A |
| 193 | without JavaScript > the full contents show and the sections render | S | shared behaviour | sectioned lesson with concept cards and steps; python-concepts/unit-03-decisions | - |
| 227 | practice: the jump list is the left column at >= 1100 px and a closed disclosure below | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 247 | practice: the ✓ indicator appears after a Check, and after a reload | S | shared behaviour | practice page with 5+ items; python-concepts/unit-01 | - |
| 264 | practice: a self-check ticked part way shows •, then ✓, kept after a reload | S | shared behaviour | self-check item on a page with 2+ items | - |
| 282 | axe on the sectioned reading view and its contents (${scheme}), wide and phone [loop: ['light', 'dark'] as const] | S | axe | sectioned lesson with concept cards and steps; python-concepts/unit-03-decisions; an aio and an ACSL lesson | K, A |
| 301 | the sectioned pages raise zero CSP violations | S | CSP | the sampled lessons; slides | K, A |

### `site/e2e/solvers.setup.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 12 | CPython verdicts for every reference solver case (tools/judge.py) | K | CPython verdicts for every solver of usaco-bronze and acsl | - | - |

### `site/e2e/solvers.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 67 | reference solvers in Pyodide match tools/judge.py: shard ${shard + 1} of ${SHARDS} [loop: loop] | K | every reference solver of usaco-bronze and acsl (4 shards) | - | - |

### `site/e2e/tryit.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 122 | unit 3: a Try-it in the reading view > it sits in a "Try it" panel inside its concept card, with the Given panel, editor, Run and Check | S | shared behaviour | given-values Try-it with its solution notebook; python-concepts/unit-03-decisions | - |
| 136 | unit 3: a Try-it in the reading view > the reference scores 10/10 and a hard-coded answer lower; the strip and the contents move | S | shared behaviour | given-values Try-it with its solution notebook; python-concepts/unit-03-decisions | - |
| 168 | unit 3: a Try-it in the reading view > the book map links the Try-it to its panel | S | shared behaviour | given-values Try-it with its solution notebook; python-concepts/unit-03-decisions | - |
| 178 | unit 3: a Try-it in the reading view > the practice page does not list it, and its count leaves it out | S | shared behaviour | given-values Try-it with its solution notebook; python-concepts/unit-03-decisions | - |
| 190 | unit 1: the stdin input Try-it > a correct input() program scores 10/10 | S | shared behaviour | stdin Try-it; python-concepts/unit-01 | - |
| 200 | unit 6: a turtle Try-it > a correct drawing scores 10/10, and a wrong side lower | S | shared behaviour | turtle Try-it; python-concepts/unit-06 u06t01 | - |
| 258 | ${unit}: a case-backed Try-it in the reading view (plan tryit-002) > the reference scores 10/10, and a hard-coded answer lower [loop: [ ['unit 1', unit1Given, 'a given-values Try-it beyond u01t01'], ['unit 2', unit2Given, 'a] | K | reference solutions of units 1 and 2 | - | - |
| 274 | unit 4: a loop Try-it in the reading view (plan tryit-002) > the reference scores 10/10, and a loop that never stops scores lower | K ? | reference solution of unit 4, and a loop that never stops | while-loop Try-it | - |
| 336 | ${unit}: a case-backed Try-it in the reading view (plan tryit-003) > the reference scores 10/10, and ${what} lower [loop: [ ['unit 5', unit5Given, 'a given-values Try-it', hardCoded, 'a hard-coded answer'], ['uni] | K | reference solutions of units 5, 7, 8 and 9 | - | - |
| 354 | unit 6: the turtle-basics Try-it (plan tryit-003) > a correct drawing scores 10/10, and a wrong pen size or colour lower | K | reference solution of u06t03 | - | - |
| 410 | ${unit}: a case-backed Try-it in the reading view (plan tryit-004) > the reference scores 10/10, and ${what} lower [loop: [ ['unit 10', unit10Expr, 'the three_rounds Try-it u10t01', [hardCodedCall], 'a function t] | K | reference solutions of units 10 to 13 | - | - |
| 435 | axe on a lesson with a Try-it, ${scheme} > the panel, its editor and its case rows pass WCAG 2.2 AA [loop: ['light', 'dark'] as const] | S | axe | given-values Try-it with its solution notebook; python-concepts/unit-03-decisions | - |
| 449 | at phone width > a lesson with a Try-it has no horizontal scroll at 360 px | S | phone width | given-values Try-it with its solution notebook; python-concepts/unit-03-decisions | - |

### `site/e2e/unit-switcher.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 36 | a unit page: every entry listed; exactly one marked, "page", linking here; the next unit is a click away | S | shared behaviour | book with 3+ entries; python-concepts/unit-03-decisions | - |
| 53 | its practice page: the summary names the unit; the mark is "true" and leads to the reading page | S | shared behaviour | unit with a practice page; python-concepts/unit-03-decisions | - |
| 62 | aio: a mock test is marked "page" on its own page; a unit "true" on its review page | S | shared behaviour | aio mock test and aio review page; aio-dl | - |
| 77 | book-level pages read "Units" with no mark; the home page has no unit switcher | S | shared behaviour | book page and reference page; python-concepts, acsl | - |
| 88 | by keyboard: Tab to the summary, Enter opens it, Tab enters the list | S | shared behaviour | unit page | - |
| 99 | one switcher open at a time: opening the unit switcher closes the book switcher | S | shared behaviour | unit page; two or more books | - |
| 115 | with JavaScript disabled > it opens and its links work | S | shared behaviour | unit page | - |
| 125 | at 320 px, on the longest-titled entry of the longest-titled book, the open panel stays in the viewport | S ? | longest title | entry with a title too long for 320 px (today the longest of all books) | W |

### `site/e2e/variants.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 268 | controls > present on case exercises and Try-its; absent on a checkpoint question, a typed exercise and a fixtures exercise | S | shared behaviour | one item of each case form (given, expression, observe, turtle, stdin), a checkpoint question, a typed answer, a fixtures item; python-concepts, acsl, usaco-bronze | - |
| 294 | controls > each selection shows the case's full Given block and leaves the editor alone; the wrap restores the authored block | S | shared behaviour | given-values items, one with a list or text (Medal Ladder, 19acbe86); python-concepts | - |
| 323 | controls > ACSL: the Input panel shows each case's lines in full; Back and the wrap restore case 1 and its sample note | S | shared behaviour | stdin-cases item with a solver and a sample; acsl/unit-00 8a4028a4 | - |
| 371 | behaviour > given values (Medal Ladder): Run shows case 4's output; the check passes the ladder and fails the starter; a hard-coded given is reported and stores nothing | S | shared behaviour | given-values exercise (Medal Ladder); python-concepts | - |
| 396 | behaviour > an expression exercise (Fix the Call Before Define): its sample print under "Your code printed", apart from the call | S | shared behaviour | expression exercise whose starter prints; u07e19a; python-concepts | - |
| 415 | behaviour > an observe: exercise (Repair the Last Number): Run shows "i was …" | S | shared behaviour | observe: exercise; u04e006; python-concepts | - |
| 428 | behaviour > a turtle Try-it (Step Up, reading view): Run draws case 2; wrong geometry with the same stdout fails | S | shared behaviour | turtle Try-it; u06t02; python-concepts | - |
| 445 | behaviour > ACSL stdin exercise and the ACSL reading-view Try-it panel: Run and check a variant | S | shared behaviour | stdin-cases exercise and stdin Try-it with solutions; acsl/unit-00 | - |
| 470 | a program passing only the selected case scores 1/N on full Check, which returns to case 1 first; the next Run uses case 1 | S | shared behaviour | given-values exercise; python-concepts | - |
| 598 | practice only: variant work moves no progress, score, status, map, TOC or export, and fires no check event | S | shared behaviour | given-values exercise and turtle Try-it; python-concepts | - |
| 691 | Stop > during the first, delayed projection fetch: the selection stays on case 1 and the item is idle afterwards | S | shared behaviour | given-values exercise; python-concepts | - |
| 710 | Stop > during a variant Run: "Case n: stopped" with the restart note | S | shared behaviour | given-values exercise; python-concepts | - |
| 725 | Stop > during a delayed file fetch: no run starts, "Case n: stopped" | S | shared behaviour | case item (a file is patched in); python-concepts | - |
| 753 | Stop > during a delayed hash comparison: the row says stopped and the store is unchanged | S | shared behaviour | given-values exercise; python-concepts | - |
| 792 | Stop > full Check keeps its existing messages: stopped before any case, and interrupted while running | S | shared behaviour | given-values exercise; python-concepts | - |
| 823 | the feedback line: a pass on case 4 counts, survives a reload before any fetch, and a new revision resets it | S | shared behaviour | given-values exercise; python-concepts | - |
| 858 | busy and results: the buttons are disabled during a delayed fetch and a run; switching clears a result | S | shared behaviour | given-values exercise; python-concepts | - |
| 889 | files: a preloaded case file is read by both variant actions; an unmounted marker is never seen again | S | shared behaviour | case item with a preloaded case file (patched in); python-concepts | - |
| 921 | leak (D5): a planted reference output never reaches the page; a pass shows only the permitted text; no answer request | S | leak rule of the page | given-values and expression items with planted outputs; python-concepts | - |
| 1018 | axe with a variant shown, ${scheme} > the values label, the panels, a variant result and the feedback line pass WCAG 2.2 AA [loop: ['light', 'dark'] as const] | S | axe | given-values and expression items; python-concepts | - |

### `site/e2e-pwa/answer-variants.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 19 | a downloaded ACSL works a short answer's variant offline | S | variants offline | short answer with variants; acsl/unit-05 e-012 | - |

### `site/e2e-pwa/offline.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 198 | offline end to end, ${book}: download, servers stopped, lesson run, a check of every kind, a card, the hang, persistence [loop: [...Object.keys(BOOKS), ...Object.keys(AIO_BOOKS)]] | S | whole offline journey, one test for each of 6 books | a demo book of each model with one item of every check kind, a Try-it, cards, a runnable block with a known output, and solvers | W (K 4, A 2) |

### `site/e2e-pwa/packages.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 246 | a book with packages: the size counts them, and offline a numpy block, a fit, a plot and a file-reading item run | S | shared behaviour | aio demo book with packages (numpy, scikit-learn, matplotlib, pandas) and a data file; aio-ml | - |
| 286 | a book without packages: no package file is fetched or cached | S | shared behaviour | book without packages; usaco-bronze | - |
| 303 | the packages move to another folder, and the book is downloaded while the new release waits (its scan came first): once ${how}, everything runs offline [loop: ['the update is accepted', 'every tab is closed and the site reopened offline'] as const] | S | shared behaviour | aio demo book with packages; aio-ml | - |
| 347 | a waiting release that cannot finish: the download fails and confirms nothing; once it can, it succeeds | S | shared behaviour | aio demo book with packages (pandas); aio-ml | - |
| 368 | an install that starts while the record is being written writes nothing before it, and then sees the record | S | shared behaviour | aio demo book with packages; aio-ml | - |
| 399 | a cleanup that already holds the lock finishes before an install writes anything | S | shared behaviour | aio demo book with packages; aio-ml | - |
| 423 | from the deployed release: its lock-free cleanup spares this one, which then opens offline by itself; its download lacks the packages, and is offered again | S | shared behaviour | fixture of the old release 2187c82d; aio demo book with packages; aio-ml | - |
| 512 | the deployed release confirms books after this one has scanned: this one, activated by the browser, serves them offline from the old files, and completes its own once online | W ? | a saved Python book and a saved AI book in two tabs (design 020 section 5) | fixture of the old release 2187c82d; aio-ml and usaco-bronze | - |
| 572 | an update cut off between the origins: the new pages beside the old runner still run a Python book offline, and say of package code that the update must be finished; ${tabs === 1 ? `a visit online to ${visited} finishes it` : 'with a second tab open the page asks to close every tab, and that finishes it'} [loop: [[PLAIN, 1], [BOOK, 1], [PLAIN, 2]] as const] | W ? | downloads aio-ml and usaco-bronze, then updates between the origins (3 tests) | fixture of the old release 2187c82d; aio-ml and usaco-bronze | - |
| 645 | an update cut off the other way round: the old pages beside this runner still run a Python book offline, and a visit online finishes it | S | shared behaviour | fixture of the old release 2187c82d; book without packages, with a fixtures item; usaco-bronze | - |

### `site/e2e-pwa/pwa.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 114 | the web app manifest is valid and installable | S | shared behaviour | none | - |
| 147 | both origins register /sw.js?r=<release_id> for the built release, served with their headers | S | shared behaviour | book to download; python-projects | - |
| 174 | download a book: size first, a progress bar, then "available offline" with both origins confirmed | S | shared behaviour | book to download; python-projects | - |
| 210 | offline (both servers stopped): the book opens and crossOriginIsolated holds in the site, the runner and its worker | S | shared behaviour | book to download; python-projects, with a lesson that runs | - |
| 250 | a runner whose storage was cleared is not 'available offline': the book says so and 'Download again' restores it; offline it cannot be confirmed | S | shared behaviour | book to download; python-projects | - |
| 279 | the release description each service worker keeps in its shell cache is never served, on either origin | S | shared behaviour | none | - |
| 296 | the update-handshake test hooks exist only in a test build (PY4KIDS_TEST_HOOKS=1) | S | shared behaviour | hook build | - |
| 331 | test hooks: a download that stops making progress says "The download stopped. Try again.", and "Try again" finishes it | S | shared behaviour | hook build; book to download; python-projects | - |
| 359 | test hooks: a download stopped midway (servers down) confirms nothing | S | shared behaviour | hook build; book to download; python-projects | - |

### `site/e2e-pwa/ui.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 44 | installable, as Chromium judges it: no installability error and a valid manifest on the catalog, a book page and a lesson | S | shared behaviour | catalog, book page, lesson; python-projects/unit-03-turtle-art-studio | - |
| 73 | axe on the new UI, ${scheme} > the download panel before and after a download; the offline and install notices [loop: ['light', 'dark'] as const] | S | axe | book to download; python-projects | - |
| 106 | axe on the new UI, ${scheme} > the download panel during a download (progress bar) [loop: ['light', 'dark'] as const] | S | axe | hook build; book to download; python-projects | - |
| 122 | axe on the new UI, ${scheme} > the export and import controls, and their status message [loop: ['light', 'dark'] as const] | S | axe | none | - |
| 135 | the book page's "Export my progress" is a link to the catalog's export controls | S | shared behaviour | book to download; python-projects | - |
| 151 | the offline recorder catches a request that escapes the caches (servers stopped) | S | tests the recorder | book to download; python-projects | - |
| 178 | the offline recorder excuses only the document of a frame that left with its page | S | tests the recorder | none | - |

### `site/e2e-pwa/update.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 223 | steps 1-3, 5, 7: the update waits (a fresh worker boots on A; a second tab blocks it), the handshake activates both origins, the unchanged book is re-confirmed without a refetch, cleanup | S | shared behaviour | book with an asserts item and a runnable lesson; python-projects | - |
| 281 | steps 4-6: the activation interval (both origins on B before the reload): the A page runs code and checks a fixtures item from A's retained files, zero network, no 404; a failed reload is retried; cleanup | S | shared behaviour | hook build; small fixtures item (2+ cases, under 20 KB); usaco-bronze | - |
| 340 | B installed and running before a book is downloaded under A: once B is active, the book's pages are served offline | S | shared behaviour | book with an asserts item and a runnable lesson; python-projects | - |
| 392 | a visitor who never downloads a book: after the update, cleanup deletes A's shell on the site and A's shell and Pyodide on the runner | S | shared behaviour | book with an asserts item and a runnable lesson; python-projects | - |
| 440 | a hard reload (a page no worker controls) while B waits: with no window left on A, the browser activates B by itself, so no prompt and no handshake is needed | S | shared behaviour | book with an asserts item and a runnable lesson; python-projects | - |
| 467 | the runner's next release still installing (a slow Pyodide): "Preparing the update…", then the handshake completes | S | shared behaviour | book with an asserts item and a runnable lesson; python-projects | - |
| 493 | step 6: a site step that keeps failing is given up after 5 attempts: the page simply reloads, still working, and B is offered again | S | shared behaviour | hook build; book with an asserts item and a runnable lesson; python-projects | - |
| 522 | step 6: a runner step that times out leaves both origins on A ("update failed — try again") and code still checks; a retry completes | S | shared behaviour | hook build; book with an asserts item and a runnable lesson; python-projects | - |
| 558 | step 6: a site step that fails after the runner activated leaves runner B and site A, still checking code; the retry completes | S | shared behaviour | hook build; book with an asserts item and a runnable lesson; python-projects | - |
| 589 | step 7: content B — an interrupted re-download keeps A's book cache and record, and its partial cache is swept on the next worker start; the retry downloads into a new cache and deletes the old one only after confirmation | S | shared behaviour | hook build; book with an asserts item and a runnable lesson; python-projects | - |

### `site/e2e-live/smoke.spec.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 10 | the deployed site: isolation, a lesson run, two checks, an offline download, the alias | W | the deployed website; outside the globs of the task | turtle lesson, u01e14a, a usaco-bronze item | - |

### `site/test/aio-runs.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 16 | an aio lesson that runs > projects each block's packages, folder, session and mounted files, and the lesson's own set | S | needs no real book: hand-built input or fixture bundle | none | - |
| 33 | an aio lesson that runs > leaves a py4kids lesson and file as they were | S | needs no real book: hand-built input or fixture bundle | none | - |
| 44 | an aio lesson that runs > offers Run on what runs, and says under the rest why it does not | S | needs no real book: hand-built input or fixture bundle | none | - |
| 55 | an aio lesson that runs > keeps the review read-only | S | needs no real book: hand-built input or fixture bundle | none | - |
| 66 | aio practice items > an item that runs gets an editor with its whole program, and keeps its self-check | S | needs no real book: hand-built input or fixture bundle | none | - |
| 80 | aio practice items > a read-only item says why only when it has code, and only what its statement shows | S | needs no real book: hand-built input or fixture bundle | none | - |
| 89 | words | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/aio-tryits.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 79 | an aio Try-it in its lesson > stands inside the card of its concept, with the text after it still below | S | needs no real book: hand-built input or fixture bundle | none | - |
| 87 | an aio Try-it in its lesson > shows its data: the given code is open, and does not claim to be above | S | needs no real book: hand-built input or fixture bundle | none | - |
| 94 | an aio Try-it in its lesson > is done when every case is right, with nothing to tick and nothing more to say | S | needs no real book: hand-built input or fixture bundle | none | - |
| 101 | an aio Try-it in its lesson > names the page its packages, though no lesson code uses them | S | needs no real book: hand-built input or fixture bundle | none | - |
| 107 | an aio Try-it in its lesson > does not say that nothing runs here when a Try-it does | S | needs no real book: hand-built input or fixture bundle | none | - |
| 125 | an aio Try-it in its lesson > offers no solution and no solution link | S | needs no real book: hand-built input or fixture bundle | none | - |
| 134 | an aio Try-it in its lesson > is a short answer with its form in words beside the field, and no code box | S | needs no real book: hand-built input or fixture bundle | none | - |
| 139 | an aio Try-it in its lesson > takes a tuple with or without its spaces, and no other | S | needs no real book: hand-built input or fixture bundle | none | - |
| 150 | an aio Try-it elsewhere on the site > is in the contents under its card, off the practice page and never core | S | needs no real book: hand-built input or fixture bundle | none | - |
| 160 | an aio Try-it elsewhere on the site > is reached from its concept: the strip opens the card, the map the box | S | needs no real book: hand-built input or fixture bundle | none | - |
| 167 | an aio Try-it elsewhere on the site > is one slide with its statement, and no code | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/aio.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 52 | lessonParts > reads an aio lesson as its titled parts, in order | S | needs no real book: hand-built input or fixture bundle | none | - |
| 58 | lessonParts > reads a py4kids lesson as one untitled part, and no lesson as none | S | needs no real book: hand-built input or fixture bundle | none | - |
| 64 | lessonParts > flattens the parts in order (block keys for cards, preludes and runs) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 80 | slides > break at every part boundary, each part opening with its title slide | S | needs no real book: hand-built input or fixture bundle | none | - |
| 93 | slides > key a title slide by its part's first block, and keep every other slide on its block key | S | needs no real book: hand-built input or fixture bundle | none | - |
| 100 | slides > leave a py4kids lesson exactly as buildSlides makes it | S | needs no real book: hand-built input or fixture bundle | none | - |
| 105 | slides > render the title slide and a code slide with its output image in the deck | S | needs no real book: hand-built input or fixture bundle | none | - |
| 114 | slides > leave an answer-reveal off the slides (it stays a collapsed page block) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 122 | slides > audit a parted lesson without counting the title slides as findings | S | needs no real book: hand-built input or fixture bundle | none | - |
| 132 | read-only blocks > are not runnable, so there is no Run and no run.json | S | needs no real book: hand-built input or fixture bundle | none | - |
| 142 | read-only blocks > show their code, output and images: a lazy <img> named "Output of the code above" | S | needs no real book: hand-built input or fixture bundle | none | - |
| 152 | read-only blocks > say once for the page why nothing on it runs | S | needs no real book: hand-built input or fixture bundle | none | - |
| 161 | answer reveals > render as a native <details>, collapsed, labelled by the summary | S | needs no real book: hand-built input or fixture bundle | none | - |
| 170 | answer reveals > render in the reading view, with a heading per titled part | S | needs no real book: hand-built input or fixture bundle | none | - |
| 185 | the unlock rule > unlocks a checklist-unlock self-check on the checklist alone, with no run | S | needs no real book: hand-built input or fixture bundle | none | - |
| 191 | the unlock rule > still needs a run for a py4kids self-check | S | needs no real book: hand-built input or fixture bundle | none | - |
| 196 | the unlock rule > writes exercise events for practice and mock-test items | S | needs no real book: hand-built input or fixture bundle | none | - |
| 207 | practice items > label each item with its set, type and difficulty | S | needs no real book: hand-built input or fixture bundle | none | - |
| 214 | practice items > a Set A MC item checks a typed letter and ships its answer after an attempt | S | needs no real book: hand-built input or fixture bundle | none | - |
| 224 | practice items > a read-only item has no Run: its starter opens in a scratch editor, with the D4 line | S | needs no real book: hand-built input or fixture bundle | none | - |
| 240 | practice items > a Set A self-check unlocks on its checklist and ships its answer; a Set B item never does | S | needs no real book: hand-built input or fixture bundle | none | - |
| 250 | practice items > only Set A items have an answer projection, and no check projection carries an answer | S | needs no real book: hand-built input or fixture bundle | none | - |
| 259 | the mock-test view > a one-day test: points, time, instructions and the problems with no day heading | S | needs no real book: hand-built input or fixture bundle | none | - |
| 278 | the mock-test view > a two-day test groups its problems by day | S | needs no real book: hand-built input or fixture bundle | none | - |
| 288 | the mock-test view > is only for mock tests; a mock test has no lesson, slides or run data | S | needs no real book: hand-built input or fixture bundle | none | - |
| 297 | the review and notation views > a unit with a review links to it; the review shows its blocks, reveals collapsed | S | needs no real book: hand-built input or fixture bundle | none | - |
| 311 | the review and notation views > the notation page renders notation_md, linked from the book page | S | needs no real book: hand-built input or fixture bundle | none | - |
| 321 | labels and counts > name mock tests on the book page and count them | S | needs no real book: hand-built input or fixture bundle | none | - |
| 332 | labels and counts > label mock-test and review pages for the resume link | S | needs no real book: hand-built input or fixture bundle | none | - |
| 338 | labels and counts > link a glossary term to its first teaching entry | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/answer-variants.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 67 | the salted hash agrees with tools/export/normalise.py answer_hash > $key variant $n [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 79 | variantsFile (D4) > has exactly the envelope and row keys, ordered by n, with the hint left out | S | needs no real book: hand-built input or fixture bundle | none | - |
| 92 | variantsFile (D4) > orders the rows by n whatever the bundle's order | S | needs no real book: hand-built input or fixture bundle | none | - |
| 98 | variantsFile (D4) > is null without variants, on another check kind, and on a checkpoint or project item | S | needs no real book: hand-built input or fixture bundle | none | - |
| 105 | variantsFile (D4) > changes its version, and so its name, for a format-only change | S | needs no real book: hand-built input or fixture bundle | none | - |
| 121 | variantsFile (D4) > changes its version for a renderer-only change | S | needs no real book: hand-built input or fixture bundle | none | - |
| 139 | answerVariants on the page (D5) > names the item's own file, version and count, on an exercise | S | needs no real book: hand-built input or fixture bundle | none | - |
| 150 | answerVariants on the page (D5) > is null without variants and on a checkpoint question | S | needs no real book: hand-built input or fixture bundle | none | - |
| 157 | answerVariants on the page (D5) > changes nothing else: the revision, the check projection, the mastery map and the rest of the view | S | needs no real book: hand-built input or fixture bundle | none | - |
| 168 | answerVariants on the page (D5) > renders variant 1 by the variants' own path exactly as the page shows it | S | needs no real book: hand-built input or fixture bundle | none | - |
| 174 | answerVariants on the page (D5) > validates against the schema only as exact rows on an answer item of a unit or a Try-it | S | needs no real book: hand-built input or fixture bundle | none | - |
| 194 | the feedback store with a joined revision (D6) > keeps passes at the same revision and version, and drops them when either changes | S | needs no real book: hand-built input or fixture bundle | none | - |
| 205 | the feedback store with a joined revision (D6) > has no revision without the item's | S | needs no real book: hand-built input or fixture bundle | none | - |
| 214 | visibleText > reads a soft break as a space, a hard break and a new block as a line break | S | needs no real book: hand-built input or fixture bundle | none | - |
| 223 | visibleText > keeps a `text` fence's lines, without its last line break | S | needs no real book: hand-built input or fixture bundle | none | - |
| 228 | visibleText > reads a table's cells with a space between, empty ones too, and its rows as lines | S | needs no real book: hand-built input or fixture bundle | none | - |
| 235 | visibleText > reads %s of Units 08, 11 and 13 as the export does [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 248 | visibleText > keeps the columns of an assembly program, spaces at a line's start included, as the export does | S | needs no real book: hand-built input or fixture bundle | none | - |
| 254 | visibleText > shows `<`, `<=` and `!=` in a definition as written, columns included, as the export does | S | needs no real book: hand-built input or fixture bundle | none | - |
| 260 | visibleText > reads the several tokens of a highlighted LISP line as the line, as the export does | S | needs no real book: hand-built input or fixture bundle | none | - |
| 268 | visibleText > reads a highlighted Python program and its Input block, as the export does | S | needs no real book: hand-built input or fixture bundle | none | - |
| 276 | visibleText > reads an ACSL program and its input span, as the export does | S | needs no real book: hand-built input or fixture bundle | none | - |
| 282 | visibleText > reads the texts of a highlighted Python program, and a word as its input, as the export does | S | needs no real book: hand-built input or fixture bundle | none | - |
| 290 | visibleText > keeps the lines of an input, and reads a pair and a split line, as the export does | S | needs no real book: hand-built input or fixture bundle | none | - |
| 299 | visibleText > reads an input of two names, a signed number and a text, after `**%s**`, as the export does [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 305 | visibleText > reads an array above the program, as the export does | S | needs no real book: hand-built input or fixture bundle | none | - |
| 313 | visibleText > takes several tokens in a Python line, side by side | S | needs no real book: hand-built input or fixture bundle | none | - |
| 339 | visibleText > takes several tokens in a LISP line, side by side | S | needs no real book: hand-built input or fixture bundle | none | - |
| 354 | visibleText > throws on a construct no variant uses | S | needs no real book: hand-built input or fixture bundle | none | - |
| 362 | innerHtml > takes the whole statement when a table is followed by a paragraph | S | needs no real book: hand-built input or fixture bundle | none | - |
| 412 | the variants in site/dist > delivers exactly the bundle's rows, format and version: files, pages and offline manifests agree | S | bundle against dist | built demo site with answer variants | K |
| 418 | the variants in site/dist > covers every registered ACSL item (plans sav-001 to sav-009) | K | counts 246 items in 16 acsl units | - | - |
| 456 | the variants in site/dist > shows each variant's visible text as the export computed it (site/variant-text/) | S | bundle against dist | variants and site/variant-text of the demo book | K |
| 462 | the variants in site/dist > renders each variant as its bundle statement, and variant 1 the same way as the page | S | bundle against dist | variants on practice items and Try-its | K |
| 473 | the variants in site/dist > gives every Try-it panel the file its practice route has | S | shared behaviour | Try-it with answer variants | K |
| 490 | the variants in site/dist > each comparison fails on a mutated copy > two swapped hashes | S | shared behaviour | two items with variants | - |
| 497 | the variants in site/dist > each comparison fails on a mutated copy > %s [loop: each] | S | shared behaviour | variants statement with a two-line fence and a table | - |
| 515 | the variants in site/dist > each comparison fails on a mutated copy > a dropped alias, on a synthetic item that has one | S | sits behind a skip that needs a build | none (synthetic item) | - |
| 525 | the variants in site/dist > each comparison fails on a mutated copy > a stale extra file, delivered or in the manifest | S | shared behaviour | item with variants | - |
| 535 | the variants in site/dist > each comparison fails on a mutated copy > a missing file, and one the manifest leaves out | S | shared behaviour | item with variants | - |
| 544 | the variants in site/dist > each comparison fails on a mutated copy > a page naming another version | S | shared behaviour | item with variants | - |

### `site/test/book-page.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 45 | bookPage > lists every entry in syllabus order with its reading, practice and slide links | S | needs no real book: hand-built input or fixture bundle | none | - |
| 71 | bookPage > has no PDF section while unreleased | S | needs no real book: hand-built input or fixture bundle | none | - |
| 76 | bookPage > lists the four release PDFs when the bundle has a release, student editions first | S | needs no real book: hand-built input or fixture bundle | none | - |
| 90 | bookPage > lists every entry of every real book, in order, with links that route | S | walks every real bundle | any bundle | K, A |
| 105 | glossaryView > renders each definition and links the unit that first teaches the term | S | needs no real book: hand-built input or fixture bundle | none | - |
| 116 | glossaryView > links every real term to an existing unit | S | walks every real bundle | glossary with first-taught units | K, A |
| 131 | referenceView > renders the reference Markdown, keeping its own heading | S | needs no real book: hand-built input or fixture bundle | none | - |
| 138 | referenceView > is warmed by warmPipeline: every highlighted class it uses is in code.css | S | walks every real bundle | reference page, glossary, aio notation page | K, A |

### `site/test/bundle.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 30 | loadBook > loads a valid bundle with its entries in syllabus order | S | needs no real book: hand-built input or fixture bundle | none | - |
| 39 | loadBook > fails on an invalid field in book.json, naming the file and the field | S | needs no real book: hand-built input or fixture bundle | none | - |
| 46 | loadBook > fails on an invalid field in an entry file | S | needs no real book: hand-built input or fixture bundle | none | - |
| 52 | loadBook > fails on a key the schema does not declare | S | needs no real book: hand-built input or fixture bundle | none | - |
| 58 | loadBook > fails when an entry file is missing or disagrees with book.json | S | needs no real book: hand-built input or fixture bundle | none | - |
| 67 | loadBook > fails when book.id is not the bundle directory name | S | needs no real book: hand-built input or fixture bundle | none | - |
| 73 | loadBook > fails on malformed JSON | S | needs no real book: hand-built input or fixture bundle | none | - |
| 81 | loadBooks > discovers every */book.json in books.yaml order | S | needs no real book: hand-built input or fixture bundle | none | - |
| 93 | loadBooks > fails clearly when there is no bundle | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/cards.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 40 | stableShuffle > is stable per seed and a permutation | S | needs no real book: hand-built input or fixture bundle | none | - |
| 54 | concept definitions (the shared Markdown pipeline) > escapes raw HTML and renders inline Markdown without a paragraph | S | needs no real book: hand-built input or fixture bundle | none | - |
| 72 | deckProjection > shows the prelude code above a prelude card, in order | S | needs no real book: hand-built input or fixture bundle | none | - |
| 85 | deckProjection > gives a choice card its term among the distractors, seeded by the card key | S | needs no real book: hand-built input or fixture bundle | none | - |
| 94 | deckProjection > lists only units that have cards | S | needs no real book: hand-built input or fixture bundle | none | - |
| 99 | deckProjection > carries no hidden material on the fixture bundle (which has a hashed checkpoint) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 108 | grading and order > compares a typed line with the output through normalise, case-sensitive | S | needs no real book: hand-built input or fixture bundle | none | - |
| 117 | grading and order > queues due cards first, then new, then later, filtered by unit | S | needs no real book: hand-built input or fixture bundle | none | - |
| 137 | grading and order > builds a report link carrying only the key and the content hash | S | needs no real book: hand-built input or fixture bundle | none | - |
| 148 | pageContext > finds the entry on its reading, slides and practice pages only | S | needs no real book: hand-built input or fixture bundle | none | - |
| 161 | pageContext > labels the resume position with its page kind ([fable] content review 1, finding 5) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 179 | real bundles > project every card with no hidden material | S | walks every real bundle | cards, hashed items | K, A |
| 196 | real bundles > have card keys that make valid card events | S | walks every real bundle | cards | K, A |
| 206 | real bundles > give every choice card its term among 2-4 options, and prelude cards their code | S | walks every real bundle | choice and prelude cards | K, A |

### `site/test/cases.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 74 | the cases projection (D3: inputs and hashes only) > projects exactly kind, key, cases, format, budget_ms and files; never the item check | S | needs no real book: hand-built input or fixture bundle | none | - |
| 90 | the cases projection (D3: inputs and hashes only) > takes precedence over an asserts check, whose asserts are never projected | S | needs no real book: hand-built input or fixture bundle | none | - |
| 104 | the cases projection (D3: inputs and hashes only) > orders each case's givens by the declared names and keeps only the form's keys | S | needs no real book: hand-built input or fixture bundle | none | - |
| 114 | the cases projection (D3: inputs and hashes only) > leaves an item without cases on its single check | S | needs no real book: hand-built input or fixture bundle | none | - |
| 122 | case requests > builds the Given block, the given names, input lines, the expression and files | S | needs no real book: hand-built input or fixture bundle | none | - |
| 138 | case requests > labels a case by its inputs | S | needs no real book: hand-built input or fixture bundle | none | - |
| 147 | case requests > cuts a long stdin input at 200 characters with its line count (as printedSummary) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 161 | the pass rule > passes a case whose normalised, framed stdout hashes to the case hash | S | needs no real book: hand-built input or fixture bundle | none | - |
| 171 | the pass rule > scores print("Gold") as 1 or 2 cases in 10, never a full run | S | needs no real book: hand-built input or fixture bundle | none | - |
| 179 | the pass rule > fails a case that errored, timed out, or carries no observation, whatever its stdout | S | needs no real book: hand-built input or fixture bundle | none | - |
| 187 | the pass rule > applies the format to stdout only, never to the canonical value | S | needs no real book: hand-built input or fixture bundle | none | - |
| 198 | the pass rule > salts by item key and case number | S | needs no real book: hand-built input or fixture bundle | none | - |
| 207 | rows, the verdict and the messages > writes one row per case, with what the code printed (never the expected result) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 216 | rows, the verdict and the messages > says "returned" for an expression case | S | needs no real book: hand-built input or fixture bundle | none | - |
| 223 | rows, the verdict and the messages > shows the verdict as passed/10 and a percentage | S | needs no real book: hand-built input or fixture bundle | none | - |
| 231 | rows, the verdict and the messages > reports a redefined given with D2's message | S | needs no real book: hand-built input or fixture bundle | none | - |
| 236 | rows, the verdict and the messages > treats a stopped Check (fewer results than its item's cases) as not a full run | S | needs no real book: hand-built input or fixture bundle | none | - |
| 254 | rows, the verdict and the messages > summarises long output on one line | S | needs no real book: hand-built input or fixture bundle | none | - |
| 261 | the practice view: the Given panel and "10 cases" > locks the Given block above an editor that holds only the body, and says 10 cases | S | needs no real book: hand-built input or fixture bundle | none | - |
| 274 | the practice view: the Given panel and "10 cases" > says 10 cases for the expression and stdin forms, and leaves an item without cases alone | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/checks.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 61 | splitAsserts > splits one assert per line | S | needs no real book: hand-built input or fixture bundle | none | - |
| 65 | splitAsserts > keeps bracketed, indented, continued and triple-quoted statements whole | S | needs no real book: hand-built input or fixture bundle | none | - |
| 87 | splitAsserts > splits every real asserts check into at least one statement, losing no line | S | walks every real bundle | asserts items | K, A |
| 100 | budgets and verdicts > budgets a case at max(1 s, 10x cpu_ms), capped at 10 s; 5 s only for a malformed value | S | needs no real book: hand-built input or fixture bundle | none | - |
| 108 | budgets and verdicts > runs sample cases first, keeping bundle order | S | needs no real book: hand-built input or fixture bundle | none | - |
| 117 | budgets and verdicts > summarises cases as pass, fail, partial, or error when none ran | S | needs no real book: hand-built input or fixture bundle | none | - |
| 127 | budgets and verdicts > writes exercise, checkpoint and project events by item kind | S | needs no real book: hand-built input or fixture bundle | none | - |
| 139 | the odd-answer gate > stays shut before an attempt, and for an item that ships no answer | S | needs no real book: hand-built input or fixture bundle | none | - |
| 144 | the odd-answer gate > opens after one Check run (any verdict) or one submitted answer | S | needs no real book: hand-built input or fixture bundle | none | - |
| 151 | the odd-answer gate > opens a self-check item only after a Run plus the checklist marked done | S | needs no real book: hand-built input or fixture bundle | none | - |
| 159 | check projections > carries a typed item's hash and format, never its answer or program | S | needs no real book: hand-built input or fixture bundle | none | - |
| 184 | check projections > lists fixture cases sample first, by file URL, with skipped (over-budget) cases marked | S | needs no real book: hand-built input or fixture bundle | none | - |
| 208 | check projections > splits asserts for the runner and mounts item files at their path in the entry | S | needs no real book: hand-built input or fixture bundle | none | - |
| 222 | check projections > answers only for odd unit exercises, rendered without raw LaTeX, with turtle drawings | S | needs no real book: hand-built input or fixture bundle | none | - |
| 245 | check projections > on the real bundles: an answer projection exactly for after-attempt unit (and aio Set A practice) items, none leaking into checks | S | walks every real bundle | after-attempt answers, one with a turtle figure; fixtures; aio Set A | K, A |
| 279 | check projections > serves every file a projection names | S | walks every real bundle | items with files and fixtures | K, A |
| 306 | lesson runs > marks runnable lesson blocks, with an input box for input() | S | needs no real book: hand-built input or fixture bundle | none | - |
| 315 | lesson runs > labels a mismatch block's stored output "may differ when you run it" | S | needs no real book: hand-built input or fixture bundle | none | - |
| 320 | lesson runs > projects the runnable blocks with their prelude and files | S | needs no real book: hand-built input or fixture bundle | none | - |
| 327 | lesson runs > replays only prelude blocks that exist in the same lesson | S | walks every real bundle | lesson blocks with preludes | K, A |
| 339 | the practice view > gives every item a check URL by anchor and an answer URL only when it ships one | S | needs no real book: hand-built input or fixture bundle | none | - |
| 351 | the practice view > lists also_check requirements beside an automatic check (plan 102 data) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 365 | the practice view > shows also_check beside an automatic check, and never on a self-check item | S | walks every real bundle | items of every check kind, one with also_check, one read-only | K, A |
| 385 | a check file newer than the page (it has a fixed address; the page may be a saved one) > Run takes what the file says a run needs, whatever its kind | S | needs no real book: hand-built input or fixture bundle | none | - |
| 393 | a check file newer than the page (it has a fixed address; the page may be a saved one) > Check is only for the kinds this page knows | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/dist.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 39 | site/dist > has no inline script, inline style or style attribute | S | audit of a build | built demo site | W |
| 48 | site/dist > has no data: URL and loads nothing from another origin | S | audit of a build | built demo site | W |
| 66 | site/dist > ships no digest of tools/aio/browser_runs.json, which is of hidden solutions too | A | digests of hidden aio solutions, tools/aio/browser_runs.json (design 020: moves to the release of py4aio) | - | - |
| 74 | site/dist > ships no test hooks (plan 105: they exist only in a PY4KIDS_TEST_HOOKS=1 build) | S | audit of a build | built demo site | W |
| 82 | site/dist > ships the service worker, release.json and a download manifest per book (plan 105) | S | audit of a build | built demo site | W |
| 95 | site/dist > ships no bundle JSON | S | audit of a build | built demo site | W |
| 99 | site/dist > builds a wired slide deck for every lesson of every book | S | audit of a build | built demo site | W |
| 122 | site/dist > ships no JSON carrying an answer_md, source or hash key (plan 103 leak rule; plan 104: hashes only in check projections and, plan sav-001, variants files) | S | audit of a build | built demo site | W |
| 151 | site/dist > writes a check projection for every item, and an answer projection for exactly the odd unit exercises and the aio Set A items | S | audit of a build | after-attempt answers; aio Set A | W |
| 176 | site/dist > projects an aio item with test cases as its allow-listed keys and its hashes (aio-006, design 019 D5) | S | audit of a build | aio item with program cases | W |
| 188 | site/dist > projects an item with test cases as exactly its cases' inputs and hashes (cases-001, design 015 D3) | S | audit of a build | item with cases | W |
| 206 | site/dist > serves no fixture file of a converted (stdin-cases) item and no expected field in its projection | S | audit of a build | stdin-cases item | W |
| 212 | site/dist > carries each case item's own case count in data-cases, on its section and its Try-it contents link | S | audit of a build | case item and case Try-it | W |
| 229 | site/dist > renders no hash, no assert source and no answer in a practice page or a Try-it's reading view | S | audit of a build | built demo site | W |
| 262 | site/dist > has a card deck page, its deck.json and a mastery.json for every book (plan 103 Phase D) | S | audit of a build | built demo site | W |
| 284 | site/dist > puts a resume link for every book on the catalog | S | audit of a build | built demo site | W |
| 293 | site/dist > has a reading page for every entry and a practice page for every entry with items | S | audit of a build | built demo site | W |
| 304 | site/dist > draws every turtle figure as an inline SVG image with a name | S | audit of a build | turtle figure; slides with it | W |
| 320 | site/dist > links "Slides" from exactly the reading pages that have a slide deck | S | audit of a build | built demo site | W |
| 330 | site/dist > keeps the build-time pipeline (Shiki, KaTeX, markdown-it) out of every client script | S | audit of a build | editor page | W |
| 350 | site/dist > defines every highlighted-code class in /code.css, linked from every page | S | audit of a build | built demo site | W |
| 362 | site/dist > shows no Markdown source as text: no HTML comment, no fenced-div marker, no raw latex | S | audit of a build | built demo site | W |
| 369 | site/dist > gives every table header cell a scope | S | audit of a build | built demo site | W |
| 373 | site/dist > links "report a problem" with only a key and the content hash | S | audit of a build | built demo site | W |
| 397 | site/dist > links the license deed and the site pages from every page | S | audit of a build | built demo site | W |
| 416 | site/dist > lists every entry on the book page, in syllabus order, with links that exist | S | audit of a build | contents list with practice and slides | W |
| 433 | site/dist > shows the PDF section exactly when the bundle has a release | S | audit of a build | book with a PDF release | W |
| 441 | site/dist > links the tools from the book page and builds a glossary and reference page per book | S | audit of a build | glossary, reference | W |
| 460 | site/dist > indexes the lessons, items, glossaries and references, and never the site pages | S | audit of a build | glossary, reference, aio book without a reference | W |
| 473 | site/dist > labels each search result with its page title and book | S | audit of a build | built demo site | W |
| 481 | site/dist > serves search from the site itself: only same-origin scripts, styles and index files | S | audit of a build | built demo site | W |
| 503 | site/dist > ships the _headers file with the strict CSP, and the favicons | S | audit of a build | built demo site | W |
| 512 | site/dist > shows the release tag in the footer of every page | S | audit of a build | built demo site | W |
| 519 | site/dist > writes the about, privacy and terms pages with their required statements | S | audit of a build | built demo site | W |

### `site/test/entry.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 34 | blocks > labels try-it, error-demo and hang-demo blocks as the PDFs do | S | needs no real book: hand-built input or fixture bundle | none | - |
| 42 | blocks > styles opener, goals, recap and notice blocks as panels | S | needs no real book: hand-built input or fixture bundle | none | - |
| 51 | blocks > shows a code block with its stored output under "Output" | S | needs no real book: hand-built input or fixture bundle | none | - |
| 58 | blocks > escapes output and sample input | S | needs no real book: hand-built input or fixture bundle | none | - |
| 64 | blocks > draws a turtle figure named for the nearest heading above it | S | needs no real book: hand-built input or fixture bundle | none | - |
| 74 | blocks > finds the last heading outside code fences | S | needs no real book: hand-built input or fixture bundle | none | - |
| 81 | reading view > renders a unit lesson with slides, practice and prev/next links | S | needs no real book: hand-built input or fixture bundle | none | - |
| 90 | reading view > shows a lesson-less checkpoint's intro, without slides | S | needs no real book: hand-built input or fixture bundle | none | - |
| 98 | reading view > lists every entry page and every practice page | S | needs no real book: hand-built input or fixture bundle | none | - |
| 108 | practice page > renders a self-check item as a checklist keyed by item | S | needs no real book: hand-built input or fixture bundle | none | - |
| 122 | practice page > gives a typed item an answer box with its format hint | S | needs no real book: hand-built input or fixture bundle | none | - |
| 137 | practice page > describes each check kind without reading a hidden field | S | needs no real book: hand-built input or fixture bundle | none | - |
| 160 | report a problem > carries only the item key and the content hash | S | needs no real book: hand-built input or fixture bundle | none | - |
| 169 | report a problem > is on every reading view and practice item | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/leak.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 270 | the poisoned-bundle leak test > poisons every kind of forbidden field | S | poisoned build | every kind of hidden field: answers, asserts, fixtures, cases, variants, predict, program cases | W |
| 277 | the poisoned-bundle leak test > poisons the full set of site books (every `site: true` book in books.yaml) | W ? | compares the bundles with every `site: true` book of books.yaml | - | - |
| 284 | the poisoned-bundle leak test > built the real pages from the poisoned bundles | S | poisoned build | practice, slides, cards; drop the limit of 100 pages | W |
| 305 | the poisoned-bundle leak test > renders no sentinel anywhere in the site, except in its own item's check, answer, variants or fixture file | S | poisoned build | the same poisoned demo bundles | W |
| 312 | the poisoned-bundle leak test > finds every allowed copy exactly where it is allowed (the exception is exact) | S | poisoned build | the same poisoned demo bundles | W |
| 322 | the poisoned-bundle leak test > catches the deliberate leak (the regression page renders one answer_md) | S | poisoned build | the same poisoned demo bundles | W |
| 328 | the poisoned-bundle leak test > catches the deliberate leak inside the decompressed Pagefind index and fragments too | S | poisoned build | the same poisoned demo bundles | W |
| 337 | the poisoned-bundle leak test > indexed the poisoned build with Pagefind and scanned its index and fragments | S | poisoned build | the same poisoned demo bundles | W |
| 346 | the poisoned-bundle leak test > ships no JSON carrying answer_md, source or hash keys | S | poisoned build | the same poisoned demo bundles | W |
| 368 | the poisoned-bundle leak test > caches only scanned dist files, and no cached file leaks | S | poisoned build | offline manifests; drop the limit of 1,000 files | W |

### `site/test/leitner.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 12 | review > treats a new card as box 1 | S | needs no real book: hand-built input or fixture bundle | none | - |
| 17 | review > moves a correct card that is due up one box and schedules it by the box interval | S | needs no real book: hand-built input or fixture bundle | none | - |
| 31 | review > sends a missed card back to box 1, due at once | S | needs no real book: hand-built input or fixture bundle | none | - |
| 43 | review > records UTC timestamps and the card identity | S | needs no real book: hand-built input or fixture bundle | none | - |
| 49 | review > is due exactly when its due time has come | S | needs no real book: hand-built input or fixture bundle | none | - |
| 60 | early review (a card that is not due yet) > does not promote a correct answer: the box and due date stay the same | S | needs no real book: hand-built input or fixture bundle | none | - |
| 67 | early review (a card that is not due yet) > promotes the same card once it is due | S | needs no real book: hand-built input or fixture bundle | none | - |
| 71 | early review (a card that is not due yet) > still sends a miss back to box 1 (a miss is honest evidence at any time) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 77 | early review (a card that is not due yet) > cannot reach the known box by going round the deck again and again ("Start again") | S | needs no real book: hand-built input or fixture bundle | none | - |
| 84 | early review (a card that is not due yet) > leaves mastery unchanged | S | needs no real book: hand-built input or fixture bundle | none | - |
| 104 | orderDeck > puts due cards first (most overdue first), then new cards in deck order, then later ones (soonest first) | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/markdown.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 8 | Pandoc fenced divs > renders the %s class [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 18 | Pandoc fenced divs > renders an unknown class visibly, as a plain block | S | needs no real book: hand-built input or fixture bundle | none | - |
| 25 | Pandoc fenced divs > reads the class list from Pandoc attributes | S | needs no real book: hand-built input or fixture bundle | none | - |
| 32 | Pandoc fenced divs > renders the realprog div as the real data writes it | S | needs no real book: hand-built input or fixture bundle | none | - |
| 40 | raw blocks > drops a {=latex} fence | S | needs no real book: hand-built input or fixture bundle | none | - |
| 48 | raw blocks > drops inline raw latex | S | needs no real book: hand-built input or fixture bundle | none | - |
| 53 | raw blocks > shows any other raw format as escaped code, never as markup | S | needs no real book: hand-built input or fixture bundle | none | - |
| 61 | HTML comments > drops a comment line without splitting the paragraph (python-projects pattern marks) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 66 | HTML comments > drops a comment between blocks, multi-line and inline comments | S | needs no real book: hand-built input or fixture bundle | none | - |
| 72 | HTML comments > keeps a comment inside code | S | needs no real book: hand-built input or fixture bundle | none | - |
| 79 | tables > renders a GFM pipe table with th scope and alignment classes | S | needs no real book: hand-built input or fixture bundle | none | - |
| 90 | escaping > escapes a raw <name> token instead of dropping it | S | needs no real book: hand-built input or fixture bundle | none | - |
| 97 | escaping > escapes <name> inside fenced code | S | needs no real book: hand-built input or fixture bundle | none | - |
| 105 | math (Pandoc tex_math_dollars, KaTeX MathML) > keeps prices as text (python-concepts unit 3) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 113 | math (Pandoc tex_math_dollars, KaTeX MathML) > renders $\overline{A}$ as MathML (acsl unit 8) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 122 | math (Pandoc tex_math_dollars, KaTeX MathML) > follows the opening and closing rules | S | needs no real book: hand-built input or fixture bundle | none | - |
| 131 | math (Pandoc tex_math_dollars, KaTeX MathML) > renders $$…$$ as display math | S | needs no real book: hand-built input or fixture bundle | none | - |
| 137 | math (Pandoc tex_math_dollars, KaTeX MathML) > shows a formula KaTeX cannot parse as code | S | needs no real book: hand-built input or fixture bundle | none | - |
| 143 | code > gives every highlighted token AA contrast (4.5:1) on its background, light and dark | S | needs no real book: hand-built input or fixture bundle | none | - |
| 155 | code > highlights with classes, never inline styles | S | needs no real book: hand-built input or fixture bundle | none | - |
| 164 | code > highlights a fenced block and renders text fences plainly | S | needs no real book: hand-built input or fixture bundle | none | - |
| 171 | code > never renders an image | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/mastery-island.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 58 | ProgressStore.hasEvents (a count over the book index, not the whole log) > ${name}: false on an empty log and with only another book's events; true with one of the book [loop: [ ['memory', async () => new MemoryProgress()], ['IndexedDB', () => openProgress({ indexed] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 68 | ProgressStore.hasEvents (a count over the book index, not the whole log) > ${name}: bookEvents reads one book's events, oldest first [loop: [ ['memory', async () => new MemoryProgress()], ['IndexedDB', () => openProgress({ indexed] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 80 | hasBookProgress > a card state answers without reading the log | S | needs no real book: hand-built input or fixture bundle | none | - |
| 85 | hasBookProgress > an unreadable log counts as "may have progress" | S | needs no real book: hand-built input or fixture bundle | none | - |
| 91 | islandData (the page load may skip the projection; nothing else does) > fresh device: the load skips (null, no fetch); an import fetches | S | needs no real book: hand-built input or fixture bundle | none | - |
| 100 | islandData (the page load may skip the projection; nothing else does) > only another book on the device: still skips | S | needs no real book: hand-built input or fixture bundle | none | - |
| 109 | islandData (the page load may skip the projection; nothing else does) > a card-only store (no event of the book): fetches and renders the card states | S | needs no real book: hand-built input or fixture bundle | none | - |
| 118 | islandData (the page load may skip the projection; nothing else does) > an event of the book and no card state: fetches | S | needs no real book: hand-built input or fixture bundle | none | - |
| 126 | islandData (the page load may skip the projection; nothing else does) > an event of the book: the fetch path reads the book's events (the items' evidence), not other books' | S | needs no real book: hand-built input or fixture bundle | none | - |
| 134 | islandData (the page load may skip the projection; nothing else does) > a failed "has events" check still fetches (and renders when the log itself reads) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 143 | islandData (the page load may skip the projection; nothing else does) > a failed events read fails the whole read (nothing of it is shown) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 150 | islandData (the page load may skip the projection; nothing else does) > a failed card read rejects (the island keeps its build-time rows) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 206 | the views and the fills (each read is shown whole) > stripView / mapView: every row, the status, the map open | S | needs no real book: hand-built input or fixture bundle | none | - |
| 216 | the views and the fills (each read is shown whole) > DOM: fillStrip and fillMap write every row and the status line of a read | S | needs no real book: hand-built input or fixture bundle | none | - |
| 236 | the views and the fills (each read is shown whole) > an events read failing fails the newest read; an older complete read still applies, whole | S | needs no real book: hand-built input or fixture bundle | none | - |
| 280 | bindIsland (which page events refresh, whether they may skip, and which read wins) > load and back-forward restore may skip; an import forces a fetch; a plain pageshow does nothing | S | needs no real book: hand-built input or fixture bundle | none | - |
| 294 | bindIsland (which page events refresh, whether they may skip, and which read wins) > overlapping refreshes finishing out of order: the newest read wins, the older one is dropped | S | needs no real book: hand-built input or fixture bundle | none | - |
| 309 | bindIsland (which page events refresh, whether they may skip, and which read wins) > in order, each newest read is applied; a superseded read that fails is not reported | S | needs no real book: hand-built input or fixture bundle | none | - |
| 334 | bindIsland (which page events refresh, whether they may skip, and which read wins) > an older read pending, the newest fails: the older read is still shown (and reported failure is the newest's) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 349 | bindIsland (which page events refresh, whether they may skip, and which read wins) > an older read pending, the newest never settles: the older read is still shown | S | needs no real book: hand-built input or fixture bundle | none | - |
| 363 | bindIsland (which page events refresh, whether they may skip, and which read wins) > an older read failing while a newer one is pending is not reported; the newer read is shown | S | needs no real book: hand-built input or fixture bundle | none | - |
| 379 | bindIsland (which page events refresh, whether they may skip, and which read wins) > the newest apply throws while an older read is pending: the older read still applies and the island is ready | S | needs no real book: hand-built input or fixture bundle | none | - |
| 406 | bindIsland (which page events refresh, whether they may skip, and which read wins) > an apply that throws is reported through fail, never an unhandled rejection | S | needs no real book: hand-built input or fixture bundle | none | - |
| 420 | bindIsland (which page events refresh, whether they may skip, and which read wins) > with the real store: an import during a slow load shows the import, not the load | S | needs no real book: hand-built input or fixture bundle | none | - |
| 438 | bindIsland (which page events refresh, whether they may skip, and which read wins) > end to end on a fresh device: load and restore fetch nothing, an import fetches | S | needs no real book: hand-built input or fixture bundle | none | - |
| 454 | bindIsland (which page events refresh, whether they may skip, and which read wins) > end to end after a review: a restore fetches | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/mastery.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 59 | attribution > takes a predict card from its block, a concept card from its concept, items from their concepts | S | needs no real book: hand-built input or fixture bundle | none | - |
| 72 | the map without a threshold > has no MIN_ATTRIBUTED and no mode | S | needs no real book: hand-built input or fixture bundle | none | - |
| 77 | the map without a threshold > lists every registry concept, however little evidence it has | S | needs no real book: hand-built input or fixture bundle | none | - |
| 85 | the map without a threshold > lists a concept with no attributed evidence at all | S | needs no real book: hand-built input or fixture bundle | none | - |
| 95 | the map without a threshold > groups by registry category, in registry order, then concepts from other books | S | needs no real book: hand-built input or fixture bundle | none | - |
| 102 | the map without a threshold > links where a concept is introduced and practised, and each unit’s practice page with its exercise count | S | needs no real book: hand-built input or fixture bundle | none | - |
| 126 | 1/k weighting > projects every card and every concept | S | needs no real book: hand-built input or fixture bundle | none | - |
| 131 | 1/k weighting > lets a 17-concept card add only 1/17 to each concept | S | needs no real book: hand-built input or fixture bundle | none | - |
| 138 | 1/k weighting > counts a single-concept card at full weight | S | needs no real book: hand-built input or fixture bundle | none | - |
| 143 | 1/k weighting > gives a concept whose only card is the 17-concept card that card’s 1/17 weight beside its items | S | needs no real book: hand-built input or fixture bundle | none | - |
| 151 | 1/k weighting > counts a card as known only from box 3 | S | needs no real book: hand-built input or fixture bundle | none | - |
| 159 | the D5 evidence states > is "no practice yet" with no attributed card | S | needs no real book: hand-built input or fixture bundle | none | - |
| 164 | the D5 evidence states > is "not started" with attributed cards, none reviewed | S | needs no real book: hand-built input or fixture bundle | none | - |
| 169 | the D5 evidence states > scores an unreviewed card 0 once anything is reviewed | S | needs no real book: hand-built input or fixture bundle | none | - |
| 262 | the build-time rows equal the islands with no progress (the load-time skip is exact) > every strip row of every entry: stripRowState == unitEvidence with no card state and no item progress | S | needs no real book: hand-built input or fixture bundle | none | - |
| 274 | the build-time rows equal the islands with no progress (the load-time skip is exact) > every map row of every book: mapConceptState == bookEvidence with no card state and no item progress | S | needs no real book: hand-built input or fixture bundle | none | - |
| 283 | the build-time rows equal the islands with no progress (the load-time skip is exact) > a concept with items and no card is "not started" in both views; one with neither, "no practice yet" | S | needs no real book: hand-built input or fixture bundle | none | - |
| 302 | the build-time rows equal the islands with no progress (the load-time skip is exact) > a hand-made projection: "not started" with cards, "no practice yet" without | S | needs no real book: hand-built input or fixture bundle | none | - |
| 311 | unitStrip > lists the introduced concepts, then the practised ones, in manifest order | S | needs no real book: hand-built input or fixture bundle | none | - |
| 328 | unitStrip > scopes the evidence to the unit’s own cards | S | needs no real book: hand-built input or fixture bundle | none | - |
| 347 | unitStrip > shows both empty states | S | needs no real book: hand-built input or fixture bundle | none | - |
| 358 | unitStrip > resolves a qualified id from a contest book against python-projects | S | needs no real book: hand-built input or fixture bundle | none | - |
| 364 | unitStrip > resolves a qualified aio id against aio-ml, linking its introducing unit | S | needs no real book: hand-built input or fixture bundle | none | - |
| 370 | unitStrip > names a qualified id of a book that is not loaded by its id, with no link | S | needs no real book: hand-built input or fixture bundle | none | - |
| 380 | unitStrip > the anchor fallback chain > links a concept marked on a card to that card’s section | S | needs no real book: hand-built input or fixture bundle | none | - |
| 389 | unitStrip > the anchor fallback chain > links a concept marked on a band heading to the band | S | needs no real book: hand-built input or fixture bundle | none | - |
| 393 | unitStrip > the anchor fallback chain > falls back to the introducing unit’s page without a marker | S | needs no real book: hand-built input or fixture bundle | none | - |
| 398 | unitStrip > the anchor fallback chain > falls back to the glossary, then to no link | S | needs no real book: hand-built input or fixture bundle | none | - |
| 403 | unitStrip > the anchor fallback chain > links the page itself when the lesson renders flat | S | needs no real book: hand-built input or fixture bundle | none | - |
| 411 | unitStrip > is empty for an entry without concepts, and refuses an unknown entry | S | needs no real book: hand-built input or fixture bundle | none | - |
| 416 | unitStrip > puts every entry concept in the projection and the map | S | needs no real book: hand-built input or fixture bundle | none | - |
| 430 | real bundles > builds a map, a projection and every entry strip for every book | S | walks every real bundle | concept registry; a concept required from another book | K, A |
| 456 | entryLabel (content review [opus] R1) > prefixes a plain title with its kind and number | S | needs no real book: hand-built input or fixture bundle | none | - |
| 459 | entryLabel (content review [opus] R1) > keeps a title that already names its kind and number | S | needs no real book: hand-built input or fixture bundle | none | - |
| 463 | entryLabel (content review [opus] R1) > does not mistake Unit 10 for Unit 1 | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/math-split.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 16 | the places of a break > %s [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 30 | the places of a break > a piece is never only an operator, and a prefix sign stays with its term: %s [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 46 | the places of a break > not after the comma inside a number, which has no space: %s [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 59 | the places of a break > never inside a fraction, root, script or matrix: %s [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 66 | one level down > only in a piece that is still long, in parentheses or brackets | S | needs no real book: hand-built input or fixture bundle | none | - |
| 75 | one level down > not two levels down, and not in braces, bars or angles | S | needs no real book: hand-built input or fixture bundle | none | - |
| 79 | one level down > a function keeps its bracket | S | needs no real book: hand-built input or fixture bundle | none | - |
| 85 | fences > %s [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 104 | fences > a row that does not balance is not split: %s [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 111 | operators keep their form > at both ends of a piece, and not at the ends of the formula | S | needs no real book: hand-built input or fixture bundle | none | - |
| 115 | operators keep their form > a sign after a comma has the spacing of today | S | needs no real book: hand-built input or fixture bundle | none | - |
| 118 | operators keep their form > a bar too, but not as the base of a script, and no bracket, which has one form | S | needs no real book: hand-built input or fixture bundle | none | - |
| 141 | formulas of the books > %s [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 144 | formulas of the books > the pieces of every formula in the bundles, joined, are the old row | A ? | needs more than 200 split formulas; only the aio books have them | formulas | - |
| 170 | what the page gets > two layers: the whole formula, byte for byte, and the pieces, hidden from screen readers and from the search | S | needs no real book: hand-built input or fixture bundle | none | - |
| 180 | what the page gets > the last piece keeps its punctuation, which a screen reader still reads | S | needs no real book: hand-built input or fixture bundle | none | - |
| 190 | what the page gets > in lists, headings and checklist lines too | S | needs no real book: hand-built input or fixture bundle | none | - |
| 194 | what the page gets > a table cell, a short formula and a display formula stay as they are | S | needs no real book: hand-built input or fixture bundle | none | - |
| 203 | what the page gets > the same formula in a table and in a paragraph, in either order | S | needs no real book: hand-built input or fixture bundle | none | - |
| 208 | what the page gets > a formula that KaTeX cannot read is still shown as code | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/node-version.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 6 | nodeVersionProblem > accepts Node 22.12 and later | S | needs no real book: hand-built input or fixture bundle | none | - |
| 10 | nodeVersionProblem > explains how to get a usable Node on anything older | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/normalise.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 50 | hash_vectors.json > has the vectors | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 54 | hash_vectors.json > normalises %s [loop: each] | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 58 | hash_vectors.json > hashes %s [loop: each] | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 62 | hash_vectors.json > covers the characters where Python and JavaScript \s differ | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 79 | parity with Python: every hash_vectors.json vector, all fields > uses only fields the TypeScript normaliser understands | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 83 | parity with Python: every hash_vectors.json vector, all fields > reproduces every vector's normalised text and hash | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 97 | case vectors: the length-framed observation and caseHash (plan cases-001) > has the case vectors and no other kind | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 102 | case vectors: the length-framed observation and caseHash (plan cases-001) > reproduces every case vector's framed text and hash | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 114 | case vectors: the length-framed observation and caseHash (plan cases-001) > covers multi-line stdout, an observed None, the framing characters and a non-BMP character | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 121 | case vectors: the length-framed observation and caseHash (plan cases-001) > frames an observed None differently from no observation | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 126 | case vectors: the length-framed observation and caseHash (plan cases-001) > counts code points, not UTF-16 units | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 130 | case vectors: the length-framed observation and caseHash (plan cases-001) > rejects an inconsistent observation and a bad case number | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 139 | Python \s, not JavaScript \s > collapses U+001C..U+001F and U+0085 (JavaScript \s does not) | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 143 | Python \s, not JavaScript \s > keeps U+FEFF (JavaScript \s would strip it) | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 147 | Python \s, not JavaScript \s > splits lines only on \n and \r, as Python split("\n") after folding CR | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 155 | whitespace: exact (plan 102 rule 3) > keeps tabs, indentation and inner runs | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 160 | whitespace: exact (plan 102 rule 3) > folds CRLF, strips trailing whitespace per line, drops leading and trailing blank lines | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 164 | whitespace: exact (plan 102 rule 3) > hashes a\tb and a b differently under exact, the same under collapse | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 174 | aliases (plan 102 rule 3) > maps the typed form to the canonical one | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 178 | aliases (plan 102 rule 3) > applies after case folding | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 184 | aliases (plan 102 rule 3) > applies after whitespace collapsing | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 188 | aliases (plan 102 rule 3) > prefers the longest key and maps in one pass | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 193 | aliases (plan 102 rule 3) > makes ^ and ↑ hash the same, and differ without the alias | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 202 | casefold > folds like Python on the known special cases | S | needs no real book: tools/export/hash_vectors.json | none | - |
| 213 | casefold > agrees with Python str.casefold() on every code point Python assigns | S | needs no real book: tools/export/hash_vectors.json | none | - |

### `site/test/offline-records.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 27 | offline records > stores one record per book, replacing it on a new confirmation | S | needs no real book: hand-built input or fixture bundle | none | - |
| 38 | offline records > repairs a database that exists without its store (created by an open without a version after the storage was cleared) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 56 | offline records > refuses to write a malformed record, and ignores one found in the store | S | needs no real book: hand-built input or fixture bundle | none | - |
| 73 | offline records > keeps exactly the confirmed caches when the worker sweeps, and reports the book status | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/offline-workers.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 99 | the runner's worker: a download with packages > caches the packages a book names, with an honest total, and records them | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 108 | the runner's worker: a download with packages > fetches and records none for a book that names none | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 115 | the runner's worker: a download with packages > confirms nothing when a package is refused or unknown | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 125 | an install > completes the files of the sets the records name, and no others | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 134 | an install > fetches nothing when no book is downloaded | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 138 | an install > fails when it cannot finish, and the old release stays | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 148 | an install > copies the Pyodide an older release kept under the old name instead of fetching it | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 157 | an install > scans again until no record is new | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 173 | a download and an install, in either order > scan first: the download sees the waiting worker, which completes its own files before the record is written | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 196 | a download and an install, in either order > write first: the install that starts during the write sees the record | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 211 | a download and an install, in either order > an install held before its last scan is completed by the download | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 222 | a download and an install, in either order > reports failure and confirms nothing when the waiting worker cannot finish | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 236 | a download and an install, in either order > confirms nothing for a worker that is no longer the active one | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 253 | cleanup > does nothing while a worker is installing or waiting, and deletes the old release after it | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 269 | cleanup > that already holds the lock finishes before a new install writes anything | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 284 | cleanup > waits until every set a record names is complete | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 293 | cleanup > removes the old names, keeping a Pyodide it can still use | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 304 | a release that waited while an older one confirmed a book > says it is not ready, completes its files, and then is | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 315 | a release that waited while an older one confirmed a book > the deployed release confirms after the scan, and the browser activates this one: the old files serve the book until the new ones are whole | S | takes the deployed worker from git (2187c82d) | none | - |
| 379 | a release that waited while an older one confirmed a book > its runner page is the old release's, offline, as long as its own shell is only begun | S | takes the deployed worker from git (2187c82d) | none | - |
| 388 | a release that waited while an older one confirmed a book > and it is a whole one: not that of a release in between which was only begun too | S | takes the deployed worker from git (2187c82d) | none | - |
| 403 | a release that waited while an older one confirmed a book > of two whole ones, that of the release which confirmed the book | S | takes the deployed worker from git (2187c82d) | none | - |
| 445 | a release that waited while an older one confirmed a book > before a takeover the old runner (${which}) refuses every download the new site's pages ask for, so none can be running [loop: [false, true]] | S | takes the deployed worker from git (2187c82d) | none | - |
| 452 | a release that waited while an older one confirmed a book > a takeover cuts off only what a closed page of the old release (${which}) had begun: the finished book stays, and the other downloads again [loop: [false, true]] | S | takes the deployed worker from git (2187c82d) | none | - |
| 471 | a release that waited while an older one confirmed a book > a second tab opened just before a takeover keeps its old runner page (${which}): what its Runs and Checks load is served, and kept until it closes [loop: [false, true]] | S | takes the deployed worker from git (2187c82d) | none | - |
| 498 | a release that waited while an older one confirmed a book > cleanup leaves the old shell while one of its pages is open, though this release's worker served it | S | takes the deployed worker from git (2187c82d) | none | - |
| 510 | a release that waited while an older one confirmed a book > keeps an older release's packages while a record names one this release dropped | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 549 | the site's worker keeps the same rules for its shell > passes the packages on in its status | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 553 | the site's worker keeps the same rules for its shell > completes a waiting release before it confirms a book, and cleans up only after it is active | S | needs no real book: workers in memory; the tests of the deployed release take its source from git (2187c82d) | none | - |
| 568 | the site's worker keeps the same rules for its shell > activated by the browser after the deployed release confirmed a book, it opens the book from the old files | S | takes the deployed worker from git (2187c82d) | none | - |

### `site/test/origins.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 12 | registrableDomain > takes one label past the public suffix | S | needs no real book: hand-built input or fixture bundle | none | - |
| 19 | registrableDomain > knows a public suffix is not registrable | S | needs no real book: hand-built input or fixture bundle | none | - |
| 26 | checkPair > accepts run.<domain> for <domain> (same site) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 30 | checkPair > rejects a runner on another registrable domain (cross-site) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 35 | checkPair > rejects one origin for both, a non-origin, and plain http off loopback | S | needs no real book: hand-built input or fixture bundle | none | - |
| 40 | checkPair > allows the loopback pair (the local tests), and only over http | S | needs no real book: hand-built input or fixture bundle | none | - |
| 45 | checkPair > checks a preview pair only for two valid, different origins | S | needs no real book: hand-built input or fixture bundle | none | - |
| 51 | deploy/origins.json > validates, with production same-site and the preview pair listed | S | needs no real book: hand-built input or fixture bundle | none | - |
| 61 | deploy/origins.json > refuses a cross-site production runner | S | needs no real book: hand-built input or fixture bundle | none | - |
| 67 | deploy/origins.json > resolves local, production (with the preview pair) and the env overrides | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/pager.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 37 | hash resolution > resolves an item anchor, its heading id, and an id inside a before block to the step | S | needs no real book: hand-built input or fixture bundle | none | - |
| 44 | hash resolution > shows the first item at load for an empty or unknown hash | S | needs no real book: hand-built input or fixture bundle | none | - |
| 51 | hash resolution > leaves the current step unchanged for an unresolvable hash after load (the skip link) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 57 | hash resolution > decodes a percent-encoded hash and tolerates a malformed one | S | needs no real book: hand-built input or fixture bundle | none | - |
| 65 | Previous / Next > has no Previous on the first step and no Next on the last | S | needs no real book: hand-built input or fixture bundle | none | - |
| 71 | Previous / Next > writes the position as "4 of 12" | S | needs no real book: hand-built input or fixture bundle | none | - |
| 92 | status (plan cases-001 D.4: on the current check revision) > is passed after any current-revision pass, even after a later failed check | S | needs no real book: hand-built input or fixture bundle | none | - |
| 98 | status (plan cases-001 D.4: on the current check revision) > never counts a partial assert or fixtures run as passed | S | needs no real book: hand-built input or fixture bundle | none | - |
| 102 | status (plan cases-001 D.4: on the current check revision) > is passed for a self-check item whose latest current-revision checklist is done | S | needs no real book: hand-built input or fixture bundle | none | - |
| 107 | status (plan cases-001 D.4: on the current check revision) > is only tried for an automatic item whose also_check list is done but whose check failed | S | needs no real book: hand-built input or fixture bundle | none | - |
| 113 | status (plan cases-001 D.4: on the current check revision) > is nothing without events | S | needs no real book: hand-built input or fixture bundle | none | - |
| 119 | status (plan cases-001 D.4: on the current check revision) > shows a legacy (revisionless) pass as "earlier version", beside new single-check events | S | needs no real book: hand-built input or fixture bundle | none | - |
| 131 | status (plan cases-001 D.4: on the current check revision) > shows a case item’s partial best as its percentage, and 10/10 as passed | S | needs no real book: hand-built input or fixture bundle | none | - |
| 138 | status (plan cases-001 D.4: on the current check revision) > scores an item with more than ten cases over its own count, as the page data-cases gives it (plan acsl-cases-002) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 148 | status (plan cases-001 D.4: on the current check revision) > scores a Try-it contents link over its data-cases count (the lesson contents, plan acsl-cases-002) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 161 | status (plan cases-001 D.4: on the current check revision) > never scores a stopped Check (fewer than 10 results) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 166 | status (plan cases-001 D.4: on the current check revision) > writes each state as a glyph and its text | S | needs no real book: hand-built input or fixture bundle | none | - |
| 177 | announcements > names the item and the outcome, and says when it was not saved | S | needs no real book: hand-built input or fixture bundle | none | - |
| 188 | groups from before blocks > starts a group only at a before block with a heading; it lasts until the next | S | needs no real book: hand-built input or fixture bundle | none | - |
| 208 | groups from before blocks > takes the label from the heading only (a heading plus a marker comment, or a paragraph) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 217 | groups from before blocks > ignores a heading inside a code fence and blocks without Markdown | S | needs no real book: hand-built input or fixture bundle | none | - |
| 224 | groups from before blocks > builds the grouped jump list in item order | S | needs no real book: hand-built input or fixture bundle | none | - |
| 238 | groups from before blocks > does not repeat the Challenge tag under a kicker that says Challenge | S | needs no real book: hand-built input or fixture bundle | none | - |
| 244 | groups from before blocks > gives every practice item of the demo book a group field and a jump entry | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/program-cases.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 62 | the fixture > has every kind of pilot item: Sets A, B and C, a function, tests on an answer, and one input set with three cases | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 72 | the client projection > %s: holds the allow-listed keys and no key that names an answer [loop: each] | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 84 | the client projection > %s: makes a request that the runner accepts, for every set and for one [loop: each] | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 97 | the client projection > sends the bans and the required answers with a Check only | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 105 | the client projection > ships a written answer for Set A alone | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 114 | the answers > pass by the hash of the value alone, and never when they are not a value | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 123 | the answers > say in words why they did not pass | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 136 | the answers > never call the result of a test on an answer the student's own | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 152 | the answers > are named by their case, and by their set when there are others | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 158 | the answers > pass the Check only all together, with every required answer; a program stopped before those has none | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 178 | the results by answer > make a line for each answer, with the sets that are not right first | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 186 | the results by answer > tell one error once, with every answer that it stopped | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 203 | the results by answer > keep different causes apart: an error on some sets and the time limit on others are both told | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 213 | the results by answer > say what is not set, and what was not run | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 221 | the results by answer > are one answer when the statement calls two parts the same, and count while they come | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 231 | a set's values (design 019 D9) > stand in the Given code where the problem has them there | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 246 | a set's values (design 019 D9) > are lines of their own for an input further down, an argument and a setup | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 257 | a set's values (design 019 D9) > are offered when there are two sets or more, and are named as sets | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 272 | the practice view > locks the Given code above an editor with the rest, and lists the bans before any Check | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 288 | the statement's empty code blocks > are left out when the editor has their line, and only then | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 296 | the statement's empty code blocks > are not on an item page with an editor, whose given code stays | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 303 | the statement's empty code blocks > leave the checklist to say what each tick means | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 323 | when an item with a checklist is passed (design 019 D5) > needs all its cases and every tick; unticking one undoes it | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 334 | when an item with a checklist is passed (design 019 D5) > needs the required answers that are not scored: all cases right without them is not passed | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 340 | when an item with a checklist is passed (design 019 D5) > does not meet the unit's 80% while a required answer is blank | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 356 | when an item with a checklist is passed (design 019 D5) > meets the unit's 80% with the checklist too | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 363 | when an item with a checklist is passed (design 019 D5) > counts only the current revision: a changed item asks for its cases and its ticks again | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 376 | when an item with a checklist is passed (design 019 D5) > has the same answer in the jump list, in words, and in the unit status | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 389 | when an item with a checklist is passed (design 019 D5) > says what is still open | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 397 | when an item with a checklist is passed (design 019 D5) > is what the page and mastery.json say of the item: one rule from both | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 409 | an item with fewer than ten cases (single_set) > is scored over its own three cases, up to passed | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 429 | an item with fewer than ten cases (single_set) > leaves the floor of ten for every other item | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 436 | an item without `completion` (python-concepts, ACSL) > passes on its cases alone, its also_check list ticked or not | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |

### `site/test/program-item.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 43 | what a screen reader is told of a Check > is its start and its end, however many cases it has; the running count is there to see | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 62 | what "Check these values" adds to the practice line > is nothing unless the set was judged | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 72 | what stands there at the end > has a line for each answer, and keeps the first set that is wrong in sight | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 82 | what stands there at the end > says that all cases ran only when no answer was cut off by an error | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 94 | what stands there at the end > says whose output it shows: other values than the page's after a full Check, the page's own otherwise | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 110 | what stands there at the end > has marks and no bullets on the required answers | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 117 | what stands there at the end > names a missing answer once | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |
| 125 | what stands there at the end > says after the time limit what was not run, and counts it as not passed | S | needs no real book: copied aio-ml items in site/test/fixtures/aio-cases | none | - |

### `site/test/progress-io.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 91 | the export file > validates against the schema, with events, cards and resume and no attempts by default | S | needs no real book: tools/export/schema | none | - |
| 107 | the export file > adds the attempt store only when asked, clearly named | S | needs no real book: tools/export/schema | none | - |
| 116 | the export file > gives a legacy record without updated_at the epoch | S | needs no real book: tools/export/schema | none | - |
| 123 | the export file > validateExport agrees with Ajv on valid and mutated files | S | needs no real book: tools/export/schema | none | - |
| 175 | the export file > refuses Object.prototype key names at every record level with the schema message, never a TypeError | S | needs no real book: tools/export/schema | none | - |
| 236 | import refuses a bad file with a student-friendly message > malformed JSON | S | needs no real book: tools/export/schema | none | - |
| 241 | import refuses a bad file with a student-friendly message > an empty file, or JSON that is not a progress file | S | needs no real book: tools/export/schema | none | - |
| 247 | import refuses a bad file with a student-friendly message > an unknown schema | S | needs no real book: tools/export/schema | none | - |
| 254 | import refuses a bad file with a student-friendly message > a file that breaks the schema | S | needs no real book: tools/export/schema | none | - |
| 267 | import refuses a bad file with a student-friendly message > a file over 20 MB, before reading it | S | needs no real book: tools/export/schema | none | - |
| 292 | mixed-version progress (plan cases-001 D.2) > reads a 1.0.0 export (1.0.0 events) and writes 1.1.0 | S | needs no real book: tools/export/schema | none | - |
| 304 | mixed-version progress (plan cases-001 D.2) > refuses a 1.0.0 event that carries a revision, in either export version | S | needs no real book: tools/export/schema | none | - |
| 313 | mixed-version progress (plan cases-001 D.2) > round-trips legacy and new events, keeping both histories (${kind}) [loop: ['IndexedDB', 'memory'] as const] | S | needs no real book: tools/export/schema | none | - |
| 346 | merge (${kind}) > export -> fresh store -> import restores cards, resume and events [loop: ['IndexedDB', 'memory'] as const] | S | needs no real book: tools/export/schema | none | - |
| 360 | merge (${kind}) > imports attempts by attempt_id when the file has them [loop: ['IndexedDB', 'memory'] as const] | S | needs no real book: tools/export/schema | none | - |
| 369 | merge (${kind}) > importing the same file twice into an existing, newer store leaves it byte-for-byte unchanged [loop: ['IndexedDB', 'memory'] as const] | S | needs no real book: tools/export/schema | none | - |
| 392 | merge (${kind}) > importing twice after a real merge changes nothing the second time [loop: ['IndexedDB', 'memory'] as const] | S | needs no real book: tools/export/schema | none | - |
| 406 | merge (${kind}) > an older export never regresses newer cards or resume [loop: ['IndexedDB', 'memory'] as const] | S | needs no real book: tools/export/schema | none | - |
| 416 | merge (${kind}) > a newer export wins over older local cards and resume [loop: ['IndexedDB', 'memory'] as const] | S | needs no real book: tools/export/schema | none | - |
| 428 | merge (${kind}) > a tie on updated_at keeps the local record [loop: ['IndexedDB', 'memory'] as const] | S | needs no real book: tools/export/schema | none | - |
| 448 | merge (${kind}) > a legacy local record without updated_at counts as the oldest [loop: ['IndexedDB', 'memory'] as const] | S | needs no real book: tools/export/schema | none | - |
| 476 | planMerge > resolves a file's duplicate keys by the later updated_at, the first on a tie | S | needs no real book: tools/export/schema | none | - |
| 482 | planMerge > writes a kept legacy local record with the epoch (a file record that cannot be read never wins) | S | needs no real book: tools/export/schema | none | - |
| 489 | planMerge > stamps a missing or unreadable updated_at as the oldest | S | needs no real book: tools/export/schema | none | - |

### `site/test/progress.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 57 | events > makes a schema-valid event with a UUID and a UTC Z timestamp | S | needs no real book: tools/export/schema | none | - |
| 67 | events > makes distinct UUIDs, also without crypto.randomUUID | S | needs no real book: tools/export/schema | none | - |
| 79 | events > refuses an event the schema rejects | S | needs no real book: tools/export/schema | none | - |
| 84 | events > validateEvent agrees with Ajv on valid and mutated events | S | needs no real book: tools/export/schema | none | - |
| 134 | progress events 1.1.0 (plan cases-001 D.2) > writes 1.1.0 events, with the revision when the attempt names one | S | needs no real book: tools/export/schema | none | - |
| 141 | progress events 1.1.0 (plan cases-001 D.2) > accepts a 1.0.0 event (no revision) and refuses a 1.0.0 event with one | S | needs no real book: tools/export/schema | none | - |
| 148 | progress events 1.1.0 (plan cases-001 D.2) > records the revision from every attempt producer: a Check, a typed answer and a checklist | S | needs no real book: tools/export/schema | none | - |
| 163 | progress events 1.1.0 (plan cases-001 D.2) > keeps the IndexedDB store unchanged at version 2: legacy events stay beside new ones | S | needs no real book: tools/export/schema | none | - |
| 195 | IndexedDB store > opens database py4kids with the events, cards, resume and attempts stores | S | needs no real book: tools/export/schema | none | - |
| 208 | IndexedDB store > records a card review: Leitner state plus a schema-valid card event | S | needs no real book: tools/export/schema | none | - |
| 222 | IndexedDB store > records an early correct review as a card event without promoting the card | S | needs no real book: tools/export/schema | none | - |
| 233 | IndexedDB store > leaves the card state untouched when the event is invalid | S | needs no real book: tools/export/schema | none | - |
| 239 | IndexedDB store > records self-check checklists and slides | S | needs no real book: tools/export/schema | none | - |
| 254 | IndexedDB store > keeps the resume position per book, with updated_at | S | needs no real book: tools/export/schema | none | - |
| 263 | IndexedDB store > persists across reopening | S | needs no real book: tools/export/schema | none | - |
| 280 | the no-IndexedDB fallback > works in memory without saving when IndexedDB is missing | S | needs no real book: tools/export/schema | none | - |
| 294 | the no-IndexedDB fallback > falls back when IndexedDB refuses to open (a private window) | S | needs no real book: tools/export/schema | none | - |
| 311 | the no-IndexedDB fallback > falls back when no indexedDB global exists (Node has none) | S | needs no real book: tools/export/schema | none | - |
| 316 | the no-IndexedDB fallback > says so once | S | needs no real book: tools/export/schema | none | - |
| 326 | the no-IndexedDB fallback > says so once per visit when the page can remember it | S | needs no real book: tools/export/schema | none | - |
| 337 | the no-IndexedDB fallback > never shows the notice when progress is saved | S | needs no real book: tools/export/schema | none | - |

### `site/test/pwa-build.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 78 | the icons (rasterised from public/favicon.svg) > reads the favicon design | S | needs no real book: hand-built input or fixture bundle | none | - |
| 95 | the icons (rasterised from public/favicon.svg) > writes a valid PNG: rounded corners transparent, the stroke white, the background blue | S | needs no real book: hand-built input or fixture bundle | none | - |
| 116 | the manifest builder > maps dist paths and URLs both ways | S | needs no real book: hand-built input or fixture bundle | none | - |
| 123 | the manifest builder > finds what a page loads, not where it links | S | needs no real book: hand-built input or fixture bundle | none | - |
| 132 | the manifest builder > lists the book, the assets its pages import (transitively), and its Pagefind fragments only | S | needs no real book: hand-built input or fixture bundle | none | - |
| 158 | the manifest builder > is deterministic: two builds of the same dist are byte-identical | S | needs no real book: hand-built input or fixture bundle | none | - |
| 166 | the manifest builder > changes a book's content hash with its files and the assets it loads, not with other pages | S | needs no real book: hand-built input or fixture bundle | none | - |
| 180 | the manifest builder > refuses a page that loads a file not in dist/ | S | needs no real book: hand-built input or fixture bundle | none | - |
| 188 | the scientific packages of a book (plan aio-005 Phase C) > are the union of its bundle's entries, and named only by a book that has some | S | needs no real book: hand-built input or fixture bundle | none | - |
| 209 | release-specific asset URLs > renames the root assets and Pagefind, and rewrites the pages | S | needs no real book: hand-built input or fixture bundle | none | - |
| 225 | release-specific asset URLs > names a stable-named asset outside the books | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/release.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 53 | release_id > is the same for the same inputs, wherever they are and whenever they were written | S | needs no real book: hand-built input or fixture bundle | none | - |
| 60 | release_id > leaves out release.json, the one file that carries it (no circularity) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 72 | release_id > is recomputed from the emitted files to the id in both release.json files | S | needs no real book: hand-built input or fixture bundle | none | - |
| 79 | release_id > changes when one runner file changes, is renamed, is added, or moves between the dists | S | needs no real book: hand-built input or fixture bundle | none | - |
| 96 | the 25 MiB check > names a file over the limit, and writeRelease refuses the build | S | needs no real book: hand-built input or fixture bundle | none | - |
| 110 | the release descriptions > describes the site shell (no book, Pagefind, manifest, sw.js or _headers) and the books | S | needs no real book: hand-built input or fixture bundle | none | - |
| 117 | the release descriptions > describes the runner shell and its versioned Pyodide | S | needs no real book: hand-built input or fixture bundle | none | - |
| 140 | the scientific packages (plan aio-005 Phase A) > are a section of their own, one set per name with its dependencies and the lockfile | S | needs no real book: hand-built input or fixture bundle | none | - |
| 159 | the scientific packages (plan aio-005 Phase A) > give their size to a book that names some, and to no other | S | needs no real book: hand-built input or fixture bundle | none | - |
| 170 | the scientific packages (plan aio-005 Phase A) > are refused when a file belongs to no set, or there are two folders or lockfiles | S | needs no real book: hand-built input or fixture bundle | none | - |
| 183 | the scientific packages (plan aio-005 Phase A) > are in the built runner: 19 files under the limit, and a lockfile | S | shared behaviour | built runner | - |
| 208 | the real release (rebuilt runner) > rebuilds to the same id, and one changed runner file changes it | S | shared behaviour | built demo site and runner | - |
| 220 | the real release (rebuilt runner) > recomputes the built release_id from site/dist and runner/dist | S | shared behaviour | built demo site and runner | W |

### `site/test/replay.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 15 | replay > runs what has not run, in order | S | needs no real book: hand-built input or fixture bundle | none | - |
| 19 | replay > stops at a block that ran out of time, or took Python with it | S | needs no real book: hand-built input or fixture bundle | none | - |
| 23 | replay > goes on after an ordinary error, as a notebook does | S | needs no real book: hand-built input or fixture bundle | none | - |
| 26 | replay > says why | S | needs no real book: hand-built input or fixture bundle | none | - |
| 32 | shows scratch work only when it is the student's own, until an attempt is a program of their own | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/revision.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 30 | canonical JSON > sorts keys at every depth, keeps array order, and has no insignificant whitespace | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 34 | canonical JSON > omits only absent or empty top-level check fields; values inside a field are kept | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 47 | revision stability across the 2.1.0 -> 2.2.0 rebuild > matches the independently computed golden revisions | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 54 | revision stability across the 2.1.0 -> 2.2.0 rebuild > keeps every unchanged item byte-identical, including an authored answer_format | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 76 | revision stability across the 2.1.0 -> 2.2.0 rebuild > changes when test cases are added (a pass before cases is an earlier version) | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 86 | revision stability across the 2.1.0 -> 2.2.0 rebuild > is sha256: + 64 hex digits | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 92 | revision stability across the 2.2.0 -> 3.0.0 step (plan tryit-001 B.7) > keeps every existing item byte-identical; a Try-it item gets its own revision | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 111 | revision stability across the 3.0.0 -> 3.1.0 rebuild (plan acsl-cases-001; first written as 2.2.0 -> 2.3.0) > matches the independently computed golden revisions, stdin-cases and fixtures items included | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 116 | revision stability across the 3.0.0 -> 3.1.0 rebuild (plan acsl-cases-001; first written as 2.2.0 -> 2.3.0) > keeps every 3.0.0 item byte-identical: the schema step changes no revision | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 121 | revision stability across the 3.0.0 -> 3.1.0 rebuild (plan acsl-cases-001; first written as 2.2.0 -> 2.3.0) > puts a stdin-cases item's cases and lines format in its check data, and no hash or timing | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 131 | revision stability across the 3.0.0 -> 3.1.0 rebuild (plan acsl-cases-001; first written as 2.2.0 -> 2.3.0) > changes with a changed input line or expected observation; a changed timing changes nothing | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 146 | the revision in the projections > is in every check projection, the practice page and mastery.json, and they agree | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 161 | the revision in the projections > is one of the cases projection’s keys | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 172 | real bundles > gives every item a well-formed revision, the same in its projection and mastery.json | S | walks every real bundle | items | K, A |
| 187 | revision stability across the 3.1.0 -> 3.2.0 rebuild (plan acsl-cases-002: ten cases a minimum) > matches the independently computed golden revisions, an 11-case item included | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 193 | revision stability across the 3.1.0 -> 3.2.0 rebuild (plan acsl-cases-002: ten cases a minimum) > keeps every 3.1.0 item byte-identical: the schema step changes no revision | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 199 | revision stability across the 3.1.0 -> 3.2.0 rebuild (plan acsl-cases-002: ten cases a minimum) > puts every case of an item in its check data: an eleventh case changes the revision | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 230 | an aio item with program cases (schema 3.5.0; plan aio-006; design 019 D12) > covers every grading field, the presence checks and the checklist | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 256 | an aio item with program cases (schema 3.5.0; plan aio-006; design 019 D12) > leaves out what is only shown | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |
| 262 | an aio item with program cases (schema 3.5.0; plan aio-006; design 019 D12) > adds nothing to an item without a program | S | needs no real book: copied real items in site/test/fixtures/revisions; demo fixture | none | - |

### `site/test/runner-client.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 60 | RunnerClient > posts a valid run envelope with the exact runner origin, and accepts the matching result | S | needs no real book: hand-built input or fixture bundle | none | - |
| 78 | RunnerClient > drops a reply from the wrong origin | S | needs no real book: hand-built input or fixture bundle | none | - |
| 87 | RunnerClient > drops a reply from another window on the runner origin (wrong source) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 100 | RunnerClient > drops a reply for an unknown id, the wrong reply type, or the wrong session | S | needs no real book: hand-built input or fixture bundle | none | - |
| 110 | RunnerClient > drops an invalid envelope | S | needs no real book: hand-built input or fixture bundle | none | - |
| 126 | RunnerClient > listens through the given subscription and stops on dispose, rejecting what is pending | S | needs no real book: hand-built input or fixture bundle | none | - |
| 138 | RunnerClient > times out as "runner unavailable" (e.g. the iframe was navigated away) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 152 | RunnerClient > sends reset, ping and interrupt envelopes; interrupt only for a pending run | S | needs no real book: hand-built input or fixture bundle | none | - |
| 169 | RunnerClient > refuses to send an invalid request | S | needs no real book: hand-built input or fixture bundle | none | - |
| 176 | RunnerClient > refuses a non-origin runner origin | S | needs no real book: hand-built input or fixture bundle | none | - |
| 186 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > drops an older reply, version 4 included (this page speaks only version 5) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 198 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > rejects with RunnerVersionError when the runner speaks no version that this page knows | S | needs no real book: hand-built input or fixture bundle | none | - |
| 210 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > with an older runner that speaks $supported (a device whose update is not finished) > asks again in the highest version both speak, and goes on in it [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 229 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > with an older runner that speaks $supported (a device whose update is not finished) > a Stop pressed before the first refusal does not fail the run, and reaches the runner [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 242 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > with an older runner that speaks $supported (a device whose update is not finished) > a Stop pressed after another request was refused, and before the run itself was, reaches the run [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 265 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > with an older runner that speaks $supported (a device whose update is not finished) > a stopped run that the older version cannot say is refused, and no Stop is sent for it [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 276 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > with an older runner that speaks $supported (a device whose update is not finished) > speaks version 2 to a runner from before test cases, which cannot be asked for one [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 287 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > with an older runner that speaks $supported (a device whose update is not finished) > sends again each request that was on its way [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 297 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > with an older runner that speaks $supported (a device whose update is not finished) > runs a Python book and an ACSL answer: a lesson block, a Check of given values, one of input lines [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 319 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > with an older runner that speaks $supported (a device whose update is not finished) > refuses in the page what that version cannot say [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 339 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > with an older runner that speaks $supported (a device whose update is not finished) > takes only what that version may answer [loop: each] | S | needs no real book: hand-built input or fixture bundle | none | - |
| 353 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > precaches with progress, and resolves on precached | S | needs no real book: hand-built input or fixture bundle | none | - |
| 366 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > sends prepare-activate and resolves on runner-activated; progress for another request is dropped | S | needs no real book: hand-built input or fixture bundle | none | - |
| 376 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > asks the runner for its own state (record and workers), and binds the state reply to that request | S | needs no real book: hand-built input or fixture bundle | none | - |
| 389 | RunnerClient: envelope versions (plans 105, cases-001, aio-005, aio-006) > times out a prepare-activate the runner never answers | S | needs no real book: hand-built input or fixture bundle | none | - |
| 400 | RunnerClient: test cases (envelope version 3, plan cases-001) > posts a case request (check kind case) and accepts its observation | S | needs no real book: hand-built input or fixture bundle | none | - |
| 411 | RunnerClient: test cases (envelope version 3, plan cases-001) > omits case when there is none, and refuses a case with a bad given name | S | needs no real book: hand-built input or fixture bundle | none | - |
| 420 | RunnerClient: test cases (envelope version 3, plan cases-001) > drops a version-2 result even when it carries an observation | S | needs no real book: hand-built input or fixture bundle | none | - |
| 436 | RunnerClient: packages, streamed cases and failed boots (plan aio-005) > sends the packages sorted, and the version-4 run fields only when given | S | needs no real book: hand-built input or fixture bundle | none | - |
| 452 | RunnerClient: packages, streamed cases and failed boots (plan aio-005) > waits as long as packages keep arriving, and gives up a stall limit after the last progress | S | needs no real book: hand-built input or fixture bundle | none | - |
| 470 | RunnerClient: packages, streamed cases and failed boots (plan aio-005) > precaches a book's packages, and waits while its download makes progress | S | needs no real book: hand-built input or fixture bundle | none | - |
| 486 | RunnerClient: packages, streamed cases and failed boots (plan aio-005) > keeps the fixed limit for a request without packages | S | needs no real book: hand-built input or fixture bundle | none | - |
| 496 | RunnerClient: packages, streamed cases and failed boots (plan aio-005) > rejects at once when Python cannot start, saying why | S | needs no real book: hand-built input or fixture bundle | none | - |
| 512 | RunnerClient: packages, streamed cases and failed boots (plan aio-005) > passes each finished case on, and settles only on the result | S | needs no real book: hand-built input or fixture bundle | none | - |
| 535 | RunnerClient: packages, streamed cases and failed boots (plan aio-005) > passes each part of a program check on before its case, with its problems and presence at the end (plan aio-006) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 560 | RunnerClient: packages, streamed cases and failed boots (plan aio-005) > allows a program its presence checks beside its sets | S | needs no real book: hand-built input or fixture bundle | none | - |
| 572 | RunnerClient: packages, streamed cases and failed boots (plan aio-005) > allows every case its budget | S | needs no real book: hand-built input or fixture bundle | none | - |
| 583 | RunnerClient: packages, streamed cases and failed boots (plan aio-005) > names the page's packages in the runner's URL, to prewarm the right worker | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/runner-update.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 17 | goes on when the runner is of this release | S | needs no real book: hand-built input or fixture bundle | none | - |
| 22 | has a waiting runner of this release take over when this is the only tab | S | needs no real book: hand-built input or fixture bundle | none | - |
| 27 | waits for one that is still installing | S | needs no real book: hand-built input or fixture bundle | none | - |
| 31 | leaves it when another tab is open, when it does not take over, or when there is none | S | needs no real book: hand-built input or fixture bundle | none | - |
| 40 | lets the download itself decide when the runner cannot say | S | needs no real book: hand-built input or fixture bundle | none | - |
| 47 | asks for a reload only when the runner is known to be of this release now | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/schema-keys.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 93 | declared > follows oneOf branches, items and if/then | S | needs no real book: fixture bundles demo, aio-demo, aio-cases | none | - |
| 105 | declared > declares the keys of a data map (`answer_format.aliases`), within any `propertyNames` enum | S | needs no real book: fixture bundles demo, aio-demo, aio-cases | none | - |
| 118 | the site reads only declared keys > catches an undeclared read | S | needs no real book: fixture bundles demo, aio-demo, aio-cases | none | - |
| 129 | the site reads only declared keys > judges each book.json against its own document (books with and without PDF links) | S | needs no real book: fixture bundles demo, aio-demo, aio-cases | none | - |
| 142 | the site reads only declared keys > on the fixture bundle | S | needs no real book: fixture bundles demo, aio-demo, aio-cases | none | - |
| 151 | the site reads only declared keys > on the aio fixture bundle (parts, read-only blocks, reveals, practice and mock-test items) | S | needs no real book: fixture bundles demo, aio-demo, aio-cases | none | - |
| 161 | the site reads only declared keys > on the aio fixture bundle with code that runs (schema 3.4.0) | S | needs no real book: fixture bundles demo, aio-demo, aio-cases | none | - |
| 169 | the site reads only declared keys > for an aio book with test cases (plan aio-006) | S | needs no real book: fixture bundles demo, aio-demo, aio-cases | none | - |
| 178 | the site reads only declared keys > on every real bundle under site/content | S | walks every real bundle | every schema field | K, A |

### `site/test/scores.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 48 | item bests, per revision > keeps the case minimum in step with the check model | S | needs no real book: hand-built input or fixture bundle | none | - |
| 52 | item bests, per revision > scores an item with more than ten cases over its own count (plan acsl-cases-002) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 61 | item bests, per revision > scores an item without its count as ten cases, as before (a page built before acsl-cases-002) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 66 | item bests, per revision > reads a data-cases attribute as a count of at least ten, else the minimum | S | needs no real book: hand-built input or fixture bundle | none | - |
| 75 | item bests, per revision > scores a case item as its best passes / 10 over full runs on the current revision | S | needs no real book: hand-built input or fixture bundle | none | - |
| 82 | item bests, per revision > never scores a stopped Check (fewer than 10 case results) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 90 | item bests, per revision > scores a single-check item 1 only on a current-revision pass, never above 1 or on a partial | S | needs no real book: hand-built input or fixture bundle | none | - |
| 96 | item bests, per revision > scores a self-check item 1 when its latest current-revision checklist is done | S | needs no real book: hand-built input or fixture bundle | none | - |
| 103 | item bests, per revision > keeps revisionless and old-revision events as history only ("earlier version") | S | needs no real book: hand-built input or fixture bundle | none | - |
| 114 | item bests, per revision > derives every item’s progress from the store’s events, any order, other books ignored | S | needs no real book: hand-built input or fixture bundle | none | - |
| 137 | the D5 formula with items > weighs each item 1/k with its best, and an unattempted item 0 | S | needs no real book: hand-built input or fixture bundle | none | - |
| 145 | the D5 formula with items > is "not started" until a card is reviewed or an item attempted on its current revision | S | needs no real book: hand-built input or fixture bundle | none | - |
| 222 | the projection carries items > gives each item its concepts, revision, scoring and core flag | S | needs no real book: hand-built input or fixture bundle | none | - |
| 243 | full-unit mastery regression > shows full bars under unit 3’s title when every unit-3 item is at 100% and every unit-3 card is known | S | needs no real book: hand-built input or fixture bundle | none | - |
| 259 | full-unit mastery regression > does not count earlier-version passes toward the bars | S | needs no real book: hand-built input or fixture bundle | none | - |
| 282 | unit status (the done rule) > is done when every core exercise is at least 80%, the challenge untouched | S | needs no real book: hand-built input or fixture bundle | none | - |
| 286 | unit status (the done rule) > is in progress when one core exercise is below 80%, or a core exercise is unattempted | S | needs no real book: hand-built input or fixture bundle | none | - |
| 293 | unit status (the done rule) > is in progress once a card is reviewed, and not started with nothing | S | needs no real book: hand-built input or fixture bundle | none | - |
| 300 | unit status (the done rule) > applies the 80% rule to an item's own count: 8/11 is not done, 9/11 is (plan acsl-cases-002) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 311 | unit status (the done rule) > never counts a stopped Check toward done | S | needs no real book: hand-built input or fixture bundle | none | - |
| 319 | real python-concepts unit 3 > shows full bars under unit 3’s title when every unit-3 item is at 100% and every unit-3 card is known | K ? | names unit 3 of python-concepts; passes without a check when the book is missing | unit with all its items and cards | - |

### `site/test/sections.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 44 | py4kids bands > opens a band at `## Lesson N:` and `## Lesson N —`, and cards at `###` | S | needs no real book: hand-built input or fixture bundle | none | - |
| 68 | py4kids bands > accepts `–` and `-` after the number, and nothing else as a first band | S | needs no real book: hand-built input or fixture bundle | none | - |
| 78 | py4kids bands > keeps acsl's opening problem (`## The problem:`, `### Input`/`### Output`, `### You will learn`) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 91 | py4kids bands > gives a band without `###` one card holding its blocks after the heading | S | needs no real book: hand-built input or fixture bundle | none | - |
| 104 | py4kids bands > puts blocks between the heading and the first `###` in the band lead | S | needs no real book: hand-built input or fixture bundle | none | - |
| 111 | py4kids bands > counts a heading only when it opens its block (not in a fence, after a comment) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 122 | the flat fallback > renders a lesson with no band flat, with its reason | S | needs no real book: hand-built input or fixture bundle | none | - |
| 131 | aio parts > bands each part, cards at `##`, with `### Checkpoint` inside its card | S | needs no real book: hand-built input or fixture bundle | none | - |
| 166 | steps and chips > finds step labels and renders them as badges | S | needs no real book: hand-built input or fixture bundle | none | - |
| 174 | steps and chips > takes a card's chips from its opening block and a band's from its heading block | S | needs no real book: hand-built input or fixture bundle | none | - |
| 193 | anchors > slugs headings and suffixes collisions | S | needs no real book: hand-built input or fixture bundle | none | - |
| 203 | anchors > never produces a reserved id (part-N, main, page chrome) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 214 | anchors > keeps every id in a lesson unique, an aio band taking its part-N | S | needs no real book: hand-built input or fixture bundle | none | - |
| 238 | the reading view renders the tree > as an opening, bands and cards, with chips and step badges | S | needs no real book: hand-built input or fixture bundle | none | - |
| 254 | the reading view renders the tree > with its contents: every band and titled card | S | needs no real book: hand-built input or fixture bundle | none | - |
| 271 | the reading view renders the tree > marks a band’s single untitled card for its band | S | needs no real book: hand-built input or fixture bundle | none | - |
| 277 | the reading view renders the tree > flat when the lesson has no band | S | needs no real book: hand-built input or fixture bundle | none | - |
| 285 | the reading view renders the tree > reports the structure per lesson | S | needs no real book: hand-built input or fixture bundle | none | - |
| 289 | the reading view renders the tree > puts the chip on a marked section’s first slide only | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/serve.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 32 | _headers semantics > applies every matching rule in order, joins repeats and detaches with "!" | S | needs no real book: hand-built input or fixture bundle | none | - |
| 37 | _headers semantics > matches whole paths: a splat spans segments, a placeholder matches exactly one | S | needs no real book: hand-built input or fixture bundle | none | - |
| 45 | _headers semantics > applies an absolute pattern only on its own host | S | needs no real book: hand-built input or fixture bundle | none | - |
| 50 | _headers semantics > reads the real public/_headers exactly as the shared helper does | S | needs no real book: hand-built input or fixture bundle | none | - |
| 79 | serve.mjs > serves directories, files and types with the matching headers | S | needs no real book: hand-built input or fixture bundle | none | - |
| 91 | serve.mjs > redirects a directory without its slash, and never serves _headers or dotfiles | S | needs no real book: hand-built input or fixture bundle | none | - |
| 103 | serve.mjs > answers only GET and HEAD | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/site-files.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 21 | _headers > applies the strict CSP and the other headers to every path | S | needs no real book: hand-built input or fixture bundle | none | - |
| 32 | _headers > makes the site cross-origin isolated (plan 104: the runner's interrupts) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 39 | favicon > ships an SVG icon and a 32x32 ICO, both linked from the layout | S | needs no real book: hand-built input or fixture bundle | none | - |
| 57 | the slide audit covers every site book > names each audited book with its slide count on its last line | S | needs no real book: hand-built input or fixture bundle | none | - |
| 63 | the slide audit covers every site book > fails when a site book has no bundle | S | needs no real book: hand-built input or fixture bundle | none | - |
| 71 | the slide audit covers every site book > lists all six real site books, each with its counts | W | names all six real site books in order | - | - |

### `site/test/slides.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 57 | splitUnits > cuts at paragraphs and top-level list items | S | needs no real book: hand-built input or fixture bundle | none | - |
| 68 | splitUnits > keeps continuation lines and nested lists with their item | S | needs no real book: hand-built input or fixture bundle | none | - |
| 75 | splitUnits > never cuts a fenced code block | S | needs no real book: hand-built input or fixture bundle | none | - |
| 83 | splitUnits > makes a pipe table one atomic unit measured by body rows, with no words | S | needs no real book: hand-built input or fixture bundle | none | - |
| 90 | splitUnits > separates a heading and drops HTML comment lines | S | needs no real book: hand-built input or fixture bundle | none | - |
| 100 | splitUnits > counts whitespace-separated tokens as words | S | needs no real book: hand-built input or fixture bundle | none | - |
| 104 | splitUnits > splits usaco-bronze unit 1 recap (110 words) into its 5 bullets and closing line | S | needs no real book: hand-built input or fixture bundle | none | - |
| 116 | buildSlides > starts slides at opener, goals, recap and code; packs consecutive prose | S | needs no real book: hand-built input or fixture bundle | none | - |
| 133 | buildSlides > labels an old `tryit` code slide 'Try it yourself' | S | needs no real book: hand-built input or fixture bundle | none | - |
| 139 | buildSlides > packs up to max_words; a heading starts a slide and is not counted | S | needs no real book: hand-built input or fixture bundle | none | - |
| 147 | buildSlides > keeps a run of headings on one slide | S | needs no real book: hand-built input or fixture bundle | none | - |
| 152 | buildSlides > puts a unit over max_words on its own slide | S | needs no real book: hand-built input or fixture bundle | none | - |
| 157 | buildSlides > holds at most one table per slide | S | needs no real book: hand-built input or fixture bundle | none | - |
| 163 | buildSlides > attaches a notice to the code slide before it, else after it, within budget | S | needs no real book: hand-built input or fixture bundle | none | - |
| 182 | buildSlides > honours slide-break (once per cell) and slide-skip | S | needs no real book: hand-built input or fixture bundle | none | - |
| 213 | slideKeys > gives every slide of a block split across several slides its own key | S | needs no real book: hand-built input or fixture bundle | none | - |
| 224 | slideKeys > keeps the plain block key for a block that starts one slide, and suffixes keys that already carry #n | S | needs no real book: hand-built input or fixture bundle | none | - |
| 246 | auditBook > fails over the failure limits and only reports the 90–150 band | S | needs no real book: hand-built input or fixture bundle | none | - |
| 258 | auditBook > passes on the limits and with every finding allow-listed | S | needs no real book: hand-built input or fixture bundle | none | - |
| 267 | auditBook > fails on a stale allow entry | S | needs no real book: hand-built input or fixture bundle | none | - |
| 273 | auditBook > reads limits from the config | S | needs no real book: hand-built input or fixture bundle | none | - |
| 280 | renderSlideMarkdown > renders through the shared Markdown pipeline: raw HTML escaped, lists, tables, code | S | needs no real book: hand-built input or fixture bundle | none | - |
| 322 | the real books > match the measured slide-audit counts and pass the audit | K | measured slide counts of 4 books | - | - |
| 322 | the real books > match the measured slide-audit counts and pass the audit | A | measured slide counts of 2 books | - | - |
| 333 | the real books > give every slide a distinct, schema-valid key (acsl graph theory l-001 splits into 4) | S | first half names acsl, second half walks every bundle | lesson block that splits into 4 slides; acsl/unit-12 | K, A |
| 352 | the real books > build a deck for every lesson, with no empty slide | S | walks every real bundle | any bundle | K, A |

### `site/test/stdin-cases.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 93 | the stdin-cases projection > projects as cases: exactly the cases keys, the lines format and the fixtures budget | S | needs no real book: hand-built input or fixture bundle | none | - |
| 109 | the stdin-cases projection > takes its budget from cpu_ms: max(1 s, 10x), capped at 10 s | S | needs no real book: hand-built input or fixture bundle | none | - |
| 116 | the stdin-cases projection > sends each case its input lines as stdin_lines | S | needs no real book: hand-built input or fixture bundle | none | - |
| 123 | the pass rule under the lines format (the judge's line rule) > passes the reference output and what the judge ignores: trailing spaces and blank lines | S | needs no real book: hand-built input or fixture bundle | none | - |
| 131 | the pass rule under the lines format (the judge's line rule) > fails what the judge fails: a leading blank line, joined lines, leading spaces, a changed character | S | needs no real book: hand-built input or fixture bundle | none | - |
| 141 | the revision of a stdin-cases item > hashes the cases and the lines format (which enters the revision), never a check hash | S | needs no real book: hand-built input or fixture bundle | none | - |
| 151 | the revision of a stdin-cases item > changes with an input line or an expected observation, and not with the timing | S | needs no real book: hand-built input or fixture bundle | none | - |
| 167 | the practice view of a stdin-cases item > is a cases editor item that runs on the sample, says line by line, and shows the hint | S | needs no real book: hand-built input or fixture bundle | none | - |
| 183 | result rows (design 015 D3: inputs and the student's output, never the expected output) > shows a failed case's input lines and what the program printed | S | needs no real book: hand-built input or fixture bundle | none | - |
| 228 | scoring a stdin-cases item > scores it as a cases item (passes/10), core unless a challenge | S | needs no real book: hand-built input or fixture bundle | none | - |
| 235 | scoring a stdin-cases item > applies the 80% rule: 7/10 blocks done, 8/10 is enough, a wrong short answer blocks, a stretch never does | S | needs no real book: hand-built input or fixture bundle | none | - |
| 248 | scoring a stdin-cases item > moves the concept strip and the mastery map after a passing Check and after a correct short answer | S | needs no real book: hand-built input or fixture bundle | none | - |
| 268 | scoring a stdin-cases item > shows the pager glyph as the percentage of cases passed, 10/10 as passed | S | needs no real book: hand-built input or fixture bundle | none | - |
| 301 | the structural leak check on dist/ > passes a clean build | S | needs no real book: hand-built input or fixture bundle | none | - |
| 307 | the structural leak check on dist/ > fails a planted fixture .out (or .in) of a converted item | S | needs no real book: hand-built input or fixture bundle | none | - |
| 318 | the structural leak check on dist/ > fails an expected field holding a short number, in the projection or in a case | S | needs no real book: hand-built input or fixture bundle | none | - |
| 326 | the structural leak check on dist/ > raises no false alarm on a short number in the statement or an input | S | needs no real book: hand-built input or fixture bundle | none | - |
| 335 | the demo bundle > has no stdin-cases item | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/structure.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 35 | the allow list > names a book, an entry and a reason on every row, and never python-concepts | K ? | the reviewed allow list of real books; names python-concepts | - | - |
| 46 | the structure report over site/content > has no flat python-concepts lesson | K | only about python-concepts | - | - |
| 51 | the structure report over site/content > allows every other flat lesson with a reason, and has no stale allow row | S ? | walks every real bundle | a flat lesson and its allow row | K, A |
| 59 | the structure report over site/content > gives every non-flat lesson at least one band, and python-concepts its chips | S | walks every real bundle; its last line is about python-concepts | sectioned lessons with chips | K, A |

### `site/test/tryit-schema.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 50 | schema 3.0.0 > binds the current schema id (3.6.0 since aio-007) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 54 | schema 3.0.0 > validates an entry with a try-it item and its panel, and rejects a 2.2.0 entry | S | needs no real book: hand-built input or fixture bundle | none | - |
| 69 | the Try-it item in the existing readers > keeps one anchor per item over the full list, and never ships an answer | S | needs no real book: hand-built input or fixture bundle | none | - |
| 80 | the Try-it item in the existing readers > leaves Try-its off the practice page, with the exercises’ anchors unchanged | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/tryit-site.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 85 | C.1 the reading view: a Try-it panel inside its concept card > renders the D7 panel, labelled "Try it", inside the marked concept card, at its placeholder | S | needs no real book: hand-built input or fixture bundle | none | - |
| 100 | C.1 the reading view: a Try-it panel inside its concept card > gives the practice section the PracticeItem view model: Given panel, editor, Run and Check | S | needs no real book: hand-built input or fixture bundle | none | - |
| 122 | C.1 the reading view: a Try-it panel inside its concept card > keeps the HTML well formed around the section: the segments rejoin to the static block list | S | needs no real book: hand-built input or fixture bundle | none | - |
| 127 | C.1 the reading view: a Try-it panel inside its concept card > moves the panel anchor, not the check route, when a card already holds the id | S | needs no real book: hand-built input or fixture bundle | none | - |
| 136 | C.1 the reading view: a Try-it panel inside its concept card > renders a panel no item names as the static panel (statement and starter) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 144 | C.1 the reading view: a Try-it panel inside its concept card > lists the Try-it in the contents under its card, with its score inputs (D8) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 158 | C.2 Try-its are not exercises > stay off the practice page, its paths and every exercise count | S | needs no real book: hand-built input or fixture bundle | none | - |
| 185 | C.3 mastery: counted, linked, never core > is never core, so the done rule ignores it | S | needs no real book: hand-built input or fixture bundle | none | - |
| 196 | C.3 mastery: counted, linked, never core > counts toward its concept in the unit strip and the book map | S | needs no real book: hand-built input or fixture bundle | none | - |
| 205 | C.3 mastery: counted, linked, never core > links each Try-it on the map by its reading-view anchor | S | needs no real book: hand-built input or fixture bundle | none | - |
| 218 | C.4 slides: a Try-it is a fresh statement slide > has its own slide kind, never shares a slide and takes no notice | S | needs no real book: hand-built input or fixture bundle | none | - |
| 226 | C.4 slides: a Try-it is a fresh statement slide > shows the statement only on the deck: no code, no editor | S | needs no real book: hand-built input or fixture bundle | none | - |
| 258 | an answer Try-it (plan acsl-tryit-001): a typed box, no starter, scored 0 or 1 > projects a typed answer box with no starter block and no editor | S | needs no real book: hand-built input or fixture bundle | none | - |
| 264 | an answer Try-it (plan acsl-tryit-001): a typed box, no starter, scored 0 or 1 > counts toward its concept, is never core and stays off the practice page | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/turtle.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 13 | turtle SVG > pads the bounding box by 10 plus the widest stroke, in flipped space | S | needs no real book: hand-built input or fixture bundle | none | - |
| 20 | turtle SVG > flips y, draws a white background and keeps every segment | S | needs no real book: hand-built input or fixture bundle | none | - |
| 30 | turtle SVG > is an image with an accessible name | S | needs no real book: hand-built input or fixture bundle | none | - |
| 36 | turtle SVG > passes colour keywords through and refuses anything else | S | needs no real book: hand-built input or fixture bundle | none | - |
| 43 | turtle SVG > draws nothing for an empty figure | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/unit-switcher.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 20 | isReadingPage > is the entry's own page, for every kind, and nothing else | S | needs no real book: hand-built input or fixture bundle | none | - |
| 36 | unitLinks > lists every entry in syllabus order, with its title, kind and reading-page href | S | needs no real book: hand-built input or fixture bundle | none | - |
| 43 | unitLinks > marks the current entry 'page' on its reading page | S | needs no real book: hand-built input or fixture bundle | none | - |
| 53 | unitLinks > marks it 'true' on its practice page, where the link leads elsewhere | S | needs no real book: hand-built input or fixture bundle | none | - |
| 60 | unitLinks > reads "Units" with no marked link on a book-level page | S | needs no real book: hand-built input or fixture bundle | none | - |
| 68 | unitLinks > lists an aio book's unit and mock tests, marking a mock test "page" and a review "true" | S | needs no real book: hand-built input or fixture bundle | none | - |

### `site/test/variants.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 47 | the order and the labels (D2) > moves 1 -> 2 -> ... -> N, then wraps to 1 | S | needs no real book: hand-built input or fixture bundle | none | - |
| 55 | the order and the labels (D2) > names the values in use and the Run label | S | needs no real book: hand-built input or fixture bundle | none | - |
| 65 | the order and the labels (D2) > counts the feedback line over N - 1 variants (cases 2..N) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 94 | panel text: each case's inputs in full > given-values: the case's Given block, as Check sends it | S | needs no real book: hand-built input or fixture bundle | none | - |
| 100 | panel text: each case's inputs in full > stdin: the lines exactly as the runner makes them sys.stdin (stdin_text) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 113 | panel text: each case's inputs in full > expression: the setup lines, then the expression, each on its own line | S | needs no real book: hand-built input or fixture bundle | none | - |
| 153 | caseForm and variants on real items (D1, D6) > a python-concepts exercise (each form) and Try-it, and an ACSL exercise and Try-it, offer variants | S | shared behaviour | items of each case form, Try-its, stdin items; 6 named real items | - |
| 168 | caseForm and variants on real items (D1, D6) > an ACSL checkpoint question, a typed answer Try-it, a usaco-bronze fixtures exercise and a project item do not | S | shared behaviour | checkpoint cases item, answer Try-it, fixtures item, project item; 4 books | - |
| 181 | caseForm and variants on real items (D1, D6) > every item offering variants is a case exercise or Try-it with an editor, in python-concepts or ACSL only | K ? | says that only python-concepts and acsl offer variants | - | - |
| 209 | runReplyView: what a variant Run shows, never judged (D3) > an expression case: the student's own output, then the call's output and value under the case heading | S | needs no real book: hand-built input or fixture bundle | none | - |
| 228 | runReplyView: what a variant Run shows, never judged (D3) > an expression case whose top-level code failed before the call: everything printed is "Output before the error" | S | needs no real book: hand-built input or fixture bundle | none | - |
| 239 | runReplyView: what a variant Run shows, never judged (D3) > an expression case whose call printed, then raised: the student's part apart from the call's | S | needs no real book: hand-built input or fixture bundle | none | - |
| 252 | runReplyView: what a variant Run shows, never judged (D3) > an observe: case: the output and the same "i was …" text a failed row shows | S | needs no real book: hand-built input or fixture bundle | none | - |
| 262 | runReplyView: what a variant Run shows, never judged (D3) > a turtle case: its drawing only, with no segment list and no "printed nothing" note | S | needs no real book: hand-built input or fixture bundle | none | - |
| 271 | runReplyView: what a variant Run shows, never judged (D3) > a redefines reply: only D2's message | S | needs no real book: hand-built input or fixture bundle | none | - |
| 277 | runReplyView: what a variant Run shows, never judged (D3) > an error, a timeout, a truncated reply, an empty run and an interrupted run with a restart | S | needs no real book: hand-built input or fixture bundle | none | - |
| 316 | the feedback line's store (D4) > keeps distinct, sorted case numbers per item and revision under py4kids-variants:<book> | S | needs no real book: hand-built input or fixture bundle | none | - |
| 331 | the feedback line's store (D4) > adds only a variant case (n >= 2); the caller records only a completed pass | S | needs no real book: hand-built input or fixture bundle | none | - |
| 342 | the feedback line's store (D4) > a revision change resets the item | S | needs no real book: hand-built input or fixture bundle | none | - |
| 354 | the feedback line's store (D4) > A -> B -> A with no pass on B: reading under B discards A's entry, so A starts empty | S | needs no real book: hand-built input or fixture bundle | none | - |
| 368 | the feedback line's store (D4) > without a revision: nothing is read or written, and the line is hidden (null) | S | needs no real book: hand-built input or fixture bundle | none | - |
| 379 | the feedback line's store (D4) > a throwing Storage leaves the result unchanged | S | needs no real book: hand-built input or fixture bundle | none | - |
| 401 | the feedback line's store (D4) > uses localStorage when no Storage is given, and a throwing localStorage getter is caught | S | needs no real book: hand-built input or fixture bundle | none | - |
| 423 | observedText (extracted from caseRowText; its rows unchanged) > words an observed value, and an observe: row ends with exactly that text | S | needs no real book: hand-built input or fixture bundle | none | - |
| 444 | practice only (D4): no scoring module imports variants.ts > file [loop: ['lib/progress.ts', 'lib/progress-io.ts', 'lib/mastery-score.ts', 'lib/pager.ts', 'scripts] | S | needs no real book: hand-built input or fixture bundle | none | - |

### `runner/test/browser-runs.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 10 | ends a program that does not end, and runs the next one in a fresh Python | S | needs no book: runner code | none | - |
| 15 | names the items whose cases are not the same in every order | S | needs no book: runner code | none | - |

### `runner/test/case-runs.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 37 | keeps the rows of the test cases apart from the blocks and solutions | S | needs no book: runner code | none | - |
| 42 | excuses the reviewed differences in words, and no other | S | needs no book: runner code | none | - |
| 52 | one item in the browser's Python > agrees when every case has its verdict; the reference also runs in reverse and set by set | S | needs no book: runner code | none | - |
| 60 | one item in the browser's Python > differs when a wrong program passes, or a set depends on the one before | S | needs no book: runner code | none | - |
| 69 | one item in the browser's Python > differs when the student is told something else, though the value and the verdict agree | S | needs no book: runner code | none | - |
| 79 | one item in the browser's Python > differs when a program did not finish, however right its answers were | S | needs no book: runner code | none | - |

### `runner/test/envelope.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 394 | request envelopes > accepts every valid request | S | needs no book: runner code | none | - |
| 400 | request envelopes > agrees with Ajv on every single-point mutation | S | needs no book: runner code | none | - |
| 405 | request envelopes > drops non-envelopes | S | needs no book: runner code | none | - |
| 414 | request envelopes > rejects unsafe file paths and out-of-range budgets | S | needs no book: runner code | none | - |
| 424 | reply envelopes > accepts every valid reply | S | needs no book: runner code | none | - |
| 430 | reply envelopes > agrees with Ajv on every single-point mutation | S | needs no book: runner code | none | - |
| 435 | reply envelopes > drops a request posing as a reply and a reply posing as a request | S | needs no book: runner code | none | - |
| 442 | envelope versions (plans 105, cases-001, aio-005, aio-006) > speaks version 5 and accepts 4, 3 and 2, which saved pages may speak; version 1 (no v) never was in one | S | needs no book: runner code | none | - |
| 456 | envelope versions (plans 105, cases-001, aio-005, aio-006) > has the offline messages in every version it accepts, and refuses any other v | S | needs no book: runner code | none | - |
| 467 | envelope versions (plans 105, cases-001, aio-005, aio-006) > takes every older message in the newer versions too | S | needs no book: runner code | none | - |
| 473 | envelope versions (plans 105, cases-001, aio-005, aio-006) > carries packages, folders, echo, figures, batches, plots and the boot replies only since version 4 | S | needs no book: runner code | none | - |
| 488 | envelope versions (plans 105, cases-001, aio-005, aio-006) > carries program, its cases and their answers only in version 5 | S | needs no book: runner code | none | - |
| 503 | envelope versions (plans 105, cases-001, aio-005, aio-006) > pairs program with a cases check of program cases | S | needs no book: runner code | none | - |
| 526 | envelope versions (plans 105, cases-001, aio-005, aio-006) > has test cases, and what a case adds to a result, only since version 3 | S | needs no book: runner code | none | - |
| 539 | envelope versions (plans 105, cases-001, aio-005, aio-006) > has the version-4 replies and result fields only since version 4 | S | needs no book: runner code | none | - |
| 548 | envelope versions (plans 105, cases-001, aio-005, aio-006) > takes only the closed package names, sorted and once each | S | needs no book: runner code | none | - |
| 557 | envelope versions (plans 105, cases-001, aio-005, aio-006) > pairs the cases check with its cases, never with case | S | needs no book: runner code | none | - |
| 575 | envelope versions (plans 105, cases-001, aio-005, aio-006) > refuses an unsafe working folder | S | needs no book: runner code | none | - |
| 582 | envelope versions (plans 105, cases-001, aio-005, aio-006) > rejects an inconsistent observation, a bad given name and an out-of-range case number | S | needs no book: runner code | none | - |
| 598 | envelope versions (plans 105, cases-001, aio-005, aio-006) > refuses a malformed release id, content hash, book or runner path | S | needs no book: runner code | none | - |
| 611 | request to reply, end to end (cases-001: main.ts answers through versioned) > answers a version-5 request in version 5 with its observation, images and presence | S | needs no book: runner code | none | - |
| 619 | request to reply, end to end (cases-001: main.ts answers through versioned) > answers a version-4 request in version 4, never with a version-5 field | S | needs no book: runner code | none | - |
| 631 | request to reply, end to end (cases-001: main.ts answers through versioned) > answers a version-3 request in version 3, never with a newer field | S | needs no book: runner code | none | - |
| 639 | request to reply, end to end (cases-001: main.ts answers through versioned) > answers a version-2 request in version 2, never with a field of version 3 or 4 | S | needs no book: runner code | none | - |
| 646 | request to reply, end to end (cases-001: main.ts answers through versioned) > passes version-mismatch through without a version | S | needs no book: runner code | none | - |
| 655 | a case check needs its case and case number (cases-001 content review) > rejects a case check with no case, or a case without n | S | needs no book: runner code | none | - |
| 661 | a case check needs its case and case number (cases-001 content review) > still lets a Given-panel Run carry a case without n | S | needs no book: runner code | none | - |

### `runner/test/harness-packages.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 49 | packages and their modules > runs all five, and a listed module costs a run nothing | S | needs no book: runner code | none | - |
| 58 | figures > returns each open figure as PNG and closes it; plt.show() does nothing | S | needs no book: runner code | none | - |
| 73 | figures > caps their number and their size, and counts the rest | S | needs no book: runner code | none | - |
| 85 | figures > drops them for a silent replay, and reports an error while drawing | S | needs no book: runner code | none | - |
| 93 | figures > is interrupted while drawing, and closes them all the same | S | needs no book: runner code | none | - |
| 100 | figures > shows the figures of a program that then failed | S | needs no book: runner code | none | - |
| 143 | the kept worker (design 019 D11) > undoes what a Run left behind before the next | S | needs no book: runner code | none | - |
| 148 | the kept worker (design 019 D11) > undoes it between the cases of a check too, and reloads a module from each case's own folder | S | needs no book: runner code | none | - |
| 159 | the kept worker (design 019 D11) > seeds random and numpy.random with the case number, and otherwise afresh | S | needs no book: runner code | none | - |
| 167 | the kept worker (design 019 D11) > puts back the contents of a library's own lists, dicts and sets, in the same objects | S | needs no book: runner code | none | - |
| 175 | the kept worker (design 019 D11) > restores in little time | S | needs no book: runner code | none | - |
| 180 | the kept worker (design 019 D11) > gives the same observations in order, in reverse and alone | S | needs no book: runner code | none | - |
| 201 | the kept worker (design 019 D11) > runs ten cases quickly once warm | S | needs no book: runner code | none | - |

### `runner/test/harness-programs.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 52 | program checks with the real packages > grades arrays, tables and models on every input set | S | needs no book: runner code | none | - |
| 74 | program checks with the real packages > gives the same outcomes in order, in reverse and alone, and undoes what a program did to numpy | S | needs no book: runner code | none | - |
| 84 | program checks with the real packages > lets every set import what adds a name to another module | S | needs no book: runner code | none | - |
| 90 | program checks with the real packages > drops a library's own object under a name of the student's, and keeps what a late import added | S | needs no book: runner code | none | - |
| 101 | program checks with the real packages > keeps one argument set apart from the next, and shares their run | S | needs no book: runner code | none | - |
| 107 | program checks with the real packages > closes a program's figures and says which package is missing | S | needs no book: runner code | none | - |
| 116 | program checks with the real packages > runs five sets of a numpy item quickly once warm | S | needs no book: runner code | none | - |
| 125 | program checks with the real packages > writes the golden values as CPython does | S ? | golden values of the shared checker | none; reads tools/aio/tests/fixtures/case_program_vectors.json | - |

### `runner/test/interrupt.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 28 | signalBuffer > keeps a signal written between the read and the clear | S | needs no book: runner code | none | - |
| 36 | signalBuffer > delivers a signal once | S | needs no book: runner code | none | - |
| 43 | signalBuffer > keeps a signal that was read without being cleared for the next poll | S | needs no book: runner code | none | - |
| 51 | signalBuffer > reset drops a signal already read, not one still in the shared array | S | needs no book: runner code | none | - |
| 63 | signalBuffer > still delivers after student code replaces Atomics.exchange | S | needs no book: runner code | none | - |
| 73 | signalBuffer > the pinned Pyodide sees a signal written straight after it reads the buffer | S | needs no book: runner code | none | - |

### `runner/test/main.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 84 | Reset clears every part of an aio lesson, not only the session it names | S | needs no real book: fake workers | none | - |
| 95 | answers a page from before aio-005, which speaks version 3, in that version, a boot that failed included | S | needs no real book: fake workers | none | - |
| 119 | stops a version-3 run, and says so in version 3 | S | needs no real book: fake workers | none | - |
| 193 | a book saved under $what still runs here: its own client speaks version $v > lesson run, Reset, Check and its offline state [loop: each] | S | old client built from git (8d669409 and 2187c82d) | none | - |
| 211 | a book saved under $what still runs here: its own client speaks version $v > Stop [loop: each] | S | old client built from git (8d669409 and 2187c82d) | none | - |
| 221 | a book saved under $what still runs here: its own client speaks version $v > a Python that cannot start: the run says so [loop: each] | S | old client built from git (8d669409 and 2187c82d) | none | - |
| 241 | tells a page it cannot speak with, older or newer, what it speaks | S | needs no real book: fake workers | none | - |

### `runner/test/offline.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 48 | cache names > names the four kinds and parses them back | S | needs no book: runner code | none | - |
| 62 | cache names > are names the deployed release does not know, so its lock-free cleanup leaves them alone | S | needs no book: runner code | none | - |
| 67 | cache names > owns nothing else | S | needs no book: runner code | none | - |
| 73 | the confirmed-record rule > sweeps every book cache that no record names (an interrupted download), and nothing else | S | needs no book: runner code | none | - |
| 78 | the confirmed-record rule > deletes a book's old cache only after its new one is confirmed | S | needs no book: runner code | none | - |
| 84 | the confirmed-record rule > says "available offline" only when both origins confirmed the active release | S | needs no book: runner code | none | - |
| 92 | the confirmed-record rule > validates records | S | needs no book: runner code | none | - |
| 100 | the confirmed-record rule > knows a download made without the packages its book uses | S | needs no book: runner code | none | - |
| 112 | cleanup > deletes the other releases' shell and Pyodide caches once every client runs the current release | S | needs no book: runner code | none | - |
| 117 | cleanup > deletes another release's packages, and every cache with an old name | S | needs no book: runner code | none | - |
| 123 | cleanup > keeps every package cache while a downloaded book names a package this release does not serve | S | needs no book: runner code | none | - |
| 132 | cleanup > deletes nothing while a client still runs another release, or does not answer | S | needs no book: runner code | none | - |
| 136 | cleanup > deletes nothing while the current release's shell is incomplete | S | needs no book: runner code | none | - |
| 139 | cleanup > may clean up with an incomplete shell only when this origin holds no downloaded book | S | needs no book: runner code | none | - |
| 148 | cleanup > never deletes a book cache | S | needs no book: runner code | none | - |
| 154 | worker scripts, navigations and paths > reads the release from a worker script URL | S | needs no book: runner code | none | - |
| 161 | worker scripts, navigations and paths > normalises navigations to the trailing-slash URL | S | needs no book: runner code | none | - |
| 170 | worker scripts, navigations and paths > finds the book of a path | S | needs no book: runner code | none | - |
| 175 | worker scripts, navigations and paths > chunks and times steps | S | needs no book: runner code | none | - |
| 182 | cached responses keep their headers > clones, not rebuilds: Content-Type survives and the isolation headers are set | S | needs no book: runner code | none | - |

### `runner/test/packages.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 17 | the closed set > is the five packages and what they depend on, from the pinned lockfile | S | needs no book: runner code | none | - |
| 30 | the closed set > is what the harness names when one is missing | S | needs no book: runner code | none | - |
| 37 | the closed set > has a lockfile of its own: only our packages, each at its absolute path, named by its content | S | needs no book: runner code | none | - |
| 54 | the build cache > downloads each file once from the pinned distribution; a complete cache needs no network | S | needs no book: runner code | none | - |
| 67 | the build cache > fails on a wrong sha256 and keeps nothing of it | S | needs no book: runner code | none | - |
| 72 | the build cache > names the missing files and the command that fills it, without a network | S | needs no book: runner code | none | - |
| 112 | loading in the worker > counts the bytes, dependencies included, and puts fetch back | S | needs no book: runner code | none | - |
| 121 | loading in the worker > fails when a package is not in loadedPackages afterwards: loadPackage itself never throws | S | needs no book: runner code | none | - |
| 129 | loading in the worker > passes a failed response through, and never sends the integrity value to fetch | S | needs no book: runner code | none | - |
| 135 | loading in the worker > fetches a file that does not match once more, past the cache, and counts it once | S | needs no book: runner code | none | - |
| 143 | loading in the worker > reports growth only, at most every half second, and always the end | S | needs no book: runner code | none | - |
| 158 | loading in the worker > knows whether the lockfile is there | S | needs no book: runner code | none | - |

### `runner/test/page-programs.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 73 | a program check through the page > passes parts and sets on as they come, and its presence with the result | S | needs no book: runner code | none | - |
| 91 | a program check through the page > reports the problems of a check that did not start | S | needs no book: runner code | none | - |
| 100 | a program check through the page > ends at a timeout midway through a set: parts sent before it stand, later ones do not count | S | needs no book: runner code | none | - |
| 114 | a program check through the page > ends at Stop in the second set, and restarts a Python that does not answer | S | needs no book: runner code | none | - |

### `runner/test/pool.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 30 | a page without packages (plan 104) > hands out the spare, starts the next at once, and never has more than three | S | needs no book: runner code | none | - |
| 47 | a page without packages (plan 104) > answers a ping with the lesson worker when there is no room for a spare, and with none when all are busy | S | needs no book: runner code | none | - |
| 60 | package sets > serves a request with a spare that holds a superset | S | needs no book: runner code | none | - |
| 68 | package sets > retires a spare that does not, and boots the union of what the page has asked for | S | needs no book: runner code | none | - |
| 82 | package sets > keeps a lesson worker that covers the request, and replaces one that does not | S | needs no book: runner code | none | - |
| 89 | package sets > has at most two workers with pandas or scikit-learn, and retires the kept one first for a slot | S | needs no book: runner code | none | - |
| 102 | package sets > lowers the limit when a large package is first asked for | S | needs no book: runner code | none | - |
| 113 | package sets > a set that could not load is not asked for again by a request that does not need it | S | needs no book: runner code | none | - |
| 136 | a busy kept worker > is not retired for a ping, which waits for the check instead | S | needs no book: runner code | none | - |
| 153 | a busy kept worker > is never retired, and there are never too many workers, whatever is asked and when | S | needs no book: runner code | none | - |
| 195 | a spare nobody has asked for yet > is retired when its boot fails, so the next request boots afresh | S | needs no book: runner code | none | - |
| 205 | a spare nobody has asked for yet > is not booted beside the first worker with large packages, only once asked to | S | needs no book: runner code | none | - |

### `runner/test/retention.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 17 | without Web Locks > confirms no download and deletes nothing; an install without downloads goes on | S | needs no book: runner code | none | - |
| 38 | is the waiting worker ready? > takes its word, however long after its release it comes | S | needs no book: runner code | none | - |
| 46 | is the waiting worker ready? > is one of an older release when its release answer does not name the question | S | needs no book: runner code | none | - |
| 49 | is the waiting worker ready? > is not, when it takes too long or says nothing at all | S | needs no book: runner code | none | - |
| 57 | a record changed by two tabs > is changed as it is now, or left alone | S | needs no book: runner code | none | - |

### `runner/test/wide-ints.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 58 | the five functions with int64 counts or positions > give what they give with the machine's own integers | S | needs no book: runner code | none | - |
| 65 | the five functions with int64 counts or positions > take lists, single numbers and what rng.integers and pandas give | S | needs no book: runner code | none | - |
| 72 | the five functions with int64 counts or positions > say of a value beyond 32 bits, or below zero, what a 64-bit machine says | S | needs no book: runner code | none | - |
| 104 | the five functions with int64 counts or positions > say of an axis that is not there what NumPy says | S | needs no book: runner code | none | - |
| 112 | the five functions with int64 counts or positions > take a single unsigned 64-bit number as a 64-bit machine does | S | needs no book: runner code | none | - |
| 131 | the five functions with int64 counts or positions > leave every other error, the name, the words and the signature as NumPy's | S | needs no book: runner code | none | - |
| 139 | the five functions with int64 counts or positions > do not show in a traceback, which is NumPy's own | S | needs no book: runner code | none | - |
| 150 | the five functions with int64 counts or positions > are the worker's own NumPy: kept by every restore, and a student's change to them undone | S | needs no book: runner code | none | - |
| 166 | where NumPy cannot be replaced > the one error gets a hint, whose advice works; no other error does | S | needs no book: runner code | none | - |
| 178 | a Python book > has a worker without any of it, and the same results to the byte | S | needs no book: runner code | none | - |

### `runner/test/worker-packages.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 85 | boots an empty set as before: the core's own lockfile, nothing loaded or prepared | S | needs no book: runner code | none | - |
| 92 | loads the packages and imports their modules before the seal, reporting progress | S | needs no book: runner code | none | - |
| 102 | says whether the packages or Python could not start | S | needs no book: runner code | none | - |
| 115 | posts each finished case as it finishes, after the seal, then the end | S | needs no book: runner code | none | - |
| 142 | writes every Python file that the harness needs | S | needs no book: runner code | none | - |

### `runner/test/worker.test.ts`

| Line | Test | Place | Reason | Demo feature needed; real page used today | Also on real books |
|---|---|---|---|---|---|
| 68 | a stop written between the read and the clear reaches the running job | S | needs no book: runner code | none | - |
| 78 | a signal one job read but did not clear stays there: $name [loop: each] | S | needs no book: runner code | none | - |
| 99 | a page without isolation has no buffer, and its jobs run | S | needs no book: runner code | none | - |

