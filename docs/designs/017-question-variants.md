# Design 017 — Question variants: re-try an exercise on another of its test cases

**Status:** APPROVED v4.1 (2026-12-14). Design-gate consensus in round 4: [codex] gpt-6.2-sol APPROVE WITH NITS and [opus] APPROVE WITH NITS, with the nits folded into v4.1.
- v4.1 folds the round-4 nits.
- v4 folds design-gate round 3 ([codex] gpt-6.2-sol REJECT: 1 Must Fix, 3 Should Fix, 1 Nit; [opus] APPROVE WITH NITS: 3 Nit).
- v3 folds design-gate round 2 ([codex] gpt-6.2-sol REJECT: 1 Must Fix, 3 Should Fix, 1 Nit; [opus] APPROVE WITH NITS: 2 Should Fix, 5 Nit).
- v2 folds design-gate round 1 ([codex] gpt-6.2-sol REJECT: 3 Must Fix, 3 Should Fix; [opus] REJECT: 2 Must Fix, 4 Should Fix, 4 Nit).

**First book:** `python-concepts`; the mechanism is generic over case items, so it reaches ACSL with no content work (D6).

## 1. Purpose and agreed understanding

On 2026-12-08 the author asked for **variants** of a question: the same task with changed inputs, so a student can practise it again.
acsl-cases-001 recorded the request as out of scope ("a separate design, 016, if wanted"); 016 later went to the repo split, so this is design 017.

The author's answer (2026-12-14), asked where variant inputs come from (reuse the authored test cases, or a seeded generator per question):

> "Reuse is enough"

So a variant is **one of the item's existing test cases** (design 015 D1–D3), worked on its own. Nothing is newly authored, and no generator is written.
Two further questions were put with recommended defaults and not answered; this design takes the defaults, recorded so reviewers can test them:
- **Books:** python-concepts first. Because the mechanism needs only an item's cases, ACSL's case items get it at the same time (D6).
- **Credit:** variants are **practice only**: a variant attempt never changes an item's best score, its "tried" status, a unit's "done", the TOC, the concept strip or the mastery map (D4).

What exists today (measured on `main` at `e2ad64a9`; site paths under `site/src`, runner paths under `runner/`):
- Every case item (`cases` in python-concepts, `stdin-cases` in ACSL's bundle) has a browser check projection of kind `cases` in both books (`lib/checks.ts:161–205`, `clientCase`) holding **every case's inputs** (`given`, `setup`+`expr`, `stdin`, `files`, `observe`) and each expected observation **only as a hash** salted with the item key and case number (`lib/normalise.ts:146–155`). The page fetches it lazily, on the first Run or Check (`scripts/practice.ts:550`).
- **Run** sends a `kind: 'output'` request with the item-level files and, as its case payload, only case 1's Given block (the server-rendered panel text, `components/PracticeItem.astro:69–72`, `lib/entry.ts:654–677`) or case 1's stdin lines (`scripts/practice.ts:538–565`, `runner/py/harness.py:153–183`). Its label is "Run", or "Run on the sample" for ACSL's stdin items (`PracticeItem.astro:85–88`). It never evaluates `setup`/`expr`/`observe` and never runs the redefinition detector; only a `kind: 'case'` request does (`harness.py:245–318`).
- **Check** sends one fresh `kind: 'case'` request per case (`scripts/practice.ts:379–402`) and shows one row per case: its inputs (a stdin row label is capped, `lib/check-model.ts:319–335`), ✓/✗ and, on ✗, what the student's code printed or returned, or `turtle_segments() was …` (`check-model.ts:375–391`). No expected output is shown.
- A Check fires the in-page `py4kids:check-start` and `py4kids:check` events (`scripts/practice.ts:136–142`), the pager listening to both and the TOC and concept strip to the terminal `py4kids:check` (`scripts/practice-pager.ts:301–315`, `scripts/toc.ts:55–59`, `scripts/concept-strip.ts:63–64`). It writes a progress event (`lib/progress.ts`, `recordCheck`, with `detail.cases`) and an attempt record; a timed-out case counts as failed, and an interrupted Check can still be saved (`scripts/practice.ts:184–189,388–402,499–521`). Progress events feed `itemProgress` (best score, `touched`), the pager, the TOC Try-it scores and the mastery map (`lib/mastery-score.ts:91,138–161`, `lib/pager.ts:73–84`, `scripts/toc.ts:39–46`). A Check is also what unlocks an odd exercise's answer projection (`check-model.ts:243–254`).
- The progress importer rejects a whole file containing any unknown event kind, detail key, schema id or top-level field (`progress.ts:111–152`, `lib/progress-io.ts:83–147,190–204`).

What is missing is a way to **work one case as a question**: see its full values, Run on them, read the program's behaviour, and check that one case, the way the student works case 1 today.
Reusing cases ships nothing new to the browser: the inputs and the salted hashes are already in the projection, and a full Check already gives a ✓/✗ per case against the same hashes.

## 2. Decisions

- **D1 — What a variant is, and where.** A variant of an item is one of its cases `n ≥ 2`, worked as that item's question with case `n`'s inputs in place of case 1's. The statement, starter, editor and task are unchanged.
  - Available on **exercises and Try-its** whose check projection is `cases` (the item's `data-event-kind` is `exercise`; checkpoints are excluded by it): on the practice page, and in a reading-view Try-it panel (the same `PracticeItem` and script).
  - **Not on checkpoint questions:** a checkpoint is assessment (acsl-cases-005), not drill. Not on single-check items (`asserts`, `expected-output`, `answer`, `predict`, `self-check`) or quiz cards, which have no other inputs to reuse (§5).
- **D2 — The control and the panels.**
  - A case item shows **"Try other values"** beside Run (`data-variant-next`). The first press fetches the check projection if it is not loaded yet; the item is busy during that fetch, so Run and Check wait for it.
  - Each press moves to the next case in plain order, 2, 3, …, N, then back to 1. A label always names the values in use: **"Values: case 4 of 10"**, or **"Values: the worked example (case 1)"**. **"Back to the example"** (`data-variant-back`) returns to case 1. A teacher can say "everyone on case 4".
  - The panels show case `n`'s inputs **in full** (not the abridged row label), locked like today's Given panel:
    - **given-values:** the Given panel shows `givenBlock(case.given)` (`check-model.ts:279`); for case 1 it restores the server-rendered authored block (`entry.ts:676–677`) exactly;
    - **stdin:** a locked **Input** panel shows case `n`'s lines exactly (case 1's are the statement's sample input);
    - **expression:** for `n ≥ 2` only, a locked **Called with** panel shows case `n`'s `setup` lines and its `expr`; "Back to the example" removes it. (Case 1's Run executes only the student's code, as today; full Check is what calls each case's expression.)
  - The panels cover givens, stdin and calls. Case `n`'s `files:` (item-level and case-level, as Check sends them) are mounted for its runs, not displayed.
  - Case 1 keeps today's Run label and "Ran on the sample input." note exactly. Only a variant changes it, to **"Run on case 4"**.
  - While a fetch, run or check is in progress, the variant buttons are disabled with Run and Check (`setBusy` covers `data-variant-next`, `data-variant-back` and `data-variant-check`).
  - Switching values clears the result region (output, drawing, verdict), so a shown result always belongs to the case named above it. A variant Run's output is headed "Case 4:"; a variant check shows the existing row text, which already begins "Case 4:".
  - On case 1, "Check these values" and "Back to the example" are `hidden` (full Check covers case 1).
  - **Full Check with a variant selected** first returns to the example (case 1's panel, label and note), then runs every case exactly as today; its rows replace the result region. So the next Run uses case 1.
  - The editor's contents are never touched (design 015 D2).
- **D3 — Run and "Check these values".** For a variant (case `n ≥ 2`), both send the **same fresh `kind: 'case'` request** that Check builds for case `n` (`caseRequest`), so no runner, envelope or schema change is needed.
  - **Run** shows the reply, never judged: the student's stdout; for an expression item, the output of the student's own top-level code (`student_stdout`, such as a retained sample `print(triple(4))`) under **"Your code printed"**, then under the case heading the selected call's own output and `expr → <the student's own value>` (`observation.canonical`); for an item with another `observe:` (such as `i` in *Repair the Last Number*) the same `i was …` text a failed Check row shows; for a turtle item (`observe: turtle_segments()`) the drawing of case `n`; and the redefinition message if the student's code writes a given before reading it (`redefinesMessage`), the misconception a variant exposes.
  - **Check these values** (`data-variant-check`) sends the same request and compares the observation hash with case `n`'s, with the same budget, normalisation and redefinition detector as Check. It shows the existing row text for that case: ✓, or ✗ with what the code printed, returned or drew.
  - Case 1 keeps today's Run (the `kind: 'output'` prelude path) and has no separate "Check these values": full Check covers it.
  - The expected output of a case `n ≥ 2` is never shown, before or after a pass (design 015 D3).
  - **Check** scores exactly as today (every case; the only thing that scores); from a variant it first returns to the example (D2).
- **D4 — Practice only: no progress event, no attempt record, no check events.**
  - A variant Run or check writes **no progress event and no attempt record**, and fires **neither** `py4kids:check-start` nor `py4kids:check`, so the pager's glyph and live region, the TOC and the strip never react to it. So the best score, `touched` ("tried"), the pager, the unit "done" rule, the TOC Try-it score, the concept strip, the mastery map, the answer unlock of an odd exercise and the progress export are unaffected by construction. No schema or importer changes.
  - The only memory of variants is the on-device feedback line "passed 3 of 9 variants" for the current revision, kept in `localStorage` under one key per book (`py4kids-variants:<book>` → `{item_key: {revision, passed: [n, …]}}`, beside the existing `py4kids-scratch:<item key>`). A case number is added only after a completed "Check these values" that passes; a failure, a redefinition, Stop or a timeout stores nothing. Cancellation is checked again after the runner replies and immediately before a pass is stored, so a Stop during the asynchronous hash comparison stores nothing, and the row shows the existing "Case n: stopped" text, not ✓. Cancellation is also checked immediately before the request is dispatched, so a Stop during preparation (the projection or file fetch) never starts Python; Stop is offered from the moment the item is busy. The line's denominator is N − 1, the cases `n ≥ 2`. Every read and write is in `try/catch`; when storage is unavailable or cleared the line simply restarts at 0. It is never exported, imported or read by any scoring code. A revision change discards that item's entry.
- **D5 — No new content, no new leak.**
  - No case, input or expected output is added or changed; revisions, hashes and the check projection are byte-identical.
  - The guarantee is about the variant feature: it ships and shows **no reference output**. An expected value may still appear where it already does, in the statement's worked example (*Medal Ladder*'s `Gold` is the answer to cases 1 and 2 alike) or as the student's own printed value.
  - The leak test has three parts, on an item with no gated answer and asserting that no `answerHref` request is made throughout:
    1. a distinct sentinel planted as a case's reference output never reaches the page or any fetched resource after switching to that case, or after a Run and a failing check of a wrong program (the starter);
    2. a passing check of the reference program shows exactly the permitted text: the row text with ✓, and on Run the program's own stdout and observation, nothing else;
    3. on production content, the fetched check projection is byte-identical to the merge base's (a seeded projection is compared with the same fixture built without the feature); and on an untouched odd exercise that has a real `answerHref`, no answer request is made during variant work.
- **D6 — Books.**
  - Every `site: true` book with case items gets the control: today python-concepts (`cases`) and ACSL (`stdin-cases`). It needs nothing from a book, so there is no book flag.
  - usaco-bronze's `fixtures` items, python-projects and the aio books show nothing new.
  - Notebooks and printed editions are unchanged; variants are site-only, like the cases (design 015 §1a).

## 3. Verification (for the plan implementing this design)

- vitest:
  - the order: 1 → 2 → … → N → 1, and "Back to the example" from any case;
  - the feedback denominator is N − 1;
  - panel text: given-values equals `givenBlock(case.given)` (case 1: the authored block, byte for byte); stdin equals the case's lines exactly, with no abridging; expression shows `setup` and `expr` in full;
  - the variant store: only a passing completed check adds a case number to `py4kids-variants:<book>`; a revision change resets the item; storage that throws leaves the page working; nothing in `progress.ts`, `progress-io.ts`, `mastery-score.ts`, `pager.ts` or `scripts/toc.ts` reads it;
  - from an untouched baseline, any number of variant Runs and checks (pass, fail, redefinition, Stop, timeout) leaves the raw progress events and attempt records, `itemProgress` (best, `touched`), the pager status, the unit state, the TOC score and mastery identical, and the progress export byte-identical with and without code (fixed export time); an export/import round-trip carries no variant history.
- Playwright, on a python-concepts given-values item, an expression item, a turtle item, an ACSL stdin item, and a reading-view Try-it:
  - "Try other values" fetches the projection when needed and shows case `n`'s full inputs; Run of the reference program shows case `n`'s behaviour (stdout, `expr →` value, the drawing);
  - "Check these values" passes the reference program and fails the starter on that case; wrong turtle geometry with identical stdout fails; a hard-coded given shows the redefinition message on Run and on the check, and records nothing;
  - a program that passes only the selected case still scores 1/N on full Check;
  - the best score, the pager status, the strip and the map do not move after variant work, and do move after a full Check; an odd exercise's answer does not unlock after a variant check;
  - "Check these values" and "Back to the example" are hidden on case 1; full Check from case 4 returns to case 1, scores k/N over every case, and the next Run uses case 1's input;
  - Run on an `observe:` item shows the `… was …` text; on an expression exercise that keeps its sample print (*Fix the Call Before Define*), that print appears under "Your code printed", apart from the case's call; Stop during a delayed hash comparison shows "stopped" and leaves the variant store unchanged; Stop during a delayed file fetch starts no run;
  - the buttons are disabled during a delayed projection fetch and during a run; switching after a result clears it; "Back to the example" restores case 1's panel text, Run label and note;
  - no `py4kids:check-start` or `py4kids:check` event fires on variant work, and the pager glyph and live region do not change;
  - files: a test-routed projection gives case `n` a preloaded file that both the variant Run and check read; a Run that also creates an unmounted marker file is followed by a Run and a check that find no marker (a fresh directory each time);
  - the sentinel leak test of D5;
  - axe, light and dark, with a variant shown.
- The existing case, leak, offline, progress-io and solver-parity suites pass unchanged, including `acsl-cases.spec.ts`'s "Run on the sample" and case-1 stdin assertions and the USACO fixtures label.
- No content changes: every book's bundle is byte-identical to the merge base's (aio's wall-clock timing lines and the known python-projects probe flip excepted).

## 4. Rollout

One plan, `variants-001`: the site mechanism (D1–D6) and its tests. It changes no units, projects or checkpoints and no runner code, so it states the tooling-only exemption in its `## Out of scope`; it still runs `scripts/ci-local.sh --all-books`, both gates and the redeploy.

## 5. Non-goals

- **Generated inputs** (a seeded generator per question): the author chose reuse. A later design may add generators where the cases run dry.
- Variants of checkpoint questions, single-check items, short answers or quiz cards.
- Mastery credit for variants, or exporting variant history. Either would need a progress-schema change and its own design.
- Showing any case `n ≥ 2`'s expected output, even after a pass.
- Variants in notebooks or printed editions.

## Design Review

### Round 1 (2d0b6277)

- [codex] gpt-6.2-sol: **REJECT** (3 Must Fix, 3 Should Fix). Folded in v2:
  1. `[FIXED]` The 1.1.0 importer rejects unknown kinds → no progress event at all (D4); variant feedback lives in a non-exported `localStorage` key.
  2. `[FIXED]` `touched` counts every event → no event is written, so nothing changes (D4); vitest from an untouched baseline.
  3. `[FIXED]` Run's `output` path skips `setup`/`expr`/`observe` → a variant Run and check both send Check's fresh `kind: 'case'` request (D3); blocked and stopped attempts record nothing.
  4. `[FIXED]` The leak guarantee is scoped to shipping no reference output, with a planted sentinel tested before and after execution; variant checks never unlock answers (D4, D5).
  5. `[FIXED]` The interaction is specified (full panels, Run label, buttons locked while running, return to case 1) and tested end to end, including a reading-view Try-it and a selected-case-only program scoring 1/N.
  6. `[FIXED]` Checkpoints are out of scope (D1).
- [opus] Opus 5.5: **REJECT** (2 Must Fix, 4 Should Fix, 4 Nit). Folded in v2:
  1. `[FIXED]` The export fallback cannot work → no exported events (as codex 1).
  2. `[FIXED]` Expression Run needs the case path → as codex 3.
  3. `[FIXED]` Other event consumers (pager, TOC, `latest`) → no events (D4); vitest covers the pager and TOC.
  4. `[FIXED]` The redefinition message on a variant Run (D3).
  5. `[FIXED]` Turtle: Run draws case `n`'s figure; a turtle item in Playwright.
  6. `[FIXED]` "Try other values" fetches the projection; the leak test covers the page after the fetch; case 1 restores the authored block.
  7. `[FIXED]` Panel tests compare with `givenBlock`, the stdin lines and `setup`+`expr`, not the row label.
  8. `[FIXED]` The seeded shuffle → plain order 2..N, then 1.
  9. `[FIXED]` No attempt record (D4).
  10. `[FIXED]` No runner change, so no runner tests or precache bump.

### Round 2 (692572c7)

- [codex] gpt-6.2-sol: **REJECT** (1 Must Fix, 3 Should Fix, 1 Nit). Round-1 findings closed except as below. Folded in v3:
  1. `[FIXED]` The new Run label broke `acsl-cases.spec.ts` → case 1 keeps today's label and note exactly; only a variant reads "Run on case n"; the existing assertions are named in §3.
  2. `[FIXED]` Results bound to their case → switching clears the result region, results are headed "Case n:", the lazy fetch is busy-serialised; tests for switching after a result and clicking during a delayed fetch; case 1's expression Run explained.
  3. `[FIXED]` Mounted files tested directly with a test-routed projection carrying a preloaded file; files are mounted, not displayed.
  4. `[FIXED]` A case number is stored only after a passing completed check; raw events, attempts and exports compared across fail, redefinition, Stop and timeout, with an import round-trip.
  5. `[FIXED]` Baseline wording: both books' browser projections are `cases`; Run mounts item-level files; `scripts/toc.ts`; checkpoints excluded by `data-event-kind`.
- [opus] Opus 5.5: **APPROVE WITH NITS** (2 Should Fix, 5 Nit). All ten round-1 findings closed. Folded in v3:
  1. `[FIXED]` The Called-with panel is shown only for `n ≥ 2`.
  2. `[FIXED]` Variant work fires neither check DOM event (D4); a pager glyph and live-region test.
  3. `[FIXED]` `scripts/toc.ts`.
  4. `[FIXED]` Run-label rule (as codex 1).
  5. `[FIXED]` The leak test runs the starter for post-run assertions, a separate reference pass, and no answer fetch.
  6. `[FIXED]` Storage key `py4kids-variants:<book>`.
  7. `[FIXED]` `setBusy` covers the named variant buttons.

### Round 3 (1a203d10)

- [codex] gpt-6.2-sol: **REJECT** (1 Must Fix, 3 Should Fix, 1 Nit). Folded in v4:
  1. `[FIXED]` The leak test was not executable (a wrong program cannot pass) → three parts: sentinel absence after selection and a wrong Run/check, exact permitted text on a reference pass, the projection byte-identical; no answer fetch throughout (D5).
  2. `[FIXED]` Full Check with a variant selected → it returns to the example first, then runs every case as today; tested from case 4 (D2).
  3. `[FIXED]` The file test now also proves a fresh directory with an unmounted marker file.
  4. `[FIXED]` Stop during the asynchronous hash comparison → cancellation rechecked before a pass is stored; tested with a delayed hash (D4).
  5. `[FIXED]` Run shows an `observe:` item's `… was …` text; the redefinition detector is described as a write before a read (D3).
- [opus] Opus 5.5: **APPROVE WITH NITS** (3 Nit). All round-2 findings closed. Folded in v4:
  1. `[FIXED]` "Case n:" heading only on Run output; a check shows the row text once.
  2. `[FIXED]` "Check these values" and "Back to the example" hidden on case 1, with a Playwright assertion.
  3. `[FIXED]` The feedback denominator is N − 1.

### Round 4 (13593006) — CONSENSUS

- [codex] gpt-6.2-sol: **APPROVE WITH NITS** (2 Should Fix, 2 Nit). Every earlier finding closed. Folded in v4.1:
  1. `[FIXED]` Expression Run separates the student's top-level output ("Your code printed") from the selected call's output and value; tested on *Fix the Call Before Define* (D3).
  2. `[FIXED]` Stop during preparation: cancellation checked before dispatch; Stop offered while busy; tested during a delayed file fetch (D4).
  3. `[FIXED]` Leak-test baselines: production projections against the merge base, a seeded projection against the same fixture without the feature; zero answer requests on an odd exercise with a real `answerHref` (D5).
  4. `[FIXED]` Baseline wording: stdin labels capped; which listeners take which event; `entry.ts:676–677`.
- [opus] Opus 5.5: **APPROVE WITH NITS** (2 Nit). Every round-3 finding closed. Folded in v4.1:
  1. `[FIXED]` D3 says Check scores as today and returns to the example first.
  2. `[FIXED]` A variant check stopped after the reply shows "Case n: stopped", not ✓; tested.

**Design gate closed:** [codex] APPROVE WITH NITS, [opus] APPROVE WITH NITS; no `[OPEN]` items.
