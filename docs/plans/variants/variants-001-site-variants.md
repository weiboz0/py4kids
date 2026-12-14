# Plan variants-001 — Question variants on the site: work one test case at a time

**Goal:** design 017 (APPROVED v4.1): on every case exercise and Try-it, a student can switch to another of the item's existing test cases, Run on its values and check that one case, as practice that never scores.

**Author decisions in force.**
- 2026-12-08: the request for variants of a question (same task, changed inputs) for practice.
- 2026-12-14: "Reuse is enough": variants are the authored test cases; nothing is generated or written.
- Defaults recorded in design 017 §1 (not answered, so taken): python-concepts first with ACSL at the same time; practice only.

**Spec:** design 017 D1–D6 and §3 (verification), on top of design 015 D2–D5 (cases, the Given panel, Check, progress).

## Survey (on `main` at `e2ad64a9`; paths under `site/src`)

- `lib/entry.ts`: the practice view model (643–686): `checkKind` (`stdin-cases` normalised to `cases`, 646), `eventKind`, `givenBlock` (the starter's authored text, 677), `sampleRun` (ACSL stdin items and usaco-bronze fixtures, 681).
- `lib/check-model.ts`: `eventKindOf` (`try-it` → `exercise`, 197–206), `givenBlock` (279), `caseRequest` (297–308, the `case` payload only), `caseLabel` (328), `casePasses` (350–361), `caseRowText` (375–391, the inline `… was …` text at 386–387).
- `components/PracticeItem.astro`: `data-check-kind`, `data-event-kind` (33–44), the Given panel (67–72), the Run label (85–88).
- `scripts/practice.ts`: `checkStarted`/`checkEnded` (136–142), `setBusy` (195–206: shows Stop, resets `ctx.stopped`), `checkCases` (351–431: fetches item files once before its loop at 352, supplies the budget and a fresh session per case, handles `redefines` from 388), `onCheck` (475–521), `runPrelude`/`onRun` (538–571, `addAttempt` kind `run`), `onStop` (624–629, interrupts only `ctx.current`), `revisionOf` (130–133), the scratch key (748–762), init (769). The ACSL "Ran on the sample input." note is written into the result region by Run (566–570). The page's book is `data-book` on `<body>` (`lib/page-context.ts:65`).
- `scripts/run-support.ts:137–151` `runOutput`: stderr, truncation, interruption, `restartNote` (DOM-building; `lib/` must not import it).
- `pages/[book]/[entry]/index.astro:66–89`: the reading view renders Try-its with `PracticeItem` and loads `practice.ts`.
- `runner/py/harness.py:245–318` `_run_case`: returns `student_stdout`, `stdout` (the student's output and the call's together, 290), `observation` (`stdout`, `canonical`), `segments`, `redefines` (an early return with no observation, 262–265). The runner opens a directory per session id (131–139), so each request needs a fresh session.
- Tests: vitest in `site/test/` (node environment, no `localStorage`), including the poisoned-bundle `leak.test.ts`; Playwright in `site/e2e/`, whose `helpers/practice.ts:70–79` `passingProjection` already rewrites case hashes with the framed observation (`frameObservation(normalise(output, format), false, null)`).
- `components/PracticeItem.astro:39–40`: `data-revision` and `data-cases` on each item, available before any fetch.

## Part 1: the mechanism

1. **`lib/entry.ts`**: add `caseForm: 'given' | 'stdin' | 'expr' | null` to the view model, from `item.cases[0]` (`given` → `given`, `stdin` → `stdin`, else `expr`); `null` for a non-case item. And `variants: boolean` = `editor && checkKind === 'cases' && eventKind === 'exercise'` (exercises and Try-its; never checkpoints or projects).
2. **`lib/check-model.ts`**: extract the `… was …` text into a named `observedText(c, observation)`, used by `caseRowText`, whose output stays byte-identical (the existing `cases.test.ts` pins it).
3. **`lib/variants.ts`** (new, pure):
   - `nextCase(n, N)` → `n + 1`, or 1 after N; `valuesLabel(n, N)` ("Values: case 4 of 10" / "Values: the worked example (case 1)"); `runLabel(n, original)` (the original for case 1, else "Run on case n").
   - `panelText(case, form)`: `given` → `givenBlock(case.given)`; `stdin` → the case's stdin exactly as the runner serialises it (`runner/py/case_norm.py:355–379`, one `\n` after each line), so no input and one empty line differ; `expr` → `setup` lines, then `expr`.
   - `runReplyView(reply, c, form)` returns **plain data** (labelled text blocks, notes and segments) that `practice.ts` renders: for `expr`, `student_stdout` under "Your code printed" and, under the case heading, `observation.stdout` and `expr → observation.canonical`, or, when there is no observation, one of two branches: the student's top-level code failed before the call (`student_stdout` absent), so `reply.stdout` shows under "Output before the error" (it may include the case's own setup output) with the error; or the call printed and then raised, so `student_stdout` shows under "Your code printed" and the rest of `reply.stdout` under the case heading, with the error; otherwise `reply.stdout` under the case heading; plus `observedText` for an `observe:` item; the drawing segments; and, as `runOutput` does, stderr (Error / Stopped), the truncation note and `restartNote`. A `redefines` reply yields only `redefinesMessage`.
   - The store, each function taking an optional `Storage`-like argument (it neither reads nor writes when the revision is undefined, and the feedback line is then hidden); when omitted, `globalThis.localStorage` is resolved **inside** the `try` (so a throwing getter is covered): `variantPasses(book, key, revision, store?)`, `recordVariantPass(book, key, revision, n, store?)` (distinct case numbers, sorted), `variantSummary(passed, N)` ("passed k of N − 1 variants"); key `py4kids-variants:<book>`; every access in `try/catch`; a revision change discards the item's entry.
4. **`components/PracticeItem.astro`**, only when `variants`: the buttons `data-variant-next` ("Try other values"), `data-variant-back` and `data-variant-check` (both `hidden`); the values label; the feedback line; and, by `caseForm`, a `hidden` locked Input panel (`stdin`) or Called-with panel (`expr`). Case 1's markup, labels and note are otherwise unchanged. The stdin Input panel stays hidden on case 1, because the statement already shows the sample input and `acsl-cases.spec.ts`'s case-1 assertions must hold.
5. **`scripts/practice.ts`**:
   - **One selection renderer**, `selectCase(ctx, n)`, used by "Try other values", "Back to the example", the wrap from N to 1 and full Check. For `n = 1` it restores exactly the server-rendered Given block and Run label (the ACSL sample note returns with the next case-1 Run, which writes it as today), hides the Input / Called-with panels and both variant actions. For `n ≥ 2` it writes `panelText`, the label and the Run label, and shows the variant actions. Every switch clears the result region. The values label sits in a polite live region, so a screen reader announces the switch.
   - "Try other values" loads the projection if needed, with the item busy while fetching. After the fetch it checks `ctx.stopped` before `selectCase`: a Stop during the fetch keeps the current selection unchanged. Busy is always cleared.
   - **Feedback line:** keyed by the page's `data-book`, the item key and the revision. It is initialised at page setup from the item's `data-revision` and `data-cases` (no fetch), reconciled with the projection's revision (`revisionOf`, as `recordCheck` uses) when it loads, and refreshed after a stored pass.
   - **One per-case dispatch**, `runOneCase(ctx, c, files)`, extracted from `checkCases` and used by Check, variant Run and "Check these values". Each action prepares the item's files **once** (Check before its loop, as today) and passes them in. It builds `caseRequest`, supplies the budget and a **fresh session id**, rechecks cancellation immediately before dispatch, and returns either the reply or a cancellation result that says whether it was cancelled before dispatch or interrupted while running; an interrupted result carries its runner reply, so a variant Run shows "Case n: stopped" with that reply's stderr and restart note. Each caller renders its own message: Check keeps exactly today's messages for a case skipped before dispatch and for an interrupted run, so its behaviour, fetch count and output are unchanged; the variant actions show "Case n: stopped" and store nothing.
   - **Variant Run** (`n ≥ 2`) renders `runReplyView`, headed "Case n:". Run on case 1 is today's code, untouched.
   - **"Check these values"**: a cancellation result is handled first ("Case n: stopped"); then a `redefines` reply shows `redefinesMessage` and stores nothing, before `casePasses`; cancellation is checked again after the hash await, before any verdict is rendered. The item stays busy until after the verdict and the store step (`setBusy(false)` resets `ctx.stopped`). Otherwise it judges with `casePasses` and shows `caseRowText`. It stores a pass only when the check completed, passed and was not stopped: cancellation is rechecked after the reply and immediately before storing, and a check stopped after the reply shows "Case n: stopped".
   - **Invariant:** the variant path never calls `checkStarted`, `checkEnded`, `addAttempt` or `recordCheck`.
   - `setBusy` also disables the three variant buttons.
   - Full Check from a variant first calls `selectCase(ctx, 1)`, then runs as today.
6. Styles for the new panels and line, reusing the Given panel's classes; light and dark.

## Part 2: tests

- **vitest** (`site/test/variants.test.ts`):
  - the order, including the wrap; the labels; the denominator N − 1;
  - `panelText` against `givenBlock`, the exact runner-serialised stdin (including a case with no input and one ending in a blank line) and `setup`+`expr`; `caseForm` and `variants` on real items (a python-concepts exercise and Try-it, an ACSL exercise: true; an ACSL checkpoint question, a typed `answer` Try-it, a usaco-bronze `fixtures` exercise, a project item: false);
  - `runReplyView` on an expression reply with `student_stdout`, an expression reply whose top-level code failed before the call, one whose call printed and then raised, an `observe:` reply, a turtle reply, a `redefines` reply, an error, a timeout and a truncated reply;
  - the store with an in-memory `Storage`, a throwing `Storage` and a throwing `localStorage` getter: only a pass adds; distinct numbers; a revision change resets; a throw leaves the result unchanged;
  - `observedText`: `caseRowText`'s output byte-identical (`cases.test.ts` passes unchanged), plus a new exact assertion for an `observe:` row's `… was …` text;
  - no module among `progress.ts`, `progress-io.ts`, `mastery-score.ts`, `pager.ts` and `scripts/toc.ts` imports `variants.ts`.
- **Playwright** (`site/e2e/variants.spec.ts`), on a python-concepts given-values exercise, *Fix the Call Before Define* (expression, keeps its sample print), *Repair the Last Number* (`observe: i`), a turtle Try-it, an ACSL stdin exercise, and a reading-view Try-it panel:
  - **controls:** present on those; absent on an ACSL checkpoint question, a typed Try-it and a usaco-bronze `fixtures` exercise; hidden variant actions on case 1; each selection shows the case's full panel text and leaves the editor's contents unchanged; "Back to the example" clicked directly from a variant clears the result and restores the authored Given block and Run label, and the next case-1 Run writes the original note (ACSL) and behaves exactly as today; a full cycle through N back to case 1 does the same;
  - **behaviour:** on a variant, Run of the pasted reference program shows the case's output (and `expr →` value, `i was …`, the drawing); "Check these values" passes it and fails the starter; wrong turtle geometry with identical stdout fails; the expression exercise's retained sample print appears under "Your code printed"; a hard-coded given shows the redefinition message on Run and on the check and stores nothing;
  - **scoring:** a program passing only the selected case scores 1/N on full Check; full Check from case 4 returns to case 1, scores k/N, and the next Run uses case 1's input. Positive control: a passing full Check moves the best score, the pager, the strip and the map;
  - **practice only** (in Playwright rather than vitest as design 017 §3 has it, because the wiring is in DOM-bound `practice.ts`): from an untouched baseline, variant work (pass, fail, redefinition, Stop, timeout) leaves the raw progress events and attempts, `itemProgress` best and `touched`, the unit state ("done"/"in progress"), the pager glyph and live region, the strip, the map and the TOC score unchanged, and fixed-time exports byte-identical with and without code. No `py4kids:check-start` or `py4kids:check` event fires. An export/import round-trip carries no variant history;
  - **Stop:** during the first, delayed projection fetch (the selection stays on the current case and the item is not busy afterwards), during a variant Run ("Case n: stopped" with the restart note), during a delayed file fetch (no run, "Case n: stopped") and during a delayed hash comparison (row "stopped", store unchanged); and full Check's existing skipped and interrupted messages unchanged;
  - **feedback line:** a pass on case 4 shows "passed 1 of N − 1 variants"; after a reload it shows the same count **before** any action fetches the projection; a test-routed projection with a new, well-formed `sha256:` revision resets it;
  - **busy and results:** buttons disabled during a delayed projection fetch and during a run; switching after a result clears it;
  - **files:** a test-routed projection gives a case a preloaded file that both variant actions read; a Run that writes an unmounted marker file is followed by a Run and a check that do not see it;
  - **leak (design 017 D5)**, in a fresh browser context, on a python-concepts given-values exercise with no `observe:`, no expression and no gated answer:
    1. the test routes the item's projection, replacing case `n`'s hash with `caseHash(key, n, frameObservation(normalise(sentinel + '\n', format), false, null))`, the framing `helpers/practice.ts:70–79` uses, and its `revision` with a well-formed test revision (`sha256:` and 64 hex digits, different from the served one, as `revisionOf` requires); the sentinel is a unique lowercase ASCII token (unchanged by `normalise`). The routed body is checked to differ from the served production projection only in that hash and the revision. The sentinel is absent from the whole page before any action (the baseline);
    2. switching to case `n`, then a Run and a failing check of the starter: the sentinel appears in no DOM text or attribute and no fetched response body;
    3. a program printing the sentinel then passes "Check these values": the row is exactly `caseRowText` of that case passing (for example "Case 4: score = 72 — ✓", with its given label), and a separate Run shows exactly the program's own output, nothing else;
    4. no answer request is made at any point of this scenario; on an odd exercise with a real `data-answer-href`, variant work makes no answer request either and its answer slot stays hidden;
    5. production projections: Phase C's byte comparison with the merge base's build (the routed body differs from them only as step 1 checks).
  - **axe**, light and dark, with a variant shown.
- The poisoned-bundle `leak.test.ts` passes unchanged over the new markup (it scans every built page and projection for planted hashes and hidden text; it does not test runtime behaviour, which the Playwright leak test does).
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

### Round 2 (d38b108f)

- [codex] gpt-6.2-sol: **REJECT** (1 Must Fix, 3 Should Fix, 1 Nit). Round-1 folds otherwise closed. Folded in v3:
  1. `[FIXED]` The D5 leak test seeds a unique expected output by routing the projection with the site's own `caseHash`, scans DOM and fetched bodies before and after the starter's Run and check, asserts the exact permitted text on a sentinel pass, keeps the production byte comparison, and checks the odd item's answer slot stays hidden.
  2. `[FIXED]` Files are prepared once per action and passed to `runOneCase` (Check's fetch count unchanged); cancellation before any reply returns `stopped`; an expression error shows the call output it has.
  3. `[FIXED]` Back is tested directly from a variant; selection keeps the editor and shows full panels; the ACSL note returns with the next case-1 Run.
  4. `[FIXED]` The feedback line's wiring (book, key, `revisionOf`, refresh points), distinct case numbers, the getter inside `try`, reload and revision-reset tests, `itemProgress` best and `touched` compared.
  5. `[FIXED]` Survey corrected; an exact `observe:` row assertion.
- [opus] Opus 5.5: **APPROVE WITH NITS** (1 Should Fix, 5 Nit). Round-1 folds closed. Folded in v3:
  1. `[FIXED]` The leak test's baseline is the whole page and its text a unique sentinel (as codex 1).
  2. `[FIXED]` Files prepared once per action (as codex 2).
  3. `[FIXED]` Survey paths and lines.
  4. `[FIXED]` The progress-invariance move to Playwright is stated; D5 parts 2 and 3 are explicit.
  5. `[FIXED]` `runReplyView` returns plain data; `lib/` does not import `scripts/run-support.ts`.
  6. `[FIXED]` The store's revision is `revisionOf`; Stop during preparation shows "Case n: stopped".

### Round 3 (f3e6b6bd)

- [codex] gpt-6.2-sol: **REJECT** (1 Must Fix, 3 Should Fix, 1 Nit). Folded in v4:
  1. `[FIXED]` The leak hash uses the framed observation (as `passingProjection`); a given-values case without `observe:`; the exact pass row with its given label and the Run output asserted separately; the routed body checked against the production projection; no answer request throughout.
  2. `[FIXED]` `runOneCase` returns a cancellation result (before dispatch / interrupted) and each caller renders its own message, Check's unchanged; variant checks handle cancellation before redefinition and after the hash await; Stop during the first projection fetch tested.
  3. `[FIXED]` The feedback line is initialised from `data-revision` and `data-cases` at page setup and asserted after a reload before any fetch.
  4. `[FIXED]` Both expression error branches (failed before the call; call printed then raised) specified and tested.
  5. `[FIXED]` Survey: `sampleRun` also for fixtures; `check-model.ts:386–387`.
- [opus] Opus 5.5: **APPROVE WITH NITS** (1 Should Fix, 3 Nit). Folded in v4:
  1. `[FIXED]` The hash recipe (as codex 1); no `observe:`; a lowercase ASCII sentinel.
  2. `[FIXED]` The exact row is `caseRowText`'s, with its label.
  3. `[FIXED]` A fresh browser context and a test revision in the routed projection.
  4. `[FIXED]` The scratch key at 748–762.

### Round 4 (9e8bdf81) — CONSENSUS

- [codex] gpt-6.2-sol: **APPROVE WITH NITS** (2 Should Fix, 1 Nit). All earlier folds closed. Folded in v4.1:
  1. `[FIXED]` Stop during the first projection fetch keeps the current selection; busy always cleared; tested.
  2. `[FIXED]` An interrupted result carries its runner reply; a variant Run shows "stopped" with stderr and the restart note; tested.
  3. `[FIXED]` The stdin panel uses the runner's serialisation; empty and trailing-blank-line cases tested.
- [opus] Opus 5.5: **APPROVE WITH NITS** (1 Should Fix, 3 Nit). All round-3 folds closed. Folded in v4.1:
  1. `[FIXED]` Test revisions are well-formed `sha256:` values.
  2. `[FIXED]` No store access without a revision; the line is then hidden.
  3. `[FIXED]` "Output before the error" for the failed-before-the-call branch.
  4. `[FIXED]` Busy until after the verdict and the store step.

**Plan gate closed:** [codex] APPROVE WITH NITS, [opus] APPROVE WITH NITS; no `[OPEN]` items.

## Content Review

The code review of this tooling-only plan, against design 017 and this plan.

### Round 1 (5f5b0fd3)

- [codex] gpt-6.1-terra: **REJECT** (1 Should Fix). The variant actions are separate from scoring and answer unlocking; full Check keeps its path. Folded in `a544a666`:
  1. `[FIXED]` A revision change only hid the old entry, so A → B → A brought A's passes back → reading under another revision discards the entry (design 017 D4); a vitest A → B → A with no pass on B.
- [opus] Opus 5.5: **APPROVE WITH NITS** (1 Should Fix, 4 Nice to Have). Every Part 1 step present; the invariant holds; `checkCases` and `onCheck` match the base; no leak; the tests assert Part 2. Folded in `a544a666`:
  1. `[FIXED]` Stop timed by fixed sleeps → a shared `stopOnceDispatched` helper (warm-up, wait for the runner to receive the run), at all three Stop sites.
  2. `[FIXED]` A comment that `checkCases`' `cancelled` branch is unreachable today and kept for `runOneCase`'s contract.
  3. `[FIXED]` Focus returns to the pressed button after busy.
  4. `[FIXED]` "Your own output" on a variant check kept, commented as deliberate parity with full Check.
  5. `[FIXED]` The feedback line is hidden while the case count is under 2.

### Round 2 (4e9a9f6c) — CONSENSUS

- [codex] gpt-6.1-terra: **APPROVE**. All round-1 folds closed; no finding.
- [opus] Opus 5.5: **APPROVE WITH NITS** (2 Nice to Have). All round-1 folds closed; the invariant holds across the whole diff.
  1. `[WONTFIX]` The page-load read, under the page's revision, now discards an entry stored under another revision, so an HTML/projection skew during a deploy (or two tabs on different versions) can drop on-device variant passes. Accepted: the window is a deploy moment, nothing scored is affected, and a real revision change discards the entry anyway (design 017 D4).
  2. `[WONTFIX]` `stopOnceDispatched` keeps a fixed 10 s warm-up: the runner has no boot signal to wait on, and the residual race (a Stop during worker boot is not delivered, `runner/src/main.ts`) predates this plan and is commented in the spec.

**Content gate closed:** [codex] APPROVE, [opus] APPROVE WITH NITS; no `[OPEN]` items.

## Post-Execution Report

Shipped on `feature/design-017-question-variants` from `e2ad64a9`.

### What shipped

- **Phase A** (`a3c8e403`): the mechanism (design 017 D1–D6). `caseForm` and `variants` in the view model (`lib/entry.ts`); `observedText` extracted (`lib/check-model.ts`, `caseRowText` byte-identical); the pure helpers and the on-device store in `lib/variants.ts`; the controls, panels and live region in `PracticeItem.astro`; selection, the per-case dispatch `runOneCase`, variant Run and "Check these values" in `scripts/practice.ts`; styles in `checks.css`.
- **Phase B** (`144d2632`): `site/test/variants.test.ts` (vitest) and `site/e2e/variants.spec.ts` (21 Playwright tests): controls and exclusions, each form's Run and check, the wrap and Back, scoring from a variant, practice-only invariance, Stop, the feedback line, files, the D5 sentinel leak test, axe light and dark.
- **Folds:** `5f5b0fd3` (a turtle variant Run shows its drawing, not the segment list); `a544a666` (content gate round 1).

### Verification (Phase C)

- `scripts/ci-local.sh --all-books`, solo, at `a544a666` (the later commits only record reviews): **ALL GREEN**. pytest 3100 passed (2 skipped) and 1873 passed; vitest 722 passed (37 files) and 33 passed; Playwright `site` 338 passed, `site-sw` 25 passed (9 skipped), offline PWA 10 passed, solver parity 314 solvers / 1682 cases, 0 mismatches; pre-merge guard OK.
- Against the deployed merge-base build (`e2ad64a9`, release `pdfs-2026-12-10`):
  - all 1833 `practice/check/*.json` and `mastery.json` files in `site/dist` are byte-identical (same file list);
  - every `site/content` bundle is identical except the release stamps (`pdfs`, `release.tag`, and the `content_hash` over them; this build is unreleased) and the known python-projects unit-02 probe flip (`prelude` / `needs_prelude`, unseeded random cells, recorded in acsl-tryit-001's report); aio-ml and aio-dl are equal once the stamps are removed.
- Dist assertion: `data-variant-next` is on 25 python-concepts and 18 ACSL pages, and on 0 pages of usaco-bronze, python-projects, aio-ml and aio-dl, and on no checkpoint or project page.
- Browser look (Playwright screenshots, 390 px wide, light and dark): given values (*Medal Ladder*), an expression (*Fix the Call Before Define*), stdin (ACSL *Letter at a Position*) and a turtle Try-it (*Step Up*), each on case 1 and after Run and "Check these values" on case 2. Panels, controls, the feedback line and the case row render in both themes, with no horizontal scroll. (The turtle Try-it's "The site cannot check this one" self-check box is pre-existing reading-view markup, present in the release build.)

### Deviations from the plan

1. `runOneCase(ctx, c, files, job)` takes a fourth argument, `CaseJob` (the runner client, the code and the time budget), read once per action by the caller, so Check and the variant actions share one dispatch without re-reading the editor per case.
2. `restartText` is duplicated in `lib/variants.ts` (pure, tested) rather than imported from `scripts/run-support.ts`, which pulls in DOM code.
3. Back moves focus to "Try other values" (its own button hides on case 1); every other control keeps focus on the pressed button.
4. A turtle item's variant Run shows only its drawing: the `turtle_segments()` observation is not repeated as a Value block (`5f5b0fd3`).
5. Progress invariance (records, `itemProgress`, unit state, exports) is asserted in Playwright, as design 017 §3 allows, not in vitest.
6. The Stop tests warm the runner up for a fixed 10 s first: a Stop during worker boot is not delivered (`runner/src/main.ts`, pre-existing and out of scope; content gate round 2 `[WONTFIX]`).

### Follow-ups

- The runner drops a Stop that arrives during worker boot (pre-existing).
- python-projects unit-02's unseeded random cells flip the export probe (pre-existing, from acsl-tryit-001).
