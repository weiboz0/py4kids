# Design 017 — Question variants: re-try an exercise on another of its test cases

**Status:** DRAFT v1 (2026-12-14), for the 2-way design gate.
**First book:** `python-concepts`; the mechanism is generic over case items, so it reaches ACSL with no content work (D6).

## 1. Purpose and agreed understanding

On 2026-12-08 the author asked for **variants** of a question: the same task with changed inputs, so a student can practise it again.
acsl-cases-001 recorded the request as out of scope ("a separate design, 016, if wanted"); 016 later went to the repo split, so this is design 017.

The author's answer (2026-12-14), asked where variant inputs come from (reuse the authored test cases, or a seeded generator per question):

> "Reuse is enough"

So a variant is **one of the item's existing test cases** (design 015 D1–D3), presented on its own. Nothing is newly authored, and no generator is written.
Two further questions were put with recommended defaults and not answered; this design takes the defaults, recorded so reviewers can test them:
- **Books:** python-concepts first. Because the mechanism needs only an item's cases, ACSL's case items get it at the same time (D6).
- **Credit:** variants are **practice only**: a variant attempt never changes an item's best score, a unit's "done", or the mastery map (D4).

What exists today (measured on `main` at `e2ad64a9`; site paths under `site/src`):
- Every case item (`cases` in python-concepts, `stdin-cases` in ACSL; exercises, checkpoint questions and program Try-its) ships **every case's inputs** to the browser in its check projection (`lib/checks.ts:161–183`, `clientCase`: `n`, `hash`, `given` / `setup`+`expr` / `stdin`, `files`, `observe`), and expected outputs **only as salted hashes**.
- **Run** uses case 1 only: the server-rendered Given panel text (`components/PracticeItem.astro:69–72`, `lib/entry.ts:654–677`), or case 1's stdin lines (`scripts/practice.ts:539–544`); an expression item's Run has no prelude.
- **Check** runs every case and shows one row per case with that case's **inputs**, ✓/✗ and, on a fail, what the student's code printed (`lib/check-model.ts:328–391`). Expected output is never shown, except case 1's, which the statement already shows as the worked sample.
- A Check is recorded as a progress event with `detail.cases: [{n, pass}]` (`lib/progress.ts:564`). A case item's best is passes/N over current-revision events; an event whose case count is not N is "stopped" and never scored (`lib/mastery-score.ts:138–147`).

So reusing cases discloses nothing new: a variant shows inputs the Check rows already show, and judges against a hash the client already holds.
What is missing is a way to **work one case as a question**: see its values in the Given panel, Run on them, reason about the output, and check that one case, the way the student works case 1 today.

## 2. Decisions

- **D1 — What a variant is.** A variant of a case item is one of its cases `n ≥ 2`, presented as that item's question with case `n`'s inputs in place of case 1's. The statement, starter, editor and task are unchanged.
  - Available on every item with `kind: cases` or `stdin-cases` in its check projection: exercises, checkpoint questions and program Try-its, on the practice page and in the reading-view Try-it panel.
  - Not available on single-check items (`asserts`, `expected-output`, `answer`, `predict`, `self-check`) or quiz cards: they have no other inputs to reuse (§5).
- **D2 — The control.** Below the editor's buttons, a case item shows **"Try other values"**.
  - It switches the item to the next variant in a fixed per-item order: cases 2..N shuffled by a seed derived from the item key (stable across visits and devices, so a teacher can say "everyone on variant 3"). After the last it wraps to case 1, the original.
  - A visible label names the current values: **"Values: case 4 of 10"**, with **"Back to the example"** to return to case 1.
  - What changes on screen:
    - **given-values:** the locked Given panel shows case `n`'s `given` block (the same formatter, `check-model.ts:279`);
    - **stdin:** a locked **Input** panel shows case `n`'s lines (case 1's are the statement's sample input, already shown there);
    - **expression:** a locked **Called with** panel shows case `n`'s `setup` and `expr`, which Run now evaluates after the student's code and prints as `expr → value`;
    - `files:` for that case are written into the run directory, as Check does.
  - The editor's contents are never touched (design 015 D2: the student's code is never edited).
- **D3 — Run and "Check these values".**
  - **Run** runs the student's code on the current variant's inputs (the same case request Check builds with `caseRequest`), showing output as today.
  - **Check these values** judges only the current case, with the same worker, budget, normalisation and redefinition detector as Check: ✓ or ✗ and, on ✗, what the student's code printed (the existing row text for that case).
  - The expected output of a case `n ≥ 2` is **never shown**, as in Check (design 015 D3). A variant is a question, not a worked answer.
  - The full **Check** button is unchanged: it still runs every case and is the only way to score.
- **D4 — Practice only.**
  - A variant check is recorded as its own event kind, **`variant`**, with `key`, `revision`, `case: n` and `pass`. It never enters `detail.cases`, so it can never be read as a stopped or partial Check.
  - `itemProgress`, the unit "done" rule, the concept strip and the mastery map **ignore** `variant` events. A pass on every variant does not raise the best score; a full Check does.
  - The progress export and import carry `variant` events (schema `py4kids/progress-event/1.2.0`). The plan measures how the current importer treats an unknown event kind; if it would reject a file, `variant` events are exported where an older importer skips them, so a newer export always imports into an older site.
  - On the practice page, each item's variant label shows which variants the student has passed on this revision ("passed 3 of 9 variants"). This is local, on-device feedback only.
- **D5 — No new content, no new leak.**
  - No case, input or expected output is added or changed; revisions, hashes and the check projection are unchanged (the projection already carries every input).
  - The leak tests extend to the variant UI: before any attempt, the page holds no expected output for any case `n ≥ 2`, in the DOM or in any fetched resource.
- **D6 — Books.**
  - Every `site: true` book whose items have cases gets the control: today python-concepts (`cases`) and ACSL (`stdin-cases`). It is a site feature, not a book flag, because it needs nothing from the book.
  - usaco-bronze's `fixtures` items and python-projects (no cases) show nothing new.
  - The notebooks and the printed editions are unchanged: variants are site-only, like the cases themselves (design 015 §1a).

## 3. Verification (for the plan implementing this design)

- vitest:
  - the variant order: deterministic per key, a permutation of 2..N, wrapping to 1;
  - the Given / Input / Called-with text for a case equals the Check row's label for it;
  - `itemProgress`, the done rule and mastery are unchanged by any number of `variant` events (pass or fail), including on a different revision;
  - the export/import round-trip keeps `variant` events, and a 1.1.0 reader skips them.
- Playwright, on a python-concepts given-values item, an expression item and an ACSL stdin item:
  - "Try other values" changes the panel to case `n`'s inputs and Run prints the reference solution's output for case `n` (the reference program pasted);
  - "Check these values" passes the reference program and fails the starter on that case;
  - the best score, the strip and the map do not move after variant checks, and do move after a full Check;
  - no expected output of a case `n ≥ 2` is in the page or its fetched resources before an attempt;
  - a reading-view Try-it panel offers variants;
  - axe, light and dark, with a variant shown.
- The existing case, leak, offline and solver-parity suites pass unchanged.
- No content changes: every book's bundle is byte-identical to the merge base's (aio's wall-clock timing lines and the known python-projects probe flip excepted).

## 4. Rollout

One plan, `variants-001`: the site mechanism (D1–D6) and its tests. It is tooling-only (no units, projects or checkpoints change), so it states that exemption in its `## Out of scope`; it still runs `scripts/ci-local.sh --all-books`, both gates and the redeploy.

## 5. Non-goals

- **Generated inputs** (a seeded generator per question): the author chose reuse. A later design may add generators where ten cases run dry.
- Variants of single-check items, short answers or quiz cards: they have no reusable inputs. A later design could give a short answer several authored versions.
- Mastery credit for variants (D4). If the author later wants it, a variant pass could count like a case of a Check; that is a scoring change for its own design.
- Showing any case `n ≥ 2`'s expected output, even after a pass.
- Variants in notebooks or printed editions.

## Design Review
