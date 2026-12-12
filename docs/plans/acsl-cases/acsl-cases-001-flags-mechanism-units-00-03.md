# Plan acsl-cases-001 — Design 015 for ACSL: the flags, fixtures exported as ten-case items, teaching markers, and units 00–03

**Goal:** bring design 015 to *Contest Python: ACSL* (`acsl/`) with the rules python-concepts uses.
This plan:
- turns on the flags;
- splits the lessons' embedded headings and marks every introduced concept;
- gives every short answer a concept;
- adds an **opt-in, per-unit conversion** that turns a unit's judge fixtures into design 015 ten-case items;
- converts units 00–03.

Later plans:
- `acsl-cases-002`… convert the remaining units; the last one makes conversion book-complete;
- `acsl-cases-005` decides the checkpoints;
- `acsl-tryit-…` add the Try-its after `tryit-001` is on `main`.

**Spec:** `docs/designs/015-test-cases-and-try-its.md` (**v7.3**), the mechanism of plan `cases-001` (merged as #177), and the author's ACSL decisions below.

## The author's decisions (2026-12-08)

Design 015 names only python-concepts' check kinds, so three questions went to the author by `AskUserQuestion`:

| Question | Answer |
|---|---|
| ACSL's program exercises already run 3–13 judge fixtures each. How does "10 cases, a % score" apply? | **Exactly 10 each.** Add or trim fixtures so every program exercise has 10 stdin cases, case 1 the statement's sample, scored passed/10. New expected outputs are computed from the reference solver, never written by hand. |
| ACSL's 287 short-answer items are checked by one typed answer. How do they count toward "unit done"? | **Single check, and it counts:** 0% or 100%, like `check-self` and `check-predict` (design 015 D1). Every core short answer must be correct for the unit to be done. |
| A Try-it for a pencil-and-paper concept? | **Match the concept:** a program concept gets a 10-case program Try-it, and a pencil-and-paper concept gets a single short-answer Try-it (the `acsl-tryit` plans). |

**Recorded extension of design 015 (not an edit to it).** Design 015 §5 lists "changing the contest books' fixtures judge" as a non-goal, and its first book is python-concepts. The author's 2026-12-08 decisions extend the design's *rules* to ACSL's program exercises.
This plan does not change the judge's verdicts or its fixture files' meaning. It adds the design 015 rules on top for converted units, and exports converted items through design 015's own hashed-case path (D3: "the client receives a hash and never an expected text").
The brief forbids editing design 015, so this section is the record. A later design-015 amendment by its owner may cite it.

## Survey (measured on `main` at `2ad8c575`)

- **16 units** (`unit-00` to `unit-15`; the brief said 15) and **4 checkpoints**.
- **Items:**
  - **287 `answer`** (typed short answer): 256 in units, 31 in checkpoints;
  - **72 `fixtures`** (program exercises judged on stdin fixtures): **68 unit exercises** and **4 checkpoint questions**;
  - no other kinds.
- **Fixture pairs per unit program exercise, units 00–03** (all in this plan):
  - unit-00: ex2 4, ex4 4, ex5 4, ex7 4, ex8 4, ex10 4, ex11 5, ex13 6, ex14 6, ex15 5;
  - unit-01: ex15 5, ex16 4, ex17 5;
  - unit-02: ex5 5, ex8 5, ex9 5, ex11 5, ex14 4, ex16 5;
  - unit-03: ex6 8, ex16 8.

  That is 21 items with 105 pairs today, so **105 new cases** to reach 210.
- **Fixture pairs elsewhere:**
  - three unit items have more than 10: unit-07 ex4 13, unit-09 ex21 12, unit-15 ex17 11;
  - checkpoints: q8/q9 have 10, 10, 10 and 8.
- **Fixture facts ([opus], measured):**
  - `1.in`/`1.out` already equal the statement's `### Sample Input`/`### Sample Output` on all 72 items;
  - no item has two samples;
  - no unit 00–03 fixture set repeats an input;
  - every solver in units 00–03 reads with `input()` only.
- **Short answers:** all 256 unit short answers export with `concepts == []` (`solution_concepts` skips `verify` cells, and no heading carries authored concepts). So the concept strip and mastery map would move only on cards and program items.
- **Lessons:** `teaching-check` (`tools/teaching.py:106-115`) fails any `###` line that does not open its cell. With the flag on, **69** such lines exist in 11 units: unit-00 5, unit-01 3, unit-02 5, unit-04 6, unit-05 8, unit-07 2, unit-08 6, unit-09 9, unit-11 1, unit-12 12, unit-13 12. Some sit in the opening hooks' problem statements.
- **Introduced concepts:** 19 across the book. Units 06, 10 and 14 introduce none.
- **Today's site and bundle:**
  - fixtures items ship their `.out` files as text (`tools/export/answers.py:505-512`) and the browser fetches them;
  - a hidden case reports pass/fail only;
  - a fixtures item scores single-check;
  - a fixtures revision hashes paths, not contents (`site/src/lib/revision.ts:66-69`);
  - the bundle's book `flags` carry only `acsl` and `judge` (`tools/export/bundle.py:361-365`; a closed schema object).

## Decision: converted fixtures export as design 015 cases, through a new bundle check kind

**Per-unit opt-in.** `acsl/curriculum/fixture-cases.yaml` lists the converted units: `converted: [unit-00-…, …]`.
- The last conversion plan sets `complete: true`, after which every unit must be listed.
- The file is valid only in a book carrying both `judge` and `test_cases`.
- The list, never a pair count, decides everything below. Unlisted units and every checkpoint keep today's judge contract (at least 2 pairs) and today's `fixtures` export, tag and scoring, byte for byte.

**One program, one source.** For a converted item, the program that is run, traced, hashed and exported is the **judge solver `assets/ex<N>.py`**:
- `answers.case_solution` gains a fixture-entry branch that returns the solver file's text;
- `answers.case_program` gains a **verbatim** branch for fixture-built entries. Nothing is stripped: no top-level `assert` removal. The program is compiled under the solver's own path as its filename, the trace is filtered to that filename, and the coverage denominator is computed from the same verbatim source, so every solver line is run and counted. python-concepts' entries keep today's transformation;
- the existing mirror rule (`tools/judge.py`, plan 094) keeps the notebook solution cell identical to it, so the two cannot diverge.

**Fixture case rules (CI, `tools/cases.py` `cases-check`)** for a converted unit's program exercise:
1. exactly 10 pairs `1..10.in|.out`, with inputs distinct as line lists (the `.in` → lines rule below);
2. `case_runs` on the solver succeeds on both seeded runs, and each run's stdout matches its `.out` under the judge's `outputs_match(line_exact=True)`. This replaces a separate double run;
3. the 10 expected observations (the `lines` normal form) are not all identical;
4. **coverage:** the 10 runs together execute every executable line of the solver file (`co_lines`, recursively over nested code objects, the trace filtered to the solver's filename), less `unreachable:` lines with reasons in `assets/<stem>/unreachable.yaml`, which the content gate must accept;
5. `1.in`/`1.out` equal the statement's sample blocks. The input comes from `answers.sample_input` (the first fence of `### Sample Input`); the output from a matching `sample_output` helper (the first fence of `### Sample Output`, so unit-15 ex17's prose before its fence is skipped). Both are compared in the `lines` normal form;
6. no case's `.in` or `.out` is over `fixture_budget_kb`, and the measured solver time per case fits the case budget (below);
7. a `cases.yaml` in a `judge` + `test_cases` book fails: fixtures are the only case store there;
8. every `.in` is canonical text (the lossless rule below);
9. **the opt-in list is authoritative.** A **program exercise** (a judged `ex<N>.py` item) is tagged `check-stdin-cases` if and only if its unit is in `fixture-cases.yaml`; short-answer items keep `check-answer` in every unit. Disagreement in either direction fails: a stale `check-fixtures` tag in a listed unit, or `check-stdin-cases` in an unlisted unit or on a checkpoint. `classify.item_kind`'s confirmed-tag precedence is checked against the list.

**Design 015 D3's `input`-concept rule** (a stdin entry needs `input` among the item's concepts) does **not** apply to fixture-built entries. ACSL's concept registry holds only its own 19 ids, and reading stdin is the contest format itself, not a concept being practised. `entry_rule_findings` skips that rule for fixture-built entries only; python-concepts' stdin entries keep it. This is part of the recorded extension above.

**How a `.in` becomes input lines, losslessly:**
- **Canonical fixture text,** enforced as fixture rule 8: a converted item's `.in` is either empty or ends with `\n`, and contains no `\r`. A blank last input line (`"a\n\n"` → `["a", ""]`) is allowed and round-trips. The check reads the file as **bytes**, before any universal-newline translation (`tools/judge.py`'s `read_text()` would hide CRLF), and a CRLF fixture has a rejection test.
- **To lines:** the text is split on `\n`, and the one final empty string the terminal newline produces is dropped. Inner blank lines and leading spaces are kept.
- **Back to the stream:** `"\n".join(lines) + "\n"` when there is at least one line, else `""`. This reproduces the file byte for byte:
  - an empty file gives `[]` and the stream `""`, so the program sees EOF at once;
  - a file holding only `"\n"` gives `[""]`, so the program gets one successful empty read, then EOF.
- **Tests:**
  - empty input;
  - a single blank line;
  - an unterminated last line, which rule 8 rejects;
  - mixed `input()` and `sys.stdin.readline()` reads on one stream.

**Stdin semantics.** A stdin case today overrides only `input`, and runs the program with `sys.stdin` empty (`runner/py/harness.py:222-224,266`; `answers.py` `_CASE_DRIVER`). A correct program reading `sys.stdin.read()`, `sys.stdin.readline()` or `open(0)` would then fail, where today's fixture runner passes it.
So for **every** stdin case, in both runtimes:
- `sys.stdin` is bound to an in-memory stream of the case's reconstructed text, and `input()` reads from that same stream. In the browser the text flows through `harness.py` `_execute`'s `stdin` argument, not the `_prelude`, which `_guarded` would overwrite. Today `_run_case` passes `""`; it will pass the case text. The Run button's prelude path (`practice.ts` `runPrelude`, which passes `stdin_lines`) uses the same binding;
- `open(0)` is routed to it too, where the runtime allows (Pyodide); otherwise that limit is recorded;
- input prompts are still not part of the observed output (design 015 D3). This is more lenient than the judge, which would see a printed prompt. ACSL statements never ask for prompts, and the difference is recorded;
- python-concepts' existing stdin case hashes stay unchanged, and a test proves it;
- end-to-end tests cover `input()`, `sys.stdin.readline()`, `sys.stdin.read()`, a blank input line and reading past EOF (an `EOFError` from `input()` and `""` from `readline()`, as in CPython).

**The bundle shape (schema 3.1.0, a required step).** A converted item's own `check` becomes a new kind, **`stdin-cases`**:
```
check: { kind: "stdin-cases", match: "line", cpu_ms: <measured>,
         answer_format: { case: "sensitive", whitespace: "lines",
                          hint: "Print exactly the lines the statement asks for." } }
cases: [ { n, stdin: [lines], hash }, … ×10 ]          # the existing top-level cases array
```
- No `.in` or `.out` file of a converted item is copied into the site (`bundle.py`'s fixture copier skips `stdin-cases`). The inputs travel inside `cases`; expected outputs exist only as hashes. Case 1's expected output is in the statement.
- The heading tag that classification confirms becomes `check-stdin-cases` for these items (`classify.item_kind`), and the confirmation logs follow.
- **Schema 3.1.0** adds:
  - the `stdin-cases` check kind;
  - the `lines` whitespace value.

  Its readers are:
  - `tools/export/__init__.py` and `check.py`;
  - `answers._valid_answer_format`;
  - `normalise.py`'s `WHITESPACE_MODES`;
  - `bundle.ts`, `types.ts`, `check-model.ts`, `checks.ts` and `normalise.ts`;
  - `entry.ts`: the `checkLine` switch, `EDITOR_KINDS` and the `CheckKind` union;
  - `revision.ts` `checkData`: the `stdin-cases` `answer_format` **does** enter the revision, as the expected-output, answer and predict formats do;
  - `PracticeItem.astro`'s "Run on the sample" label. Other books' bundles are compared after normalising the schema version and the derived `release.content_hash` (`bundle.py:160-167,404-411`), and must then be byte-identical. Every item revision must also be unchanged. A test proves both.
- **The projection:** `casesProjection` takes `answer_format` from a `stdin-cases` check, so hashing uses `lines`, never a silent fallback to `collapse`. The per-case time budget is `caseBudget(cpu_ms)`, the fixtures rule (10× the measured solver time, at least 1 s, capped). The exporter keeps measuring converted items into `tools/export/timings/acsl.json`, so their entries are refreshed, not dropped.
  A Playwright test runs each converted unit 00–03 item's **reference solver** in the browser and requires 10/10.

**The `lines` mode copies the judge exactly.** It is `_output_lines` (`tools/judge.py:166-170`): Python `str.splitlines()` (every separator it knows: `\n`, `\r`, `\r\n`, `\v`, `\f`, `\x1c`–`\x1e`, `\x85`, U+2028, U+2029), each line `str.rstrip()`-ed (Python's whitespace set), trailing empty lines dropped, joined with `\n`.
- Leading blank lines are kept, unlike `exact`.
- The TypeScript port reimplements Python's `splitlines` and `rstrip` sets; JavaScript's `trimEnd` differs on `\x1c`–`\x1f`.
- Shared hash vectors cover leading and trailing blank lines, indentation, every separator and the `rstrip` edge characters.
- **The equivalence test:** for every converted fixture, plus a mutation corpus of near-misses (a joined line, an inner blank line, trailing spaces, one changed character, a Unicode separator), judge `outputs_match` and observation-hash equality agree.

**What follows from cases-001, unchanged:**
- **Revision.** It is derived from the item's check data and its cases' inputs and hashes. Changed input lines, or a changed *normalised* expected observation, change it, and old passes stop counting. A `.out` edit that only touches judge-ignored trailing whitespace changes neither the hash nor the revision. Both cases are tested.
- **Scoring.** passes/10 over current-revision events with exactly 10 results, in every reader (`mastery.ts`, `mastery-score.ts`, `pager.ts`, `practice-pager.ts`, `practice.ts`); `checkProjection`, `revision.ts` and `projectedItem` already prefer `cases`.
- **Result rows.** A failed case shows its input lines and what the program printed. Cases 2–10 never show the expected output.

**The independent verifier and the leak check** (`tools/export/answer_model.py`):
- independent case derivation reads the opt-in fixture source as well as `cases.yaml`, so a shipped `stdin-cases` item is matched to its derived entry, in the same `lines` format;
- **the independent verifier also checks:**
  - the converted check itself: kind `stdin-cases`, `match: line`, and `answer_format` exactly `{case: sensitive, whitespace: lines}` with its hint;
  - its `cpu_ms`, against the current fingerprint-bound timing entry. The solver stem comes from the repository item (`assets/ex<N>.py`), not from fixture URLs, which no longer ship;
- negative tests: a changed whitespace mode, a stale timing entry and a wrong `cpu_ms` each fail;
- **structural leak checks** on the built `dist/`: no fixture `.out` (or `.in`) file of a converted item is present, and no converted item's projection carries an expected-output field. Structural checks avoid false alarms on common short numbers that legitimately appear in statements and inputs;
- negative tests plant a forbidden `.out` file and an expected field in a converted projection, one of them a short numeric output, and both must fail.

## Global constraints

- **Keyed on the book flags and the opt-in list, never on the book id.**
  - usaco-bronze (`judge`, no `test_cases`) keeps fixtures, verdicts and site behaviour.
  - python-concepts' `cases-check` findings are unchanged.
  - Tests prove both.
- **Short answers stay single-check**, scored 0 or 1 (`answer` is already single-check in `mastery-score.ts`).
  `answer` joins `SINGLE_CHECK_KINDS` in `tools/cases.py` only for consistency; python-concepts has no `answer` items.
- **Short-answer concepts, keyed on `test_cases`:**
  - **Default:** a **unit** short-answer item whose detected concepts are empty is attributed, at export, to its unit's `introduces:` concepts. A unit that introduces none uses the book-owned concepts in its `practices:` (the registry `acsl/curriculum/concepts.yaml`): units 06 and 14 give `code-tracing` and `acsl-pseudocode`; unit 10 adds `grid-2d`.
  - **Authored overrides:** heading metadata `concepts: [ids]` (`concepts: []` for "practises none of them") wins over the default. Phase A authors them wherever the default is wrong. Known cases:
    - unit-00, where only *Tuple Trouble* fits `tuple`, and "Quotient and Remainder", "Glue or Add?", "Trace the Sentinel Loop" and "Count the Tens" fit none;
    - unit-03's non-grid traces: `code-tracing` and `acsl-pseudocode`, without `grid-2d`.
  - **The full per-item attribution table** (units 00–15, each item's concepts and whether default or override) is produced in Phase A, committed as `docs/plans/acsl-cases/companions/acsl-cases-001-attribution.md` and reviewed in the content gate.
  - **Checkpoint short answers are deferred** to `acsl-cases-005` and keep today's attribution (none).
- **Expected outputs are computed, never typed.** A helper writes missing `.out` files from the reference solver and refuses to overwrite an existing `.out` that differs.
- **Content law:**
  - new inputs are original test data, never ACSL contest text;
  - statements do not change, and new inputs respect each statement's constraints;
  - a solver bug exposed by a new case is an erratum, recorded in the plan with an `ERRATA.md` entry.
- **No edits** to `python-concepts/` or design 015.

## Phases

- **Phase A: flags, heading splits, markers and concepts.**
  1. **Flags.** `books.yaml`: `acsl` gains `teaching_markers: true` and `test_cases: true`. The `test_cases` comment gains the fixtures meaning.
     `acsl-check` and the design 009 season structure are unaffected: `tools/acsl.py` reads only `season.yaml`, the manifest `acsl:` block, the heading-cell ladder tags and the checkpoint shape. The judge's at-least-2 rule stays for unlisted units.
  2. **Heading splits** (text-preserving, design 015 D7's migration as site-ux-001 Phase A did it):
     - the 69 embedded `###` lines in 46 cells of 11 units' `lesson.ipynb` each open their own markdown cell, the opening-hook problem statements included;
     - a split cell keeps its id; new cells get stable new ids;
     - `site/ids/acsl.json` holds 82 lesson part keys (`#2` ×65, `#3` ×12, `#4` ×4, `#5` ×1) on the affected cells. Each moved key maps in a new `site/ids/acsl-retired.yaml` to its new cell key, as `tools/export/ids.py` requires. Part keys created by boundaries other than `###` are left as the ID check reports them;
     - none of the 46 cells carries metadata, and no `acsl/site.yaml` `slides.allow` key names a `#k` part (checked again at implementation);
     - a split changes no character of text, proved by a test that joins the cells back;
     - the slide audit and the PDF build pass after the splits.
  3. **Teaching markers:** one `teaches: [id]` per `introduces:` id (19), on the heading cell that opens the concept's teaching section, after the hook. `teaching-check` passes with no `FAIL:`. Each `WARN:` is reviewed and listed in the report.
  4. **Short-answer concepts:** the default, the authored overrides and the attribution table (above), with a test of the default rule and of an override.
- **Phase B: tooling (an Opus subagent).**
  1. The opt-in list, its loader and its validity rule: both flags present, the listed units exist, and `complete: true` requires every unit.
  2. Fixture case rules 1–9 in `tools/cases.py` (`cases-check`), each failing on its own test fixture:
     - the fixture-entry branch of `case_solution` (the solver file);
     - the `.in` → lines rule;
     - the `input`-concept exemption for fixture-built entries only.
  3. The `.out` writer, from `case_runs` stdout, refusing to overwrite a differing `.out`.
  4. Stdin semantics: `sys.stdin` (and `open(0)` where possible) bound to the case's lines in both runtimes (`runner/py/case_norm.py` and `harness.py`, and `answers._CASE_DRIVER`), with python-concepts' stdin case hashes unchanged.
  5. The `lines` whitespace mode, copying `_output_lines` exactly, in `normalise.py`, `normalise.ts` and the case module, with shared hash vectors and the judge-equivalence corpus.
  6. The independent verifier's fixture source and the structural leak checks, with their negative tests.
- **Phase C: export and site (an Opus subagent).**
  1. **Schema 3.1.0** (the `stdin-cases` kind, the `lines` value) and every reader listed in the Decision.
  2. Export: converted items get the `stdin-cases` check and the `cases` array, with no fixture files copied. The classification tag `check-stdin-cases` and the confirmation logs follow. Unconverted fixtures items are unchanged.
  3. `casesProjection` reads `answer_format` and `cpu_ms` from a `stdin-cases` check, with the budget `caseBudget(cpu_ms)`. Timings are measured and kept for converted items.
  4. vitest for each reader on a `stdin-cases` item: the projection's format and budget, the revision, the mastery map, the concept strip, the pager glyph and the result rows.
- **Phase D: units 00–03 to ten cases (content).**
  1. A fresh Opus subagent writes the 105 new `.in` files, boundary-aware: each constraint's edges, the smallest and largest sizes, each branch of the statement.
  2. The `.out` files are written by the reference solvers.
  3. Units 00–03 are added to the opt-in list.
  4. The fixture case rules pass on all 21 items. Each `unreachable.yaml` is justified.
  5. The timing cache is refreshed.
- **Phase E: verification (the named verification phase).**
  - **Unit tests:**
    - each fixture case rule failing on its own fixture;
    - the opt-in validity rules;
    - unlisted units and checkpoints keeping the at-least-2 judge rule and the `fixtures` export;
    - the `input`-concept exemption applying to fixture-built entries only;
    - the `.in` → lines rule;
    - stdin semantics end to end (`input()`, `sys.stdin.readline()`, `sys.stdin.read()`, a blank line, past EOF) in the exporter and the browser runner;
    - python-concepts' stdin case hashes and `cases-check` findings unchanged;
    - `lines` vectors and the judge-equivalence corpus;
    - the `.out` writer refusing a differing overwrite;
    - short-answer attribution (the default and an override);
    - heading-split text preservation and the retired-ID mapping;
    - usaco-bronze's fixtures, export and site behaviour unchanged.
  - **Schema and bundles:**
    - 3.1.0 validates a `stdin-cases` item and rejects an expected-output field on it;
    - other books' bundles are byte-identical once the schema version and `release.content_hash` are normalised, with every item revision unchanged.
  - **Revision stability:**
    - a changed `.in` line, or a semantically changed `.out`, changes a converted item's revision; a trailing-whitespace-only `.out` edit does not;
    - unconverted items, short answers and usaco-bronze items keep theirs byte for byte.
  - **Leak, on `dist/`:** no fixture file of a converted item, and no expected field in its projection. The negative tests (a planted `.out`, and an expected field with a short numeric output) fail as they must.
  - **Site (Playwright, on ACSL converted exercises):**
    - each converted unit 00–03 item's reference solver scores 10/10 in the browser;
    - a wrong program shows "k of 10" and the percentage, a failed case's input lines and the student's output, and no expected output for cases 2–10;
    - a usaco-bronze exercise still shows today's sample-only rows;
    - **the 80% rule:** 7/10 on a core program exercise blocks "done"; 8/10 satisfies it; a wrong core short answer blocks it; a stretch item never blocks it;
    - the concept strip and the mastery map move after a passing check and after a correct short answer;
    - axe on the result rows.
  - `teaching-check`, the slide audit and the PDF build pass for `acsl`.
  - `scripts/ci-local.sh` solo on the final commit, once `pgrep -f ci-local.sh` is empty.
- **Phase F: content gate, report, PR, merge, redeploy.**
  - Both reviewers solve a sample of the converted exercises blind and check the new cases against the statements' constraints.
  - After the merge, redeploy from an up-to-date `main` (the brief's standing authorisation), once `pgrep -f "build-release|deploy-pages"` is empty:
    1. `bash scripts/build-release.sh pdfs-2026-09-30`
    2. `bash scripts/deploy-pages.sh site`
    3. `pnpm -C site e2e:live`

## Notes for the release

- Students' existing passes on the 21 converted items become "passed an earlier version", because the revision changed. That is intended (design 015 D5).
- The post-execution report says so, and so does each converted unit's `teacher-notes.md` (one line).

## Out of scope

- Units 04–15 and the book-complete switch (`acsl-cases-002…`).
- Checkpoint conversion (`acsl-cases-005`).
- Try-its (`acsl-tryit-…`, after `tryit-001`).
- Variant/drill practice: the author's 2026-12-08 question; a separate design, 016, if wanted.
- Statement rewrites. ACSL's program exercises already read input, so design 015's no-input rewrites do not arise. A small domain with fewer than 10 distinct valid inputs is raised with the author by the plan that meets it.

## Plan Review

### Round 1 (f62da068)

- `[codex]` **REJECT** (gpt-6.2-sol). Folded:
  - BLOCKER, the book-wide rule contradicted the staged rollout → the per-unit opt-in list.
  - MUST:
    - fixture revisions ignored contents;
    - the `.out` files leaked hidden expected text;
    - the flag did not reach the site and scoring was decided in several readers;
    - over-budget cases left fewer than ten runnable.

    All four → converted items export as design 015 `cases` items with hashed observations, plus fixture rule 6.
  - MUST, the 69 embedded headings → Phase A.2 splits.
  - MUST, the 80% acceptance test → Phase E's 7/10, 8/10 and short-answer cases.
  - NITs folded: rule 5's sample-output extraction and the coverage execution details (rules 4–5); design v7.3.
- `[opus]` **REJECT** (Opus 5.5). Folded:
  - BLOCKER, no partial conversion and checkpoints already at 10 → the opt-in list, which never counts pairs.
  - BLOCKER, teaching-check → Phase A.2.
  - MUST, short answers had no concepts → the attribution rule (Global constraints, A.4).
  - MUST, the flag was absent from the bundle; MUST, revisions ignored contents; MUST, the scoring readers → the `cases` export.
  - MUST, over-budget cases → rule 6.
  - MUST, unrecorded departures from design 015 → "Recorded extension of design 015" above, and the hashed export.
  - NITs folded:
    - 72 = 68 + 4;
    - a `cases.yaml` is rejected in a fixtures book (rule 7), and the books.yaml comment is updated;
    - "distinct" defined, two runs, and `case_runs` reused;
    - `sample_input` plus a sample-output helper for rule 5;
    - Phase E gains the slide audit, PDF build, revision stability, the unconverted-path test, the schema readers and the budget rule.


### Round 2 (77a608a8)

- `[codex]` **REJECT** (gpt-6.2-sol). Folded:
  - MUST, the bundle representation → the `stdin-cases` check kind, schema 3.1.0 (required), `answer_format` with `hint`, and no fixture files copied.
  - MUST, execution was bound to the notebook cell rather than the judge solver → `case_solution`'s fixture branch runs the solver file, and coverage, hashes and `unreachable` all refer to it.
  - MUST, input override is not fixture stdin → `sys.stdin` (and `open(0)`) bound in both runtimes; prompts recorded as unobserved; tests for blank lines and EOF.
  - MUST, the timing budget → `caseBudget(cpu_ms)` and kept timing entries, with a browser 10/10 test of each reference solver.
  - MUST, the independent verifier and leak → the fixture source in `answer_model.py`, plus structural leak checks with negative tests (including a short numeric output).
  - MUST, the checkpoint attribution → deferred to `acsl-cases-005`.
  - NITs folded:
    - revisions follow normalised observations, and a whitespace-only edit is tested;
    - `lines` pinned to `_output_lines` with full vectors.
- `[opus]` **REJECT** (Opus 5.5). Folded:
  - MUST, the bundle shape → as above, plus the `check-stdin-cases` tag.
  - MUST, the D3 `input`-concept rule would fail every entry → the recorded exemption for fixture-built entries only.
  - MUST, a `sys.stdin` regression → stdin binding as above; the `.in` → lines rule.
  - MUST, short-answer misattribution and an undefined checkpoint rule → authored overrides (unit-00, unit-03 named), the attribution table through the content gate, and checkpoints deferred.
  - MUST, the schema step is required and `lines` must be pinned → both, with the Python separator and `rstrip` sets ported.
  - NITs folded:
    - the split migration's 82 part keys and `acsl-retired.yaml`;
    - the budget rule;
    - rule 2 restated as `case_runs` plus `outputs_match`.


### Round 3 (4d48275a)

- `[opus]` **APPROVE WITH NITS** (Opus 5.5). All folded:
  1. the non-empty hint;
  2. the full reader list, with the `stdin-cases` format entering the revision;
  3. the stdin text flows through `_execute`'s `stdin` argument and `runPrelude`;
  4. the tag and list agreement rule (rule 9);
  5. a note on earlier passes ("Notes for the release").
- `[codex]` **REJECT** (gpt-6.2-sol). Folded:
  - MUST, lossy stdin → canonical `.in` text (rule 8) and byte-exact reconstruction, with tests for empty input, a single blank line, an unterminated last line and mixed reads.
  - MUST, assert stripping and coverage of a transformed program → the verbatim `case_program` branch, with matching filename, trace filter and denominator.
  - MUST, the verifier missed format and timing → it now checks kind, `match`, `answer_format` and the fingerprint-bound `cpu_ms`, with the stem taken from the repository item, plus negative tests.
  - MUST, conflicting authorities → rule 9, the opt-in list being authoritative and disagreement failing both ways (a checkpoint included).
  - NIT, byte identity → bundles compared after normalising the schema version and `release.content_hash`, with item revisions unchanged.


### Round 4 (47f9ab53) — CONSENSUS

- `[codex]` **APPROVE WITH NITS** (gpt-6.2-sol). Every round-3 finding is closed, and the plan is "ready for implementation". Both NITs folded:
  - rule 9 applies to program exercises only (short answers keep `check-answer`);
  - rule 8 reads the file as bytes before newline translation, with a CRLF rejection test.
- `[opus]` **APPROVE WITH NITS** (Opus 5.5). Every fold verified. Rule 8 measured on all 105 existing unit 00–03 `.in` files: none needs migration. NIT folded: rule 8 allows a blank last input line.

## Content Review

### Review 1 (bebbcaf7)

- **Blind solving** (both reviewers wrote solutions from the statements alone and judged them line-exact on all 10 pairs): [opus] 9 items (unit-00 ex13, ex15; unit-01 ex16, ex17; unit-02 ex11, ex14, ex16; unit-03 ex6, ex16) and [codex] 4 items (unit-00 ex2; unit-01 ex15; unit-02 ex5; unit-03 ex6). All passed 10/10, with no disagreements.
- [opus] validated all 210 inputs against their statements' constraints: canonical, distinct and boundary-aware. Both reviewers confirmed the two `unreachable.yaml` excuses.
- `[opus]` **REJECT** (Opus 5.5):
  1. `[FIXED]` MUST: the opener layout regressed in units 00/02 (the 9 split hook cells). → The cells are re-merged to their exact original text and ids. `tools/teaching.py` exempts cell 0 (the opener, rendered whole), and python-concepts' output is unchanged. The never-released keys were dropped.
  2. `[FIXED]` MUST: the result-row input label was unbounded (up to 2,207 characters) and joined with ", ". → `inputLabel` joins with " / ", truncates at 200 characters and shows a line count.
  3. `[FIXED]` NIT: a naive Double Palindromes solution could time out in the browser. → Case 9 is narrowed to 73737..100000 and case 4 to 1..50000; outputs come from the solver, and `cpu_ms` is unchanged.
  4. `[FIXED]` NIT: an `unreachable` excuse could match several lines. → A unique match is required in both paths.
  5. `[FIXED]` NIT: record the unit-00 deviation. → Recorded in the Post-Execution Report.
  6. `[FIXED]` NIT: the "Ran on the sample input." note was missing for `stdin-cases` items. → Added.
- `[codex]` **REJECT** (gpt-6.1-terra):
  1. `[FIXED]` MUST: binary stdin (`sys.stdin.buffer`, `open(0,'rb')`). → `case_norm.stdin_stream`, a TextIOWrapper over BytesIO, is bound in both runtimes and tested against CPython's piped behaviour.
  2. `[FIXED]` MUST: Python-only short answers were credited to `acsl-pseudocode`. → 22 items now take `code-tracing` (plus `grid-2d` where they walk a grid). There are 54 overrides, and a test enforces the rule.
  - It judged the opener split acceptable; [opus]'s restoration was taken instead, and both reviewers approved it in round 2.

### Review 2 (086c64e0) — CONSENSUS

- `[opus]` **APPROVE** (Opus 5.5): every round-1 finding is verified, its blind solution still scores 10/10 on the narrowed cases, all 210 inputs are still valid, and there are no new findings.
- `[codex]` **APPROVE** (gpt-6.1-terra): no open findings. It checked all 19 marker placements, sampled overrides across units 00, 03, 09, 10 and 14, and spot-checked fixture inputs against their constraints.

### Review 3 (ccef7b8a, the merge of origin/main): delta review — CONSENSUS

The branch merged origin/main: cases-003..005, build-release `--after-ci`, site-ux-002 and tryit-001..004. tryit-001 brought schema 3.0.0.
The branch's schema step was rebased to **3.0.0 → 3.1.0**, `CACHE_VERSION` went to 6, and the revision golden and the python-concepts case-hash pin were re-derived on main.

- `[codex]` **APPROVE** (gpt-6.1-terra): no open findings in the integration. The only behaviour changes against main are the intended ones: the opener-cell exemption and the short-answer default.
- `[opus]` **APPROVE** (Opus 5.5):
  - the branch's own changes are re-applied byte for byte, and the two hand-resolved files were checked branch by branch;
  - the schema's changes against main are exactly `stdin-cases` and `lines`;
  - python-concepts behaves as on main: 24 pinned case hashes were re-derived with main's own tools, and the old pin entries are unchanged;
  - revisions are unchanged.
- **Noted for a later plan:** fixture rule 7 bans `cases.yaml` in a `judge` book, so ACSL Try-its need a home other than `cases.yaml` (`acsl-tryit-001`).

## Post-Execution Report

**Shipped: design 015 for ACSL, part 1.** The flags, the per-unit fixture conversion and teaching markers, and units 00–03 converted to ten cases per program exercise.

- **Flags.** `acsl` gains `teaching_markers` and `test_cases`; `acsl-check` and the season structure are unaffected.
- **Lessons.**
  - 60 embedded `###` lines are split into their own cells, in 44 cells across 11 units, without changing their text. Openers are exempt and stay whole, and 61 site part keys are mapped in `site/ids/acsl-retired.yaml`.
  - There are 19 `teaches:` markers. `teaching-check` passes, with 14 `WARN:` lines, each reviewed (code scans finding a concept in a later Python section).
- **Short-answer concepts.**
  - The default is the unit's `introduces:`, or, for units that introduce none, its book-owned `practices:`.
  - There are 54 authored overrides; `acsl-pseudocode` goes only to items that show ACSL pseudocode.
  - The table is `companions/acsl-cases-001-attribution.md`. Checkpoints are deferred to `acsl-cases-005`.
- **The mechanism** (keyed on the `judge` and `test_cases` flags and the opt-in list `acsl/curriculum/fixture-cases.yaml`):
  - fixture case rules 1–9 in `cases-check`;
  - the `stdin-cases` bundle check, under schema 3.1.0;
  - each converted program exercise ships ten stdin cases with hashed observations, and no fixture files;
  - the `lines` whitespace mode, an exact copy of the judge's line-exact rule, in Python, TypeScript and the case module, shown equivalent to the judge on every fixture plus near-miss mutations;
  - verbatim runs of the judge solver;
  - stdin semantics (text, `readline`, binary `buffer` and `open(0)`) bound in both runtimes;
  - an independent verifier with structural leak checks.
- **Unchanged.** usaco-bronze, python-projects and python-concepts: their bundles are byte-identical once the schema version and `release.content_hash` are normalised, every item revision is the same, and python-concepts' case hashes are pinned.
- **Content.** 105 new `.in` files bring all 21 program exercises in units 00–03 to exactly 10 cases. The outputs come from the reference solvers. Two `unreachable.yaml` excuses were accepted in the content gate.
  Double Palindromes (unit-01 ex17): case 9 is narrowed to 73737..100000 and existing case 4 to 1..50000, so that a correct but naive solution fits the browser budget.
- **Accepted deviation** (content gate, [opus] r1 #5): unit-00 short answers 1, 3, 6 and 9 are attributed by the code each one traces (`input-parse`/`str-split`, plus `tuple` for 9), not `concepts: []` as the plan text said. All four trace Lesson 2's `input().split()`/`int()` reading, so the attribution is accurate for the mastery map; *Count the Tens* (12) keeps the full default.
- **Other deviations:**
  - rule 6's size limit is the per-case `.in` + `.out` sum, the same measure as `over_budget`;
  - `cases_book.py` drops `judge`, because rule 7 rejects a `cases.yaml` in a judge book;
  - `io.open(0)`, `builtins.open(0)` and `os.read(0)` bypass the stdin binding; this is recorded.
- **Schema step renumbered (merge of `main`).** This plan was written and gated as the minor step 2.2.0 → 2.3.0. Before it merged, `tryit-001` shipped the breaking step 2.2.0 → 3.0.0 (the `try-it` item kind). The branch was merged with `main`, and its additions (the `stdin-cases` check kind and the `lines` whitespace value) became the minor step **3.0.0 → 3.1.0** on top of 3.0.0, so every "2.3.0" in this plan now reads 3.1.0. The site-check cache version is 6. The revision fixture `items-2.3.0.json` became `items-3.1.0.json` (3.0.0's items plus the two acsl items), and `golden.json` gains a `3.1.0` set computed in Python; no item revision changes across 3.0.0 → 3.1.0.
- **Release note.** Students' earlier passes on the 21 converted items show as "passed an earlier version". Each converted unit's teacher notes say so.
- **Verification:**
  - pytest (the stdin-cases, cases, split, concept, teaching, normalise, runner and case-norm suites, and the slow python-concepts pin);
  - vitest: 657;
  - Playwright:
    - every converted item's reference solver scores 10/10 in the browser;
    - wrong-program rows, the 80% rule, the concept strip and mastery map, and axe;
    - the usaco-bronze rows are unchanged;
    - the structural leak check on the served site;
    - acsl offline;
  - acsl `cases-check`, `teaching-check`, `judge-check`, `site-check`, the slide audit and `build-pdf`.
  - `scripts/ci-local.sh` on ccef7b8a: **ALL GREEN** (2026-12-11). It ran 269 site/site-sw/lighthouse, 25 PWA and 10 hooks e2e tests and 5 solver shards, on ports 4891/4892 in parallel with another session's run, by user decision.
- **Follow-ups:**
  - `acsl-cases-002…`: units 04–15, including the three items with more than 10 cases;
  - `acsl-cases-005`: the checkpoints, with short-answer attribution;
  - `acsl-tryit-…`: Try-its, after `tryit-001`;
  - "Practice more" drills: a design 016, if the author wants one.
