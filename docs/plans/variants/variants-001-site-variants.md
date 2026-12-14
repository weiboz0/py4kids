# Plan variants-001 — Question variants on the site: work one test case at a time

**Goal:** design 017 (APPROVED v4.1): on every case exercise and Try-it, a student can switch to another of the item's existing test cases, Run on its values and check that one case, as practice that never scores.

**Author decisions in force.**
- 2026-12-08: the request for variants of a question (same task, changed inputs) for practice.
- 2026-12-14: "Reuse is enough": variants are the authored test cases; nothing is generated or written.
- Defaults recorded in design 017 §1 (not answered, so taken): python-concepts first with ACSL at the same time; practice only.

**Spec:** design 017 D1–D6 and §3 (verification), on top of design 015 D2–D5 (cases, the Given panel, Check, progress).

## Survey (on `main` at `e2ad64a9`; paths under `site/src`)

- `components/PracticeItem.astro` (166 lines): the item section, the Given panel (69–72), the Run label (85–88), `data-check-href`, `data-event-kind`.
- `scripts/practice.ts` (776 lines): per-item context (`ctx`), `setBusy` (195–199), Stop (624–629), `runPrelude`/`onRun` (538–571), `checkCases` (351–431), `onCheck` (475–521), `checkStarted`/`checkEnded` DOM events (136–142), the scratch key `py4kids-scratch:` (16, 754), init over `section.practice-item[data-check-href]` (769).
- `lib/check-model.ts` (403 lines): `givenBlock` (279), `caseRequest` (296–308), `caseLabel` (314–336), `casePasses` (≈350–359, 420–430), `caseRowText` (375–391), `casesVerdictText` (391).
- `lib/checks.ts`: the `cases` projection (161–205); `lib/entry.ts:654–677`: the authored Given block.
- `runner/py/harness.py`: `_run_case` (245–318) returns `student_stdout`, the case stdout, `observation` (`canonical`, hash input), `segments`, `redefines`. No runner change is needed.
- Tests: vitest under `site/test/`; Playwright under `site/e2e/` (`cases.spec.ts`, `acsl-cases.spec.ts`, `tryit.spec.ts`, `acsl-tryits.spec.ts`, `progress-io.spec.ts`, `pager.spec.ts`, `a11y.spec.ts`), with shared helpers in `e2e/helpers/`.

## Part 1: the mechanism

1. **`lib/variants.ts`** (new, pure, unit-tested):
   - `nextCase(n, N)` → `n + 1`, or 1 after N; the label text ("Values: case 4 of 10", "Values: the worked example (case 1)"); the Run label (case 1: the item's own label unchanged; `n ≥ 2`: "Run on case n").
   - `panelText(case, form)`: given-values `givenBlock(case.given)`; stdin the case's lines joined exactly; expression `setup` lines then `expr`.
   - `runReplyView(reply, item)`: the pieces a variant Run shows (top-level `student_stdout` under "Your code printed"; the case stdout; `expr → canonical`; the `… was …` observe text from the same code as `caseRowText`; the drawing segments; the redefinition message).
   - The store: `loadVariants(book)` / `recordVariantPass(book, key, revision, n)` / `variantSummary(book, key, revision, N)` over `localStorage` key `py4kids-variants:<book>`, every access in `try/catch`, a revision change discarding the item's entry, the summary "passed k of N − 1 variants".
2. **`components/PracticeItem.astro`**: for an item whose projection is `cases` and whose `data-event-kind` is `exercise` (exercises and Try-its; never checkpoints): the buttons `data-variant-next` ("Try other values"), `data-variant-back` ("Back to the example", `hidden`), `data-variant-check` ("Check these values", `hidden`); a values label; an Input panel for stdin items and a Called-with panel for expression items (both `hidden` until a variant is selected); a feedback line. Case 1's markup, labels and note are otherwise unchanged.
3. **`scripts/practice.ts`**:
   - `ctx.variant` (current case number, 1 by default). "Try other values" loads the projection if needed (busy while fetching), moves to `nextCase`, rewrites the panels and the Run label, clears the result region, shows the two hidden buttons. "Back to the example" restores the server-rendered Given block, label and note and hides them again.
   - Run with `ctx.variant ≥ 2` sends Check's fresh `kind: 'case'` request (`caseRequest`) and renders `runReplyView`, headed "Case n:"; it writes no attempt record and fires no check event. Run on case 1 is today's code, untouched.
   - "Check these values" sends the same request, judges with `casePasses`, shows `caseRowText`; it writes no progress event or attempt and fires no check event; it stores a pass only when it completed, passed and was not stopped (cancellation rechecked after the reply and immediately before storing; a stopped check shows "Case n: stopped").
   - Cancellation is checked immediately before dispatch, so Stop during the projection or file fetch starts no run; Stop is offered whenever the item is busy.
   - `setBusy` also disables the three variant buttons.
   - Full Check from a variant first returns to the example, then runs exactly as today.
4. Styles for the new panels and line, reusing the Given panel's classes; light and dark.

## Part 2: tests

- **vitest** (`site/test/variants.test.ts`): the order and labels; the denominator N − 1; panel text against `givenBlock` (case 1: the authored block byte for byte), the stdin lines and `setup`+`expr`; `runReplyView` on the `student_stdout` split, an `observe:` item and a turtle item; the store (only a passing completed check adds, revision reset, throwing storage); no import of the store from `progress.ts`, `progress-io.ts`, `mastery-score.ts`, `pager.ts` or `scripts/toc.ts`.
- **Playwright** (`site/e2e/variants.spec.ts`), per design 017 §3, on: a python-concepts given-values exercise, an expression exercise that keeps its sample print (*Fix the Call Before Define*), an `observe:` exercise (*Repair the Last Number*), a turtle Try-it, an ACSL stdin exercise, and a reading-view Try-it panel:
  - the controls, labels, full panels, hidden buttons on case 1, and the return to the example;
  - Run and check of the reference program (pasted) and the starter on a variant; wrong turtle geometry with identical stdout fails; a hard-coded given shows the redefinition message and stores nothing;
  - a program passing only the selected case scores 1/N on full Check; full Check from case 4 returns to case 1;
  - from an untouched baseline, variant work (pass, fail, redefinition, Stop, timeout) leaves raw progress events, attempts, `itemProgress`, the pager glyph and live region, the strip, the map, the TOC score and a fixed-time export byte-identical; no `py4kids:check-start` / `py4kids:check` event; an export/import round-trip carries no variant history;
  - Stop during a delayed hash (row "stopped", store unchanged) and during a delayed file fetch (no run);
  - busy states during a delayed projection fetch and a run; switching after a result clears it;
  - files: a test-routed projection with a preloaded file that the variant Run and check both read, and an unmounted marker that a later Run and check do not see;
  - the three-part leak test of design 017 D5;
  - axe, light and dark, with a variant shown.
- The existing suites pass unchanged, including `acsl-cases.spec.ts`'s "Run on the sample" and case-1 stdin assertions and the USACO fixtures label.

## Phases

- **Phase A: Part 1** (an Opus subagent; the active session reviews the diff).
- **Phase B: Part 2** (an Opus subagent), then a fix loop until green.
- **Phase C: verification (the named verification phase).**
  - vitest, the new and existing Playwright suites, the offline PWA suite.
  - Every book's bundle byte-identical to the merge base's (aio's wall-clock timing lines and the known python-projects probe flip excepted); `site/dist/<book>/mastery.json` byte-identical.
  - A manual look in the browser at one item per form, light and dark, at phone width.
  - `scripts/ci-local.sh --all-books` solo.
- **Phase D: content gate (as the code review: both reviewers read the diff against design 017), report, PR, `scripts/pre-merge-guard.sh --pr`, squash-merge, redeploy** (`build-release.sh pdfs-2026-12-10 --after-ci`, `deploy-pages.sh runner` **and** `site`, `e2e:live`).

## Notes for the release

No content, revision, progress or export change; students see a new "Try other values" button on case exercises and Try-its.

## Out of scope

- **Tooling-only exemption:** this plan ships no units, projects or checkpoints and changes no content; its verification phase is Phase C.
- Runner, envelope and progress-schema changes (design 017 needs none).
- Generated inputs, checkpoint variants, single-check or quiz-card variants, mastery credit for variants (design 017 §5).

## Plan Review

## Content Review

## Post-Execution Report
