# Plan sav-001 — Short-answer variants: the mechanism, and ACSL Units 01 and 05

**v1** (2026-12-22) is the first draft.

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
| Visible text of math, fences, images, containers, comments, escapes and entities (the site's custom Markdown rules) | the first unit whose statement has one |
| Aliases in the grader-equivalent matcher beyond the shared fixtures | Unit 04 |

Aliases, `exact` and `lines` **are** implemented and tested in the matcher here, because the cross-item audit runs over the whole book, and Unit 04 already ships an alias.

## Part 1: `tools/variants/` (Python core)

1. **Dependency:** `markdown-it-py`, pinned exactly in `pyproject.toml` and `uv.lock`.
2. **`draw.py`:** the sampler. `Draw(seed)` over `random.Random(int)`, using `getrandbits` only: `below(n)` by rejection, `pick(seq)`, `bits(k)`. Golden vectors in the tests.
3. **`spec.py`:** loads and validates `variants.yaml` (D2): `complete`, and per item either `exempt` with a reason, or `generator`, `params`, `bind` (`text`, `as`, `at`, `keep`, `pattern`), `example`, `invariants`, `answer_pattern`, optional `count` (4..10, default 10) and `answer_in_prompt: slots` with a reason. Unknown keys, unknown item ids and unlisted short answers of a `complete` unit FAIL. A `pattern` with `.`, a whitespace class or unbounded repetition FAILs.
4. **`markdown.py`:** the visible text and slot placement (D3.1).
   - Parses `statement_md` with the site's options (`html: false`, tables and strikethrough as the site has them).
   - **Supported tokens only:** paragraph, bullet and ordered list, `text`, `softbreak`, `hardbreak`, `em`, `strong`, `code_inline`. Any other token type, a backslash escape or an entity FAILs with the item and the construct.
   - **Offsets:** each inline block's content lines are located in their source lines (a content line is a suffix of its source line, after the indent or list marker). Child tokens are then located in order. The text between two tokens must consist only of the delimiters of the tokens it separates, or the item FAILs. For the supported tokens this gives the same result as the design's segment lists, and every step is checked.
   - **Independent check of the placement:** after substitution the variant is parsed again. Its token sequence must equal variant 1's with exactly the slot runs replaced (D3.1). A wrong offset cannot pass this.
   - Returns the visible text and each character's provenance (slot name, or fixed).
5. **`match.py`:** the grader-equivalent matcher (D3.1): every `WORD`-aligned span, any length, base subscripts split from their digits, and in `exact` and `lines` modes every position inside a whitespace run. Each span is normalised on its own with `tools/export/normalise.py`.
6. **`confine.py`** and its child entry point: runs a generator family in a subprocess, in a temporary directory holding only `acsl/variants/*.py`, the sampler and a JSON request, with `sandbox_env()`, a 20 s timeout and the audit hook with the design's exact event list (D10). The request carries the item's `params`, `example`, `statement_md` and the seeds. It never carries an answer. The reply is JSON.
7. **`build.py`:** the generation loop (D3.1–D3.4), returning for each item its variants `2…K` (values, statement, answer), or findings.
   - Checks before drawing: `check_params`, the binding keys, protected operator spans, the title check, the invariants on `example`, and `answer(example)` equal to the authored canonical text exactly.
   - A draw is retried when it is a duplicate, violates an invariant, has no unique answer or shows its own answer. After 1000 attempts the build FAILs.
   - A value outside its `pattern`, or an answer outside `answer_pattern`, FAILs at once.
   - At least half the answers must differ from variant 1's.
   - The seed is as D3.3 states. The parent computes it, so the child cannot choose it.
8. **`check.py`:** `variants-check` in `tools/checks.py` and `tools/cli.py`.
   - Runs the build for every opted-in unit, then the static independence scans of D10: generator imports and path literals; and solution notebooks and `assets/verify/**` for imports of `acsl/variants`, and for absolute or escaping paths.
   - `--list --prompts` and `--list --answers` write to the gitignored `build/variants/`. The prompts file lists each item's drawn variants and boundary fixtures under opaque row numbers, with no answers.
   - A `variants.yaml` in a book without `answer_variants` FAILs.
9. **`books.yaml`:** `answer_variants: true` on `acsl`, and its line in the header comment and in `tools/books.py`. `scripts/ci-local.sh` runs `variants-check` beside `cases-check` for a flagged book.

## Part 2: export and audit

1. **Schema 3.3.0:** an item's optional `variants`: 3 to 9 rows of exactly `{n, statement_md, hash}`, allowed only when `check.kind` is `answer` and `kind` is `unit` or `try-it`.
2. **Export:** `export_book` attaches `variants` after `export_item`, from `build.py`. A finding is an `ExportError`. `hash = answers.format_hash(f"{key}#v{n}", answer, format)`.
3. **Hidden sources:** `tools/publish.py`'s `is_hidden_solution_file` also refuses `variants.yaml` and any path with a `variants` directory part. The generator sources join the audit's hidden code corpus.
4. **Audit (`answer_model.py`), as D3.6:**
   - **Equality:** variant statements become the tie "variant statements" in `TIES`, `tie_of` and `REPEATS`. The audit regenerates every variant itself, and requires each shipped `statement_md` to equal its own reconstruction.
   - **Counting:** each slot value, and each window that straddles a slot edge, is added as a counted string with a variant-scoped `where`. Check 6 leaves tied statements out of its shipped text.
   - **Generated answers** are matched with `match.py` in the rendered visible text of every other counted field, against an authored baseline matched the same way. A single short token (`PUBLIC_WORD`) is public vocabulary here, as check 7 already rules for case outputs: a generated `17` proves nothing about a `17` elsewhere.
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
2. **`variants.yaml`** for both units, `complete: true`, by the active session. Each item names a domain invariant, and a teaching-point invariant where its title states one: "Different Lengths", "Round and Round", "Lost Off the Edge", "One Pattern".
   - Domain bounds follow what the lesson before the item teaches: no negative difference; e-074 and e-076 keep their digit counts; `solve` items have at least one solution, and at most as many as fit the answer format comfortably (8).
3. **One statement reworded** (D1): Unit 01 e-054, "The colour `#1E90FF` is a bright sky blue." becomes "A web page uses the colour `#1E90FF`." The description would be false for other values. Its answer, check and revision do not change. The released PDFs keep the old sentence until the next PDF release.

## Part 5: tests

**pytest** (`tests/test_variants_*.py`, on a small fixture book plus the real units):
- the sampler's golden vectors;
- `spec.py`: each rejection in Part 1.3;
- slots: `LCIRC-11 1011001` with the amount and operand bound; u01t01's two `1C5`s; an unaccounted occurrence, overlapping slots, a slot over part of an operator, a binding covering `10110₂`, `OR` not found inside `XOR`; a two-line paragraph and a list item; a slot in a link destination, a fence, math, an escape (each FAILs as unsupported);
- the own-answer guard: a hint example (`00110` for a 5-bit XOR), the title, fixed text, a slot, `3 **2** 7`, a match across a slot edge, a multi-token answer; aliases, overlapping aliases and repeated multi-token aliases; `exact` and `lines` whitespace;
- the loop: disagreement with an authored answer, an invariant false on the example, a `None` answer retried, exhausted retries, a malformed value or answer failing at once although the next draw is valid, a lowercase hex row, duplicates, half-differ, an unbound key, a changed base (`check_params`);
- confinement: a generator that opens a repository file through a path assembled at run time, lists a directory, starts a process, or imports a verifier; and an ordinary generator passes;
- independence scans in both directions; the operator literal `"/"` passes;
- the verifier view: generators absent, an uncommitted notebook edit present, a new unignored verifier file present, a deleted file skipped;
- the audit: a poisoned statement, a generated answer planted in another item's hint (plain, as Unit 04's alias, and split by Markdown), an allowed repeat of fixed text ("in base 10"), an operand equal to another item's authored answer, a wrong and a swapped hash, a missing and an extra row, a shipped generator or `variants.yaml`;
- the flag gate, and `complete` coverage;
- determinism: two ACSL exports in fresh processes under `PYTHONHASHSEED` 0 and 1 are byte-identical.

**vitest:** the salted hash on shared Python vectors; the envelope's exact keys; `version` changes for a renderer-only and a format-only change; variant 1 rendered by the same path equals the page's statement; the store with a changed version; and, on the built `dist`:
- each variant's HTML has the visible text the export computed (a vector file written by `variants-check`), and equals the rendering of its bundle statement;
- the delivered rows, format and version equal those recomputed from the bundle;
- the authored inventory, the pages' versions, the delivered files and the offline-manifest entries are equal sets;
- the poisoned-bundle leak test plants a generator, a `variants.yaml` and sentinel answers.

**Playwright** (`site/e2e/answer-variants.spec.ts`): every item of design 018 §3's list that applies to the pilot, on e-012, e-052, e-054 and the reading view's u01t01, with the locked odd exercise e-040 for the zero answer requests. Controls are absent on a checkpoint question and on a short answer of another unit. The also-check rule is tested on a page with an injected list, since no pilot item has one. Axe runs in light and dark, and one downloaded book works offline.

## Phases

- **Phase A:** Part 1 with its tests (an Opus subagent). It delivers the interface that Part 4's snapshot needs first.
- **Phase B:** Part 2 with its tests (an Opus subagent).
- **Phase C:** Part 4: the generators (a separate fresh Opus subagent, from the snapshot), then `variants.yaml` and the rewording (active session).
- **Phase D:** Part 3 with its tests (an Opus subagent).
- **Phase E: verification (the named verification phase).**
  - Against a build of the merge base: every item revision, check projection and `mastery.json` is byte-identical. The bundles differ only in the `variants` fields, e-054's statement, the schema version and the release hash.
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

## Plan Review

## Content Review

## Post-Execution Report
