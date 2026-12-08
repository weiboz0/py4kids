# Plan cases-001 — Ten test cases per exercise: the mechanism, and the unit-3 pilot

**v2.1** (2026-12-06) folds the round-2 nits. **Plan gate CLOSED (consensus, round 2).**
**v2** folded plan-review round 1 ([codex] REJECT: 7 MUST, 1 NIT; [opus] REJECT: 8 MUST, 4 NIT).
**v1** was the first draft.

**Design:** `docs/designs/015-test-cases-and-try-its.md` (APPROVED v7.2; Phase G amends D6 to v7.3). This plan is its §4 row **cases-001**:
- D1–D3 tooling (given-values, expression, stdin, `observe:`);
- schema 2.2.0 and all its readers; progress-event 1.1.0;
- the Given panel, the multi-case Check and its percentage, isolation, the redefinition detector;
- D5's formula with exercise scores, revisions and the done rule;
- **pilot:** unit 3's `cases.yaml` and its rewrites, plus one unit-05 no-input rewrite.

**Precondition:** site-ux-001 merged (schema 2.1.0, `entry.concepts`, the strip, map and TOC).
**Autopilot** per AGENTS.md and design 015 §1a.

## Goal

On *Medal Ladder* (unit 3, Exercise 5), a student sees `score = 95` in a locked **Given** panel and writes only the ladder.
- **Check** runs their code on 10 cases and shows `7/10` with one row per case.
- `print("Gold")` scores 10%.
- The unit-3 strip, the book map, the TOC and the practice list show current-revision scores. A pass recorded before cases existed is shown as "earlier version" and is not counted.
- Every other unit keeps its single check until its `cases.yaml` lands in cases-002…. Under design 015 D5 (approved), every pass recorded before revisions existed shows "passed an earlier version" in every unit, and no longer counts toward mastery or done (see the report).

## Global constraints

- **No expected output is written by hand.** Every case's expected result comes from running the reference solution, under D3's transformation, in the exporter.
- **One case module, two runtimes.** `runner/py/case_norm.py` (named so it cannot shadow `tools/cases.py`) is used by the exporter (CPython, loaded with `importlib` under a unique module name) and by the runner (Pyodide). It does:
  - the given replacement, the `input` override and the turtle binding;
  - the canonical form of values;
  - the redefinition detector.
- **Observation encoding** (one rule for the exporter and the browser):
  - the program's stdout is normalised with the item's `answer_format`, by the existing normalisers (`tools/export/normalise.py` and `site/src/lib/normalise.ts`);
  - the observation is **length-framed**, `"o1\n" + len(stdout) + "\n" + stdout + "\n" + ("1\n" + canonical if observed else "0")`. It is unambiguous whatever stdout contains, and an observed `None` differs from no observation;
  - it is hashed by a new `case_hash(key, n, framed) = "sha256:" + sha256("py4kids-case-v1\n{key}\n{n}\n{framed}")`, in Python (`normalise.py`) and TS (`normalise.ts`). This avoids a second normalisation pass, so the item's casefold and aliases apply to stdout only, never to the canonical part;
  - stdin and expression entries use the same rule. An expression entry's stdout is the output of `setup` and `expr` only;
  - `hash_vectors.json` gains `case_hash` parity vectors: multi-line stdout, trailing blank lines, an observed `None`, a stdout containing the framing characters, and a collision pair (an unobserved stdout that spells an observed frame).
- **No hidden expected text reaches the client** (D3). The client check projection (`site/src/lib/checks.ts`, the `practice/check/<anchor>.json` files) of a converted item carries the `cases` kind only: its inputs and hashes. The item's reference asserts or sample hash are never projected. A dist test rejects any other key.
- **Bundles are unchanged apart from the version string** for books and units without `cases.yaml` (site-ux-001's C.5 method).
- Local-only progress, strict CSP, axe clean and phone width.

## Phases

### Phase A — the case module and the case format (Opus subagent)

1. **`runner/py/case_norm.py`** (new, stdlib only) provides:
   - `split_given(source, names)`: line-based, tolerating an unparsable debug starter; returns `(block, body)`, and the values must be literals;
   - `replace_given(source, names, values)`: the declared names are the first assignments of the solution's leading run, in the starter's order; accumulators after them stay;
   - `strip_top_level_asserts(source)` (exact `ast` line spans);
   - `definitions_only(source)`;
   - `canonical(value)`:
     - `repr`;
     - floats rounded to 9 significant digits, recursively;
     - dict and set entries sorted by the canonical form of their keys;
     - a default-`repr` object raises `CaseError`;
   - `input_override(lines)` (no prompt written);
   - `turtle_binding()`, plus `fake_turtle.reset()` before each case;
   - `case_seed(n)` and the `CASE_PRELUDE`;
   - `redefines(student_source, names)` (`n = n // 10` counts as a read);
   - `globals_read(expr)`.
2. **The `cases.yaml` format** (per unit), keyed by exercise number:
   ```yaml
   complete: true            # false only during a pilot (unit 5 in this plan)
   exercises:
     5: {given: [score], cases: [{score: 95}, {score: 85}, ...]}          # exactly 10; case 1 = the worked sample
     12: {cases: [{setup: "pts = [(1, 2), (0, 1)]", expr: "closest_point(pts, (0, 0)) is pts[1]"}, ...]}
     30: {stdin: true, cases: [["Sam"], ...], observe: "count", files: {"scores.txt": "3\n5\n"}}
     9: {given: [n], cases: [...], unreachable: [{line: "else:", reason: "..."}]}
   try-its: {}               # reserved for tryit-001
   ```
   `tools/cases.py` (new) loads and validates it: one form per entry, 10 cases, distinct cases, the keys allowed per form, `complete` a boolean.
3. **Tests:** `tests/test_case_norm.py`, covering every function, including:
   - the 5 unparsable debug starters;
   - all 21 unit-3 solutions through `replace_given` and `strip_top_level_asserts` (measured: one code cell each, top-level asserts only);
   - mixed-type keys;
   - default `repr`;
   - an observed `None` compared with no observation.

### Phase B — the exporter, the CI rules and schema 2.2.0 (Opus subagent, after A)

1. **`tools/export/answers.py` `case_runs(item, entry)`** builds each case's program under D3:
   - **given-values:** the givens replaced, and every top-level assert stripped;
   - **expression:** `definitions_only(solution)`, then `setup`, then `expr`;
   - **stdin:** asserts stripped, and `input` overridden.

   **Turtle solutions** come from `assets/solutions_exN*.py`, through the existing turtle path (`tools/turtle_figure`).
   **Isolation:**
   - each case runs in a fresh temp directory holding **only `item.files` plus the case's `files:`**, as the browser session does;
   - with `CASE_PRELUDE` and the turtle binding;
   - under `RUN_TIMEOUT_S`, twice (seeds 0 and 1), and the two must match.

   The observation is hashed by the encoding rule.
2. **`tools/export/items.py` `export_item`** writes:
   - **`given: {names, block, body}`;**
   - **`cases: [{n, given? | setup+expr? | stdin?, files?, observe?, hash}]`;**
   - its `check` unchanged, as the export-time guard: the verbatim solution's sample assert or sample hash keeps verifying case 1.

   That `check` is bundle data. The client projection of a converted item is the `cases` kind (Global constraints).
3. **`cases-check`** (`tools/cases.py`, registered in `tools/checks.py`) runs in ci-local step 4 for books with the new `test_cases` flag. The flag is set on python-concepts, and wired like site-ux-001's `teaching_markers`: the `books.yaml` header, the ci-local flag tuple and the aio-forbidden list, `tests/test_books.py`, `tests/test_tools.py`.
   - **Completeness:** in a unit whose `cases.yaml` has `complete: true`, every case-able exercise (any check but `check-predict`/`check-self`) has an entry. With `complete: false`, only the listed entries are checked. Unit 5 is the only `complete: false` unit, and cases-002 flips it. A test covers both modes, and a missing entry in a complete unit fails.
   - **The rules** (design 015 D3):
     1. exactly 10 distinct cases;
     2. the transformed solution runs clean on all 10;
     3. every declared given is read in the task region;
     4. the 10 results are not all identical;
     5. coverage: `sys.settrace` over the measured region, against the executable lines from `co_lines`, with `unreachable:` lines excused;
     6. the declared givens are the first assignments of the solution's leading run;
     7. the reference task region passes `redefines`;
     8. an expression entry's `setup` rebinds every global its `expr` reads.
4. **`tools/export/check.py`:**
   - the findings cache key adds `runner/py/` (including `case_norm.py` and `fake_turtle.py`), with `CACHE_VERSION` bumped;
   - a cache regression proves that a change to `case_norm.py` invalidates the cache.
5. **`tools/export/answer_model.py`:**
   - re-derives every case's observation and FAILs on a hash mismatch;
   - checks the typed case projection (no expected text, only the allowed keys);
   - adds the provenance-scoped leak check: a case-k (k ≥ 2) expected text in the item's shipped fields fails unless it also appears in the item's own statement or starter;
   - **mutations:** a wrong hash; an extra `expected` key; a leaked case-3 answer in a hint; *Medal Ladder*'s statement naming every medal, which must pass.
6. **Schema 2.2.0:** optional, typed `given` and `cases` item fields; `$id`, the consts and `SCHEMA_VERSION`. Readers and fixtures are updated as in site-ux-001 C.4, and D6's readers are audited.
7. **Tests:**
   - *Medal Ladder* on four medals, with the exact texts;
   - *Garden Border* calls, plus an expression solution that also prints its sample calls (its own output is not hashed);
   - a class-method expression, an identity predicate and a global-state expression;
   - a unit-12 file write then read, a stdin case, an `observe:` case, a turtle case;
   - a timed-out case followed by a passing one;
   - each CI rule failing on its fixture.

### Phase C — the runner, the Check and the Given panel (Opus subagent, after A; parallel with B)

1. **Envelope v3:**
   - `runner/src/envelope.ts` sets `ENVELOPE_VERSION = 3` and `ACCEPTED_VERSIONS = [2, 3]`.
   - `RunRequest.case?: {given_names?, given_block?, stdin_lines?, setup?, expr?, observe?, files?}`.
   - `ResultReply` gains `observation?: {stdout, observed, canonical?}`, `student_stdout?` and `redefines?`.
   - `isCheck`, `parseRequest` and `parseReply` accept exactly these keys.
   - `runner/schema/request.schema.json` and `reply.schema.json` are updated, along with the Ajv parity tests in `runner/test/envelope.test.ts`.
   - **`runner/src/main.ts`:**
     - the worker job (around line 194) carries the case fields and returns the observation;
     - the version handling (around line 308) is fixed so that a v2 request (which has a `v` field) and a v3 request are both recognised;
     - an end-to-end v2 and v3 request-reply test.
   - **`runner/src/worker.ts`:** writes `case_norm.py` into Pyodide's file system beside `harness.py` and `fake_turtle.py`, before the `LIB` path is removed. `harness.py` imports it at module level.
   - Each case is its own request with `budget_ms = DEFAULT_BUDGET_MS` (5000). It carries `check: {kind: 'case'}`, so `main.ts` routes it to `runCheck` (an isolated worker, around line 349).
   - **A Given-panel Run** sends `case: {given_block}` with `check: null`, and keeps Run semantics. The harness applies the block as a prelude on that path too.
   - **Version handling, everywhere `v === 2` is hard-coded:** `versionKeys`, the offline request and reply parsers, `Versioned { v?: 2 | 3 }`, and the site's accepted version. Dropping v1 from `ACCEPTED_VERSIONS` is intended (the N−1 policy). A v2 reply never carries the v3-only fields. A v3 site's `precache` is tested.
2. **`runner/py/harness.py`** handles a case request:
   1. it writes `item.files` and the case's `files:` into the fresh session directory;
   2. it applies `fake_turtle.reset()` and the prelude: the case seed, then the given block or the `input` override, then the turtle binding;
   3. it returns `redefines` before running, when `given_names` is set and a name is redefined;
   4. it runs the student's code;
   5. for an expression case, it runs `setup` and `expr` with stdout captured apart from the student's;
   6. it returns the raw observation (stdout, `observed` and `canonical`).

   The client normalises and hashes it (Global constraints).
3. **`site/src/scripts/practice.ts`:**
   - `checkCases` makes one fresh-session request per case, and a case passes when its composed hash equals `case.hash` and the status is ok;
   - an error or timeout fails that case only;
   - `redefines` gives the D2 message, and no event is recorded;
   - **rows:** "Case n: score = 72 — ✓", or "✗ — your code printed: …" ("returned: …" for an expression case); the student's top-level output goes under "Your own output";
   - the verdict shows `passed/10` as a percentage;
   - **Stop:** a stopped Check records an event with fewer than 10 case results. Such an event is never scored, and the event schema is not changed for it.
4. **Given panel:**
   - `PracticeItem.astro` and `site/src/lib/entry.ts` render a locked, labelled "Given" `<pre tabindex="0">` above the editor, and the editor holds `given.body`;
   - Run sends `given.block` as the case prelude (case 1's values), so traceback line numbers match the editor;
   - the "How this is checked" line says "10 cases";
   - `site/src/lib/check-model.ts` gains the `CasesCheck` variant, and `checks.ts` gives it precedence over the item's single check.
5. **Tests:**
   - the envelope v3 validators and schemas;
   - the harness case path, under pytest on the CPython twin;
   - vitest for rows, percentage, redefinition, Stop, and the projection's keys.

### Phase D — progress: revisions, scores, status and mastery (Opus subagent, after C)

1. **Revisions** (`site/src/lib/revision.ts`): `sha256("py4kids/check-rev/1\n" + canonical JSON)` of the item's own check data. Absent or empty top-level fields are omitted, and an authored `answer_format` keeps its explicit fields exactly as written.
   - It is computed at build time into every item's client projection and into `mastery.json`.
   - **Every attempt producer records it:**
     - the multi-case Check and the single Check (`practice.ts`);
     - typed answers (`onAnswer`);
     - checklist completion (`progress.ts` `recordChecklist`, `progress-page.ts`).
2. **Progress events 1.1.0:**
   - `progress-event.schema.json` adds an optional `revision`;
   - `progress.ts` `EventDetail` and `validateEvent` accept 1.0.0 and 1.1.0 events in the store;
   - `progress-export.schema.json` → 1.1.0, whose events may be either version, and `progress-io.ts` accepts 1.0.0 and 1.1.0 exports;
   - a **mixed-version round trip** (legacy and new events exported, then re-imported, with both histories kept) is tested.
3. **Scores:**
   - `bestScore(item, revision)`:
     - **case item:** the maximum, over that item's events with that revision and exactly 10 case results, of `passes / 10`;
     - **single-check item** (asserts, fixtures, answer, expected output): 1 if any event with that revision has `result === 'pass'`, else 0. A partial assert or fixtures pass never counts as full, and the score never exceeds 1.
   - a `check-self` marked done scores 1;
   - revisionless events are history only.
4. **Status:**
   - `site/src/lib/pager.ts` `stepStatus`, `site/src/scripts/practice-pager.ts` and the TOC glyphs use the current-revision best;
   - the states are: passed (100%), a percentage (partial), tried, "earlier version" (only revisionless or old-revision passes), and none;
   - tests cover new single-check passes beside legacy events.
5. **`site/src/lib/mastery-score.ts`:** D5's formula with items (weight `1/k`, best current-revision score, unattempted counting 0).
   - The unit-scoped strip and the book-wide map include items.
   - `mastery.json` gains each item's concepts and revision.
6. **Unit status:** **done** when every core exercise's current-revision best is ≥ 0.8; **in progress** once anything is attempted.
7. **Tests:**
   - revision stability across a 2.1.0 → 2.2.0 rebuild, including an item with an authored `answer_format`;
   - bests, Stop, legacy, the formula and the done rule;
   - a **full-unit mastery regression:** every unit-3 item at 100% and every unit-3 card known gives full bars under unit 3's title.

### Phase E — the pilot content (Opus: case sets and statements in one session; solutions in a separate fresh session)

1. **Unit 3: all 21 exercises are case-able** (all `check-expected-output`; 16 core and 5 challenges). `complete: true`. The rewrites, listed before writing (D1):
   - **Ex 4 *Weekend Label***: its 7 day names gain `is_holiday` (bool). It prints `Day off` when the day is a weekend day **or** a holiday, and the weekday label otherwise, giving 14 distinct inputs.
   - **Ex 6 *Repair the Exact-Score Check*** (debug): the broken program's `score` becomes the declared given. The statement gains an `else` that prints `Not exact`, so every case produces observable output.
   - **Ex 12 *Rock-Paper-Scissors Judge***: the 9 move pairs gain `player1_name` and `player2_name` (str). The output is `<name> wins` naming the winner, or `Tie`, using the `f-string` concept the unit already practises.
   - **Ex 15 *Traffic Light Art***: the 3 states gain `seconds_left` (int).
     - The picture stays one triple-quoted string, printed as before.
     - **After the picture**, a status line follows: a yellow light prints `Slow down` when `seconds_left > 2` and `Stop` otherwise; red prints `Stop`; green prints `Go`.
   - **Ex 19 *Closed Sign***: `is_open` (bool) gains `hour` (int, 0–23).
     - The required form keeps `if not is_open:` (printing `Closed`), then `elif 9 <= hour < 17:` (`Open`), then `else:` (`Closed`).
     - So the challenge still assesses `not`, and gives 48 distinct inputs.

   Each rewrite keeps its number, title, task and concept closure, and its worked sample becomes case 1. If the case-set author finds another exercise whose givens admit fewer than 10 distinct cases, autopilot stops the content phase, and the plan is amended through the gate before writing it.
2. **Unit 5, Exercise 2 *Stop-Bound Inspector*** (a no-input exercise): it gains the givens `start` and `end`, replacing the statement's literal `range(3, 9)`. **`end` is inclusive**, so the student must write `range(start, end + 1)`: the stop-bound lesson the exercise exists for. Its `cases.yaml` has `complete: false` and only this entry.
3. **Process:**
   - the case-set and statement author writes `python-concepts/units/unit-03-decisions/cases.yaml`, `unit-05-for-and-range/cases.yaml`, and the rewritten statements and starters;
   - a separate fresh Opus session writes the rewritten solutions without reading the statements' outlines;
   - `cases-check`, the notebook checks and site-check pass;
   - the editions are rebuilt for units 3 and 5.

### Phase G — design 015 v7.3 (inline; reviewed in this plan's gates)

D6 is amended: per-revision bests are derived from revisioned events. D5's sentence "Best scores are stored per revision" becomes "derived per revision". §3's IndexedDB-upgrade test becomes "the store is unchanged, at version 2". Events already hold every case result, and are indexed by `item_key`. So the IndexedDB schema keeps version 2 with no new store, and no record is lost. D5's revision text names every attempt producer, and the non-stopped rule.

### Phase F — verification (named)

1. **Tooling:**
   - the Phase A and B tests;
   - `cases-check`, `teaching-check`, the notebook checks and site-check on python-concepts;
   - the bundle comparison, which changes only the version string, unit 3's and unit-5 Exercise 2's `given`/`cases`, and the rewritten exercises' text.
2. **Site vitest:** case rows, percentage, redefinition, Stop, revisions, bests, status, the formula, the done rule, projection keys.
3. **e2e:**
   - *Medal Ladder*:
     - the Given panel is locked, and the editor holds only the body;
     - a correct solution scores 10/10, and `print("Gold")` scores 1/10;
     - re-assigning `score` is reported, not scored;
     - a timed-out case leaves the other nine scored;
     - Stop records no score;
   - after a Check, the unit-3 strip, map, TOC and practice list move and survive a reload;
   - an imported pre-cases pass shows "earlier version";
   - the no-network test passes; axe runs on the practice page with results in both themes; the phone-width (360 px) practice page has no horizontal scroll.
4. **Gates:** `TMPDIR=/dev/shm bash scripts/ci-local.sh` green; `pre-merge-guard.sh --pr` OK.
5. **The report records:**
   - the rewrites;
   - every `unreachable:` with its reason;
   - per-exercise coverage;
   - the bundle comparison;
   - the D6 amendment.

## Out of scope

- Case sets for units other than 3, unit 5's other exercises, and the remaining rewrites (cases-002…).
- Try-its (tryit-001).

This plan ships content (unit-3 case sets and rewrites), so Phase F is its named verification phase.

## Plan Review

### Round 1 — [codex] gpt-6.2-sol (2026-12-06), on v1
- **Verdict**: REJECT (7 MUST, 1 NIT). Phase F is a valid verification phase. The events-derived bests clarification is sound.
1. `[FIXED]` MUST: the unit-5 pilot contradicts the completeness rule. → B.3: `complete: false` for unit 5 only, tested.
2. `[FIXED]` MUST: a converted item must not publish its asserts. → Global constraints, B.2 and C.4: the client projection is the `cases` kind only.
3. `[FIXED]` MUST: runner transport (`main.ts` job fields, `worker.ts` install, v2 detection). → C.1.
4. `[FIXED]` MUST: revisions must be recorded by every producer, and status must use them. → D.1 and D.4.
5. `[FIXED]` MUST: a mixed-version progress contract. → D.2.
6. `[FIXED]` MUST: the findings cache must include `runner/py`; wire `items.py`. → B.4 and B.2.
7. `[FIXED]` MUST: observed `None`; the stdin format; the format adapter; parity with sample-printing solutions. → the observation encoding; B.7.
8. `[FIXED]` NIT: the full-unit mastery regression, phone width, rewrites enumerated in advance. → D.7, F.3 and E.1.

### Round 1 — [opus] Opus 5.5 (2026-12-06), on v1
- **Verdict**: REJECT (8 MUST, 4 NIT). Measured: unit 3 has 21 expected-output exercises (16 core, 5 challenges), each a single code cell with top-level asserts; Ex 19 is a single bool, Ex 4 the 7-day case; unit-5 Ex 2 is no-input.
1. `[FIXED]` MUST: the unit-5 completeness contradiction. → B.3.
2. `[FIXED]` MUST: rewrites under-listed (Ex 12, Ex 15), with vague new givens. → E.1 lists 4, 6, 12, 15 and 19 with concrete givens and behaviour; E.2 gives `start`/`end`; a newly found case stops for a plan amendment.
3. `[FIXED]` MUST: `stepStatus` ignores revisions. → D.4.
4. `[FIXED]` MUST: a stopped Check inflates the best. → C.3 and D.3: stopped events are never scored, and scores divide by the revision's case count.
5. `[FIXED]` MUST: the observation encoding (whole-string normalisation, casefold and aliases on the canonical part). → Global constraints; parity vectors.
6. `[FIXED]` MUST: runner plumbing; the "tools locates runner/py" claim; shadowing. → C.1; `case_norm.py` loaded by `importlib`.
7. `[FIXED]` MUST: the exporter and the browser gave cases different directories. → B.1: only `item.files` plus the case's `files:`.
8. `[FIXED]` MUST: amend design D6 in the design itself. → Phase G (v7.3).
9. `[FIXED]` NIT: name the client projection and its test. → Global constraints.
10. `[FIXED]` NIT: Run line numbers. → C.4: the block is sent as a prelude.
11. `[FIXED]` NIT: the turtle solution source. → B.1.
12. `[FIXED]` NIT: authored-format revision stability. → D.1 and D.7.

### Round 2 — [codex] gpt-6.2-sol (2026-12-06), on v2
- **Verdict**: APPROVE WITH NITS (4 NIT). All 20 round-1 findings closed. Every rewrite yields at least 10 distinct cases with taught concepts only.
1. `[FIXED]` NIT: the observation encoding was ambiguous, and `answer_hash` normalises twice. → Length-framed observation and a dedicated `case_hash`, with collision vectors.
2. `[FIXED]` NIT: runner dispatch uses `check === null`. → C.1: case requests carry `check: {kind: 'case'}`; a Given-panel Run keeps Run semantics.
3. `[FIXED]` NIT: preserve fixtures scoring. → D.3: a single-check item scores 1 only on a pass.
4. `[FIXED]` NIT: keep `not` in Ex 19 and the triple-quoted picture in Ex 15. → E.1.

### Round 2 — [opus] Opus 5.5 (2026-12-06), on v2
- **Verdict**: APPROVE WITH NITS (8 NIT). Every unit-3 exercise was measured, and no small-domain exercise is missing. The encoding matches both normalisers. Phase G is sound (`DB_VERSION = 2`, `item_key` index).
1. `[FIXED]` NIT: a single-check score could exceed 1. → D.3.
2. `[FIXED]` NIT: `stopped` had no encoding. → C.3 and D.3: fewer than 10 case results means stopped and never scored; no schema change.
3. `[FIXED]` NIT: `v === 2` is hard-coded in several places; v1 dropped; v2 replies; case routing. → C.1.
4. `[FIXED]` NIT: whose name is printed in Ex 12. → E.1: `player1_name` and `player2_name`.
5. `[FIXED]` NIT: where Ex 15's status line goes. → E.1: after the picture.
6. `[FIXED]` NIT: Ex 4's label; keep `not` in Ex 19. → E.1.
7. `[FIXED]` NIT: `end` is inclusive in unit-5 Ex 2. → E.2.
8. `[FIXED]` NIT: reword D5's "stored per revision". → Phase G.

**Consensus (round 2):** [codex] APPROVE WITH NITS and [opus] APPROVE WITH NITS; nits folded into v2.1. The plan gate is CLOSED.

## Content Review

### Review 1 — [opus] Opus 5.5 (2026-12-06), on `c7c7c6db` (Phases A–G)
- **Verdict**: APPROVE WITH NITS.
  - The blind solve of unit-3 Ex 4, 6, 12, 15, 19 and unit-5 Ex 2 agrees with `case_runs` on all 60 cases.
  - Rewrites keep number, title and tag; case 1 is the sample in all 22 entries.
  - No non-sample answer appears in `site/dist`.
1. `[FIXED]` Ex 14 (*Valid Triangle*) covered only the a+b==c boundary, so `>=` mutants of the other two inequalities passed. Priority: Must Fix.
   → Response: two cases replaced with (5,2,3) and (2,5,3); each mutant is now caught. `faf9e275`.
2. `[FIXED]` The plan Goal said other units behave as today, but revisionless passes stop counting in every unit. Priority: Should Fix.
   → Response: the Goal is reworded, and the report states the class-wide effect.
3. `[FIXED]` Envelope v3 did not require `case` and `case.n` on a case check. Priority: Should Fix.
   → Response: required in `parseRequest` and `request.schema.json` (`run_case_numbered`), with tests. `faf9e275`.
4. `[FIXED]` The plan file was out of order, and the report was empty. Priority: Nice to Have.
   → Response: reordered; the report is written.
5. `[FIXED]` Unit-5 Ex 2 handed over the exact `range` header. Priority: Nice to Have.
   → Response: the statement now asks for a `range` stop that visits `end`; the `start == end` case catches `range(start, end)`. `faf9e275`.

### Review 1 — [codex] gpt-6.1-terra (2026-12-06), on `faf9e275`
- **Verdict**: REJECT (3 Must Fix).
  - The Given-panel Run deviation is acceptable if recorded; `case.n` is consistent.
  - "Earlier version" everywhere follows the approved design; the corrected boundary sets and rewrites are consistent.
1. `[FIXED]` `SystemExit(0)` was handled differently by the exporter (one `try` around everything) and the harness (phase by phase). Priority: Must Fix.
   → Response: the exporter's driver now matches the harness. `exit()`/`exit(0)` ends the program and the observation runs; another code is an error; an exit in `setup`/`expr`/`observe` is an error. Parity tests run both sides (`test_system_exit_is_handled_alike_…`). `8e52f9ef`.
2. `[FIXED]` The e2e did not assert the TOC after a case Check, or axe with case results. Priority: Must Fix.
   → Response: `cases.spec.ts` now asserts the practice TOC (the pager jump list) after a Check and a reload, and runs axe on the practice page with case results in light and dark; 9/9. `8e52f9ef`.
3. `[FIXED]` The post-execution report was empty. Priority: Must Fix.
   → Response: written below.

### Review 2 — [codex] gpt-6.1-terra (2026-12-06), on `e7d0ea4b`
- **Verdict**: REJECT (1 Must Fix). Round-1 findings 1 and 2 are closed.
1. `[FIXED]` The report lacked per-exercise coverage and the no-network result. Priority: Must Fix.
   → Response: a per-exercise coverage table (from `answers.case_runs`) and the isolation/no-network e2e result (13 passed). `12c69a62`.

### Review 3 — [codex] gpt-6.1-terra (2026-12-06), on `12c69a62`
- **Verdict**: APPROVE. No findings; the round-2 finding is closed.

**Consensus:** [opus] APPROVE WITH NITS (round 1, all fixed) and [codex] APPROVE (round 3). No `[OPEN]` finding.

## Post-Execution Report

**Status:** all phases implemented on `feature/cases-001`:
- `b95824ca` A;
- `cfa0c073` B–C;
- `c7c7c6db` D and G (design 015 v7.3);
- `e8c866c6` E;
- e2e spec `4beebed6`; content-review fixes `faf9e275`, `8e52f9ef`.

### Verification
1. **Tooling:**
   - the case-module, format, cases, runner-case and harness tests pass (70 case-path tests including SystemExit parity; 401 across the case suites);
   - `cases-check` PASS on python-concepts (unit 3 complete: 21 entries; unit 5 pilot: Ex 2), with every line covered and no `unreachable:` exemption needed;
   - site-check, exec-solutions, hygiene, structure and cell-lint pass.
2. **Site:**
   - vitest 503 passed; runner 33; tsc and astro check clean;
   - e2e on a fresh build: `cases.spec.ts` 9/9. It covers:
     - the locked Given panel;
     - a correct ladder at 10/10, and `print("Gold")` scoring exactly the 3 Gold cases;
     - redefinition reported;
     - a timeout failing alone;
     - Stop never scored;
     - an imported pre-cases pass as "earlier version";
     - the strip, map and TOC moving and surviving a reload;
     - axe with results in both themes.

     Also checks, concept-strip, progress-io, pager, sections and a11y: 126 passed.
   - The no-network and isolation suites pass: `isolation.spec.ts`, including "no network: a Check sends no code or answers in any request", plus `recorder.spec.ts` and `journey.spec.ts`, 13 passed.
3. **`ci-local.sh`:** GREEN.
   One combined `scripts/ci-local.sh` run, on the top of the stacked branches, by the author's decision of 2026-12-06.
   It ran on 2026-12-08 at `feature/cases-005` `67960bd3`, which contains this branch.
   - Steps 1–6 passed:
     - registry and lint;
     - the unit tests;
     - notebook execution and hygiene;
     - curriculum and assets (register verification 437/437);
     - the PDF build;
     - the site: vitest 600/600, runner 33/33, Playwright 222 passed, e2e:pwa 25 passed (9 hooks-only skipped), pwa-hooks 10 passed, plus 5 more.
   - Lighthouse medians: book page 0.97, lesson 0.98; accessibility and best practices 1.
   - Step 7, the pre-merge guard, flagged duplicate `docs/plans/cases` numbers.
     These came from the cases-003/004/005 companion files.
     Those files moved under `docs/plans/cases/companions/` (a docs-only rename).
     After the move, the guard passes on every branch, and `tests/test_guard.py` with the other plan-path tests passes 90/90.

   Earlier combined runs forced these fixes:
   - **Site vitest:** 3 tests were stale against the case-check format: the dist practice-page hash ban vs `data-revision`, the leak test's per-case hashes, and the schema-keys timeout.
     Fixed on this branch (`45a46134`).
   - **Stale e2e specs:** 9 specs were stale after units became multi-case.
     All were stale tests, not site bugs.
     Fixed on this branch (`33b8a3e9`, the odd-answer test) and on cases-002 (unit 1's checks, pager and sections specs).
   - **Lighthouse regression:** the new concept-strip and mastery-map islands fetched a 272 KB `mastery.json` on every load.
     Lesson performance dropped from 0.98 to 0.89 against the 0.90 budget.
     Fixed on site-ux-001 and mirrored into this branch (`7bb2990c`, `22dec72e`, `3d332c7e`), so the page load skips that fetch when the device has no progress for the book (cheap `hasEvents` index count, build-time `data-state` rows, monotonic refresh apply, atomic fill).
     Here the islands read the book's events by its index, and a failed event-log read fails the whole read, so rows and the unit status are always shown from one complete read.
   - **Review of the Lighthouse fix:** post-gate, by the 2-way roster over 5 rounds (the history is in site-ux-001's report, "Lighthouse fix review").
     Final round: [codex] gpt-6.1-terra APPROVE, [opus] Opus 5.5 APPROVE WITH NITS.
   - **Nits left as follow-ups (open):**
     - no test that a throwing view computation inside the real `fillStrip`/`fillMap` leaves every row untouched;
     - a run-on doc line in `mastery-island.ts` near line 121;
     - apply failures are reported even when a newer refresh is pending, while read failures are reported only for the newest.
4. **Bundle comparison:** PASS, exactly as Phase F.1 allows.
   The python-concepts bundle was exported with `python -m tools.cli --book python-concepts export` at the tip of `feature/site-ux-001` and at this branch, on 2026-12-08, and compared file by file and field by field.
   - 20 of 46 files differ.
     `book.json` differs only in `schema_version` (2.1.0 → 2.2.0) and its `release.content_hash` digest.
     17 of the 19 entry files differ only in `schema_version`.
   - Unit 3: all 21 items gain `given` and `cases`.
     Only the five rewrites change anything else:
     - `statement_md` and `starter`: Ex 4, 6, 12, 15, 19;
     - `also_check`: Ex 12, 15, 19;
     - `answer_md`: Ex 15, 19;
     - the sample check's hash: Ex 4, 12, 15;
     - the item `concepts`, which the exporter derives from the rewritten starter and solution: Ex 4 gains `boolean`, Ex 6 `elif-else`, Ex 12 `f-string`, Ex 19 `comparison`.
   - Unit 5: only Ex 2 changes: `given`, `cases`, `statement_md`, `starter` and `also_check`.
   - Nothing else differs: no other entry, item, field, or `files/` asset.

### Rewrites (design 015 D1; listed in the plan before writing)
- Unit-3 Ex 4 *Weekend Label*: + `is_holiday`; `Day off` for a weekend day or a holiday.
- Ex 6 *Repair the Exact-Score Check*: `score` is the declared given; the program gains `else: print("Not exact")`.
- Ex 12 *Rock-Paper-Scissors Judge*: + `player1_name`, `player2_name`; `<name> wins` (f-string) or `Tie`.
- Ex 15 *Traffic Light Art*: + `seconds_left`; the unchanged triple-quoted picture, then a status line.
- Ex 19 *Closed Sign*: + `hour`; it keeps `if not is_open:`, then `elif 9 <= hour < 17:`, then `else:`.
- Unit-5 Ex 2 *Stop-Bound Inspector*: `start`/`end` givens, with `end` inclusive.

Statements and case sets were written by one Opus session, and solutions by a separate fresh session from the published statements.

### Coverage (per pilot exercise)
- Computed from the exporter's own case runs (`answers.case_runs`):
  - "distinct results" counts the different observations over the 10 cases;
  - "lines covered" counts the executable lines of the measured region (`co_lines`, the task region after the givens) that the 10 runs execute.
- Every region is fully covered, and no `unreachable:` entry exists.
- An exercise with two possible outputs (for example *Target Message*, *Weekend Label*, *Valid Triangle*) shows 2 distinct results. Its cases still sit on each boundary named in its `cases.yaml` comment: *Medal Ladder* 90/89, 80/79, 70/69; *Valid Triangle* all three equal-sum boundaries.

| Unit | Ex | Title | Form | Distinct results | Lines covered |
|---|---|---|---|---|---|
| 03 | 1 | Target Message | given-values | 2 of 10 | 3/3 |
| 03 | 2 | Even or Odd | given-values | 2 of 10 | 4/4 |
| 03 | 3 | Inclusive Range | given-values | 10 of 10 | 4/4 |
| 03 | 4 | Weekend Label | given-values | 2 of 10 | 4/4 |
| 03 | 5 | Medal Ladder | given-values | 4 of 10 | 8/8 |
| 03 | 6 | Repair the Exact-Score Check | given-values | 2 of 10 | 4/4 |
| 03 | 7 | Permission and Score | given-values | 3 of 10 | 6/6 |
| 03 | 8 | Temperature Check | given-values | 2 of 10 | 5/5 |
| 03 | 9 | FizzBuzz for One Number | given-values | 6 of 10 | 8/8 |
| 03 | 10 | Largest of Three | given-values | 6 of 10 | 7/7 |
| 03 | 11 | More Practice: Order Three Numbers | given-values | 5 of 10 | 14/14 |
| 03 | 12 | More Practice: Rock-Paper-Scissors Judge | given-values | 7 of 10 | 15/15 |
| 03 | 13 | More Practice: Quadrant Finder | given-values | 10 of 10 | 15/15 |
| 03 | 14 | More Practice: Valid Triangle | given-values | 2 of 10 | 4/4 |
| 03 | 15 | More Practice: Traffic Light Art | given-values | 4 of 10 | 12/12 |
| 03 | 16 | More Practice: Mood Face | given-values | 3 of 10 | 6/6 |
| 03 | 17 | Triangle Logic Puzzle | given-values | 3 of 10 | 6/6 |
| 03 | 18 | Leap-Year Logic Puzzle | given-values | 10 of 10 | 4/4 |
| 03 | 19 | Closed Sign | given-values | 2 of 10 | 6/6 |
| 03 | 20 | Ticket Price | given-values | 5 of 10 | 11/11 |
| 03 | 21 | Valid Clock Time | given-values | 3 of 10 | 6/6 |
| 05 | 2 | Stop-Bound Inspector | given-values | 10 of 10 | 5/5 |


### Deviations and clarifications
1. **The Given-panel Run keeps the practice page's isolated output check** (with `case: {given_block}` as its prelude) rather than `check: null`. `check: null` would route to the lesson worker and change the traceback filename. A stdin item's Run sends case 1's lines.
2. **The envelope's `case` carries `n`** (required on a case check) for the seed prelude.
3. **Every pass recorded before revisions existed now shows "passed an earlier version"** in every unit, and stops counting toward mastery and done (design 015 D5, approved). For a class with progress on its devices, every earlier pass resets on deploy.
4. **Per-revision bests are derived from events,** and IndexedDB stays at version 2 with no new store (design 015 v7.3, D6).
5. **Unit status** ("done" / "in progress") shows as a line at the bottom of the unit's concept strip.
6. **YAML has no tuple type,** so a given written `"py: <literal>"` is `literal_eval`'d (`tools/cases.py`). Unit 3 does not need it.
7. **Two checks beyond the eight D3 rules:** case 1 must equal the starter's sample, and a stdin entry requires `input` among the exercise's concepts.
