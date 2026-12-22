# Plan sav-001 — Short-answer variants: the mechanism, and ACSL Units 01 and 05

**v4.1** (2026-12-22) folds the round-4 nits. **Plan gate CLOSED (consensus, round 4).**
**v4** (2026-12-22) folded plan-review round 3 ([codex] REJECT, [opus] APPROVE WITH NITS): exact equality with a variant-free projection replaces text matching in the leak audit.
**v3** (2026-12-22) folded plan-review round 2 ([codex] REJECT, [opus] APPROVE WITH NITS).
**v2** (2026-12-22) folded plan-review round 1 ([codex] REJECT, [opus] REJECT).
**v1** (2026-12-22) was the first draft.

**Origin:** the author, 2026-12-15 ("short-answer variants"), with the choices of 2026-12-17: generators, and a pilot before the rollout.
**Design:** design 018 v13.2 (approved; this plan's branch carries it).
**Autopilot** per AGENTS.md.

## Goal

A student on an ACSL short answer in Unit 01 or Unit 05 can press "Try other values", get the same question with new values, and check an answer to it.
It is practice only. No answer, generator or hidden source reaches the site, and no saved progress changes.

## Survey (on `main` at `682ce6a8`)

- **Items.** 19 in Unit 01 (18 exercises and the Try-it `u01t01`) and 18 in Unit 05 (17 and `u05t01`), all `check.kind: answer`.
  - Their statements hold only paragraphs, soft line breaks, one bullet list (e-052), inline code and `**strong**`. There is no table, fence, image, link, math, comment, escape or entity.
  - None has `also_check`, an alias or a non-default `whitespace` in its format.
- **Export.** `export_book` (`tools/export/bundle.py`) builds each item's dict through `export_item`, for exercises and for the unit's Try-its. `_finish` validates the schema (3.2.0) and writes.
- **Canonical answers:** `answers.canonical_text` and `answers.format_hash` (`tools/export/answers.py:403,503`).
- **Audit:** `answer_model.py`: `TIES`, `tie_of`, `REPEATS`, check 2's counted strings, check 4's hashes, check 6's prose.
- **Site.** Each item has a check projection route (`practice/check/[item].json.ts`). `practice.ts` wires 017's controls only when the item has a code editor, and a typed item's form submits to `onAnswer`, which records progress. The self-check boxes are recorded by a document-level listener in `progress-page.ts`.
- **Notebooks:** `execute_notebooks` (`tools/notebooks.py`) takes `root` and runs each kernel in its entry directory. Unit 05's `verify` cells import `assets/verify/bsf_eval.py`.

## What this plan leaves to later plans

The design covers every ACSL unit. This plan builds what the pilot's 37 items use and **fails closed** on the rest, so nothing half-supported can ship.
`variants-check` FAILs an item that needs any of these. The plan of the first unit that uses one adds it, with its design 018 §3 fixtures:

| Design 018 feature | Added by the plan for |
|---|---|
| `program.output`, the exported `**Input**` selector and Input-fence slots | Unit 00 |
| Slots in table cells; `answer_in_prompt: fixed` and `choices` with `choice_spans` | Unit 12 |
| **Registering** a statement that holds math, fences, images, containers, comments, escapes or entities, with the parity fixtures of the site's custom Markdown rules | the first unit whose statement has one |

This table limits which statements can be **registered**. It does not limit the leak audit, which covers every field of the book (Part 2.4).
Aliases, `exact` and `lines` **are** implemented and tested in the matcher here, so later units inherit a complete own-answer guard.

## Part 1: `tools/variants/` (Python core)

1. **Dependency:** `markdown-it-py`, pinned exactly in `pyproject.toml` and `uv.lock`.
2. **`draw.py`:** the sampler. `Draw(seed)` over `random.Random(int)`, using `getrandbits` only: `below(n)` by rejection, `pick(seq)`, `bits(k)`. Golden vectors in the tests.
3. **`spec.py`:** loads and validates `variants.yaml` (D2): `complete`, and per item either `exempt` with a reason, or `generator`, `params`, `bind` (`text`, `as`, `at`, `keep`, `pattern`), `example`, `invariants`, `answer_pattern`, optional `count` (4..10, default 10) and `answer_in_prompt: slots` with a reason. Unknown keys, unknown item ids and unlisted short answers of a `complete` unit FAIL. A `pattern` with `.`, a whitespace class, a negated class or unbounded repetition FAILs.
4. **`markdown.py`:** the visible text and slot placement (D3.1).
   - Parses `statement_md` with the site's options (`html: false`, tables and strikethrough as the site has them).
   - **Supported tokens only:** paragraph, bullet and ordered list, `text`, `softbreak`, `hardbreak`, `em`, `strong`, `code_inline`. Any other token type, a backslash escape or an entity FAILs with the item and the construct.
   - The token list alone cannot see the site's custom syntax, which plain parsing leaves as ordinary text. So a **source-level scan** runs first and FAILs `$` math, `<!--` comments, `:::` containers, raw `{=…}` spans and any `<`.
   - **Offsets:** each inline block's content lines are located in their source lines (a content line is a suffix of its source line, after the indent or list marker). Child tokens are then located in order. The text between two tokens must consist only of the delimiters of the tokens it separates, or the item FAILs. For the supported tokens this gives the same result as the design's segment lists, and every step is checked.
   - **Independent check of the placement:** after substitution the variant is parsed again. Its token sequence must equal variant 1's with exactly the slot runs replaced (D3.1). A wrong offset cannot pass this.
   - Returns the visible text and each character's provenance (slot name, or fixed).
5. **`match.py`:** the grader-equivalent matcher (D3.1): every `WORD`-aligned span, any length, base subscripts split from their digits, and in `exact` and `lines` modes every position inside a whitespace run. Each span is normalised on its own with `tools/export/normalise.py`.
   - It serves the own-answer guard on one item's short texts, so the exhaustive search is cheap.
6. **`confine.py`** and its child entry point: runs a generator family in a subprocess, in a temporary directory holding only `acsl/variants/*.py`, the sampler and a JSON request, with `sandbox_env()`, a 20 s timeout and the audit hook with the design's exact event list (D10). The request carries the item's `params`, `example`, `statement_md` and the seeds. It never carries an answer. The reply is JSON.
7. **`build.py`:** the generation loop (D3.1–D3.4), returning for each item its variants `2…K` (values, statement, answer), or findings.
   - Checks before drawing: `check_params`, the binding keys, protected operator spans, the title check, the invariants on `example`, and `answer(example)` equal to the authored canonical text exactly.
   - A draw is retried when it is a duplicate, violates an invariant, has no unique answer or shows its own answer. After 1000 attempts the build FAILs.
   - A value outside its `pattern`, or an answer outside `answer_pattern`, FAILs at once.
   - No drawn slot value may contain a lexicon entry (keywords as `WORD` tokens, symbols and subscripts by character). This is checked on the values, besides the protected source spans.
   - The K variants must be distinct as **rendered** statements, and at least half the answers must differ from variant 1's.
   - `boundaries(params)`: per item, a fixture that violates an invariant or has no unique answer is dropped. An item left with none FAILs.
   - The result records the sequence of rejected attempts and their reasons, so a test can require the export and the audit to reject identically.
   - The seed is as D3.3 states. The parent computes it, so the child cannot choose it.
8. **`check.py`:** `variants-check` in `tools/checks.py` and `tools/cli.py`.
   - Runs the build for every opted-in unit, then the static independence scans of D10: generator imports and path literals; and solution notebooks and `assets/verify/**` for imports of `acsl/variants`, and for absolute or escaping paths.
   - `--list --prompts` and `--list --answers` write to the gitignored `build/variants/`. The prompts file lists each item's drawn variants and boundary fixtures under opaque row numbers, with no answers.
   - A `variants.yaml`, or a `variants/` generator package, in a book without `answer_variants` FAILs. This presence check is **registry-wide**: it runs once in the registry step of `scripts/ci-local.sh` (step 1), over every book of `books.yaml` whatever its content model or flags. The per-book loop skips aio books and unflagged checks, so it could not see one.
9. **`books.yaml`:** `answer_variants: true` on `acsl`, and its line in the header comment and in `tools/books.py`. In `scripts/ci-local.sh` step 1 the flag joins both hard-coded lists: the emitted flags (or `has_flag` never sees it) and the flags forbidden to an aio book. `scripts/ci-local.sh` runs `variants-check` beside `cases-check` for a flagged book.
10. **Caching:** `tools/export/check.py`'s `cache_key` gains `uv.lock` and `CACHE_VERSION` is bumped, so a `markdown-it-py` update never reuses stale findings.

## Part 2: export and audit

1. **Schema 3.3.0:** an item's optional `variants`: 3 to 9 rows of exactly `{n, statement_md, hash}`, allowed only when `check.kind` is `answer` and `kind` is `unit` or `try-it`.
2. **Export:** `export_book` attaches `variants` after `export_item`, from `build.py`. A finding is an `ExportError`. `hash = answers.format_hash(f"{key}#v{n}", answer, format)`.
3. **Hidden sources:** `tools/publish.py`'s `is_hidden_solution_file` also refuses `variants.yaml` and any path with a `variants` directory part **below the book root**. An absolute path is made relative to its book first, so a checkout under a directory named `variants` hides nothing. The predicate gets no root, so it takes the nearest ancestor holding `books.yaml`. A relative path is already below its book (`bundle.py:154`, `probe.py:237`). The generator sources join the audit's hidden code corpus.
4. **Audit (`answer_model.py`), as D3.6:**
   - **Equality:** variant statements become the tie "variant statements" in `TIES`, `tie_of` and `REPEATS`. The audit regenerates every variant itself, and requires each shipped `statement_md` to equal its own reconstruction.
   - **Counting (D3.6 step 2):** once equality holds, a variant statement adds no counted text of its own.
     - A hidden text wholly inside a slot value is allowed in that slot. An operand `01101` that is another item's authored answer is legal.
     - A hidden text that straddles a slot edge is counted, unless **that hidden text itself** occurs across the same slot edge in the authored statement.
     - Check 6 leaves tied statements out of its shipped text.
   - **Generated answers: exact equality with a variant-free projection.** The audit rebuilds the bundle from the repository in process with variants switched off, through `export_book`'s own steps, so no generated answer exists anywhere in it. It does not run the probe again: each lesson cell's probe result (status, prelude, files) is taken from the shipped bundle and passed in, because prediction cards and file lists are built from those results.
     - Every field of the shipped bundle, by its pointer, and every copied file must be **identical** to the projection's. The only exceptions are the items' `variants` (held by equality with their reconstruction, above) and `book.json`'s `release` object. The shipped `release.tag` is passed in, so `pdfs` compares equal. A pointer present on one side only FAILs.
     - The passed-in probe results are held by the existing ties: statuses are enums, preludes are keys, files are tracked paths.
     - The projection takes about 90 s for ACSL with its other checks, so one projection is built per audit run, cached per test session, and never rebuilt per test.
     - The projection is assembled in memory: the assembly is split from `_finish`, which writes `build/site-report/` and the timings, and only the assembly runs here. It runs only for a book with `answer_variants`.
     - For every field outside `variants`, this implies design 018 D3.6 step 2 and is stronger. Identical text contains a generated answer exactly as often as the authored text does, under **any** spelling, alias, Markdown mode or literal display. So the audit needs no matcher, no table of rendered fields, no short-token rule and no baseline count for generated answers, and it cannot raise a false positive.
     - **A deliberate narrowing:** one item's generated answer that happens to straddle a slot edge in another item's variant statement is not counted. That statement equals its reconstruction, so such a match is a coincidence, not a leak. Authored hidden texts that straddle are still counted, as above.
     - Checks 1, 2 and 6 keep their own baselines for the authored hidden material.
   - **Hashes:** check 4 recomputes every variant row's hash.
   - **Inventory:** the shipped rows are exactly the registered items' `2…K`.
5. **Verifier view (D10):** for a book with `answer_variants`, `exec_solutions_findings` runs from a temporary copy of the working tree (`git ls-files -z --cached --others --exclude-standard`, minus deleted paths, `**/variants/**` and `variants.yaml`), through `execute_notebooks`' existing `root`.

## Part 3: the site

1. **Types and view model.** `Item.variants` in `types.ts`. `entry.ts` gives a typed item `answerVariants: { href, version, total } | null`. It is null on a checkpoint, and without `variants`.
2. **`lib/answer-variants.ts`:** `variantsFile(item)` builds the strict envelope `{version, answer_format, variants: [{n, statement_html, hash}]}` (D4). The practice page, the reading view and the route all call it, so the page and the file cannot disagree. `version` is the SHA-256 of the canonical JSON of the rest.
   - The route is `practice/variants/[item].[version8].json.ts`.
   - `statement_html` uses the statement's own renderer.
3. **`PracticeItem.astro`:** for `answerVariants`, the section carries `data-variant-version` and `data-variants-href`. The answer form's block gets 017's values label (the live region), "Try other values", "Back to the example", a "Check these values" submit button and the feedback line. An item without `answerVariants` renders exactly as before.
4. **`practice.ts`:**
   - The form's one submit handler dispatches on `ctx.selected`: a variant goes to `onAnswerVariant`, variant 1 to today's `onAnswer`. `onAnswerVariant` never calls `recordCheck`, `addAttempt`, `checkStarted` or `checkEnded`.
   - A switch swaps the `.statement` element's content (variant 1 restores the saved original nodes), clears the answer box and the verdict, and is refused while busy. The first fetch holds the busy state, so switching and submitting are locked.
   - A 404, or a `version` that differs, keeps variant 1 and shows "Reload the page to try other values". Any other failure keeps the current version and shows 017's error line.
   - On a variant the answer slot and any `also-check` list are hidden. A reveal that lands late stays hidden until variant 1 returns.
   - Feedback uses 017's store, with `revision` set to `<item revision>|<version>`.
5. **`progress-page.ts`:** the checklist listener ignores a box whose item section is on a variant (`data-on-variant`).
6. Labels and styles are 017's.

## Part 4: content

1. **Generators** `acsl/variants/base.py` and `acsl/variants/bits.py`, and `lexicon.yaml`, by a fresh Opus subagent working **only** from a snapshot (D10): each item's id, statement, title and answer format, the sampler, and the interface in D2. It sees no solution, no `assets/verify`, no `answer_md` and no repository path. The dispatch is recorded below.
   - `base.py` families: `to_decimal`, `convert` (between bases 2, 8, 16, and base 10 to base 7), `add`, `subtract`, `times_digit`, `largest`, `colour_channel`, `colour_inverse`, `count_ones`, `fraction_to_decimal`, `fraction_to_binary`, `mystery_base`.
   - `bits.py` families: `evaluate` (a parser and evaluator for the statement's own expression, with its operators fixed) and `solve` (all x, by exhaustive search, as a list, a pattern or a count).
   - Each family has `sample`, `answer`, `check_params`, `boundaries` and its named invariants.
   - The pilot lexicon lists the bit-string keywords and symbols, the base subscripts, and Unit 01's `+`, `×` and `−` (U+2212). It leaves out ASCII `-`, `/` and `.`, which are parts of the pilot's numerals (`-11`, `11/16`, `0.34`). Unit 04 uses `-` and `/` as operators, so its plan scopes them per unit.
2. **`variants.yaml`** for both units, `complete: true`, by the active session. Each item names a domain invariant, and a teaching-point invariant where its title states one: "Different Lengths", "Round and Round", "Lost Off the Edge", "One Pattern".
   - **Every variant's answer fits the item's shipped hint.** e-008, e-014 and e-016 say "a number", because their authored answers start with 1; the other bit-string items say to keep the 0s on the left. So these three take the invariant `leading_one_answer` and an `answer_pattern` that starts with `1`. Changing the hint instead would change the item's revision, and so its saved progress.
   - **Slots take whole numerals as a reader sees them:** a shift amount with its hyphen (`-11` of `LCIRC-11`), a fraction as one slot (`11/16`), a point numeral as one slot (`0.34`). Otherwise short authored answers such as `-2` and `7/16` would straddle a slot edge and be counted.
   - Domain bounds follow what the lesson before the item teaches: no negative difference; e-074 and e-076 keep their digit counts; `solve` items have at least one solution, and at most as many as fit the answer format comfortably (8).
3. **Two statements reworded** (D1): Unit 01 e-054, "The colour `#1E90FF` is a bright sky blue." becomes "A web page uses the colour `#1E90FF`." The description would be false for other values. Unit 01 e-078, "Write 11/16 in base 2." gains ", with no extra 0s at the end" (content gate, round 2). Their answers, checks and revisions do not change. The released PDFs keep the old sentences until the next PDF release.

## Part 5: tests

**pytest** (`tests/test_variants_*.py`, on a small fixture book plus the real units):
- the sampler's golden vectors;
- `spec.py`: each rejection in Part 1.3;
- slots: `LCIRC-11 1011001` with the amount and operand bound; an unmatched `*` beside a slot; a value that turns a line into a list item (`1.`); a value that changes a code span's edge spaces; u01t01's two `1C5`s; an unaccounted occurrence, overlapping slots, a slot over part of an operator, a binding covering `10110₂`, `OR` not found inside `XOR`; a two-line paragraph and a list item; a slot in a link destination, a fence, math, an escape, a comment, a container, a raw `{=latex}` span (each FAILs as unsupported);
- the own-answer guard, on the page's own texts (the title and hint read literally, the statement as rendered): a hint example (`00110` for a 5-bit XOR), the title, fixed text, a slot, `3 **2** 7`, a match across a slot edge, a multi-token answer; aliases, overlapping aliases and repeated multi-token aliases; `exact` and `lines` whitespace;
- the loop: disagreement with an authored answer, an invariant false on the example, a `None` answer retried, exhausted retries, a malformed value or answer failing at once although the next draw is valid, a lowercase hex row, duplicates, half-differ, an unbound key, a changed base (`check_params`);
- confinement: a generator that opens a repository file through a path assembled at run time, lists a directory, starts a process, or imports a verifier; and an ordinary generator passes;
- independence scans in both directions; the operator literal `"/"` passes;
- the verifier view: generators absent, for a `verify` cell and for the subprocess helper it starts; an uncommitted notebook edit present, a new unignored verifier file present, a deleted file skipped;
- the audit: a poisoned statement; a generated answer planted, one at a time, in another item's hint (plain, and as `<!-- 10101 -->`), in a checklist entry (`[x]: 10**101**`, which only inline rendering shows), in a lesson table, in a lesson fence and in a copied file (the fixture book supplies one, since ACSL ships none); a generated `8` planted in a hint beside a source heading `## Exercise 8`; a field on one side only; and the unmodified ACSL bundle passes, its 148 prediction cards included;
- a slot's example value that occurs in the title; a negative octal difference; an answer that reaches the prompts-only listing;
- slot edges: a hidden text straddling one, allowed and refused; `-2` and `7/16` wholly inside a slot, allowed; an allowed repeat of fixed text ("in base 10"), an operand equal to another item's authored answer, a wrong and a swapped hash, a missing and an extra row, a shipped generator or `variants.yaml`;
- a slot value holding a lexicon entry, a negated or unbounded `pattern`, boundary fixtures dropped by an invariant, an item left with none, two variants equal once rendered;
- the export and the audit reject the same attempts in the same order (a fixture whose first draw renders as its own answer);
- the flag gate through the registry step, for an unflagged py4kids book and for an aio book; and `complete` coverage;
- determinism: two ACSL exports in fresh processes under `PYTHONHASHSEED` 0 and 1 are byte-identical.

**vitest:** the salted hash on shared Python vectors; the envelope's exact keys; `version` changes for a renderer-only and a format-only change; variant 1 rendered by the same path equals the page's statement; the store with a changed version; and, on the built `dist`:
- each variant's HTML has the visible text the export computed (a vector file written by the export beside `site/content`; a missing or stale file FAILs the test, never skips it), and equals the rendering of its bundle statement;
- the delivered rows, format and version equal those recomputed from the bundle;
- the authored inventory, the pages' versions, the delivered files and the offline-manifest entries are equal sets;
- each of those comparisons against an independent expected projection FAILs on a mutated copy: a swapped hash, a dropped alias (on a synthetic registered item that has one, since no pilot item does; the unmodified projection must pass first), a stale extra file, a page naming another version;
- the poisoned-bundle leak test plants a generator, a `variants.yaml` and sentinel answers.

**Playwright** (`site/e2e/answer-variants.spec.ts`): every item of design 018 §3's list that applies to the pilot, on e-012, e-052, e-054 and the reading view's u01t01, with the locked odd exercise e-040 for the zero answer requests. Controls are absent on a checkpoint question and on a short answer of another unit. The also-check rule is tested on a page with an injected list, since no pilot item has one. Axe runs in light and dark. The offline test (download ACSL, disconnect, reload, use a variant) goes in `site/e2e-pwa/`, whose configuration runs the service worker; the main suite blocks it.

## Phases

- **Phase A:** Part 1 with its tests (an Opus subagent). It delivers the interface that Part 4's snapshot needs first.
- **Phase B:** Part 2 with its tests (an Opus subagent).
- **Phase C:** Part 4: the generators (a separate fresh Opus subagent, from the snapshot), then `variants.yaml` and the rewording (active session).
- **Phase D:** Part 3 with its tests (an Opus subagent).
- **Phase E: verification (the named verification phase).**
  - Against a build of the merge base: every item revision, check projection and `mastery.json` is byte-identical. The bundles differ only in the `variants` fields, e-054's and e-078's statements, the schema version and the release hash.
  - `variants-check --list`: the active session reads every prompt against its lesson.
  - Screenshots at phone width, in light and dark: one item of each shape.
  - `scripts/ci-local.sh --all-books`, alone.
- **Phase F:** the content gate, the post-execution report, the PR, `scripts/pre-merge-guard.sh --pr`, squash-merge, redeploy (`build-release.sh pdfs-2026-12-10 --after-ci`, `deploy-pages.sh runner` and `site`, `e2e:live`).

**The content gate** adds design 018 D9's blind solve. Each reviewer gets only the prompts listing, solves at least two drawn variants of every item and every boundary fixture, and records the answers in this plan before the answers listing is opened. Each reviewer also reads the invariants against the lesson, and the code against the design.

**Order with export-001:** the determinism test relies on export-001's probe fix, so this plan merges after it.

## Out of scope

- Every ACSL unit but 01 and 05, and the features in the table above.
- Interpreters for pseudocode, LISP and assembly: the author's decision (design 018 D9.3), asked before those units.
- Variants for checkpoints, program items and other books; mastery credit; worked solutions for variants.
- New concepts, exercises or changed answers. This plan ships no new unit, project or checkpoint. Its verification phase is Phase E.

## Dispatch record

- Phase A (Part 1): an Opus 5.6 subagent, 2026-12-22, in this branch's worktree.
- Phase C generators: a separate fresh Opus 5.6 subagent, 2026-12-22, given only a snapshot directory with each item's id, title, statement and answer format, and the interface, and told to read nothing outside it. It reports that it did not; its session also held the project instructions and memory index, which contain no answer.
  - Its answers to all 37 authored questions matched the authored hashes on the first comparison. It was then asked, with no answer shown, for more boundary fixtures: nine items had none that kept their invariants.
  - It also drafted the bindings, params and invariants. The active session wrote them into the two `variants.yaml` files, read every drawn variant, and changed no value rule.
- Phases B (Part 2) and D (Part 3): two Opus 5.6 subagents in parallel, 2026-12-22, on separate directories (`tools/` and `tests/`; `site/`).

## Plan Review

### Round 4 (76596018) — CONSENSUS

- [codex] gpt-6.3-astra: **APPROVE WITH NITS** (1 Should Fix, 1 Nit). All round-3 folds close, and equality satisfies D3.6 for the pilot. Folded in v4.1:
  1. `[FIXED]` The token list cannot see the site's custom syntax → a source-level scan refuses it first (Part 1.4).
  2. `[FIXED]` Three fixtures named: an example value in the title, a negative octal difference, an answer in the prompts listing (Part 5).
- [opus] Opus 5.6: **APPROVE WITH NITS** (3 Nit). It rebuilt ACSL with the shipped probe results passed in: all 21 documents byte-identical, the 148 prediction cards and `content_hash` included. The lexicon rule holds on all 37 statements. Folded in v4.1:
  1. `[FIXED]` The projection must not run `_finish`; the exemption is `release` alone (Part 2.4).
  2. `[FIXED]` "Implies D3.6" narrowed to fields outside `variants`, with the narrowing recorded (Part 2.4).
  3. `[FIXED]` The projection runs only for books with `answer_variants` (Part 2.4).

**Plan gate closed:** [codex] APPROVE WITH NITS, [opus] APPROVE WITH NITS; no `[OPEN]` items.

### Round 3 (bbd96293)

- [codex] gpt-6.3-astra: **REJECT** (1 Must Fix, 1 Should Fix). Its round-2 finding 2 and 3 and all of [opus] round 2 close; the practice boundary, dispatch and Phase E are sound. Folded in v4:
  1. `[FIXED]` Checklists render inline Markdown, so `[x]: 10**101**` shows an answer that block parsing loses → no matching at all: every field equals a variant-free projection exactly (Part 2.4). `audit_text` and the field table are gone.
  2. `[FIXED]` A Markdown-split fixture sat in a hint, which is literal → fixtures restated for equality, where any planted text fails (Part 5).
- [opus] Opus 5.6: **APPROVE WITH NITS** on v3 (2 Should Fix or lower, 1 Must Fix against the v4 draft it saw in the worktree). It ran the projection: all 2474 counted fields and the copied files match the built bundle. 400 random draws for each of the 37 items gave no straddle. Folded in v4:
  1. `[FIXED]` With the probe off, the 148 prediction cards vanish and a clean bundle fails → the shipped probe results are passed into the projection (Part 2.4).
  2. `[FIXED]` A lexicon with ASCII `-`, `/` or `.` would refuse the whole-numeral slots → left out for the pilot (Part 4.1).
  3. `[FIXED]` The field table's site references → moot, the table is gone.
  4. `[FIXED]` The projection takes about 91 s → built once per audit run and test session (Part 2.4).

### Round 2 (66e825a8)

- [codex] gpt-6.3-astra: **REJECT** (2 Must Fix, 1 Should Fix). Folds 1, 3, 4 and 5 of its own and 2–7 of [opus] close; the families cover all 37 items; confinement, reconstruction and the isolation of progress are sound. Folded in v3:
  1. `[FIXED]` Parsing a literally shown field as Markdown hides `<!-- 10101 -->` in a hint → each field is read as the page shows it, by one table that a test ties to the site (Part 2.4).
  2. `[FIXED]` The aggregate baseline leaves slack from stripped headings → a per-field comparison with a fresh variant-free projection (Part 2.4).
  3. `[FIXED]` Fixtures named: list markers, code-span spaces, an unmatched delimiter, a verifier's subprocess, a synthetic aliased item (Part 5).
- [opus] Opus 5.6: **APPROVE WITH NITS** (1 Should Fix, 3 Nit). It prototyped `audit_text` over the real bundle: 1.2 s, no false positive for any answer-shaped token. Folded in v3:
  1. `[FIXED]` The straddle rule had two readings, and the strict one failed pilot content → the strict rule is stated, and slots take whole numerals (`-11`, `11/16`) (Parts 2.4, 4.2).
  2. `[FIXED]` The flag joins both hard-coded lists of CI step 1 (Part 1.9).
  3. `[FIXED]` How the hidden-path predicate finds the book root (Part 2.3).
  4. `[FIXED]` False positives are settled in Phase C, when the answers exist (Part 2.4).

### Round 1 (e4017d32)

- [codex] gpt-6.3-astra: **REJECT** (3 Must Fix, 2 Should Fix). The Survey, the generator families' coverage, the integration points and the isolation of scored progress are confirmed. Folded in v2:
  1. `[FIXED]` `PUBLIC_WORD` exempted most generated answers from the leak audit → removed; the baseline count decides; a five-bit planted-hint fixture (Part 2.4, Part 5).
  2. `[FIXED]` The audit needs every Markdown construct of the book → a separate tolerant `audit_text`, applied alike to bundle and baseline; the strict parser only registers statements (Parts 1.4, 2.4).
  3. `[FIXED]` CI never looked for `variants.yaml` in unflagged or aio books → a registry-wide presence check in step 1 (Part 1.8).
  4. `[FIXED]` Missing checks → lexicon entries in drawn values, narrow patterns, boundary filtering, distinct rendered statements, slot-edge fixtures, identical rejection sequences (Parts 1.3, 1.7, 5).
  5. `[FIXED]` The offline test sat where workers are blocked → `site/e2e-pwa/`; delivered-file mutations named (Part 5).
- [opus] Opus 5.6: **REJECT** (1 Must Fix, 3 Should Fix, 3 Nit). It prototyped the offset method: correct on all 37 statements. The verifier view and the practice boundary are confirmed. Folded in v2:
  1. `[FIXED]` The audit could not be built from the strict module, and every-length spans cost about 35 million comparisons → as codex 2, with equal-length spans for collapse formats without aliases (Part 1.5).
  2. `[FIXED]` Counting slot values would fail valid operands → allowed inside their slot; only straddles count (Part 2.4).
  3. `[FIXED]` `PUBLIC_WORD` → as codex 1.
  4. `[FIXED]` Three "a number" hints mislead for answers starting with 0 → `leading_one_answer` on e-008, e-014 and e-016 (Part 4.2).
  5. `[FIXED]` The site-check cache ignored `uv.lock` (Part 1.10).
  6. `[FIXED]` A checkout under a `variants` directory → matched below the book root (Part 2.3).
  7. `[FIXED]` A missing vector file FAILs the site test (Part 5).

## Content Review

### Round 3 (c037f9ea) — CONSENSUS

**Blind re-solve** of the two items whose rows changed (e-048, e-078; 25 rows): [codex] gpt-6.1-terra and [opus] Opus 5.6 each agree on all of them.
Every row of the final listing (514: 331 drawn variants and 183 boundary fixtures) has now been solved blind by both reviewers.

- [codex] gpt-6.1-terra: **APPROVE WITH NITS** (1 Nit). Its four findings close.
  1. `[WONTFIX]` No test of e-078's wording → `check_params` already refuses the build without that sentence.
- [opus] Opus 5.6: **APPROVE WITH NITS** (1 Nit). Its solver agrees on every row and on 4,000 seeds each for e-048, e-074, e-076 and e-078.
  1. `[FIXED]` The plan named only e-054's rewording → e-078 added in Part 4.3 and Phase E.

**Follow-up (not this plan):** the answer hints of Unit 05 e-008, e-014 and e-016 ("a number" for a bit string) and Unit 01 e-048 (whether to write the base subscript). A hint is part of the item's revision, so changing one resets its saved results.

**Content gate closed:** [codex] APPROVE WITH NITS (Unit 05 and site APPROVE), [opus] APPROVE WITH NITS; no `[OPEN]` items.

### Round 2 (8f2e1042, 54f28b6a)

**Blind re-solve** of every item whose rows changed: 101 rows at 8f2e1042, then e-016's 13 rows at 54f28b6a.
[codex] gpt-6.1-terra and [opus] Opus 5.6 each agree on all of them. Folded:

1. `[FIXED]` [opus] With the direction rule, e-016's nine versions had only four different answers → both moves go one or two places (six different answers); a test holds at least five.

**Code and content review.**

- [codex] gpt-6.1-terra. One whole-scope session again ended without a verdict (not counted). Three small sessions with their material pasted in full replaced it. (A first pair of content packets held only the Try-its, by a packet error of the active session; those approvals are not counted.)
  - Unit 05, all 18 items and `bits.py`: **APPROVE**.
  - Unit 01, all 19 items and `base.py`: **REJECT** (1 Must Fix, 2 Should Fix):
    1. `[FIXED]` e-078: `0.10110` is as right as `0.1011`, but only the shortest form is accepted → the statement now ends ", with no extra 0s at the end". The statement is not part of an item's revision, so no saved result resets.
    2. `[FIXED]` e-048 drew `1011₂ + 110₂`, the lesson's Example 9 → `not_taught`. A search of every drawn version against both lessons found no other repeat.
    3. `[FIXED]` e-076 could draw the lesson's `0.4C₁₆` → `not_taught`.
  - Tools: **REJECT** (1 Must Fix):
    1. `[FIXED]` The class `[ ]` passed the narrow-pattern check, because Python parses it as a plain literal → any whitespace in a slot pattern is refused.
- [opus] Opus 5.6: **APPROVE WITH NITS** at 54f28b6a. Its rewritten solver agrees on every row and on 4,000 seeds per changed item; no invariant starves a draw; both `[WONTFIX]` reasons accepted. Folded:
  1. `[FIXED]` The blind-solve record must cover the redrawn rows → this section and round 3's.
  2. `[FIXED]` The single-character whitespace class → as codex.
  3. `[FIXED]` Only two items' direction rule had a test → a test holds it on all six.

### Round 1 (16123b00)

**Blind solve**, from a directory that holds only the prompts-only listing and the two student lessons.
Each reviewer answered all 531 rows (331 drawn variants and 200 boundary fixtures) before any comparison; a script then compared them with the answers listing.

- [codex] gpt-6.1-terra: 531 of 531 agree.
- [opus] Opus 5.6: 531 of 531 agree. No row is ambiguous, lacks a solution or uses anything untaught. Folded:
  1. `[FIXED]` In e-016, five of the nine drawn versions circulate 6 bits by 3, where the wrong direction gives the right answer; other items had single cases → a `direction_matters` invariant on the six items whose example meets it. e-032 stays: its authored values do not meet it either.
  2. `[FIXED]` e-024 could have the answer `00000` at sight → `solutions_mixed`.
  3. `[FIXED]` e-074 could draw 0.24₈, which the lesson works out in full → `taught: ['0.24']` and `not_taught`.
  4. `[WONTFIX]` e-008, e-014 and e-016 say "Answer format: a number" for a bit string (also [codex]) → the authored items' existing hint, and their answers always start with 1. A new hint changes the item's revision and so its saved results; recorded as a follow-up.

**Code and content review.**

- [codex] gpt-6.1-terra: a first session read only part and gave no verdict (not counted). Two scoped sessions followed. Site: **APPROVE**. Tools: **APPROVE WITH NITS** (1 Should Fix), stating that it had not read every file in full, so round 2 covers the rest and the content rules.
  1. `[WONTFIX]` Boundary fixtures are not held to the own-answer rule → design 018 D3.5 exempts them: they never ship.
- [opus] Opus 5.6: **APPROVE WITH NITS** (3 Nit). Its own solver agrees on all 531 rows and on 37,375 further draws; 1,693 planted answers were all caught; the bundles of all six books differ only as planned. Folded:
  1. `[FIXED]` A slot pattern could take wide ranges, whitespace in a class or huge repeats → refused (at most 16 repeats; a range stays within one kind of character).
  2. `[FIXED]` `solve.boundaries` listed repeats → removed.
  3. `[FIXED]` The audit did not see a stray file in the bundle directory → a finding for any file that is neither a document nor a copied file.

## Post-Execution Report

Branch `feature/design-018-short-answer-variants`, with main at `daa4dfbe` (export-001) merged in.

### What shipped

- **Phase A** (`294e72cf`): `tools/variants/`, the generator interface, the seeded sampler, the statement parser and the checks.
- **Phase C** (`dab44793`): generators, params and invariants for all 37 short-answer items of ACSL Units 01 and 05.
- **Phase D** (`55443530`): the site's "Try other values" for short answers, with one lazily loaded file of variants per item.
- **Phase B** (`a518f32d`): bundle schema 3.3.0 (`variants` rows of `n`, `statement_md` and `hash`; no plain answer), the answer-model check, the variant-free projection and the verifier view.
- **Gate folds:** `8f2e1042`, `54f28b6a`, `c037f9ea`; closed in `50f9a072`.

### Verification (Phase E)

- Against the deployed merge-base build:
  - all 1827 check projections, 643 answer files and 6 `mastery.json` files are byte-identical;
  - the bundles differ only in the `variants` of 37 items, e-054's and e-078's statements, the schema version, the release stamps, and wall-clock timings printed by three AI Olympiad lessons (aio-ml 01 and 04, aio-dl B2-024), which vary from run to run;
  - the site gains 37 variant files; the only other added or removed files are fingerprinted assets, offline lists and the search index.
- Phone-width screenshots (390 px, light and dark) of one item of each shape.
- Blind solve: both reviewers match all 514 listed rows (331 drawn, 183 boundary).
- `scripts/ci-local.sh --all-books`, first run, at `43d6bba4`: **failed in step 6**. Steps 1–5 passed (pytest 3398 passed with 2 skipped, and 1873 passed), as did vitest (750 and 33) and 358 Playwright tests. The two axe tests of the sectioned reading view (`sections.spec.ts:282`) hit their 120 s limit. This was a timeout under machine load, not an axe finding: at the same commit both passed in 34 s when run alone, and the pages they open match the deployed build in size but for the release stamp.
- The browser stages the first run did not reach, run separately at the same commit: `site-sw` and Lighthouse 12 passed, the test-hooks build 10 passed, solver parity 5 passed. The offline suite had 25 passed and 1 failed: the ACSL offline test's hang step reported `restart` where it expects `sab`.
  - This is an intermittent fault that main already has: the runner sometimes loses the stop signal, and restarts Python one second later. In a stress run of short endless loops, main's build lost 22 of 1969 and this branch's 29 of 1900. The two runner builds are byte-identical but for the release stamp.
- `scripts/ci-local.sh --all-books`, second run, at `d983d927` (the later commit only fills in this line): **ALL GREEN**. pytest 3398 passed (2 skipped) and 1873 passed; vitest 750 and 33 passed; Playwright `site`, `site-sw` and Lighthouse 364 passed, offline suite 26 passed, test-hooks build 10 passed, solver parity 5 passed; pre-merge guard OK.

### Deviations from the plan

1. The content gate (Phase F) ran before the full CI run (Phase E). Later commits only record the gate and merge main.
2. e-078's statement changed too ("with no extra 0s at the end"): a content-gate finding.
3. The sampler is imported before the audit hook is installed, and a generator cannot import `tools.variants.draw`.
4. The statement parser also refuses link reference definitions and carriage returns, slot patterns refuse `\w`, and a soft line break counts as a space.
5. The site reads the hash vectors from a gitignored file, `site/variant-text/<book>.json`, and pins them in vitest.
6. The export's `CACHE_VERSION` is 9.
7. Check 1 skips variant statements, as the plan says; only exec-solutions uses the verifier view.
8. Variant text uses the plain renderer, and variant files are named by the bare hexadecimal version.
9. The site treats an HTML reply as a missing file: the live site answers unknown paths with its home page and status 200.

### Follow-ups

- Clearer answer hints for Unit 05 e-008, e-014 and e-016 and Unit 01 e-048. A hint is part of an item's revision, so this resets saved results for those items.
- Released PDFs keep e-054's and e-078's old sentences until the next PDF release.
- The runner loses about 1% of stop signals (pre-existing, above). The student sees Python restart, and a lesson's earlier variables are cleared. It also makes the offline suite's hang step fail now and then.
- The remaining ACSL units, one plan at a time (design 018 D9). The author decides first about the interpreter-type units (02, 03, 06, 07, 10, 14, 15).
