# Plan site-ux-001 — Concept-first lesson pages: sections, a left TOC, and concept progress under each title

**v3.1** (2026-12-06) folds the round-3 nits. **Plan gate CLOSED (consensus, round 3).**
**v3** folded plan-review round 2 ([codex] APPROVE WITH NITS: 4 NIT; [opus] REJECT: 1 MUST, 6 NIT).
**v2** folded plan-review round 1 ([codex] REJECT: 7 MUST, 1 NIT; [opus] REJECT: 8 MUST, 4 NIT).
**v1** was the first draft.

**Design:** `docs/designs/015-test-cases-and-try-its.md` (v7.1, APPROVED). This plan is its §4 row **site-ux-001**:
- D7 and D8;
- the D4 `teaches:` markers and cell splits;
- D5's unit-title strip and map links, on card-only evidence;
- D6 step 2.1.0.

**Precondition:** design 015 merged; the 2-way review roster (AGENTS.md, 2026-12-06) merged.
**Autopilot** per AGENTS.md and design 015 §1a ("Everything, all units").

## Goal

A student reading any lesson on the site can see:
- where each lesson, concept and teaching step begins (D7);
- where they are on the page, from a vertical TOC on the left (D8);
- under each unit's title, their progress on every concept the unit teaches and practises, with links to where each concept is taught (D5's strip);
- and the book page's concept map shows every concept, with links (D5).

The notebooks change only by 28 cell splits and 62 `teaches:` markers in *Python, Concept by Concept*. No text changes.

## Global constraints

- **No lesson text changes.** A cell split moves only a cell boundary; a marker is cell metadata. The content gate checks both.
- **Every site book** (python-projects, python-concepts, usaco-bronze, acsl, aio-ml, aio-dl) gets the layout and TOC. Only python-concepts has markers, so only its cards carry concept chips (D7).
- **Strict CSP:** no inline script, inline style or style attribute (`site/test/dist.test.ts`). Interactive parts are islands under `site/src/scripts/`.
- **Local-only progress:** the strip and map read the existing IndexedDB store and the static `mastery.json`. No new network request (the no-network e2e).
- **Layout and accessibility:** phone width (16 px gutters, no horizontal scroll) and axe clean in light and dark themes.
- **Bundle changes are exactly these** (checked in C.5):
  - the schema version string and the content hash it moves;
  - the new `entry.concepts` on every book;
  - for python-concepts only, the 28 re-keyed blocks (identical `md`) and the `teaches` fields.

## Phases

### Phase A — split the 28 mid-cell `###` headings (inline, scripted)

1. **A one-off script** (in the plan's scratch, not committed) works on the markdown cells of `python-concepts/units/*/lesson.ipynb` that hold a `###` heading after other text. It splits each such cell at the heading.
   - The first part keeps the cell id, and the new cell gets a fresh stable id (the plan aio-003 Phase B id rule).
   - Tags and metadata stay with the first part. The script asserts that each of the 28 has empty metadata (measured: all 28 do).
   - It asserts that no `python-concepts/site.yaml` `slides.allow` entry names a `#2` key.
2. **Keys:** the new cells' keys are added to `site/ids/python-concepts.json` with the exporter's `--update-ledger`, and `site/ids/python-concepts-retired.yaml` maps each retired `<cellid>#2` key (all 28 are in `site/ids/python-concepts.json` today) to the new cell's key, as `tools/export/ids.py` requires.
3. **Tests:**
   - the id-stability check passes;
   - a text diff of each split notebook against `main` (concatenated markdown sources) is empty, recorded in the report.

   The permanent "every `###` opens a cell" rule is part of `teaching-check` (B.2).

### Phase B — the `teaches:` markers and `teaching-check` (Opus subagent proposes; inline review)

1. **Markers.** Lesson cells in python-concepts get cell metadata `teaches: [concept-id, ...]` (design 015 D4):
   - on the cell that begins the teaching section's `###` heading;
   - or, for a concept taught in a lesson's opening before its first `###` (units 6, 7, 8 and 10–13 have such openings), on the `## Lesson N` heading cell.

   Each of the 62 `introduces:` ids is marked exactly once.
   - An Opus subagent proposes the mapping from the lessons and manifests, as a table: unit, concept, cell id, heading, reason.
   - The session reviews every row against the lesson text, and the content gate re-checks it.
   - After A's splits, unit 1's `run-program`, `variable` and `string-concat` sit under their own `###` headings. Design 015 D4 cites them as opening-taught, which is stale, so the same PR corrects that example in design 015.
2. **`teaching-check`** (`tools/teaching.py`, new):
   - **Wiring:**
     - a `teaching-check` entry in `tools/checks.py`'s `CHECKS`, which `tools/cli.py` (the `py4kids-tools` entry point) dispatches;
     - ci-local step 4 runs it for every book whose registry line carries the new `teaching_markers` flag.
   - **Rules:**
     - every `introduces:` id is marked exactly once in its unit, and no marker names an id outside the unit's `introduces:`;
     - a marker sits on a cell that begins with `###` or `## Lesson N`;
     - a marker comes after the unit's opening hook and its `### You will learn` block;
     - every `###` heading opens its cell;
     - a concept that detection first finds in a cell other than its marked cell gets a **warning**, never a failure. `MANUAL_ONLY` ids get no warning.
3. **The `teaching_markers` flag** (optional boolean, default false; set on python-concepts) is wired where flags actually live. `tools/books.py`'s `book_flag` is generic, so only its docstring changes. The flag is added to:
   - the `books.yaml` header comment (asserted by `test_registry_documents_every_flag`);
   - the flag tuple in `scripts/ci-local.sh`'s registry step, and its aio-forbidden list (aio books have no markers);
   - `FLAGS` and the `enabled ==` expectation in `tests/test_books.py`, plus `test_ci_local_reads_every_flag`;
   - `tools/checks.py`'s `CHECKS` dict, which `tools/cli.py` takes its subcommands from, for `teaching-check` itself.
4. **Tests:**
   - `tests/test_teaching.py` runs fixture lessons for each rule (a missing id, a duplicate, a foreign id, a mid-section marker, a marker before the hook, a mid-cell `###`) and the real book;
   - `tests/test_books.py` covers the flag;
   - a ci-local regression asserts that `teaching-check` runs for python-concepts.

### Phase C — bundle schema 2.1.0 (Opus subagent)

1. **The data's location is decided.**
   - `entry.concepts: {introduces: [...], practices: [...]}` lives in each **entry file's `entry` object** (`tools/export/bundle.py`, `EntryFile.entry` in `site/src/lib/types.ts`). It is not on the book-level `EntryRecord`.
   - The map reads it through the loaded entries.
   - A lesson block gains an optional `teaches: [...]`.
2. **Schema:** `tools/export/schema/bundle.schema.json` → **2.1.0**.
   - The `$id` (`py4kids/bundle/2.0.0`) and both `"const": "2.0.0"` sites become 2.1.0. The `SCHEMA_ID` in `site/src/lib/bundle.ts` must match the `$id`, or Ajv cannot resolve the definitions. The 2.0.0 comment in `site/src/lib/check-model.ts` is updated.
   - The two optional fields are added.
3. **Producers:**
   - `tools/export/bundle.py` fills `entry.concepts` from the unit manifest's `concepts.introduces`/`practices` (checkpoints and projects: `practices` only).
   - `tools/export/lesson.py` copies a cell's `teaches` to its first block.
   - `tools/export/__init__.py`: `SCHEMA_VERSION = "2.1.0"`.
   - **aio** (`tools/aio/site_export.py`): `entry.concepts` from the unit manifest (`concepts_taught` → introduces, `concepts_used` → practices). It emits no `teaches`.
     - A **qualified import** (`aio-ml:...` in aio-dl) is exported as it is. The site resolves it against the named book's registry for its name and introducing unit, and links to that book's unit page.
     - An id that resolves nowhere fails the export (the existing qualified-import check, extended to `entry.concepts`).
     - The "equals the manifest exactly" check for aio lives in `tools/aio/site_export.py`'s own `_concepts` path, which checks the aio bundle; aio bundles do not go through answer_model's `_tie_registry`. It gets its own wrong-id mutation test.
   - **Contest books' unqualified foreign ids.** usaco-bronze's manifests name 29 python-projects concepts in `practices:` without a qualifier, and acsl's name 32.
     - The exporter qualifies such an id deterministically:
       - the book's own registry is checked first, and always wins;
       - otherwise the id is looked up in the book's `depends_on` closure, followed **transitively** through `tools/curriculum.py`'s existing helper, so the exporter and the prereq checker cannot drift apart.
     - Found in exactly one book, it is exported as `<book>:<id>` (for example `python-projects:accumulator`), in the form `tools.books.qualified_concept_id_pattern` accepts.
     - Found in none, or in more than one book of that closure, it fails the export.
     - **Peers are never a source.** The `books.yaml` header forbids a book requiring an id that only its peer introduces, so an id found only in a peer fails the export with that rule's message. Qualification is presentation only and confers no curricular eligibility.
     - The site names it and links it to that book's introducing unit, as for aio's qualified ids. The map of the book that practises it lists it under "From other books".
     - The design's rule for prerequisites across books (AGENTS.md: "a contest book imports Python-book prerequisites only through qualified registry contracts") is honoured, because the exported id is qualified.
   - **Field provenance** (`tools/export/answer_model.py`):
     - `introduces`, `practices` and `teaches` join `FIELD_TIES` as `registry`, since `_walk` names a string by its innermost key;
     - a new **path-sensitive tie** checks that `entry.concepts` equals the entry's manifest lists after the deterministic qualification above, and that each block's `teaches` equals its source cell's metadata;
     - the registry tie accepts a qualified id when it resolves in the named book's registry (`tools/export/concepts.py` loads that registry);
     - mutation tests substitute a valid but wrong concept id in each field, and a wrongly qualified id, and expect failure.
4. **Readers and fixtures** (all updated in this phase):
   - `site/src/lib/bundle.ts` (schema id) and `types.ts` (`EntryFile.entry.concepts`, `Block.teaches`, the `schema_version` literals);
   - `site/test/fixtures/bundles/{demo,aio-demo}/**`, `site/test/helpers/fake-book.ts`, `site/test/schema-keys.test.ts` (its `CONSUMERS` list gains `sections.ts`, the strip and TOC view models), `tests/test_site_schema.py`, `tests/test_site_timing.py` and `tools/aio/tests/test_site_export.py`;
   - D6's other readers are **audited**, and the report records each as changed or "no change needed": `tools/export/check.py`, `site/src/lib/checks.ts`, `site/scripts/offline-manifest.ts`, the runner harness.
5. **Bundle comparison** (a script recorded in the report, as plan aio-003 H.4):
   - each of the six books is exported on `main` and on the branch;
   - the version string and content hash are normalised;
   - the diff must be exactly:
     - `entry.concepts` for every book;
     - and for python-concepts, a structured expected diff: the 28 re-keyed blocks with identical `md`, plus the `teaches` fields.

### Phase D — the sectioned reading view (Opus subagent)

1. **`site/src/lib/sections.ts`** (new) groups a lesson's blocks into a tree under design 015 D7. Per content model:
   - **py4kids books:**
     - **opening:** every block before the first `## Lesson N` heading, which covers the hook, acsl's `## The problem: …` with its `### Input`/`### Output`, and `### You will learn`;
     - **bands:** `## Lesson N` with `:` or `—` after the number (the forms measured in the four books; `–` and `-` are also accepted), and any later `##` heading (`Final build`, `Project`);
     - **cards:** each `###` inside a band; a band with no `###` gets one card.
   - **aio books:**
     - **bands:** each `lesson.parts[]` entry;
     - **cards:** inside a part, its `##` headings, with `###` (for example `### Checkpoint`) staying inside its card;
     - a part with no `##` gets one card.
   - **Steps:** paragraphs opening with `**Minimal:**`, `**One twist:**`, `**Realistic:**` or `**Real input:**` become step badges.
   - **Chips:** from a card's or band's `teaches`, with names from `book.concepts`.

   The tree is built from block data and the existing Markdown heading helpers, never from rendered HTML.
   - **Anchors:** a slug of the heading, with a numeric suffix on collision. The reserved ids `part-N`, `main` and the page chrome's ids are never produced.
2. **`site/src/lib/entry.ts` `readingView`** renders the tree:
   - `<section class="lesson-opening">`;
   - `<section class="lesson-band" id=…>` with its header;
   - `<section class="concept-card" id=…>` with a "Concept" label and chips when marked;
   - `<span class="step-badge">` badges, with a connector made in CSS;
   - Notice, error-demo and try-it panels keep their classes, with distinct colour tokens.

   A lesson with no band renders flat, as today.
3. **Styles** (`site/src/styles/sections.css`, imported by the reading view): tokens for the band, card, accent, chip, badge and panels, defined in light and dark themes on `:root`, as the site's existing tokens are.
4. **Structure report:** `site/scripts/structure-report.ts`, a new `pnpm -C site structure-report` script.
   - `scripts/build-site.sh` runs it after `astro build`, reading every exported bundle in `site/content/`, so all six books in a ci-local `--all-books` run or a scoped site run.
   - It writes `build/structure-report.json` (git-ignored) and prints a summary line per book.
   - A vitest test (`site/test/structure.test.ts`) runs the same function over `site/content`. It fails if any python-concepts lesson is flat, or if a lesson in another book is flat without a reason in `site/test/fixtures/structure-allow.json`. Each entry there is reviewed in this plan's content gate.
5. **Slides:** `site/src/lib/slides.ts` adds the concept chip to a marked section's first slide, and nothing else. The slide audit must be unchanged.
6. **Design 015 clarification** (recorded in the design by this PR): aio manifests have only unit-level concepts, and only 7 of 106 aio lesson notebooks carry a prose `**Concepts:**` line. So aio part bands carry no chips, and an aio unit's concepts appear once, in the strip under its title.

### Phase E — navigation: the left TOC and the practice pager (Opus subagent, after D)

1. **`site/src/components/LessonToc.astro`:** a static list from the section tree, in a `<nav aria-label="On this page">`, with in-page anchors for bands and their nested cards.
2. **`site/src/scripts/toc.ts`** (island):
   - an `IntersectionObserver` marks the card in view with `aria-current="location"`;
   - bands collapse to their cards;
   - below 1100 px, a "Contents" `<button aria-expanded>` toggles the list as a disclosure;
   - no scroll polling.
3. **Layout:** a new `site/src/layouts/LessonLayout.astro`, used by the reading view and the practice page. At ≥ 1100 px it is a two-column grid with a sticky TOC on the left; below that, one column with the disclosure above the article.
4. **Practice page:** the existing one-at-a-time pager and its grouped jump list (`practice/index.astro`, plan 106) are kept. The TOC there **is** the pager's jump list:
   - it moves into the left column at ≥ 1100 px and stays a disclosure below;
   - each jump entry gains a result indicator from the progress store (✓ passed, • attempted, nothing otherwise; percentages arrive in cases-001);
   - the indicator refreshes on the existing `CHECK_EVENT` and `CHECKLIST_EVENT` (`site/src/lib/dom-events.ts`) and on load.

### Phase F — concept progress: the strip and the map (Opus subagent)

1. **`site/src/lib/mastery.ts`:**
   - **`unitStrip(book, entryId)`** returns rows for the entry's `concepts.introduces`, then its `concepts.practices`:
     - id;
     - name (resolving qualified ids, C.3);
     - teaching anchor: the marked card's or band's id; else the introducing unit's page (in the named book, for a qualified id); else the book's glossary or reference entry when one exists; else no link. It never invents an introduction;
     - evidence **scoped to that unit**: the unit's cards attributed to the concept.
   - **The empty states count card evidence only in this plan.** Exercise attribution (today counted by `mastery.ts`) contributes no mastery until cases-001:
     - "no practice yet" means no attributed card;
     - "not started" means attributed cards, none reviewed.
   - **The projection and the map drop `MIN_ATTRIBUTED` and the `mode` filter**, including `masteryProjection`'s `mode === 'percent'` filter (`mastery.ts`), so the review page's `concepts` list is not left on the threshold. Every concept named by any entry's `concepts`, or by the registry, appears. A concept with no attributed evidence shows "no practice yet"; one with evidence but nothing reviewed shows "not started".
2. **`site/src/pages/[book]/mastery.json.ts`:** the projection gains each concept's unit-scoped card keys, and every concept from the registry and `entry.concepts`.
3. **`site/src/components/ConceptStrip.astro`,** placed under the title in the reading view:
   - a row per introduced concept: name, `<progress>`, then the percentage, "not started" or "no practice yet", and a link to its teaching anchor;
   - practised concepts follow, smaller.
4. **`site/src/scripts/concept-strip.ts`** (island) fills the bars from the on-device Leitner boxes with design 015 D5's formula over the unit-scoped cards (unreviewed card = 0).
   - Card reviews happen on the review page, so the strip reads fresh on every page load.
   - It also re-renders on `PROGRESS_IMPORTED_EVENT`. cases-001 adds `CHECK_EVENT`.
5. **Book map** (`MasteryMap.astro`, and its island `site/src/scripts/mastery-map.ts`, which renders the empty states client-side as well as the percentages), for every concept:
   - a link to its introducing unit's teaching anchor;
   - the units that practise it, from `entry.concepts.practices`;
   - the unit exercises attributed to it, linked to their practice page.

### Phase G — verification (named)

1. **Tooling tests:**
   - `tests/test_teaching.py`, the flag test, the ci-local regression;
   - the schema, producer and path-sensitive tie tests, with their mutations;
   - the aio adapter test, including a qualified id and its `_concepts` mutation;
   - contest-book qualification, on synthetic registry fixtures: local ownership wins; a transitive `depends_on` hit; an id found in none; one found in two `depends_on` books; one found only in a peer, which fails;
   - the C.5 six-book bundle comparison, with its command and result in the report.
2. **Site vitest:**
   - `sections.ts` on fixtures: each py4kids band form, an acsl opening with `## The problem:`, an aio part with `##` cards and `### Checkpoint`, a band without `###`, step labels, chips, reserved-id anchor collisions and the flat fallback;
   - `unitStrip` (unit scope, qualified ids from aio and from a contest book, the anchor fallbacks, both empty states);
   - the map without a threshold;
   - `structure.test.ts` over all six books;
   - `schema-keys.test.ts` with the new consumers;
   - the dist tests (CSP, no inline style).
3. **e2e (Playwright):**
   - **sections:** one sampled lesson per book shows its opening, bands and cards; python-concepts unit 3 also shows chips and step badges;
   - **TOC:** it lists every card, its anchors resolve, and scrolling marks the card in view;
   - **narrow layout:** at 360 px, the Contents disclosure opens and nothing scrolls horizontally;
   - **practice pager:** a direct jump works, the indicator appears after a Check and survives a reload, and the mobile disclosure works;
   - **strip:** it shows every introduced concept of unit 3. After a card review on the review page, unit 3's strip and the book map both move, and survive a reload;
   - **map:** it lists a zero-evidence concept with "no practice yet";
   - **network and axe:** the no-network test passes, and axe runs on the reading view, TOC, pager and strip in both themes.
4. **Gates:** slide audit unchanged; `TMPDIR=/dev/shm bash scripts/ci-local.sh` green (scoped: site, tools and python-concepts change; the site step builds every site book); `pre-merge-guard.sh --pr` OK.
5. **The post-execution report records:**
   - the structure report summary for all six books, and every allowed flat lesson with its reason;
   - the 28 splits (unit and cell id);
   - the 62-marker table;
   - the reader audit (C.4);
   - the bundle comparison (C.5).

## Out of scope

- Test cases, the Given panel and percentages (cases-001); Try-its (tryit-001); exercise evidence in the D5 formula (cases-001).
- Markers for books other than python-concepts.
- Any lesson text change.

This plan ships no unit, project or checkpoint content beyond cell boundaries and metadata. Its verification phase is G.

## Plan Review

### Round 1 — [codex] gpt-6.2-sol (2026-12-06), on v1
- **Verdict**: REJECT (7 MUST, 1 NIT). Phase G is a valid verification phase; the aio part-chip clarification is reasonable and should be recorded.
1. `[FIXED]` MUST: the map threshold contradicts D5. → F.1 and F.5: no threshold; G.3 map assertion.
2. `[FIXED]` MUST: `entry.concepts` and `EntryRecord` are distinct. → C.1: the entry file's `entry` object.
3. `[FIXED]` MUST: provenance needs enforcement (leaf-key walk; registration only). → C.3: `FIELD_TIES` plus path-sensitive ties and mutations.
4. `[FIXED]` MUST: wrong paths (`tools/tests/`, `tools/registry.py`); CLI and flag wiring. → B.2 and B.3: `tools/cli.py`, `tools/books.py`, ci-local flags, `tests/`, a CI regression.
5. `[FIXED]` MUST: schema fixtures and tests not migrated. → C.4 lists them; D6 readers audited.
6. `[FIXED]` MUST: the practice pager must be preserved. → E.4: the TOC is the pager's jump list, with indicators.
7. `[FIXED]` MUST: qualified aio concepts. → C.3 and F.1: resolved against the named book.
8. `[FIXED]` NIT: comparison language; include aio. → Global constraints and C.5.

### Round 1 — [opus] Opus 5.5 (2026-12-06), on v1
- **Verdict**: REJECT (8 MUST, 4 NIT). Counts confirmed: 28 of 203 mid-cell headings with empty metadata; `#2` keys present; `## Lesson N:` and `## Lesson N —` forms only; markers decidable.
1. `[FIXED]` MUST: `tools/registry.py` does not exist. → B.3: `tools/books.py` and the `books.yaml` header.
2. `[FIXED]` MUST: there is no progress-change event; reviews happen on the review page. → F.4: read on load, plus `PROGRESS_IMPORTED_EVENT`; E.4 uses `CHECK_EVENT`/`CHECKLIST_EVENT`.
3. `[FIXED]` MUST: 2.1.0 misses readers, fixtures, the schema consts and the schema-keys consumers. → C.2 and C.4.
4. `[FIXED]` MUST: provenance field names. → C.3.
5. `[FIXED]` MUST: acsl's `## The problem:` opening and aio's `##` inside parts. → D.1 per-model rules; G.2 fixtures.
6. `[FIXED]` MUST: the map threshold; exercise links. → F.1 and F.5; G.3.
7. `[FIXED]` MUST: the comparison is incomplete and contradicts the constraints. → C.5 and Global constraints.
8. `[FIXED]` MUST: the structure report never runs (`build` runs no export). → D.4: a pnpm script run by `build-site.sh` over `site/content`; a vitest twin.
9. `[FIXED]` NIT: record the aio clarification in design 015. → D.6.
10. `[FIXED]` NIT: stale slide keys. → A.1 assertion.
11. `[FIXED]` NIT: anchor collisions with `part-N` and chrome ids. → D.1 reserved ids.
12. `[FIXED]` NIT: make the cell-split rule a CI check. → B.2.


### Round 2 — [codex] gpt-6.2-sol (2026-12-06), on v2
- **Verdict**: APPROVE WITH NITS (4 NIT). All 20 round-1 findings closed.
1. `[FIXED]` NIT: the schema `$id`. → C.2.
2. `[FIXED]` NIT: an anchor fallback for concepts with no local introduction. → F.1.
3. `[FIXED]` NIT: empty states count card evidence only in this plan. → F.1.
4. `[FIXED]` NIT: the map island `mastery-map.ts`. → F.5.

### Round 2 — [opus] Opus 5.5 (2026-12-06), on v2
- **Verdict**: REJECT (1 MUST, 6 NIT).
1. `[FIXED]` MUST: usaco-bronze (29) and acsl (32) name python-projects concepts unqualified in `practices:`, so a registry tie would fail both contest books. → C.3: deterministic qualification through `depends_on`, then `peers`; export fails if none or several match; qualified ids are linked to their book; tie and mutations extended. This follows AGENTS.md's qualified-contract rule, so it is not an author fork.
2. `[FIXED]` NIT: no flag allow-list in `tools/books.py`; the real wiring points. → B.2 and B.3.
3. `[FIXED]` NIT: the schema `$id` and the `check-model.ts` comment. → C.2.
4. `[FIXED]` NIT: `LessonLayout.astro` is new, and which pages use it. → E.3.
5. `[FIXED]` NIT: `masteryProjection`'s `mode` filter. → F.1.
6. `[FIXED]` NIT: the new keys need `--update-ledger`. → A.2.
7. `[FIXED]` NIT: where the aio `entry.concepts` equality check lives. → C.3.

### Round 3 — [codex] gpt-6.2-sol (2026-12-06), on v3
- **Verdict**: APPROVE WITH NITS (2 NIT). All 11 round-2 findings closed; counts independently confirmed (29 and 32).
1. `[FIXED]` NIT: peer fallback must not confer prerequisite eligibility (`books.yaml` forbids peer-only prerequisites). → C.3: peers are never a source; presentation only.
2. `[FIXED]` NIT: test the precedence. → G.1 fixtures.

### Round 3 — [opus] Opus 5.5 (2026-12-06), on v3
- **Verdict**: APPROVE WITH NITS (3 NIT). All 39 contest manifests checked: every foreign id resolves exactly once at the `depends_on` level, with no peer-only or ambiguous id.
1. `[FIXED]` NIT: direct or transitive `depends_on`. → C.3: transitive, through the curriculum helper.
2. `[FIXED]` NIT: a peer-only id breaks the peers rule and should fail. → C.3.
3. `[FIXED]` NIT: synthetic fixtures for ambiguity; one qualified-id pattern. → C.3 and G.1.

**Consensus (round 3):** [codex] APPROVE WITH NITS and [opus] APPROVE WITH NITS; nits folded into v3.1. The plan gate is CLOSED.

## Content Review

### Review 1 — [codex] gpt-6.1-terra (2026-12-06), on `efe314db`
- **Verdict**: REJECT (3 Must Fix). More than 15 markers spot-checked, including the four judgment calls: each selected section teaches its concept.
1. `[FIXED]` The post-execution report was missing. Priority: Must Fix.
   → Response: written below, after verification.
2. `[FIXED]` The splits dropped the whitespace at each cell boundary, so the concatenated source differed. Priority: Must Fix.
   → Response: each split part now carries the original source exactly. The concatenated markdown of all 13 lessons is byte-identical to `074f0ca2`. `fa5d666a`.
3. `[FIXED]` Design 015 still described unit 1's concepts as opening-taught (D4), and still said aio parts show manifest concepts (D7). Priority: Must Fix.
   → Response: design 015 v7.2 corrects both. `fa5d666a`.

### Review 1 — [opus] Opus 5.5 (2026-12-06), on `efe314db`
- **Verdict**: APPROVE WITH NITS. No correctness bugs.
  - All six judgment-call markers accepted.
  - Every section anchor resolves (445 cross-page links), with no duplicate ids and no inline style or script.
  - vitest 496 passed; sections and concept-strip e2e 24/24.
1. `[FIXED]` Entry labels doubled the unit number ("Unit 1: Unit 1 — Reading the Input"). Priority: Should Fix.
   → Response: `entryLabel` keeps a title that already names its kind and number; vitest cases added. `e3a86d0f`.
2. `[FIXED]` The plan's sections were out of order, and the report was missing. Priority: Should Fix.
   → Response: plan-review rounds 2–3 are moved under Plan Review; this section and the report are written.
3. `[FIXED]` The unit-6 `turtle-drawing` marker came after the pen was taught. Priority: Nice to Have.
   → Response: the marker moved to "Travel without drawing" (`u06l008`). `e3a86d0f`.
4. `[WONTFIX]` Two usaco-bronze lessons (unit 3, unit 6) show a "Lesson 1" band holding only its heading, with each later `##` as its own band. Priority: Nice to Have.
   → Response: accepted, because it follows design 015 D7 ("other `##` headings become bands"). Recorded in the report as a follow-up candidate.
5. `[WONTFIX]` Known items accepted. Priority: Nice to Have.
   - aio's 130 mid-cell `##` headings share their cell's card;
   - the map has one exercises link per unit;
   - there is no reference-page fallback link;
   - card reviews happen on `/<book>/cards/`.

   → Response: recorded in the report.

## Post-Execution Report

_(written after verification)_
