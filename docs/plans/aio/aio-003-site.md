# Plan aio-003 — The website: both aio books on the learning site (read-only code)

**v1** (2026-12-05), the first draft.
**Design:** `docs/designs/014-aio-books.md` (v4.2) §2 D7 and the §4 roadmap row **aio-003**, as split by the author on 2026-12-05 (below).
**Precondition:** aio-001 (PR #172) and aio-002 (PR #173, `5ef4e797`) merged; `ci-local.sh --all-books` green on `main` with the reference corpus provisioned.
**Autopilot** per AGENTS.md.

This plan puts `aio-ml` and `aio-dl` on the learning website (design 012).
It **writes no new content**: its only change to aio files is the mechanical cell-id backfill of Phase B.

## The split (author decision, 2026-12-05)
Design 014 D7 assumed the site's runner "runs numpy, pandas, scikit-learn, scipy and matplotlib".
It does not: `runner/src/worker.ts:98-125` boots Pyodide, writes its harness and seals the network, and never calls `loadPackage` or micropip.
Making those packages run means self-hosting their wheels inside the offline cache and the 25 MiB per-file deploy limit, then loading them before `seal()`.
Asked how to handle this, the author chose **"Split it out"**:
- **aio-003 (this plan):** both books on the site with **every aio code block read-only** (`runnable: false`), shown with its output; Set A answers revealed after an attempt; multiple-choice items auto-checked; everything else self-checked.
- **aio-003b (new roadmap row):** runner package loading, the per-block runnable classification of D7 ("a block whose cumulative namespace imports an unsupported package is `runnable: false`"), and assert-based checking (`check-asserts`).

Phase A records the split in design 014.

## Goal
`bash scripts/build-site.sh` exports and builds both aio books beside the four py4kids site books.
A student can:
- read every unit's lessons as parts, in the reading view and in slides;
- see each lesson code block read-only with its output, including torch blocks and matplotlib figures;
- attempt a practice item, have a Set A multiple-choice answer checked, and see a Set A answer after an attempt;
- open a unit's review page, the notation page and the glossary;
- read and attempt a mock test.

**No Set B or Set C answer, no mock-test solution and no rubric reaches any bundle.**
The py4kids books' bundles are unchanged apart from the schema version.
`ci-local.sh --all-books` is green.

## Global constraints
- **The repo is PUBLIC; answers stay private.** A bundle ships only what the aio Student Edition prints:
  - lessons, the unit overview, review notebooks, practice statements, and Set A answers (`publication.yaml` `student_answers: {set: A}`);
  - for mock tests, `test.md`, `theory/*.md` and the `problems/*.ipynb` statements, never `solutions/**`.
  - **`rubric.md` is never shipped.**
    D7 says mock tests show "the rubric", but `aio-ml/mocktests/r1-001/rubric.md` states the answers ("10 for C; 0 otherwise", "concludes σ=1/13").
    The mock-test view therefore shows each problem's points from `manifest.yaml`, and Phase A corrects D7.
- **The answer gate is one rule, read from config.** An aio item's answer ships only when its `set` is in `publication.yaml` `student_answers.set`, the same selector the aio Student Edition uses (`tools/aio/publish.py:582`).
  A multiple-choice answer hash is an answer: an MC item outside Set A is self-checked, because a hash over five letters is trivially reversible.
- **py4kids bundles unchanged.** The schema becomes 2.0.0 (closed enums change, D7), and every new field is optional or aio-only.
  py4kids books emit no `parts`, no `runnable`, no `set`, `type` or `difficulty`, and no `review`.
  Phase H diffs the four py4kids bundles against `main`.
- **Isolation.** The aio adapter lives in `tools/aio/` and is reached from `tools/export/bundle.py` by a `content_model` branch, taken before any py4kids-only reader (`book_registry`, `entries()`, `publication_config`).
  Export-time execution runs under `uv run --group aio`. The group-free `pytest -q` stays group-free, and the aio tests live in `tools/aio/tests/`.
- **No content edits** beyond Phase B's ids. `../usaaio` is never written.
- **Dispatch** (AGENTS.md):
  - Phases C–F are tooling and site code, done by Opus subagents, each briefed with this plan and design D7.
  - C and D form one subagent (they share the schema); E is a second and F a third, run after C/D land.
  - Phases A, B, G and H run inline.

## Phases

### Phase A — design 014 amendment (inline)
Design 014 → **v4.3**, with a revision-history line citing this plan and the author's 2026-12-05 decision:
1. **§4:** the aio-003 row reads as this plan's Goal (read-only code).
   A new **aio-003b** row covers runner package loading (self-hosted wheels, offline cache, 25 MiB check), the per-block runnable classification, and `check-asserts` for portable Set A items. Its verification is: a numpy block runs offline, a torch block stays read-only, and an assert-checked Set A item passes and fails.
2. **D7 "Runnable vs. read-only code":** it records that the runner loads no packages today. Until aio-003b, every aio code block is `runnable: false`.
3. **D7 "Mock tests":** the view shows each problem's points from the manifest, and `rubric.md` is never shipped because it states the answers.
4. **D7 "Checking":** in aio-003, an MC item in Set A gets `check-answer`, and every other item gets `check-self`. `check-asserts` moves to aio-003b.

### Phase B — cell-id backfill (inline, scripted)
Bundle keys are `book/entry/notebook/cell_id` (`tools/export/ids.py:30`), and design 012 requires every exported cell to carry a stable id.
75 student-facing aio notebooks still lack ids on some cells (nbformat 4.4). By folder:

| Folder | aio-ml | aio-dl |
|---|---|---|
| `practice/` statements | 30 | 24 |
| `lessons/` | 7 | 6 |
| `review.ipynb` | 2 | 2 |
| `lesson.ipynb` | 2 | 2 |

1. A scratch script (not committed) gives each id-less cell `id = sha256("<book-relative path>\0<cell index>")[:8]`, re-drawing on a collision within the notebook, and sets `nbformat_minor` to at least 5.
   Existing ids are kept.
   It touches only `units/*/{lesson,review}.ipynb`, `units/*/lessons/*.ipynb`, `units/*/practice/p*.ipynb` (not `*_solution.ipynb`) and `mocktests/*/problems/*.ipynb`.
   Solution notebooks are never exported, so they are left alone.
2. **Proof of a mechanical change:** a check script compares each touched notebook with its `main` version after deleting `id` keys and normalising `nbformat_minor`. They must be equal. The report records the file count and the check's output.
3. The aio notebook execution and hygiene checks pass unchanged (they run in the Phase H `--all-books` run).

### Phase C — bundle schema 2.0.0 (Opus subagent, with D)
`SCHEMA_VERSION` becomes `2.0.0` in `tools/export/__init__.py:7`, in the schema `$id`, in its two `const`s, in `site/src/lib/bundle.ts:19` `SCHEMA_ID`, and in the `'1.1.0'` literals in `types.ts`/`check-model.ts`.
The closed enums widen as follows:
1. **Entry ids** (`bundle.schema.json` `entry_id`): `anyOf` the existing py4kids pattern, the aio-ml unit `^[0-9]{2}-[A-Z][0-9]+(-[a-z0-9]+)+$`, the aio-dl unit `^B2-0[0-9]{2}(-[a-z0-9]+)+$`, and a mock test `^r[0-9]-[0-9]{3}$`.
   Each unit pattern is checked against every real aio unit folder.
2. **Kinds:**
   - `entry_kind` gains `mocktest`;
   - `item.kind` gains `practice` (an aio unit practice item) and `mocktest`;
   - `book.json` `book` gains a required `content_model` (`py4kids` | `aio`).
3. **Lesson parts:** `lesson` becomes `oneOf` `{blocks}` (py4kids, unchanged) or `{parts: [{title, blocks}]}` with at least one part (aio).
4. **Blocks:** new optional fields.
   - `runnable: bool`.
   - `images: [bundle_path]` holds export-time PNG outputs, served from `files/<entry>/_outputs/<sha256>.png`.
   - `output` keeps its meaning: the text outputs.
5. **Items:** new optional `set` (`A`|`B`|`C`), `type` (the manifest type string), `difficulty` (`intro`|`core`|`advanced`) and `points` (mock-test problems).
   All four are required when `kind` is `practice` (`points` for `mocktest`) and forbidden otherwise.
6. **Entry:** new optional `review: {title, blocks}` (an aio unit's `review.ipynb`) and `mocktest: {duration_minutes, total_points, instructions_md}`, each on its kind only.
7. **Book:**
   - new optional `notation_md`;
   - glossary records gain optional `entries: [entry_id]`, which aio records use instead of `units` (`units` becomes `[]` for them).

### Phase D — the aio adapter (Opus subagent, with C)
`tools/aio/site_export.py` produces an aio book's entry documents and book fields.
`tools/export/bundle.py` `export_book` branches on `content_model` straight after the `site` gate.
The branch reuses the shared tail: schema validation, `duplicate_key_findings`, the content hash, the write and the report.
`_settings`, `book_registry` and `entries()` are never called for an aio book.
1. **Entries:**
   - **Units:** `publication.yaml` `chapters` order, ids = unit folder names.
   - **Mock tests:** `publication.yaml` `mocktests` if listed (aio-dl), otherwise the `mocktests/r{aio_round}-*` folders (aio-ml), matching the aio publisher's rule (`tools/aio/books.py:557`).
   - Book entry `number` = the unit's position, and `null` for a mock test.
2. **Lesson parts:** part 1 is `lesson.ipynb` (the overview, title from its `# ` heading); then `lessons/NN-*.ipynb` in name order, each titled from its first `# ` heading.
   - Markdown cells → `prose` blocks. The `<!-- api-card -->` cell → a `notice` block.
   - Code cells → `code` blocks with `runnable: false`, `output` from text outputs (stream, `text/plain`), and `images` from `image/png`.
   - Outputs come from the stored cell outputs when the cell has any, otherwise from the Phase E cache.
   - `probe` is `null`, and `prelude` is empty.
3. **Review:** `review.ipynb` → `entry.review`, built the same way as a lesson part.
4. **Practice items:** one per manifest `practice:` row, in manifest order.
   - Key `book/<unit>/<pNN>/<first statement cell id>`.
   - `statement_md` is the statement notebook rendered as markdown, with given code fenced and `# YOUR CODE HERE` slots kept as written.
   - `starter` is the concatenated answer-slot code.
   - `concepts` come from the row.
   - `check`:
     - `mc`/`mc-normal-form`/`mc-multipart` in Set A → `answer`. The hash is over the solution's `answer_pNN` value, or every part's value for multipart, and is normalised as the py4kids answer check does.
     - Everything else → `self-check`, with requirements taken from the statement's `**Task …**` prompts. If there are none, the one requirement is "I worked the problem and checked my answer against the solution" (Set A) or "I worked the problem and can justify each step" (Sets B/C).
   - **Answer gate:** `answer_visibility: after-attempt` and `answer_md` only when `set ∈ student_answers.set`.
     `answer_md` comes from the same Set A source the aio Student Edition prints, reused from `tools/aio/publish*.py` (the answer-region parser of `publish_audit.py`) and not re-derived.
     Every other item gets `answer_visibility: none` and no answer fields.
5. **Mock tests:**
   - `entry.mocktest` comes from `test.md` front matter.
   - `intro` holds the `test.md` body as prose.
   - Items, kind `mocktest`, follow manifest problem order. A theory problem's `statement_md` comes from `theory/pNN.md`, and a notebook problem's from `problems/pNN.ipynb` as in D.4.
   - `points` is summed over the problem's manifest sub-part rows.
   - `check` is `self-check` and `answer_visibility` is `none`.
   - `solutions/**`, `rubric.md` and `data/**` are never read by the adapter.
6. **Concepts:** the syllabus canonical block's `concepts:` (id, cluster) is the registry.
   Each concept's first teaching unit comes from the manifests' `concepts_taught`, in chapter order.
   Item `concepts` are the manifest row's, and every one must be in the registry, or it is a FAIL.
7. **Glossary:** a new parser for the aio entry form: `**term** — definition *(LABEL)*` then `<!-- concept: id -->`.
   - aio-ml labels are unit codes (`C1`, `F1`), resolved to the unit folder whose second segment is the code.
   - aio-dl labels (`B2-019`) resolve to the folder with that prefix.
   - An unresolved label, or a record without a concept comment, is a FAIL.
   - Concept cards reuse `tools/export/cards.py` `concept_cards`, placed in the entry of the record's first resolved unit.
8. **Notation:** `back-matter/notation.md` → `book.notation_md`. `reference_md` is `""`.
9. **Ledger:** `site/ids/aio-ml.json` and `site/ids/aio-dl.json` are created by the first export, as for the py4kids books (`ids.py:71-93`), and committed.
10. **The leak guard:** before the write, `site_export` asserts:
    - no shipped string contains any code cell source that occurs only in a solution notebook of a Set B/C item or of a mock test (`*_solution.ipynb`, `solutions/*`);
    - no shipped string contains a line of any `rubric.md` or `solutions/answers.md`, ignoring blank lines, headings and lines of fewer than 20 characters.

    A hit is an `ExportError`.

### Phase E — export-time output cache (Opus subagent)
`tools/aio/site_outputs.py` implements D7's export-time outputs exactly. It is called by D.2 for a lesson or review notebook that has a code cell with no stored outputs.
1. **Key:** sha256 over
   - the notebook bytes;
   - the `uv.lock` bytes;
   - every git-tracked file under the lesson's unit directory and the book's `curriculum/` and `data/`, each as (path, bytes) in sorted order;
   - the recorded SHA-256 of every provisioned artifact (D8) the unit consumes, taken from `scripts/aio-provision-cache.sh`'s manifest.

   Entries live at `build/aio-outputs/<book>/<key>.json` (git-ignored under `build/`).
2. **Execution** reuses the aio notebook executor, with its timeouts.
   It runs nbclient under the `aio` group with the cwd at the notebook directory and the `AIO_REFERENCE_CACHE` environment as for aio exec.
   The notebook in the repo is never written.
3. **Recorder:**
   - A first injected cell, run before the notebook's own cells and stripped from the outputs, installs `sys.addaudithook`.
   - It records read-mode `open` events whose resolved path is outside the allowed roots, and every `subprocess.Popen`, `os.system`, `os.exec*`, `os.spawn*` and `os.posix_spawn` event.
   - **Allowed roots:** the hashed set of E.1, the interpreter prefix and site-packages, `reference/cache/`, `build/aio-outputs/`, `$TMPDIR`, `~/.cache` and matplotlib's config dir.
   - A final injected cell dumps the telemetry.
   - The lesson is recorded **uncacheable**, and re-executed on every export, on any outside read, any process launch, or missing or unparsable telemetry.
4. **Failure:** a lesson that fails to execute fails the export with its error. A missing provisioned artifact fails with the message naming `scripts/aio/aio-provision-cache.sh`.
5. **`scripts/build-site.sh`:** step 1 reads each site book's `dependency_group` and runs `uv run --group <group> py4kids-tools --book <id> export`, or without `--group` when the book has none.
   This is D7's group routing. ci-local step 4's `site-check` already runs through `book_run`'s group.

### Phase F — the site (Opus subagent)
1. **Types:**
   - `site/src/lib/types.ts` mirrors Phase C exactly: `EntryKind` gains `mocktest`, `Item.kind` gains `practice`/`mocktest`, and the new optional fields are added.
   - `site/test/schema-keys.test.ts` stays green, so the schema keys land in the same commit as the code that reads them.
   - `check-model.ts` `ItemKind` follows. `eventKindOf` maps `practice` and `mocktest` to the `exercise` event kind, so **the progress-event and progress-export schemas are unchanged**.
2. **Parts:** a lesson without `parts` is one untitled part. One helper (`lessonParts(lesson)`) is the only reader of `lesson.blocks`/`lesson.parts`.
   Its consumers are:
   - `entry.ts` (reading view: a part heading per titled part);
   - `checks.ts` run projection and file collection;
   - `lesson-blocks.ts`;
   - `slide-view.ts` and `slide-config.ts`, which feed the slide audit;
   - `book-page.ts`.

   **Slides break at every part boundary.** A part's first slide is its title.
   Resume and progress keys stay block keys, so nothing about them changes.
3. **Read-only blocks:** `checks.ts` `isRunnable` returns false when `block.runnable === false`, so no Run button appears.
   The block shows its code, its `output` and its `images` (lazy `<img>`, with alt text "Output of the code above").
4. **Items:**
   - The practice page labels each item with its set, type and difficulty ("Set B · proof · core").
   - `answer` and `self-check` items use the existing check UI.
   - `answer_visibility: none` shows no reveal control (as today).
5. **New views:**
   - **Mock test:** `[book]/[entry]/` for a `mocktest` entry shows duration, total points and instructions, then the problems with their points, each attemptable as self-check. It has no answer reveal.
   - **Review:** `[book]/[entry]/review/`, linked from the unit page when `review` is present.
   - **Notation:** `[book]/notation/`, linked from the book page when `notation_md` is non-empty.
6. **Labels and counts:**
   - `book-page.ts` `KIND_LABELS`/`PRACTICE_LABELS` gain `mocktest` ("Mock test" / "Problems"), and the counts and `[book]/index.astro` count text include mock tests.
   - `page-context.ts` labels gain `mocktest`.
   - `catalog.ts` `unitCount` is unchanged, since aio units are kind `unit`.
   - Glossary unit links use `entries` when present.
7. **Tests:**
   - **Vitest:** a hand-written aio fixture bundle beside `site/test/fixtures/bundles/demo/` (two parts, a read-only block with output and image, a Set A MC item, a Set B self-check item, a review, a mock test). Tests cover parts flattening, slide breaks at part boundaries, `isRunnable` with `runnable: false`, the labels, and the three new views' data functions.
   - **Playwright (real content):** `e2e/helpers/site.ts` gains the aio books' lesson ids. A new `e2e/aio.spec.ts` covers:
     - read an `aio-ml` lesson part;
     - step slides across a part boundary;
     - reload and resume;
     - attempt a Set A MC item (wrong, then right) and reveal its answer;
     - a Set B item shows no reveal;
     - an `aio-dl` torch block shows its output and no Run button;
     - open `r1-001` and see points with no solution;
     - open a review page and the notation page.
   - The existing every-book e2e loops (offline, a11y) include the aio books.

### Phase G — registry and site config (inline)
1. `books.yaml`: `site: true` on `aio-ml` and `aio-dl`. The header comment says an aio book is exported by `tools/aio/site_export.py` (design 014 D7).
2. `aio-ml/site.yaml` and `aio-dl/site.yaml`:
   - `classification: proposed` (aio-004/005 confirm);
   - `fixture_budget_kb: 130`, which is read only by judge books, so it is inert here;
   - `slides:` limits.
   Any oversized block is first counted by the slide audit. Each one is either split by the existing `slide-break` route (no source change, so allow-listed with a reason) or allow-listed, and the report lists the count.
3. `tests/test_books.py:241-244`: the site list gains the aio books. Lines 246-254 already expect `proposed`.
4. `tools/aio/tests/`: the adapter, cache and leak-guard tests of Phase H.1 land with their phases. Their fixtures are small synthetic aio books.

### Phase H — verification (named)
1. **Schema and consumer tests**, one per new part:
   - entry-id patterns (every real aio folder accepted; `unit-01-x` still accepted; `r1-01`, `b2-019-x` rejected);
   - the `mocktest` kind;
   - parts `oneOf`;
   - `runnable`/`images`;
   - set/type/difficulty/points required-iff-kind;
   - `review`/`mocktest` per kind;
   - `notation_md`;
   - aio glossary resolution on both real glossaries, with an unresolved-label FAIL;
   - the `content_model` branch never calling `publication_config`.
2. **Output-cache tests** (D7 / §4 row), each on a synthetic lesson:
   - changing a provisioned artifact checksum, `uv.lock`, or a tracked file under the unit's `data/` invalidates the key;
   - a read outside the hashed set, a `subprocess.run`, or a missing telemetry dump marks the lesson uncacheable;
   - a matplotlib lesson and a lesson reading a cached GloVe file under `reference/cache/` stay cacheable;
   - the repo notebook is byte-identical after export.
3. **Leak-guard tests:**
   - a synthetic book whose Set B solution code is planted in a statement fails the export;
   - so does one with a rubric line planted in `test.md`;
   - on the real exported bundles, every Set B/C and mock-test item has `answer_visibility: none` and no `answer_md`, and no file under `files/` comes from `solutions/`, `rubric.md` or `data/`;
   - the D.10 guard runs on the real books and passes.
4. **py4kids bundles unchanged:** each of the four py4kids site books is exported on `main` and on this branch. After replacing `schema_version`, the release `content_hash` and the schema `$id` string, the trees are byte-identical, and the report records the diff command and its empty output.
5. **site-check:** passes for all six site books (aio books in `proposed` mode) in the `--all-books` run.
6. **Site:**
   - `pnpm -C site test`, `pnpm -C runner test`, `pnpm -C site e2e` and `pnpm -C site e2e:solvers` pass inside ci-local step 6, including `e2e/aio.spec.ts`;
   - the slide audit passes;
   - `deploy/release.mjs`'s 25 MiB check passes.
   - The report records dist size by book.
7. **`TMPDIR=/dev/shm bash scripts/ci-local.sh --all-books`** is green with the reference corpus provisioned, so `overlap --require-corpus` runs because Phase B touches aio notebooks (design D4).
   The report records the step-6 wall time with and without a warm `build/aio-outputs/`, and the uncacheable-lesson list.
8. `pre-merge-guard.sh --pr` OK. `git ls-files` shows no `build/` path and no `output/` PDF.

## Out of scope
- Runner packages, runnable aio code, `check-asserts`: **aio-003b**.
- Classification confirmation (`classification: confirmed`): aio-004/005.
- Shipping mock-test or practice data files for download (aio-003b, with runnable code).
- Any content change beyond Phase B's ids, and any change to the aio editions or to `../usaaio`.
- Phase H is this plan's verification. No unit, mock test or checkpoint ships.

## Plan Review

## Content Review

## Post-Execution Report
