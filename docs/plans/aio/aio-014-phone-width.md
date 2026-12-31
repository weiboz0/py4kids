# Plan aio-014 — Pages that fit a phone: long formulas, checklists and long words

**Status:** plan gate pending (v1).
**Origin:** the site part of plan aio-008. Its phone-width test covers each lesson that has a Try-it, and F2, F4 and F5 failed it. The fault is older than that plan, and it is live.
**Repository:** py4kids only (page, styles, tests). No book content, runner or bundle schema. The plan file is mirrored to py4aio.
**Order:** the branch stands on the combined release of aio-006, 007 and 010. It merges before, or together with, aio-008's site part, whose full CI needs it.
**Autopilot** per AGENTS.md.

## What is wrong (measured 2026-12-31, all 335 pages of the six books)

At 360 px, 54 pages are wider than the screen, 38 at 390 px, so the whole page slides sideways. 12 of the 25 aio lesson pages show it as they open; the worst, B2-023, by 502 px.

1. **Inline formulas (312).** Chromium does not break a MathML formula across lines. In lists, paragraphs, closed answers, five checklist labels, two headings, and 35 table cells (these already scroll in `.table-wrap`).
2. **Checklists.** The label in `.self-check li` is a flex item that does not shrink, and the `fieldset` has a minimum width. The Python books have it too: five pages.
3. **Long words with slashes** in four practice statements: `.statement` has no `overflow-wrap`.

Display formulas and tables already scroll in their own box and stay as they are.

## Phase A — inline formulas break where printed mathematics breaks

- `renderMath` (site/src/lib/markdown.ts) gives an inline formula **break opportunities at build time**: its top-level row is split into several `<math>` elements with `<wbr>` between them, inside the one `span.katex`. The browser then wraps it like words, only where the line needs it. No script, no scroll box, no tab stop, and it works in print and without JavaScript.
- **Where:** before a top-level relation (`=`, `≈`, `≤`, `∈`, `→`, `∣` and the like), after a top-level comma, and before a top-level `+`, `−`, `·` or `×` between two operands. Never inside a fraction, root, script, table or fence, never after a prefix sign, and never so that a piece is only an operator.
- **Only long formulas.** A formula is split only when a build-time estimate of its width (glyph count, scripts counted smaller) passes a limit. The limit is set by measurement so that every formula wider than 200 px is above it; short ones stay byte-identical.
- **Spacing:** an operator that now begins a piece keeps its infix spacing (`form="infix"`). On a wide screen the formula looks as before: total width within 1 px, same baseline.
- **Punctuation** that follows the formula in the text sticks to its last piece, as today.
- **Accessibility:** the pieces are read one after another. The full TeX stays available once, in the first piece's `annotation` or on the span, whichever today's output and its tests use; axe stays clean.
- **What cannot break** (a matrix, a long fraction, a single name) and is still wider than its line at 360 px: listed by the test of Phase C. If any is left, it gets the scroll box of display formulas, `tabindex="0"` included, by a build-time mark; formulas in table cells never get one. If more than ten are left, stop and return to the plan.

## Phase B — checklists and long words

- `.self-check`: `min-inline-size: 0` on the fieldset and the label, `overflow-wrap: anywhere` on the label.
- `.statement`: `overflow-wrap: anywhere`, as `.block` has.

## Phase C — verification (named)

- Unit tests of the splitter: each kind of break; none inside a fraction, script, root, fence or table; prefix minus; short formulas unchanged; nothing lost (the pieces joined give the old row).
- **A width test over all pages:** a Playwright spec visits every lesson, review, practice and overview page of the six books at 360 and 390 px, answers opened, and fails on any page wider than the screen. It replaces no existing test. If it takes more than three minutes, it runs on all aio pages and on one page of each kind in the other books, and the full sweep is run once by hand and recorded here.
- **Nothing moved on a wide screen:** for every inline formula of both aio books at 1280 px, height, baseline and width (within 1 px) are the same as before, except where a line now breaks.
- The Python and ACSL pages change in no byte of HTML; their styles change only in checklists and statements. Screenshots of one checklist in each, before and after.
- Slides, cards and print: one deck with long formulas (B2-023) fits as before or better; one printed page is looked at.
- Search index and offline bundle: no new file; the page weight of the largest lesson grows by less than 2%.
- Screenshots at 360 px of F5, B2-023, C10 and a practice page with a long checklist label, looked at by the coordinator.
- vitest, tsc, the site suites, `ci-local.sh --all-books` (with aio-008's site part if both are ready), then deployment with it and one live look on a phone width.

## Out of scope

- Shipping units or mock tests: none, so there is no content verification phase.
- Display formulas, tables, code, the slides' own layout.
- Rewriting formulas in the books.

## Plan Review
