# Plan tryit-004 — Try-its for units 10–13, and book-wide completeness

**v2.2** (2026-12-09) folds round 2 ([opus] APPROVE WITH NITS: 2 NIT; [codex] REJECT: 1 MUST, 1 SHOULD, 1 NIT). **Plan gate CLOSED (consensus, round 3).**
**v2** (2026-12-09) folds plan-review round 1 ([codex] REJECT: 2 MUST, 3 SHOULD, 1 NIT; [opus] REJECT: 2 MUST, 4 SHOULD, 3 NIT; the same two MUSTs).
**v1** (2026-12-09) was the first draft.

**Design:** `docs/designs/015-test-cases-and-try-its.md` (v7.3).
- §4 row **tryit-002…** (the last Try-it plan).
- D4's staged enforcement: "after the last Try-it plan, completeness is enforced book-wide".

**Mechanism:** tryit-001, with tryit-002's Phase 0 fixes. **Lessons applied:** tryit-002's and tryit-003's plan and content reviews, as listed under Global constraints.
**Precondition:** tryit-003 merged. This branch is stacked on `feature/tryit-003-units-5-9` and is rebased onto main after tryit-003 merges.
**Autopilot** per AGENTS.md and design 015 §1a.

## Goal

1. **Try-its:** every concept introduced in units 10–13 of *Python, Concept by Concept* gets its Try-it, one per concept, 17 in all:

   | Unit | Concepts (manifest `introduces:`) | New Try-its |
   |---|---|---|
   | 10 Lists | list-literal, list-index, list-loop, list-append, list-sort, find-extreme, filter-into-list | 7 |
   | 11 Dictionaries | dict-literal, dict-access, dict-loop | 3 |
   | 12 Files | file-write, with-statement, file-read | 3 |
   | 13 Objects | class-def, init-method, attributes, methods | 4 |

   With tryit-001 (6), tryit-002 (22) and tryit-003 (17), all 62 introduced concepts then have a Try-it.
2. **Book-wide completeness** (D4). A new registry flag, `try_its_complete`, makes completeness a book rule. In a book carrying it, every unit's every introduced concept has its Try-it, including a unit with no `cases.yaml` and no Try-it material at all, whatever the unit's `try-its-complete` key says.
   - python-concepts sets the flag.
   - No other book does. ACSL will adopt `teaching_markers` and `test_cases` in its own plans (a separate session), so the rule cannot key on those flags without failing ACSL's units before they have Try-its.

## Global constraints

- **No other mechanism change** beyond Phase 0.
- **Every tryit-001 rule applies to every new Try-it:**
  - placement;
  - ordered closure;
  - exact stdin;
  - starters run clean and hold no solution;
  - D3 rules 1–8;
  - tryit-002's Phase 0 rules.
- **Lessons from tryit-002 and tryit-003, applied in the brief:**
  - **Placement after instruction.** Each Try-it sits after the operation it exercises has been demonstrated, not merely after its marker. A marker says which concept ids are available, not which forms have been shown.
  - **Shared-marker groups get clearly different tasks:**
    - unit 10: {list-literal, list-index};
    - unit 11: {dict-literal, dict-access};
    - unit 12: {file-write, with-statement};
    - unit 13: {class-def, init-method, attributes}.
  - **No near-copy** of the demo just before the Try-it, with the application meaningfully different.
  - **Statements forbid shortcuts the cases cannot catch:**
    - `find-extreme` is an explicit running-best scan: the statement forbids `max()`, `min()` and `sorted()`/`.sort()`. Unit 10 teaches `max`/`min`/`sum` at cell 70, before the marker, and the detector reports `min()` only as `builtin-functions`, so CI cannot catch them;
    - `filter-into-list` is an explicit loop with a conditional `append`, no comprehension;
    - `dict-loop` actually iterates the dictionary;
    - `list-sort` follows exactly the form its band teaches (`.sort()` vs `sorted()`).
  - **Whitespace.** Output is compared with spaces collapsed, so a "no trailing space" rule is the teacher's to check, and the report lists any such clause.
  - **Asserts** check computed results, not only givens.
  - **The 60-minute cuts** name the Try-its to move first.
- **Files (unit 12).**
  - **The form.** The unit's exercises use the expression form: each case runs in a fresh temporary directory, and every function writes its path before reading it (unit 12 `cases.yaml` header). The file Try-its do the same. The function wrapper (a `def` with a `path` parameter) combines known concepts and is allowed, although the lesson first wraps a write in a `def` at cell 13.
  - **Observing the file.** Reading the saved file back belongs in the case `expr`. That is harness code, not task source.
    - At least three cases observe the saved file on a path other than the sample's, so a hard-coded path or a skipped write fails.
    - Where the task replaces a file's contents, one case calls the function twice on the same path and observes the second contents, so `"a"` in place of `"w"` fails.
  - **The write-only solutions.** `file-write` and `with-statement` read nothing back, not even in a notebook assert, because closure scans the whole solution cell. Their asserts check a computed value without `file-read`.
  - **`file-read`.** Its Try-it writes its own input file first, or takes the text as a given and writes it, so no `files:` are needed.
- **Separate sessions:** statements, starters and case sets come from one Opus session, and solutions from a separate fresh one. Teacher notes are written inline by the active session.
- **Revision stability:** no existing item's revision moves, and no key retires.

## Phases

### Phase 0 — two mechanism fixes (Opus subagent)

1. **An `__init__`-only class is not `methods` in Try-it closure** (`tools/teaching.py` `_tryit_findings`, beside tryit-002's `_only_exact_counters`).
   - **The defect:** `tools/concept_scan.py` `visit_ClassDef` reports `methods` for every function in a class body, `__init__` included. Unit 13's `{class-def, init-method, attributes}` marker is at cell 3 and `methods` at cell 18, so any Lesson-1 Try-it that defines a class with `__init__` fails ordered closure. Both reviewers probed this; the lesson's own cells 4 and 7 detect as `methods` too.
   - **The fix:** when `init-method` is allowed at the Try-it, drop `methods` from the source's early set if every function directly in every class body of that source, nested classes included, is an undecorated `__init__` (a decorated `__init__`, such as a `@staticmethod` one, is not the taught constructor and still counts as `methods`).
   - **Unchanged:** `concept_scan` itself. It feeds coverage and closure for every book, so it is not changed.
   - **Tests:**
     - an `__init__`-only class in the Lesson-1 band passes;
     - a class with `__init__` and one more method in that band FAILs;
     - the same two-method class after the `methods` marker passes;
     - two classes in one source in the Lesson-1 band, one `__init__`-only and one with a second method, FAIL (every class body counts);
     - a nested class holding a non-`__init__` method FAILs;
     - a decorated `__init__` FAILs.
2. **The registry flag `try_its_complete`:**
   - **Requirements:** it requires both `test_cases: true` and `teaching_markers: true` (Try-its need markers, and cases-check needs case sets). A non-boolean value is a step-1 FAIL, so a quoted `"true"` cannot silently disable it.
   - **Registry wiring:**
     - `scripts/ci-local.sh` step 1 lists it in its flag tuple and its aio-forbidden tuple;
     - step 4 needs no new dispatch, because cases-check already runs for `test_cases` books.
   - **Documentation:** in `tools/books.py` (the `book_flag` docstring) and in the `books.yaml` header (`#   try_its_complete:`, which `test_registry_documents_every_flag` requires). `tools/cases.py`'s `try-its-complete` docs (lines 15 and 60) say the book flag overrides `false`.
   - **Existing tests that pin the flag lists, updated:**
     - `tests/test_books.py`: `FLAGS` (:22–23), the `enabled` map (:133–143), the ci-local tuple asserts (:155–163) and the aio-forbidden tuple (:418–419);
     - `tests/test_tools.py:1615–1624`.
   - **New tests** reuse the executable step-1 fixture harness (`tests/test_books.py:474–489`) for:
     - the flag without `test_cases`;
     - the flag without `teaching_markers`;
     - a non-boolean value;
     - an aio book carrying it.
3. **The rule reaches every unit** (`tools/cases.py`, `tools/tryits.py`):
   - **In `cases_findings`:** in a flagged book, every unit is visited, routed straight to `_unit_findings` (whose loader handles malformed YAML), bypassing the `has_tryits()` probe, whose YAML load is unguarded (`tools/tryits.py:174–178`). Today a unit with neither `cases.yaml` nor Try-it material is skipped (`tools/cases.py:631–633`).
   - **In `tryit_findings`:** completeness is enforced when the book flag is set, whether or not the cases file parsed. Today it runs only when `parsed is not None and parsed.try_its_complete`.
   - **What FAILs:** each introduced concept with no Try-it FAILs, naming the unit and concept. A unit's `try-its-complete: false` does not exempt it.
   - **The per-unit key** stays valid for books without the flag.
   - **Tests:**
     - a flagged fixture book with one concept lacking a Try-it FAILs, even with `try-its-complete: false`;
     - a flagged fixture unit with introduced concepts, no `cases.yaml` and no Try-its FAILs;
     - both pass unflagged;
     - a flagged-book unit with a malformed `cases.yaml` reports a structured FAIL, not an exception;
     - a flagged-book unit with `introduces: []` and no `cases.yaml` passes, so visiting every unit adds no "cases.yaml required" rule.
4. **books.yaml:** python-concepts gains `try_its_complete: true`.
   - This change lands in **Phase B's commit**, together with the last Try-its, so no commit on this branch fails the rule.
   - That commit also flips the real-registry expectation in `tests/test_books.py`'s `enabled` map to `["python-concepts"]`.
   - Phase 0's tests use fixtures only.

### Phase A — statements, starters and case sets (one Opus session)

For each of the 17: the `try-it` cell and starter, its `cases.yaml` entry, and `try-its-complete: true` for units 10–13.

**Marker order and bands** (verified against the lessons):

| Unit | Marker order (cell) |
|---|---|
| 10 | {list-literal, list-index} (3) → list-loop (16) → list-append (19) → list-sort (57) → find-extreme (72) → filter-into-list (85) |
| 11 | {dict-literal, dict-access} (3) → dict-loop (31) |
| 12 | {file-write, with-statement} (3) → file-read (6) |
| 13 | {class-def, init-method, attributes} (3) → methods (18) |

**Bands where the placement is narrow (given so it is not guessed):**
- unit 10:
  - `list-loop`: cells 17–18. The only demo is a summing loop, so the Try-it does not sum.
  - `find-extreme`: cells 73–80.
- unit 11: `dict-literal`/`dict-access`: cells 4–29 (`## Lesson 2` is at cell 30).
- unit 12: `{file-write, with-statement}`: cells 4–5. They hold a single top-level one-line literal write, and writing in a loop is first shown at cell 10, so these two Try-its use no loop. The two tasks are clearly different:
  - `file-write` saves one computed f-string line to `path`;
  - `with-statement` makes several `f.write` calls in one block, for example a header and a value.
- unit 13: `methods`: cells 19–22. Marker 18 sits on the `## Lesson 2` heading, so its band ends at the first `###` heading (cell 23).

**Closure limits per unit:**
- **Unit 10:**
  - `list-literal` and `list-index` (cells 3–15) use no loop over a list;
  - `list-loop` uses no `append`;
  - nothing before `list-sort` sorts.
- **Unit 11:**
  - `dict-literal` and `dict-access` (cells 4–29) use no loop over a dict, and no `.items()`, `.keys()` or `.values()` before the `dict-loop` band;
  - `.get()` and `in` on a dict only where the band shows them;
  - `dict-loop` iterates the dictionary itself.
- **Unit 12:**
  - `file-write` and `with-statement` (cells 4–5) write only, and read nothing back from the file (see Global constraints, Files);
  - `file-read` (cells 6–23) reads only text its own code has written, in the same case.
- **Unit 13:**
  - the three Lesson-1 Try-its (cells 3–17) define no method other than `__init__`;
  - `class-def` may create objects and print an attribute, but its task is defining and instantiating the class;
  - `init-method` is the constructor's parameters;
  - `attributes` is reading or updating an object's attributes from outside;
  - `methods` (cells 19–22) is a method that uses `self` and is clearly different from the demos `area`, `perimeter` and `describe` on `Rectangle`. For example a `can_afford(self, price)` that returns a bool, or a method that uses a parameter together with `self`.
- **Everywhere:** no later unit's concepts (in particular, no dictionaries before unit 11, files before 12, or classes before 13).

### Phase B — solutions (a separate, fresh Opus session), and the flag

1. **Solutions:** `lesson-solutions.ipynb` for units 10–13, one group per Try-it, each asserting a computed result.
2. **Runs:** the solutions run clean, and the case machinery agrees on every case.
3. **The flag:** this commit also sets `try_its_complete: true` on python-concepts in `books.yaml` (Phase 0.4). Every unit of the book then passes the book-wide rule.

### Phase C — teacher notes (active session, inline)

For units 10–13:
- pacing names each Try-it with its minutes, within 60–90 min a lesson;
- the 60-MINUTE CUT lines name the Try-its to move first;
- old "try-it cell" wording becomes "real-input cell" or "Try it yourself", by the cell's own name.

### Phase D — verification (named)

0. **Phase 0:** its tests pass. With the flag set (after Phase B), cases-check passes for python-concepts; removing any one Try-it from a scratch copy makes it FAIL (a manual spot check, recorded).
1. **Checks:**
   - `cases-check`, `teaching-check`, the notebook checks and site-check pass;
   - the publish audit passes.
2. **Bundle comparison:**
   - only units 10–13 change, by new `try-it` items and `#panel` blocks;
   - `book.json` changes only its content hash. The exporter's `book.flags` carries only `acsl` and `judge` (`tools/export/bundle.py`), so the new flag is not exported and there is no schema change. Other books' bundles are unchanged: `books.yaml` is part of the site-check cache key, so their cache is invalidated, but their content is the same;
   - no existing revision moves, and no key retires.
3. **Site:** the Try-it e2e still passes. A sampled e2e opens one case-backed Try-it in each of units 10–13: a correct answer scores 10/10 and a wrong one lower. Unit 12's wrong answer writes to the wrong path or does not replace the existing contents.
4. **Editions:** units 10–13 build with the boxes, the publish audit passes, and the baseline is re-baselined after confirming the diff is only the boxes, the Teacher Edition solutions and the notes.
5. **Content gate:**
   - **blind solving** of all 17, against their cases;
   - one plausible wrong answer per Try-it scores below 10/10;
   - **boundaries and fairness;**
   - **closure,** including what CI cannot see:
     - MANUAL_ONLY `list-loop` and `dict-access`;
     - direct list or dictionary iteration, which is not reliably detected;
     - indexing, which is not distinguished between list, dictionary and string;
     - the running-best scan and the filter loop, which are not attributed to their concepts;
     - `min()`/`max()`, detected only as `builtin-functions`;
     - no `.items()`/`.keys()`/`.values()` before the dict-loop band;
   - **no near-copies;**
   - review of the Phase 0 rules.
6. **CI, merge and deploy:**
   - `TMPDIR=/dev/shm bash scripts/ci-local.sh` green;
   - `pre-merge-guard.sh --pr` OK;
   - redeploy (`build-release.sh --after-ci`, the runner and the site, `e2e:live`).
7. **The report records:**
   - each Try-it's id, concept, form and coverage;
   - the 62-of-62 completeness result;
   - the bundle comparison and the re-baseline;
   - any disagreements.

## Out of scope

- Units 1–9 (tryit-001 to tryit-003).
- Converting old "Try it yourself" cells.
- Other books' Try-its, ACSL included (the separate ACSL session).
- A new PDF release; it follows the content merges as its own step.

This plan ships content, so Phase D is its named verification phase.

## Plan Review

### Round 1 (v1, 5d54d99e)

**[codex] gpt-6.2-sol: REJECT** (2 MUST, 3 SHOULD, 1 NIT)
1. `[FIXED]` MUST: an `__init__`-only class is detected as `methods`, so unit 13's Lesson-1 Try-its fail closure. → Phase 0.1 (a Try-it-closure-only fix; `concept_scan` unchanged).
2. `[FIXED]` MUST: a unit with no `cases.yaml` and no Try-its, or an unparsed one, escapes completeness. → Phase 0.3.
3. `[FIXED]` SHOULD: require `teaching_markers` too, reject non-booleans, update the flag-pinning tests, document the flag. → Phase 0.2, Phase 0.4.
4. `[FIXED]` SHOULD: unit 12's harness boundary (case `expr` reads back; write-only solutions read nothing) and same-path double calls. → Global constraints (Files), D.3.
5. `[FIXED]` SHOULD: pin the manual closure and shortcut duties (running-best scan, conditional append loop, real dict iteration, no `.items()` before dict-loop). → Global constraints, Phase A, D.5.
6. `[FIXED]` NIT: the export invariant stated definitively. → D.2.

**[opus] Opus 5.5: REJECT** (2 MUST, 4 SHOULD, 3 NIT; probed every band with the real detector)
1. `[FIXED]` MUST: the `__init__` → `methods` trap. → Phase 0.1.
2. `[FIXED]` MUST: the completeness rule never reaches a bare unit. → Phase 0.3.
3. `[FIXED]` SHOULD: the flag needs `teaching_markers`. → Phase 0.2.
4. `[FIXED]` SHOULD: the tests and docs that pin flag lists; the `enabled` map in Phase B. → Phase 0.2, Phase 0.4.
5. `[FIXED]` SHOULD: the `methods` band is cells 19–22, and the task must differ from the Rectangle demos. → Phase A.
6. `[FIXED]` SHOULD: unit 12's cells 4–5 band, two clearly different tasks, the `def` wrapper allowed, no loop. → Phase A, Global constraints.
7. `[FIXED]` NIT: name the narrow bands. → Phase A.
8. `[FIXED]` NIT: find-extreme forbids `max()`/`min()`/`sorted()` plainly. → Global constraints.
9. `[FIXED]` NIT: `tools/cases.py`'s `try-its-complete` docs. → Phase 0.2.

### Round 2 (v2, 9c2177bb)

**[opus] Opus 5.5: APPROVE WITH NITS** (2 NIT; all 9 round-1 findings closed; Phase 0.1 opens no hole)
1. `[FIXED]` NIT: a two-class test, one `__init__`-only and one with a method. → Phase 0.1 tests (v2.1).
2. `[FIXED]` NIT: an `introduces: []` unit with no `cases.yaml` passes. → Phase 0.3 tests (v2.1).

**[codex] gpt-6.2-sol: REJECT** (1 MUST, 1 SHOULD, 1 NIT; round-1 MUST 2 and all SHOULDs closed)
1. `[FIXED]` MUST: a decorated `__init__` (e.g. `@staticmethod`) would be exempted. → Only an undecorated `__init__`; a decorated-`__init__` FAIL test. (v2.2)
2. `[FIXED]` SHOULD: `has_tryits()`'s unguarded YAML load runs before the completeness check. → Flagged units route straight to `_unit_findings`; a malformed-YAML fixture. (v2.2)
3. `[FIXED]` NIT: a nested-class test. → Phase 0.1 tests. (v2.2)

### Round 3 (v2.2, a25731b9)

**[codex] gpt-6.2-sol: APPROVE.** All round-2 findings closed; no new findings.

**Gate: CLOSED** — consensus ([opus] APPROVE WITH NITS round 2, folded in v2.1; [codex] APPROVE round 3), no open blockers.

## Content Review

### Round 1 (at ba2f67ba)

**[codex] gpt-6.1-terra: APPROVE WITH NITS** (1 NIT). **Blind solve:** all 17 agree on 10/10 cases; one plausible wrong answer per Try-it scores 0–9/10. No closure, placement, case-quality, shortcut or Phase 0 defect.
1. `[FIXED]` NIT: the unit-13 notes said Lamp Objects makes two objects; the statement makes one. → `a239ef9e`.

**[opus] Opus 5.5: APPROVE WITH NITS** (5 NIT). **Blind solve:** all 17 agree; every wrong answer below 10/10. 62 of 62 concepts have a Try-it; ACSL and python-projects unaffected; step 1 accepts the real registry.
1. `[FIXED]` NIT: the Lamp Objects note. → As [codex] 1.
2. `[FIXED]` NIT: u13t01's `Lamp` differs from Lesson 3's state-machine `Lamp`. → A unit-13 teacher note says so (the Try-it keeps its name). `a239ef9e`.
3. `[FIXED]` NIT: the unit 11–13 notes ran the new Try-it paragraph into the Hook sentence and appended to cut lines. → One sentence per line, Hook first. `a239ef9e`.
4. `[WONTFIX]` NIT (optional): u13t01's asserts check constants. → A class-def Try-it computes nothing; [opus] called it acceptable.
5. `[FIXED]` NIT: the e2e comment on append mode. → Names case 6, the same-path double call. `a239ef9e`.
- **Recorded for the teacher (no change):** two shortcuts pass all cases and are forbidden only in the statements: u11t03 looping over `prices`, and u10t02 a tuple swap or `del`/`insert`. The unit-12 `"a"`-for-`"w"` defect is caught by exactly one case per Try-it, the plan's minimum.

The teacher digests for units 11–13 were re-baselined for these note changes (`a239ef9e`).

**Gate: CLOSED** — consensus (both APPROVE WITH NITS), no open findings.

## Post-Execution Report

**Status:** all phases implemented; both gates closed (content gate: 1 round, consensus at `ba2f67ba` + `a239ef9e`).

### What changed
- **Phase A:** 17 new in-class Try-its for units 10–13 — statements, starters and ten-case sets (`e17661e6`).
  Units 10, 11, 12 and 13 now hold 7, 3, 3 and 4 Try-its.
- **Phase B:** their solutions (`783900ad`). python-concepts is now Try-it complete:
  - 62 Try-its across units 1–13;
  - every one of the 62 concepts has a Try-it;
  - `try-its-complete: true` makes `cases-check` fail on any concept without one.
- **Phase C:** teacher notes for units 10–13, with Try-it pacing and cuts, naming the real-input cells (`75327ad8`).
- **D.4:** the python-concepts publication digests were re-baselined for units 10–13 (`ee53a4b9`).
- **D.3:** one case-backed Try-it in each of units 10–13 in `site/e2e/tryit.spec.ts` (`ba2f67ba`).
  Each scores 10/10 with its reference, and lower with:
  - a function always returning case 1's value (units 10 and 11);
  - a write to the wrong path, or in append mode (unit 12);
  - `>` for `>=` (unit 13).
- Content-review nits were folded in `a239ef9e`.

### Verification
- Blind solves by both reviewers: all 17 agree on 10/10 cases, and every wrong answer scores below 10/10.
- ACSL and python-projects are unaffected, and step 1 accepts the real registry.
- The D.3 e2e was written before any run. It passed in the combined CI below (`tryit.spec.ts`, 47/47 with `pager.spec.ts` in the targeted re-run, then in full).

### Full CI
Run once, combined, on `integration/m0-stack` (all queued M0 branches on `main`; the author's decision of 2026-12-09):
- `ci-local.sh` steps 1–5 passed at `aabcc67e`.
- Steps 6–7 were re-run in full at `d58a3b46`, after tryit-001's site fixes (its Content Review, Review 4), and passed: site vitest 625/625, runner 33/33, Playwright e2e (including `tryit.spec.ts`), PWA and solver e2e, and the pre-merge guard.

