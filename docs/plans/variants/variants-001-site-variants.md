# Plan variants-001 — Question variants on the site: work one test case at a time

**Goal:** design 017 (APPROVED v4.1): on every case exercise and Try-it, a student can switch to another of the item's existing test cases, Run on its values and check that one case, as practice that never scores.

**Author decisions in force.**
- 2026-12-08: the request for variants of a question (same task, changed inputs) for practice.
- 2026-12-14: "Reuse is enough": variants are the authored test cases; nothing is generated or written.
- Defaults recorded in design 017 §1 (not answered, so taken): python-concepts first with ACSL at the same time; practice only.

**Spec:** design 017 D1–D6 and §3 (verification), on top of design 015 D2–D5 (cases, the Given panel, Check, progress).

## Survey (on `main` at `e2ad64a9`; paths under `site/src`)

- `lib/entry.ts`: the practice view model (643–686): `checkKind` (`stdin-cases` normalised to `cases`, 648–649), `eventKind`, `givenBlock` (the starter's authored text, 677), `sampleRun` (ACSL only, 681).
- `lib/check-model.ts`: `eventKindOf` (`try-it` → `exercise`, 197–206), `givenBlock` (279), `caseRequest` (297–308, the `case` payload only), `caseLabel` (328), `casePasses` (350–361), `caseRowText` (375–391, the inline `… was …` text at 388–389).
- `components/PracticeItem.astro`: `data-check-kind`, `data-event-kind` (33–44), the Given panel (67–72), the Run label (85–88).
- `scripts/practice.ts`: `checkStarted`/`checkEnded` (136–142), `setBusy` (195–206: shows Stop, resets `ctx.stopped`), `checkCases` (351–431: fetches item files, supplies the budget and a fresh session per case, handles `redefines` at 403–407), `onCheck` (475–521), `runPrelude`/`onRun` (538–571, `addAttempt` kind `run`), `onStop` (624–629, interrupts only `ctx.current`), the scratch key (16, 754), init (769).
- `lib/run-support.ts:137–151` `runOutput`: stderr, truncation, interruption, `restartNote`.
- `pages/[book]/[entry]/index.astro:66–89`: the reading view renders Try-its with `PracticeItem` and loads `practice.ts`.
- `runner/py/harness.py:245–318` `_run_case`: returns `student_stdout`, `stdout` (the student's output and the call's together, 290), `observation` (`stdout`, `canonical`), `segments`, `redefines` (an early return with no observation, 262–265). The runner opens a directory per session id (131–139), so each request needs a fresh session.
- Tests: vitest in `site/test/` (node environment, no `localStorage`), including the poisoned-bundle `leak.test.ts`; Playwright in `site/e2e/`.

## Part 1: the mechanism

1. **`lib/entry.ts`**: add `caseForm: 'given' | 'stdin' | 'expr' | null` to the view model, from `item.cases[0]` (`given` → `given`, `stdin` → `stdin`, else `expr`); `null` for a non-case item. And `variants: boolean` = `editor && checkKind === 'cases' && eventKind === 'exercise'` (exercises and Try-its; never checkpoints or projects).
2. **`lib/check-model.ts`**: extract the `… was …` text into a named `observedText(c, observation)`, used by `caseRowText`, whose output stays byte-identical (the existing `cases.test.ts` pins it).
3. **`lib/variants.ts`** (new, pure):
   - `nextCase(n, N)` → `n + 1`, or 1 after N; `valuesLabel(n, N)` ("Values: case 4 of 10" / "Values: the worked example (case 1)"); `runLabel(n, original)` (the original for case 1, else "Run on case n").
   - `panelText(case, form)`: `given` → `givenBlock(case.given)`; `stdin` → the case's lines joined exactly; `expr` → `setup` lines, then `expr`.
   - `runReplyView(reply, c, form)`: for `expr`, `student_stdout` under "Your code printed" and, under the case heading, `observation.stdout` and `expr → observation.canonical`; otherwise `reply.stdout` under the case heading; plus `observedText` for an `observe:` item; the drawing segments; and, as `runOutput` does, stderr (Error / Stopped), the truncation note and `restartNote`. A `redefines` reply yields only `redefinesMessage`.
   - The store, each function taking a `Storage`-like argument defaulting to `globalThis.localStorage`: `variantPasses(store, book, key, revision)`, `recordVariantPass(store, book, key, revision, n)`, `variantSummary(passed, N)` ("passed k of N − 1 variants"); key `py4kids-variants:<book>`; every access in `try/catch`; a revision change discards the item's entry.
4. **`components/PracticeItem.astro`**, only when `variants`: the buttons `data-variant-next` ("Try other values"), `data-variant-back` and `data-variant-check` (both `hidden`); the values label; the feedback line; and, by `caseForm`, a `hidden` locked Input panel (`stdin`) or Called-with panel (`expr`). Case 1's markup, labels and note are otherwise unchanged. The stdin Input panel stays hidden on case 1, because the statement already shows the sample input and `acsl-cases.spec.ts`'s case-1 assertions must hold.
5. **`scripts/practice.ts`**:
   - **One selection renderer**, `selectCase(ctx, n)`, used by "Try other values", "Back to the example", the wrap from N to 1 and full Check. For `n = 1` it restores exactly the server-rendered Given block, Run label and note, hides the Input / Called-with panels and both variant actions. For `n ≥ 2` it writes `panelText`, the label and the Run label, and shows the variant actions. Every switch clears the result region. The values label sits in a polite live region, so a screen reader announces the switch.
   - "Try other values" loads the projection if needed, with the item busy while fetching.
   - **One per-case dispatch**, `runOneCase(ctx, c)`, extracted from `checkCases` and used by Check, variant Run and "Check these values": it fetches the item's files, builds `caseRequest`, supplies the budget and a **fresh session id**, rechecks cancellation immediately before dispatch (so Stop during preparation starts no run), and returns the reply. Check's own behaviour and output are unchanged.
   - **Variant Run** (`n ≥ 2`) renders `runReplyView`, headed "Case n:". Run on case 1 is today's code, untouched.
   - **"Check these values"**: a `redefines` reply shows `redefinesMessage` and stores nothing, before `casePasses`. Otherwise it judges with `casePasses` and shows `caseRowText`. It stores a pass only when the check completed, passed and was not stopped: cancellation is rechecked after the reply and immediately before storing, and a check stopped after the reply shows "Case n: stopped".
   - **Invariant:** the variant path never calls `checkStarted`, `checkEnded`, `addAttempt` or `recordCheck`.
   - `setBusy` also disables the three variant buttons.
   - Full Check from a variant first calls `selectCase(ctx, 1)`, then runs as today.
6. Styles for the new panels and line, reusing the Given panel's classes; light and dark.

## Part 2: tests

- **vitest** (`site/test/variants.test.ts`):
  - the order, including the wrap; the labels; the denominator N − 1;
  - `panelText` against `givenBlock`, the exact stdin lines and `setup`+`expr`; `caseForm` and `variants` on real items (a python-concepts exercise and Try-it, an ACSL exercise: true; an ACSL checkpoint question, a typed `answer` Try-it, a usaco-bronze `fixtures` exercise, a project item: false);
  - `runReplyView` on an expression reply with `student_stdout`, an `observe:` reply, a turtle reply, a `redefines` reply, an error, a timeout and a truncated reply;
  - the store with an in-memory and a throwing `Storage`: only a pass adds; a revision change resets; a throw leaves the result unchanged;
  - `observedText`: `caseRowText`'s output byte-identical (`cases.test.ts` passes unchanged);
  - no module among `progress.ts`, `progress-io.ts`, `mastery-score.ts`, `pager.ts` and `scripts/toc.ts` imports `variants.ts`.
- **Playwright** (`site/e2e/variants.spec.ts`), on a python-concepts given-values exercise, *Fix the Call Before Define* (expression, keeps its sample print), *Repair the Last Number* (`observe: i`), a turtle Try-it, an ACSL stdin exercise, and a reading-view Try-it panel:
  - **controls:** present on those; absent on an ACSL checkpoint question, a typed Try-it and a usaco-bronze `fixtures` exercise; hidden variant actions on case 1; a full cycle through N back to case 1 restores the authored Given block, the Run label and the note, and the next Run behaves exactly as case 1's does today;
  - **behaviour:** on a variant, Run of the pasted reference program shows the case's output (and `expr →` value, `i was …`, the drawing); "Check these values" passes it and fails the starter; wrong turtle geometry with identical stdout fails; the expression exercise's retained sample print appears under "Your code printed"; a hard-coded given shows the redefinition message on Run and on the check and stores nothing;
  - **scoring:** a program passing only the selected case scores 1/N on full Check; full Check from case 4 returns to case 1, scores k/N, and the next Run uses case 1's input. Positive control: a passing full Check moves the best score, the pager, the strip and the map;
  - **practice only:** from an untouched baseline, variant work (pass, fail, redefinition, Stop, timeout) leaves the raw progress events and attempts, the unit state ("done"/"in progress"), the pager glyph and live region, the strip, the map and the TOC score unchanged, and fixed-time exports byte-identical with and without code. No `py4kids:check-start` or `py4kids:check` event fires. An export/import round-trip carries no variant history;
  - **Stop:** during a delayed hash comparison (row "stopped", store unchanged) and during a delayed file fetch (no run);
  - **busy and results:** buttons disabled during a delayed projection fetch and during a run; switching after a result clears it;
  - **files:** a test-routed projection gives a case a preloaded file that both variant actions read; a Run that writes an unmounted marker file is followed by a Run and a check that do not see it;
  - **leak (design 017 D5):** on a python-concepts given-values exercise with no gated answer, one fresh page runs the reference program on case `n` and captures that case's output text, which must not appear in the statement; a second fresh page switches to case `n`, Runs and checks the starter, and must not contain that text anywhere, nor make any answer request. On an odd exercise with a real `data-answer-href`, variant work makes no answer request;
  - **axe**, light and dark, with a variant shown.
- The poisoned-bundle `leak.test.ts` covers the new markup unchanged: it scans every built page and projection for planted case hashes and reference text.
- The existing suites pass unchanged, including `acsl-cases.spec.ts`'s "Run on the sample" and case-1 stdin assertions and the usaco-bronze fixtures label.

## Phases

- **Phase A: Part 1** (an Opus subagent; the active session reviews the diff against the invariant in step 5).
- **Phase B: Part 2** (an Opus subagent), then a fix loop until green.
- **Phase C: verification (the named verification phase).**
  - vitest, the new and existing Playwright suites, the offline PWA suite.
  - Against a site build of the merge base: every book's bundle byte-identical (aio's wall-clock timing lines and the known python-projects probe flip excepted), every `site/dist/<book>/**/practice/check/*.json` byte-identical, and every `mastery.json` byte-identical.
  - A dist assertion: `data-variant-next` appears zero times in usaco-bronze, python-projects, aio-ml and aio-dl pages, and on no checkpoint or project item.
  - A manual look in the browser at one item per form, light and dark, at phone width.
  - `scripts/ci-local.sh --all-books` solo.
- **Phase D: content gate (as the code review: both reviewers read the diff against design 017 and the step-5 invariant), report, PR, `scripts/pre-merge-guard.sh --pr`, squash-merge, redeploy** (`build-release.sh pdfs-2026-12-10 --after-ci`, `deploy-pages.sh runner` **and** `site`, `e2e:live`).

## Notes for the release

No content, revision, progress or export change; students see a new "Try other values" button on case exercises and Try-its.

## Out of scope

- **Tooling-only exemption:** this plan ships no units, projects or checkpoints and changes no content; its verification phase is Phase C.
- Runner, envelope and progress-schema changes (design 017 needs none).
- Generated inputs, checkpoint variants, single-check or quiz-card variants, mastery credit for variants (design 017 §5).

## Plan Review

### Round 1 (b74b35ee)

- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix, 3 Should Fix). Folded in v2:
  1. `[FIXED]` The wrap to case 1 left variant controls shown → one selection renderer `selectCase` for Next, Back, the wrap and full Check; a full-cycle test.
  2. `[FIXED]` Incomplete request handling → one per-case dispatch extracted from `checkCases` (files, budget, fresh session, cancellation before dispatch); `runReplyView` takes the case; `redefines` handled before `caseRowText`.
  3. `[FIXED]` The build-time predicate is named (`variants`, from `checkKind`, `eventKind`, `editor`); `caseForm` picks the panel; exclusion tests.
  4. `[FIXED]` An executable leak test: a captured reference output from one page must be absent from a second page's starter Run and check; production projections compared with the merge base's build; no answer requests on an odd exercise with a real `answerHref`; the poisoned-bundle test covers the markup.
  5. `[FIXED]` Progress verification: unit state, fixed-time exports with and without code, and a positive full-Check control.
- [opus] Opus 5.5: **APPROVE WITH NITS** (5 Should Fix, 6 Nit). Folded in v2:
  1. `[FIXED]` `caseForm` in the view model.
  2. `[FIXED]` "Check these values" handles `redefines` first.
  3. `[FIXED]` `runReplyView` covers errors, timeouts, truncation and restarts, and splits `student_stdout` from `observation.stdout`.
  4. `[FIXED]` The wrap to 1 (as codex 1).
  5. `[FIXED]` Phase C diffs every check projection and asserts no variant control in the other books or on checkpoints and projects.
  6. `[FIXED]` The store takes a `Storage`-like argument.
  7. `[FIXED]` `observedText` extracted, `caseRowText` byte-identical.
  8. `[FIXED]` Unit state, the positive control, and full Check from case 4 added.
  9. `[FIXED]` The stdin Input panel stays hidden on case 1, with the reason.
  10. `[FIXED]` Survey line references corrected.
  11. `[FIXED]` The values label is in a polite live region.

## Content Review

## Post-Execution Report
