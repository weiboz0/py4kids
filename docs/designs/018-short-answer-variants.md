# Design 018 — Short-answer variants: the same question with generated values

**Status:** DRAFT v1 (2026-12-17).

**First book:** `acsl`. The mechanism is generic over `answer` items; a book opts in with a flag (D7).

## 1. Purpose and agreed understanding

Design 017 gave every case exercise and Try-it a "Try other values" button that works its other test cases one at a time.
A short answer (`check: answer`) has no test cases, so 017 could not reach it. ACSL's paper-and-pencil topics are almost all short answers.

The author, 2026-12-15: "fix the unit-02 export nondeterminism and short-answer variants".
Asked how (2026-12-17), the author chose:

- **Source: generators.** Each question gets a small Python generator that makes new values and computes the answer at build time. Answers are correct by construction, and one generator serves every question of its type.
- **Scope: a pilot, then a rollout.** The design, the site mechanism and two units first (Unit 01 number systems, Unit 05 bit strings), then the rest unit by unit, as the case rollout went.

Credit follows design 017 (practice only), which the author accepted when 017 shipped.

What exists today (on `main` at `682ce6a8`):

| ACSL short answers | Count |
|---|---|
| unit exercises (`kind: unit`, `check.kind: answer`) | 256 |
| short-answer Try-its (`kind: try-it`, `check.kind: answer`) | 14 |
| checkpoint questions (`kind: checkpoint`, `check.kind: answer`) | 31 (out of scope, D8) |

- A short answer's statement is markdown in `exercises.ipynb`.
  Its answer is authored in `solutions.ipynb` and proved there by a `verify` cell (`assert str(int("10110", 2)) == "22"`).
- The bundle carries only a salted hash of the canonical answer: `answer_hash(item_key, canonical, …)` in `tools/export/normalise.py:66`, `answerHash` in `site/src/lib/normalise.ts:126`.
- An item's revision is built from its check data only (`site/src/lib/revision.ts`), so a new top-level item field leaves every revision, and so all saved progress, unchanged.
- Question shapes in the pilot units:
  - one line with values: "What is 10110₂ in base 10?", "Evaluate `NOT 1011010`.", "Evaluate `RSHIFT-3 11010110`.";
  - later units: a code block plus an **Input** block (WDTPD), a graph given as vertex and edge sets, an expression.

## 2. Decisions

### D1. A variant is the authored question with other values

- Variant 1 is the item as authored, unchanged.
- Variants 2…K are the same question text with generated values.
- Only a marked **question region** of the statement changes. The region is a contiguous piece of `statement_md`: a sentence, an inline-code expression, an Input block.
- The title, the rest of the statement and the answer format never change.
- K is 10 (the case rule's "ten a minimum", design 015).
  An item whose value space is smaller declares `count:`, at least 4.
  Variants are distinct from each other and from variant 1, by values and by question text.

### D2. Where variants are authored: `variants.yaml` and book generators

Each opted-in unit has `units/<unit>/variants.yaml`:

```yaml
complete: true            # every unit short answer and short-answer Try-it is listed below
items:
  e-040:                  # the item's id: an exercise's heading cell id, or a Try-it's id (u01t02); never the number
    generator: base.to_decimal
    params: {base: 2, digits: [4, 6]}
    question: "What is {n}₂ in base 10?"
    example: {n: "10110"}
  e-0xx:
    exempt: "asks which statement is true; no values to vary"
```

- **`question`** is a template over the example's values. Filled with `example`, it must appear **exactly once** in the authored `statement_md`. That occurrence is the question region.
- **`generator`** names a function in the book's generator package `acsl/variants/` (e.g. `acsl/variants/base.py`). It provides:
  - `sample(rng, params) -> values`: values within the question's constraints;
  - `answer(values, params) -> str`: the canonical answer, in the item's answer format.
- **`exempt`** with a reason: for a question with nothing to vary (a definition, "which of these…"). The content gate judges each exemption.
- `complete: true` requires every unit short answer and short-answer Try-it of the unit to be listed. CI enforces it once set.
- A **WDTPD** question varies its input through a shared `program.output` generator:
  - `sample` draws the input from a stated set or range;
  - `answer` runs the item's own program on it, under the same sandbox and normalisation as the export's answer-model runs.
  The program is the item's own code block in `statement_md` (exactly one Python block; else a FAIL). Its question region is the **Input** block.
  So the answer is the program's real output. The program text, which the student reads, never changes.

### D3. Build-time generation and checks

The export (`tools/export`) generates each registered item's variants and checks them.
Any failure is a site-check FAIL.

1. **Reproduction:** the template filled with `example` appears exactly once in `statement_md`.
2. **Agreement:** `answer(example)` hashes to the item's authored answer hash.
   The generator thus reproduces the authored, verified answer. This is an independent cross-check of the generator against `solutions.ipynb`.
3. **Determinism:** variant `n`'s values come from `random.Random(sha256("py4kids/variant/1\n" + item_key + "\n" + n))`. The same commit always gives the same variants.
4. **Validity:**
   - K distinct question texts and values (D1);
   - every answer is non-empty and one line (or the format's multi-line form);
   - every answer is unchanged by the format's normalisation (it is canonical);
   - every answer is different from variant 1's for at least half the variants, so a student cannot simply repeat the example's answer.
5. **Hygiene:**
   - `acsl/variants/` and `variants.yaml` never ship. They join the hidden-source rules beside solutions (`is_hidden_solution_file`).
   - A variant's answer exists in the bundle only as a hash, salted with the item key and the variant number: `answer_hash(f"{item_key}#v{n}", …)`.

### D4. The bundle and the site's data

- The item gets a new top-level `variants` field (not inside `check`, so revisions do not change).
  It holds, per variant `n ≥ 2`: `n`, `question_md` (the filled template) and `hash`.
  It also holds `region` (the authored region's text) and `digest`, a hash over the whole variant list.
- As with check projections, the site writes the variant list to a lazily fetched file per item, `/<book>/<entry>/practice/variants/<item>.json`.
  The page does not inline it.
  The file holds each variant's `question_html`, rendered at build time by the site's own markdown pipeline, and its `hash`.
- The rendered statement wraps the question region in one element (`data-variant-question`, a `span` or a `div` as the region's markdown requires), so the page can swap it.
  The statement's visible text is otherwise unchanged.

### D5. On the page

The controls follow design 017 wherever they can:
- **"Try other values"** cycles 1→2…K→1 and swaps the question region in place. A polite live region announces "Version n of K".
- **"Back to the example"** appears on variant n ≥ 2.
- The answer box is cleared on every switch.
- On a variant, the item's Check button reads **"Check this version"** and compares the typed answer with that variant's hash, using the item's own `answer_format` normalisation and `answerHash` with the variant salt.
  It shows ✓ or "Not yet", and nothing else.
- **No solution, no worked answer and no answer reveal** appear for a variant.
  The odd-exercise answer slot keeps its existing rule for variant 1 only.
- The controls are absent from checkpoints and from items with no registered variants.

### D6. Practice only

As design 017 D4:
- A variant check records no attempt and emits no progress event, no `py4kids:check-start` and no `py4kids:check`.
- It never changes a best score, "tried", "done", the TOC, the strip or the map.
- On-device feedback goes in `localStorage` `py4kids-variants:<book>`, beside 017's entries: `{item_key: {digest, passed: [n]}}`.
  A changed `digest` discards the entry. The page shows "passed k of K − 1 versions".
- Full Check (variant 1) behaves exactly as today.

### D7. Opt-in and coverage

- `books.yaml` gets a feature flag, `answer_variants`. The `acsl` book sets it. A book without the flag gets no variants, even if it has `variants.yaml` (that is a FAIL).
- A per-book `variants-check` (in `scripts/ci-local.sh`, beside `cases-check`) runs D3 on every registered item and enforces `complete: true` coverage.
- Completeness is per unit, so the rollout can proceed unit by unit (D9).

### D8. Scope

- **In:** ACSL unit short answers and short-answer Try-its.
- **Out:**
  - Checkpoints, which stay strict practice tests (as 017).
  - Single-check program items.
  - Predict items, quiz cards, and other books until they opt in.

### D9. Rollout

1. **sav-001** — the mechanism (D2–D7: export, schema step, site, CI check, tests) and ACSL **Unit 01** (number systems) and **Unit 05** (bit strings) with `complete: true`.
2. **sav-002…** — the remaining units in groups of three or four, each to `complete: true`. WDTPD units (03, 06, 10, 14) share `program.output`.

Each plan's content gate includes a **blind solve**: both reviewers solve a sample of generated variants (at least two per item) from the statements alone, and their answers must match the generator's.

### D10. Who writes what (AGENTS.md "Agent dispatch")

- **Generators:** they compute answers, like solutions. Each unit's generators are written by an Opus subagent working from the statements and answer formats, never from `solutions.ipynb`.
  The agreement check (D3.2) then ties every generator to the separately authored, verified answer.
- **`variants.yaml` templates and exemptions:** the active session or an Opus subagent. The content gate reviews them.
- **Tooling** (export, check, site): an Opus subagent, reviewed by the active session.

## 3. Verification (for the plans implementing this design)

- **pytest:**
  - D3's checks, each with a failing fixture: a missing region, a region found twice, a generator that disagrees with the authored answer, duplicate variants, a non-canonical answer, a shipped generator file;
  - determinism (two exports byte-identical);
  - `complete: true` coverage;
  - the hidden-source rules;
  - the flag gate.
- **Bundles:** every existing item's revision and every check projection byte-identical to the merge base's build. Only `variants` fields and the new variants files are added.
- **vitest:** the variant store (`digest` reset); the salted hash agrees with Python's `answer_hash` on shared vectors; the view helpers.
- **Playwright:**
  - controls present on a registered pilot item and absent on a checkpoint, an unregistered item and a case item's answer path;
  - the swap, the live region, Back and the wrap;
  - a correct and an incorrect variant answer;
  - variant 1's Check unchanged;
  - no progress records or check events after variant checks;
  - no answer reveal on a variant;
  - feedback survives a reload and resets on a new digest;
  - axe in light and dark.
- **Leak:**
  - The poisoned-bundle leak test also plants a generator file and a `variants.yaml` and asserts neither ships.
  - A seeded fixture item whose generator answers are unique sentinels asserts no sentinel appears anywhere in `site/dist`. Real answers such as `22` are too short to scan for.
  - Each variants file holds only `n`, `question_html` and `hash`.
- **Blind solve** in each content gate (D9).

## 4. Rollout

As D9: sav-001 (mechanism + Units 01 and 05), then the remaining units in groups.
The site is redeployed after each merge (standing OK).

## 5. Non-goals

- Variants for checkpoints, case items (design 017 covers those), or other books in this rollout.
- Mastery credit for variants.
- Changing a question's program text, structure or answer format in a variant.
- Showing worked solutions for variants.
- Unlimited or random-on-load variants: the set is fixed per commit, so the content gate can review it.

## Design Review
