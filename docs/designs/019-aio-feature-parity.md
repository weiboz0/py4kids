# Design 019 — Feature parity for the AI Olympiad books

**Status:** draft v1 (2026-12-30), for the 2-way design gate.
**Author direction (2026-12-30):** "auto pilot all parity features update for this book against the sister books from ../py4kids (acsl & python learning books)".
**Builds on:** design 014 D7 (the aio site contract), 015 (cases, Try-its, mastery), 017 (question variants), 018 (short-answer variants), and the author's aio-003b decisions of 2026-12-06.
**Repositories:** the site, runner, exporter and case tools exist only here (py4kids). The books and `tools/aio/` are shared with `weiboz0/py4aio` and are mirrored there (py4aio D-007). This design is kept in both.

## 1. Purpose

A student of `aio-ml` or `aio-dl` should get what a student of *Python, Concept by Concept* or *Contest Python: ACSL* gets:
run code on the page, have work checked and scored, practise each concept where it is taught, retry with other values, and see progress per concept.

| Feature | Sister books | aio books today | Decision |
|---|---|---|---|
| Run lesson and practice code | yes | read-only | D1, D2 |
| Checked, scored exercises | ten or more cases | Set A multiple choice only | D3, D4 |
| Confirmed check tags | yes | `proposed` | D5 |
| Concept taught at a named section | `teaches:` markers | unit-level list | D6 |
| In-class Try-its, one per concept | yes | none | D7 |
| Try other values (017) | every case item | none | D8 |
| Generated short-answer variants (018) | ACSL, rolling out | none | D9 |
| Concept progress and unit status | yes | bars with no scored evidence | follows from D4, D6, D7 |

### Measured (2026-12-30, on the books at py4aio `e3d2295`)

- `aio-ml`: 19 units, 149 concepts, 69 lesson parts, 437 practice items. `aio-dl`: 6 units, 37 concepts, 37 parts, 148 items.
- 418 of the 585 practice solutions import neither torch, torchvision, gensim nor seaborn.
- **409 of those 418 run unmodified, asserts included, under Pyodide 0.27.8** (numpy 2.0.2, pandas 2.2.3, scipy 1.14.1, scikit-learn 1.6.1, matplotlib 3.8.4), at most 2.4 s each.
  Six failures read their own source with `inspect`, which the probe's `exec` did not support.
  Three are wasm32's 32-bit `intp` ("Cannot cast int64 to int32").
- The 19 wheels total 44.7 MB; the largest (scipy) is 13.5 MB, under the 25 MiB per-file limit.

## 2. Decisions

- **D1 — Packages in the runner.**
  - The build fetches the Pyodide 0.27.8 wheels of numpy, pandas, scipy, scikit-learn, matplotlib and their dependencies from the official jsDelivr distribution,
    verifies each against the sha256 in the npm-pinned `pyodide-lock.json`, caches them under `build/`, and serves them from the runner origin (author, 2026-12-06). They are never committed.
  - **Per-run packages.** A `run` request may carry `packages`, a list from that closed set. The worker boots with exactly those, loaded before `seal()`. A page that asks for none boots as today, so the Python books download nothing new.
    A session's worker boots with the package set of its page, so lesson cells share one namespace.
  - Offline: the wheels join the offline set of the aio books only.
  - matplotlib uses the Agg backend. Figures left open at the end of a run are returned as PNG images (count- and size-capped) and shown under the output.
- **D2 — What is runnable.**
  - A block or item is `runnable: true` when neither it nor any earlier code of its notebook imports a package outside D1's set, reads a file that is not shipped, or launches a process.
    The rule is computed, never hand-set.
  - seaborn, gensim, torch and torchvision code stays read-only with its stored output (author, 2026-12-06: seaborn stays read-only).
  - **Honesty about aio-dl.** Its subject is PyTorch, which no browser Python provides, so most of its code stays read-only. Parity there means checked concepts, Try-its and variants through numpy and short answers, not running torch.
  - Tracked data files a runnable notebook reads are shipped and mounted. Hidden and local-only files never are; the leak guard refuses them.
- **D3 — Checks are cases with hashed answers.**
  - Code practice becomes case items through a per-unit `cases.yaml` beside `practice/`, keyed by practice id, with design 015 D3's **expression** and **given-values** forms, `observe:`, and its CI rules.
    The client receives inputs and hashes, never an expected value, an assert or a solution. So Sets B and C can be checked while their answers stay unpublished (design 014 D7).
  - **The aio answer rule is unchanged:** only Set A shows a written solution, after an attempt.
  - **Ten or more cases**, distinct, for every case item, as in the sister books.
    - A function task gets ten calls.
    - A task on given data varies the given data. The authored statement and its case 1 do not change.
    - A multi-part task observes one part per case, so its percentage says which parts pass.
  - **Values.** `case_norm.canonical` gains numpy arrays and scalars and pandas objects, as (kind, shape, dtype class, values).
    The dtype class is `bool`, `int`, `float`, `complex` or `str`, never a bit width, so wasm32's `int32` equals the exporter's `int64`.
    Python values keep today's text exactly, so no existing hash changes.
  - **Tolerance.** An entry may declare `digits: n` (3 to 9 significant digits, default 9) for float results.
    Hashing cannot compare within a tolerance, so CI fails a case whose reference value lies near a rounding boundary at that precision (within 1% of a unit in the last kept place), and authors pick another input.
  - **Two runtimes must agree.** The exporter runs newer packages than the browser does. A CI step runs every aio reference solution through every case under the same Pyodide and wheels, and requires the same hash. An item that cannot agree is not a case item.
  - Banned constructs in a statement ("no loops") are checked by an entry's `forbid:` list of closed AST names (`for`, `while`, `comprehension`, named calls), reported in words.
- **D4 — Which items are checked how.**
  - Code items that D2 makes runnable: cases (D3).
  - Multiple choice in every set: `check-answer` on the letter, by hash. Sets B and C show right or wrong and never the solution text.
  - Proofs, open scenarios, and code bound to torch, gensim or seaborn: `check-self` on the statement's own requirements, as today. An item may instead take cases on a part that is pure numpy.
  - Mock tests stay read-and-attempt, uncheckable on the page, as checkpoints of an exam should be; design 014 D7's rule that no answer field ships is unchanged.
- **D5 — Confirmed tags.** Each item's check kind is reviewed once at its unit's rollout, and `site.yaml` becomes `classification: confirmed` when a book is complete (design 014's aio-004 and aio-005).
- **D6 — Teaching markers.**
  - Every `concepts_taught` id is marked once, by `teaches:` metadata on the opening cell of the section that teaches it, in the overview or a lesson part.
  - `teaching_markers` becomes legal on an aio book, with aio readers: `concepts_taught` for `introduces`, and `lesson.ipynb` then `lessons/NN-*.ipynb` as the one ordered lesson.
  - The concept strip links to that section.
- **D7 — Try-its.** At least one per taught concept (186), after its marker and before the next, as design 015 D4.
  - A concept practised in portable code gets a ten-case program Try-it.
  - A theory concept, or one whose code needs torch, gensim or seaborn, gets a short-answer Try-it (ACSL's rule: match the concept), a small computation or shape question whose answer a verify cell computes.
  - Solutions go in `lesson-solutions.ipynb`. Answers show as in the sister books.
  - Editions print each Try-it boxed in the Student Edition, with its solution in the Teacher's Edition.
  - `try_its_complete` becomes legal on an aio book, enforced when its last unit lands.
- **D8 — Try other values.** Design 017 needs nothing from a book: every D3 and D7 case item gets it. `MIN` and `MAX` cases are unchanged.
- **D9 — Short-answer variants.** Design 018's `variants.yaml` and generators, for D7's numeric short-answer Try-its, ten variants each. Multiple-choice items are excluded: a changed value changes which options are true.
  `answer_variants` becomes legal on an aio book.
- **D10 — No regression for other books.** Every existing item's revision and hash in the four Python books is byte-identical. The schema step is additive where it can be; `packages`, `images` in a run reply, `digits` and `forbid` are optional.
- **D11 — Content rules.** Every new statement and solution follows the aio laws: prereq closure at the point of use, original work, seeded data, the overlap scan with `--require-corpus`.
  Statements and solutions are written by separate fresh Opus sessions, and the gate solves blind.

## 3. Rollout

| Plan | Scope | Done when |
|---|---|---|
| **aio-003b** Runner | D1, D2: packages, images, runnable classification, data files, the deferred aio-003 follow-ups | a numpy block and a plot run offline; a torch block stays read-only; Python books' downloads are unchanged |
| **aio-004** Checks | D3, D4 mechanism and the two-runtime check; pilot on `aio-ml` units 01 (F1) and 06 (C1) | pilot items score by case in the browser; an injected wrong hash fails |
| **aio-005** Teaching and Try-its | D6, D7 mechanism; the same two pilot units, and `aio-dl` B2-019 | every pilot concept has its marker and Try-it |
| **aio-006 …** Roll-out | cases, markers and Try-its together, a few units per plan, `aio-ml` then `aio-dl` | each unit `complete: true` |
| **aio-0NN** Variants | D9, per unit group | numeric short answers have ten variants |
| **last** | D5: `confirmed`; `try_its_complete: true` on both books | the parity table in §1 holds |

Each plan is mirrored to py4aio, passes both gates and `ci-local.sh --all-books` there, and is deployed.

## 4. Verification

- **Runner:** unit tests for the package list and images; Playwright runs of a numpy cell, a pandas cell, a plot and an sklearn fit, online and offline; a request to a package outside the set is refused; the network stays sealed after packages load.
- **Cases:** design 015's eight rules on every entry; the two-runtime agreement; the rounding-boundary rule; the leak guard over every new field.
- **Regression:** the four Python books' bundles are byte-identical to the merge base except the schema version and release stamps.
- **Books:** the full aio gate, including both overlap scans.

## 5. Non-goals

- PyTorch, gensim or seaborn in the browser. A server-side runner.
- Marks or accounts. Checking proofs automatically.
- Checked or varied mock tests.
- Rewriting existing lessons or practice statements, beyond markers and Try-its.

## 6. Risks

- **Version skew** (numpy 2.0 in the browser, 2.5 in the exporter): caught per case by the two-runtime check.
- **Boot time and size** (44.7 MB): packages load only on pages that need them, and are cached after the first use.
- **Volume** (about 330 case items and 186 Try-its): pilots first, then a few units per plan; no unit is marked complete early.

## Design Review
