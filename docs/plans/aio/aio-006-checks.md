# Plan aio-006 — Scored checks for the AI Olympiad books: the `program` cases, and four pilot units

**Status:** draft v1, for the plan gate.
**Spec:** design 019 v6 D3, D4, D5, D9, D11, D12; the audit tables and rulings of plan aio-004; aio-005 (runner, `run` with `cases`).
**Repositories:** shared `tools/aio/` and book files start in py4aio and are mirrored; the exporter's hash step, the site and the two-runtime check are py4kids only.
**Autopilot** per AGENTS.md.

## Goal

A student solves an aio code problem on the page, presses Check, and sees which parts pass, as a percentage, in every set.
Written parts stay on a checklist. Sets B and C never publish a solution or an answer to the printed problem.
"Try other values" works on every item with at least two input sets.

**What the audit found:** 228 of 249 code items can be scored (217 in `aio-ml` by 1,136 parts, 7 in `aio-dl` by 25); 56 have one fixed input set; 25 stay self-checked.

## Phase A — `tools/aio/case_program.py`, one module for both runtimes

Standard library plus, only when present, numpy and pandas; bundled into the worker by `runner/scripts/build.ts`.

- **Split** a statement into Given and editor by statement (D3); find each input's assignment; **replace** it by syntax tree in the submission and in the reference, tuple targets included. A changed input line is reported, not scored.
- **The reference program:** the solution's code cells without top-level asserts and top-level `np.testing.assert_*` calls.
- **`n1` values** (D4): scalars, arrays, pandas, nested dicts, lists and tuples; the 1e-9 floor, `decimals`, `digits`, `-0.0`, infinities, missing values; the size limits; the `strict` words exactly as `parity_audit.py` defines them.
- **`forbid`:** `for`, `while`, `comprehension`, dotted calls and package names with everything under them; scopes `editor` and `functions`, following a scoped function into the student's own helpers.
  New words the audit needs: `matmul` (`@`), `transpose` (`.T`), `method:<name>` (`.score`, `.sort`), `keyword:<name>=<value>`, and `allow:` (a list of the only calls permitted under a package).
  A ban on one part of an item stays a checklist line.
- **Partial grading** (D3): parts already computed are graded after an error; `...` reads "not set yet", also when a scaffold line such as `lam, Q = ...` cannot unpack; `raises`.

## Phase B — `cases.yaml` and its checks

- One file per unit beside `practice/`, keyed by item id. It holds only what the audit table does not: the substituted input sets or argument sets, rounding (`decimals` or `digits`), `setup`, `unreachable` lines. Forms, parts, flags, bans and checklists are read from `curriculum/parity-audit.yaml`, so nothing is written twice.
- `py4kids-tools aio --book <id> cases-check`, in both repositories' gates:
  - the rules of design 019 D3's table, the rounding-boundary and near-zero rules, the size limits, D11's contamination test;
  - an array under printed inputs has at least eight numbers whose joint values are not enumerable; a predicate's reference value is `True`;
  - **every array-valued answer is also graded as a list,** unless `strict` says otherwise (a correct list once failed in C3-p17);
  - the leak function of `parity_audit.py` over every field;
  - **wrong solutions:** each scored part must reject at least one mutant. Mutants are generated (each named result replaced by zeros, ones, a shifted or a reversed copy, or a wrong type; each function returning its first argument), and an item may add its own;
  - a unit is `complete: true` only when every scored item of the table has its cases.
- **Input sets** follow the conditions in the table's `note`s (seeds that keep a stated gap, one best cutoff, a separated eigenvalue, …), which the author verifies by a `require:` expression, evaluated on the reference. A set that breaks its condition fails.

## Phase C — export and leak boundary (py4kids)

- The hash-only opener (`solution_facts` of aio-005) also returns digests: it runs the reference on each set and hashes each part's `n1` text with the existing `case_hash` framing, in a mode that omits printed output. `random` and `numpy.random` are seeded with the case number, as the runner does.
- The bundle ships, per item, an allow-listed projection: inputs or arguments, `observe`, flags the page needs, rounding, `forbid` in words, checklist, hashes. Schema step, additive.
- **Checklist:** the table's written parts, plus the standard rules line ("I kept to this problem's rules: its allowed and banned tools, and the methods it asks for") unless the statement has no such rule.
- **Revision** covers every grading field and the checklist text; absent fields are omitted (D12).
- Multiple choice in Sets B and C still ships no hash.
- `LeakGuard` scans the new fields. Sentinels in a Set B and a Set C solution, as a value, a statement, a comment and an f-string, reach no bundle, page, projection, log or error.

## Phase D — the site (py4kids)

- An item with cases gets the locked Given panel, the editor, Run, Check, one row per part, and the percentage. The bans are listed beside the editor in words, before any Check.
- Check sends one `run` with `cases` (aio-005), shows each part as it arrives, and handles Stop, a timeout and a failed boot as designed.
- **Done:** design 019 D5. The score is the parts' percentage; passed also needs every checklist line. The pager, strip, map, unit status and progress export read one function.
- "Try other values" steps over input sets; "Check these values" grades every part of the selected set.

## Phase E — two runtimes

`site/scripts/aio-two-runtimes.ts`, run under Node with the pinned Pyodide and wheels: every reference program and set, every part, the same hash as the exporter's; and every list variant.
An item that cannot agree falls back to `self` in the table, with the reason. Results join `browser_runs.json`.

## Phase F — the pilot

F1 (numpy basics), C1 (metrics), C4 (files, pandas, scikit-learn) and F6 (SVD, invariants): 58 scored items.
Cases are written by fresh Opus subagents, one per unit, from the table and statements. Independent solutions (another fresh session, statements only) run through every case; each disagreement is settled before the gate.

## Phase G — verification (named)

- Unit tests for each rule, with a failing fixture; golden vectors for `n1` and for the Python books' unchanged `canonical`.
- `cases-check` for the four units; the two-runtime run; the independent solutions; the mutants.
- Playwright: a correct, a partly correct and a wrong program in each set; a ban; a changed input line; "not set yet"; a mixed item that is passed only with its checklist, and not after unticking or a new revision; Try other values; Stop midway; a Set A solution only after an attempt, a Set B and C one never; offline.
- Latency on the pilot's real programs against D11's targets.
- The Python books' bundles are byte-identical except version and release stamps.
- `ci-local.sh --all-books` in py4aio, then the mirror's gate in py4kids; then deploy and one live check.

## Proposed amendments to design 019

- **D5:** under printed inputs, "an array with at least eight non-integer numbers" becomes "an array of at least eight numbers whose joint values cannot be enumerated (at least 1e9 combinations)". Integer slices of simulated data qualify.
- **D3:** `forbid`'s added words, and `require:` for the conditions on input sets.

## Out of scope

- The other 21 units (aio-008 on), Try-its (aio-007), variants of short answers.
- The errata found by the audit (their own plan): C2 formatting, F1-p11, F2-p20, F3-p18, F7's check cells and others. F1-p11, C4 and F6-p25 are in pilot units, so **the errata plan merges before Phase F**.

## Plan Review

## Content Review

## Post-Execution Report
