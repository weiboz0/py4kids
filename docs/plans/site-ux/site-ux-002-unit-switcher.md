# Plan site-ux-002 — A unit switcher in the header

**v2.1** (2026-12-08) folds the round-2 nits. **Plan gate CLOSED (consensus, round 2).**
**v2** (2026-12-08) folds plan-review round 1 ([codex] REJECT: 2 MUST, 2 NIT; [opus] APPROVE WITH NITS: 9 NIT).
**v1** was the first draft.

**Origin:** the author, 2026-12-08: "the website doesn't have a quick jump from unit to unit, but have quick jump book to book".
**Design:** design 012 (the learning website) and design 015 §2 (site-wide formatting and navigation apply to every site book).
**Autopilot** per AGENTS.md.

## Goal

Every page inside a book that shows the site header gets a **unit switcher** next to the book switcher.
- It is a native `<details>` disclosure, the same pattern as `BookSwitcher.astro`. It works by keyboard and with no script.
- It lists every entry of the current book in syllabus order (`book.book.entries`), with titles as the book gives them:
  - py4kids books: units, checkpoints and projects;
  - aio books: units and mock tests.
  The largest site book has 21 entries.
- Each link goes to the entry's reading page (`/<book>/<entry>/`).
- **The current entry** (`pageContext(book, pathname)`, `site/src/lib/page-context.ts:35-47`):
  - The summary shows the entry's title, and the entry's link is marked visually. This applies to its reading, practice, aio review and mock-test pages.
  - The link gets `aria-current="page"` on `/<book>/<entry>/` for every kind, mock tests included, because the link is that page.
  - It gets `aria-current="true"` only on the entry's `practice/` and `review/` pages, where the link leads elsewhere.
  - One rule decides which: an exported helper in `site/src/lib/page-context.ts` (for example `isReadingPage(book, pathname)`), true when the normalised path is exactly the entry's `entryHref`. `Base.astro` and the Vitest cases both use it.
- **Book-level pages** (the book home with its mastery map, glossary, notation, reference, cards): the summary reads **"Units"**, and no link is marked.
- **Pages outside a book** (home, search, about, privacy, terms, offline): no unit switcher.
- **Slides pages:** the full-viewport slide player hides the whole site header (`site/src/styles/slides.css:6-8`, plan 103). The switcher is in the HTML but never visible there, and slide mode keeps its own Exit slides navigation. No e2e test expects the switcher on a slides page.
- The landmark is `nav aria-label="Units"`. On an aio book it also lists mock tests, which we accept for consistency with the author's word "unit". "Books" and "Units" are distinct landmark names.

Every site book gets the switcher, because it lives in the shared header.

## Global constraints

- **No new data.** The switcher reads only keys the site already reads: entry `id`, `title` and `kind` from `book.json`.
- **No script, and no change to the Content Security Policy.**
- **One switcher open at a time.** Both disclosures carry `name="site-switcher"`. This is the native exclusive group, so opening one closes the other with no script, and their panels never overlap.
- **Layout** (the header wraps: `site/src/styles/global.css:130-138`):
  - Both switcher containers can shrink (`min-width: 0`).
  - Each summary truncates its title with an ellipsis. The title sits in an inner `<span>`, so the disclosure triangle (`::after`, `global.css:164`) is not clipped. The book switcher's summary truncates the same way, because "Python, Concept by Concept" beside a long checkpoint title is the real 320 px worst case.
  - The unit panel is never wider than the viewport minus the gutters (`max-width: calc(100vw - 2 * var(--gutter))`, as the book switcher already uses).
  - At narrow widths it is anchored to the header's inner container, not the switcher: the switcher is `position: static` there, so the panel spans the available width. That way it cannot overflow either edge wherever the wrapped switcher lands. Phase C's bounding-box test is the acceptance gate.
  - Its height is viewport-relative (`max-height: 70vh`, `overflow-y: auto`).
- **Accessibility:** a visible focus ring, and axe clean in light and dark with the panel open.
- **Performance:** about 21 links inside a closed `<details>`. Lighthouse scores must not drop below the gates in `site/e2e/lighthouse.spec.ts`.
- **Wiring:** `Base.astro` already computes `pageContext`. It computes the switcher view once (`unitLinks(book, context)`) and passes it to `Header.astro`, so the header does not load the books again.

## Phases

### Phase A — the view model
- New `site/src/lib/unit-switcher.ts`.
  - `unitLinks(book, current?: { entry: string; reading: boolean })` returns `{ label, links: { id, href, title, kind, current: 'page' | 'true' | null }[] }` in syllabus order.
- Vitest covers:
  - syllabus order and hrefs;
  - the current entry on a reading page (`'page'`) and on a practice page (`'true'`);
  - the "Units" label with no marked link on a book-level page;
  - the demo fixture's unit and checkpoint;
  - the aio fixture's unit and mock tests.
  - The demo fixture has no project, so the test claims checkpoints only.
- Register `unitLinks` in `site/test/schema-keys.test.ts` `CONSUMERS`, both without a current entry and with each entry as current, as the `pageContext` row does.

### Phase B — the component and the header
- Add `site/src/components/UnitSwitcher.astro`, modelled on `BookSwitcher.astro`, with `name="site-switcher"`.
  - `BookSwitcher.astro` gains the same `name` and the inner-span summary.
- `Base.astro` passes the switcher view to `Header.astro`, which renders it after the book switcher when the view is given.
- Add CSS to the existing header styles (`global.css`), following the layout constraints above. The current entry is marked visually, for example bold with a left bar, as well as with `aria-current`.

### Phase C — verification
**Site verification phase.** e2e in `site/e2e/`:
- On a python-concepts unit page:
  - open the switcher and follow the next unit's link; it lands on that unit;
  - exactly one link is marked, with `aria-current="page"`, and it points to this page.
- On that unit's practice page:
  - the summary names the unit;
  - the marked link has `aria-current="true"` and points to the reading page.
- aio:
  - the summary names the mock test on `/aio-dl/r2-001/`, and its link has `aria-current="page"`;
  - it names the unit on `/aio-dl/B2-019-attention-transformers/review/`, and its link has `aria-current="true"`.
  Both are routes already in `site/e2e/helpers/site.ts` TEMPLATES.
- A book home page and a reference page show the "Units" label and no marked link.
- The home page has no unit switcher.
- With JavaScript disabled it opens and its links work.
- Keyboard: Tab to the summary, Enter, then Tab into the list.
- Exclusive group: opening the unit switcher closes an open book switcher.
- At 320 px, on the longest-titled entry of the longest-titled book:
  - the page does not scroll horizontally;
  - the open panel's bounding box is inside the viewport on both edges (`x >= 0`, `x + width <= 320`) and above the viewport's bottom edge.

**Other checks:**
- axe runs on an entry page with the unit switcher open, in light and dark. The existing TEMPLATES runs cover the rest.
- Lighthouse runs unchanged.
- No existing spec counts header links or `nav` landmarks; the Tab tests start from in-page focus. So no existing spec needs updating. If one fails anyway, update it and record that in the report.

`scripts/ci-local.sh` must be ALL GREEN.

## Out of scope

- This is a site-only plan. It ships no units, projects or checkpoints, so the content-verification-phase rule is exempt; Phase C is the site verification phase. The content-review gate still applies before the PR.
- Prev/next at the top of the page. The bottom Previous/Next pair stays as it is.
- A switcher inside slide mode.
- A switcher for lessons inside an aio unit; they are parts of one page.
- A jump straight to an entry's practice page.

## Plan Review

### Round 1 (v1, ca867915)

**[codex] gpt-6.2-sol: REJECT** (2 MUST, 2 NIT)
1. `[FIXED]` MUST: the slide player hides the header (`slides.css:6-8`). → Goal: slides pages are exempt, and the slide player keeps Exit slides.
2. `[FIXED]` MUST: `aria-current="page"` was wrong on practice and review pages. → Goal and Phase A: `'page'` only on the reading page, `'true'` on the entry's other pages.
3. `[FIXED]` NIT: viewport-safe panel and shrinkable containers. → Global constraints: Layout. Phase C checks both edges at 320 px.
4. `[FIXED]` NIT: route-level tests (aio review and mock test, the book-level label, exactly one marker). → Phase C.

**[opus] Opus 5.5: APPROVE WITH NITS** (9 NIT)
1. `[FIXED]` Slides hide the header. → as codex 1.
2. `[FIXED]` A left-edge overflow check and the panel's own anchoring. → Layout; Phase C.
3. `[FIXED]` Truncation clips the triangle; the book-switcher summary also needs it. → Layout: inner span, both summaries.
4. `[FIXED]` Overlapping open panels. → `name="site-switcher"` exclusive group. "Units" vs "Contents" decided deliberately: "Units". → Goal.
5. `[FIXED]` aio titles have no ordinal. → titles as the book gives them, no kind labels; the Lighthouse fallback is dropped.
6. `[FIXED]` The demo fixture has no project; record the current-entry branch in the schema-key test. → Phase A.
7. `[FIXED]` An aio e2e check; no spec counts header links. → Phase C.
8. `[FIXED]` Out-of-scope wording. → reworded.
9. `[FIXED]` Header wiring. → Base passes the computed view.

### Round 2 (v2, 09af21eb)

**[codex] gpt-6.2-sol: APPROVE WITH NITS** (2 NIT; both round-1 MUSTs closed)
1. `[FIXED]` `left: 0` plus a viewport max-width can still overflow on the right. → Layout: at narrow widths, anchored to the header container.
2. `[FIXED]` `PageContext` has no reading field. → Goal: the `isReadingPage` helper in `page-context.ts`.

**[opus] Opus 5.5: APPROVE WITH NITS** (3 NIT)
1. `[FIXED]` A mock test's page is its reading page, so its link gets `'page'`. → Goal; Phase C asserts it.
2. `[FIXED]` Where `reading` comes from. → as codex 2.
3. `[FIXED]` The mastery map is a section of the book home. → Goal wording.

**Gate: CLOSED** — consensus (both APPROVE WITH NITS), no open blockers.

## Content Review

### Round 1 (implementation at 2b2b0c97)

**[codex] gpt-6.1-terra: APPROVE** (no findings). It accepted the four implementation deviations (see the report).

**[opus] Opus 5.5: APPROVE WITH NITS** (3 NIT). It accepted the four deviations.
1. `[FIXED]` NIT: the 320 px triangle assertion was vacuous (the summary's padding alone made the gap). → `e2e/unit-switcher.spec.ts`: the title must really truncate, and the gap after it must exceed the summary's right padding and border by more than 6 px.
2. `[FIXED]` NIT: a short landscape viewport with a wrapped header could put the panel's bottom off screen. → `global.css`: `max-height: min(70vh, calc(100vh - 12rem))`.
3. `[FIXED]` NIT: `isReadingPage` re-spelled `entryHref` to avoid an import cycle. → `entryHref` moved to `catalog.ts` beside `bookHref`; `entry.ts` re-exports it and `page-context.ts` uses it.

After the folds: `tsc --noEmit` clean, Vitest 607 passed, `build-site.sh` rc 0, `e2e/unit-switcher.spec.ts` 8 passed.

**Gate: CLOSED** — consensus, no open findings.

## Post-Execution Report

**Status:** all phases implemented; both gates closed. Merged via the M0 combined CI.

### What changed
- **A:** `site/src/lib/unit-switcher.ts`.
  - `unitLinks(book, current?)` lists a book's entries in syllabus order, each with its reading-page href.
  - The current entry is marked `aria-current="page"` on its reading page and `"true"` on its other pages (practice, slides, review). `isReadingPage` in `site/src/lib/page-context.ts` decides which.
  - `entryHref` moved to `site/src/lib/catalog.ts`; `entry.ts` re-exports it.
- **B:** `site/src/components/UnitSwitcher.astro` is a native `<details>`, like `BookSwitcher.astro`.
  - It follows the book switcher on every page inside a book; `Base.astro` computes its view once and passes it through `Header.astro`.
  - Both disclosures share `name="site-switcher"`, so only one is open at a time.
  - They truncate their titles in an inner span, so the triangle stays visible.
  - The current entry is bold with a left bar.
  - In `global.css`, below 72rem the switchers are static and their panels anchor to the header's inner container. The unit panel's height is capped at `min(70vh, calc(100vh - 12rem))`, and it scrolls.
- **C:** `site/e2e/unit-switcher.spec.ts` (8 tests) covers:
  - the unit, practice, aio mock-test and review pages, and book-level "Units";
  - no switcher on the home page;
  - no-JS, keyboard, and only one disclosure open at a time;
  - 320 px with the longest titles: no horizontal scroll, the triangle unclipped, and both panels inside the viewport.

  `site/e2e/a11y.spec.ts` runs axe with the switcher open, in both themes.
  Vitest: `site/test/unit-switcher.test.ts`; `schema-keys.test.ts` gains the view as a consumer.

### Deviations from the plan (accepted by both content reviewers)
1. **Panel anchoring:** the panels anchor below 72rem, not the planned 64rem. Measured: the header's widest row (aio-ml's title beside its longest entry) is about 1030 px, so at 1025 px it still wrapped while the panels were anchored to their switchers.
2. **Shared `name`:** both disclosures share `name="site-switcher"`, so only one is open at a time.
3. **Inner span:** each title truncates in an inner span, so the disclosure triangle is never clipped.
4. **Moved helper:** `entryHref` moved to `catalog.ts` to avoid an import cycle with `page-context.ts`.

### Verification
- On the branch: `tsc --noEmit` clean; Vitest 607 passed; `build-site.sh` rc 0; `e2e/unit-switcher.spec.ts` 8 passed.
- **Full CI:** run once, combined, on `integration/m0-stack` (all queued M0 branches on `main`; the author's decision of 2026-12-09).
  - `ci-local.sh` steps 1–5 passed at `aabcc67e`.
  - Steps 6–7 were re-run in full at `d58a3b46`, after tryit-001's site fixes, and passed: site vitest 625/625, runner 33/33, Playwright e2e (including `unit-switcher.spec.ts` and the a11y switcher case), PWA and solver e2e, and the pre-merge guard.

