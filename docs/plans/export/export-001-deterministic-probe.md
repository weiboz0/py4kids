# Plan export-001 — A deterministic standalone-cell probe

**v5.1** (2026-12-17) folds the round-5 nits. **Plan gate CLOSED (consensus, round 5).**
**v5** (2026-12-17) folded plan-review round 4 ([codex] REJECT, [opus] APPROVE WITH NITS): `getstate`/`setstate` count as draws; a stronger reseed test; predict-card preludes in the exception.
**v4** (2026-12-17) folded plan-review round 3 ([codex] REJECT): fixed re-seed for `seed()`, `setstate` unseeds, stronger tests 6–7.
**v3** (2026-12-17) folded plan-review round 2 ([codex] REJECT): the runner counts draws instead of comparing states; Phase C sweeps through `lesson_export`; a prelude-path test.
**v2** (2026-12-17) folded plan-review round 1 ([codex] REJECT, [opus] REJECT): an exact unseeded-draw rule replaces the two-seed rule.
**v1** (2026-12-15) was the first draft.

**Origin:** the author, 2026-12-15: "fix the unit-02 export nondeterminism".
The flip was recorded as a follow-up in acsl-tryit-001's and variants-001's post-execution reports.
**Design:** design 012 D3, D6 (the standalone-cell probe); plan 101 C.
**Autopilot** per AGENTS.md.

## The defect

`tools/export/probe.py` runs every executed lesson cell on its own, then (on a miss) after a prelude of earlier cells, and compares its stdout with the stored output.
The interpreter's `random` is seeded from the OS, so a cell that draws a random number can match its stored output **by luck**.

python-projects unit-02 (`unit-02-number-detective/lesson.ipynb`):

| Cell | Source (each cell has its own `import random`, except the first two) | Stored | Alone matches by luck |
|---|---|---|---|
| `c90724f9` | `import random` | — | (no output: always standalone) |
| `u02-seed` | `random.seed(1)` | — | — |
| `f262cac4` | `print(random.randint(1, 6))` | `2` | 1 in 6 |
| `176e2ead` | `print(random.randint(1, 100))` | `73` | 1 in 100 |
| `790cafe0` | `secret = random.randint(1, 10)`, then a print | `(sneak peek) the secret is 2` | 1 in 10 |
| `dfe1ea40e81f` | guesses `random.randint(1, 10)` until 7, printing each | six guesses | about 1 in 10⁶ |

When `f262cac4` rolls a 2 alone, the probe records it `standalone` with `prelude: []`, not `prelude` with `[c90724f9, u02-seed]`.
That changes the exported bundle, so `content_hash` and the bundle bytes differ between two exports of the same commit.
On the site, the lucky outcome also makes the cell's Run produce a random number instead of the lesson's seeded `2`.

## Goal

The probe's result is a function of the commit alone, and a cell counts as matching only when its output does not depend on the interpreter's random state.

## Change (Phase A)

**The rule:** every probe run seeds the interpreter's `random` with one fixed value, so every run is reproducible.
A run that **drew a number while unseeded** never counts as a match, because its output depends on the probe's seed and not on the lesson.
"Unseeded" is the state from the start of the run until an explicit `random.seed(x)` with `x` not `None`, and again after any `random.seed()` / `random.seed(None)` (an entropy reseed) or a `setstate`.
Reading the state (`getstate()`) while unseeded, and restoring any state (`setstate()`), count as draws: both can carry the injected state, or a cached `gauss` value, into the output.

1. `tools/export/probe.py`:
   - A module constant `SEED = 20261215`, read by `_Runner.run` at call time (not as a default argument), so a test can monkeypatch it.
   - `_RUNNER`, before the first cell (prototyped in round 2; every case below behaved as stated):
     - It seeds the shared generator `random._inst` with the seed from its command line.
     - It keeps a mode, `seeded = False`, and a flag, `drew = False`.
     - It wraps the instance's two draw primitives, `_inst.random` and `_inst.getrandbits`. A call while not `seeded` sets `drew`.
       Every module-level function (`randint`, `randrange`, `choice`, `choices`, `sample`, `shuffle`, `uniform`, `gauss`, `randbytes`, …) reaches the generator only through these two, via `self.random` / `self.getrandbits` (instance lookups).
       Module-level `random.random` and `random.getrandbits` are rebound to the wrappers, so `from random import random` gets a wrapper too.
     - It wraps `seed` (instance and module):
       - `seed(x)` with `x` not `None` seeds as asked and sets `seeded`;
       - `seed()` / `seed(None)` re-seeds with the fixed `SEED`, not from the OS, and clears `seeded`.
       So even a run that never matches (an `error` or a `mismatch`) is the same on every probe.
     - It wraps `getstate` (instance and module): a call while not `seeded` sets `drew`.
     - It wraps `setstate` (instance and module): it restores the state as asked, sets `drew` and clears `seeded`.
       This is conservative, because a restored state, including a cached `gauss` value, may come from the injected seed. No probed lesson calls `setstate`, `getstate` or a bare `seed()` (checked by grep in rounds 3 and 4).
     - It writes `drew` to a flag file named on its command line, in a `finally` block.
       The file sits in the run's scratch directory beside `cells.json`, outside the entry copy the cells run in, so no cell can list it.
       A missing or unreadable flag (a killed process, `os._exit`) counts as `unseeded`.
     - The runner's own names (the module, the wrappers, the mode) live in the runner's module globals, never in the `namespace` dict the cells run in.
       Today's `_RUNNER` already separates them (`tools/export/probe.py:44–52`), so a cell that uses `random` without importing it still fails alone.
   - Saving and restoring state (`getstate` / `setstate`) does not undo a counted draw. A draw before the restore is already recorded.
   - The flag sees draws however `random` is reached: a cell, a helper module, `__import__`.
   - `_Runner.run(sources)` returns a fourth value, `unseeded` (the flag).
   - In `probe_cells`, a run **matches** only when it finished, its stdout equals the stored output, and `unseeded` is false.
     This applies to the standalone pass and to each prelude attempt. The status names and the order of attempts are unchanged.
   - The module docstring states the rule.
2. Nothing else changes:
   - `sandbox_env` (shared with answer-model runs) is unchanged.
   - There is no schema, site or content change.
   - There is no extra run: the flag comes from the same run.

**Conservative cases:**
- A cell that draws while unseeded, then seeds, then prints only seeded numbers is treated as unseeded. It gets the prelude path, and is a `mismatch` if that fails.
- No site lesson does this; the verification below asserts every status.

**Inline:** Phase A is about 40 lines in one module, a "trivially-scoped edit" under AGENTS.md "Agent dispatch", so the active session writes it. The content gate reviews it.

## Expected effect on the bundles

- python-projects unit-02:
  - `f262cac4`, `176e2ead`, `790cafe0` and `dfe1ea40e81f` are always `prelude`. That is their status in the currently deployed build.
  - `c90724f9` and `u02-seed` are unchanged.
- python-concepts unit-08 (randomness): its cells seed themselves, or need a prelude because `random` is not defined when they run alone. They are unchanged.
- ACSL unit-03 mentions `random` only in prose, which the probe never runs.
- aio does not use this probe.

## Tests (Phase B, `tests/test_site_probe.py`)

1. **The runner reports draws (direct `_Runner` runs).** Every case asserts `outcome == "ok"` and its exact stdout as well as the flag, so a crashed run cannot satisfy a flag assertion.
   - `import random\nprint(random.randint(1, 10**9))` prints `random.Random(SEED).randint(1, 10**9)` with `unseeded` true. This also proves the injected seed reaches the subprocess.
   - `unseeded` is true for:
     - `from random import choice` / `choice("ab")`;
     - `from random import random as r` / `r()`;
     - `random.shuffle(xs)`;
     - an entropy reseed, for both spellings:
       - `random.seed(5)`, then `random.seed()` or `random.seed(None)`, then `print(random.randint(1, 10**9))`;
       - the draw equals `random.Random(SEED).randint(1, 10**9)`, so the generator really was re-seeded with `SEED`;
       - a guard asserts it differs from the seed-5 draw;
     - `print(random.getstate()[1][1])` with no seed;
     - a restored cached `gauss` value: `random.seed(5)`, `random.gauss(0, 1)` (fills the cache), `s = random.getstate()`, `random.setstate(s)`, `print(random.gauss(0, 1))`. The last call is served from the cache without a draw, so only the `setstate` rule flags it;
     - seed, save, restore, draw: `s = random.getstate()`, `random.seed(5)`, `random.setstate(s)`, `print(random.randint(1, 6))`;
     - save, draw, restore: `s = random.getstate()`, `x = random.randint(1, 6)`, `random.setstate(s)`, `print(x)`.
   - `unseeded` is false for:
     - `random.seed(5)`, then draws;
     - `print(1)`.
2. **A lucky standalone match is rejected:**
   - Monkeypatch `probe.SEED = 1`.
   - Cells: `a` `import random`, `b` `random.seed(1)`, `c` `import random\nprint(random.randint(1, 10**9))`, with the stored output `random.Random(1).randint(1, 10**9)`.
   - A precondition asserts that a direct standalone run of `c` prints exactly the stored output: the lucky case really occurs.
   - Assert `c` is `prelude` with `[a, b]`.
3. **A lucky prelude match is rejected:**
   - Cells: `a` `import random`, `c` `print(random.randint(1, 10**9))` (no import of its own, so it fails alone), with the stored output the first draw after the injected seed.
   - A precondition asserts that a direct run of `[a, c]` prints exactly the stored output.
   - Assert `c` is `mismatch`. This fails if the prelude path omits the guard.
4. **Small output spaces:** a lone cell `import random\nprint(random.randint(1, 6) % 3)` is `mismatch` for each stored value `0`, `1` and `2`. This is codex r1's counterexample.
5. **Self-seeded cell:** `import random\nrandom.seed(5)\nprint(random.randint(1, 10**9))`, stored the seed-5 value, is `standalone`.
6. **Draw, then seed:**
   - The cell is `import random\nrandom.random()\nrandom.seed(5)\nprint(random.randint(1, 10**9))`, stored the seed-5 value.
   - A precondition asserts that a direct run succeeds and prints exactly that value.
   - Assert `mismatch`. This documents the conservative case.
7. **Restored state:**
   - The cell is `import random\ns = random.getstate()\nrandom.seed(5)\nrandom.setstate(s)\nprint(random.randint(1, 10**9))`, stored the first draw from the injected seed.
   - A precondition asserts that a direct run prints exactly that.
   - Assert `mismatch`.
8. **Unchanged behaviour:** the existing tests, including `test_probe_is_deterministic`, pass unchanged.

## Verification (Phase C — the named verification phase)

- `uv run pytest tests/test_site_probe.py tests/test_site_lesson.py`.
- **Freeze the baseline:** copy the deployed bundles (main checkout `site/content/`, release `pdfs-2026-12-10`, built from `682ce6a8`) to the scratchpad before any export.
- **Probe statuses:**
  - Run `lesson_export` (the export's own cell set: Try-it starters excluded, as `tools/export/lesson.py:216–219` does) over every lesson of every `site: true` py4kids book, three times.
  - `Lesson.probes` are identical across the three runs. This checks reproducibility only: with a fixed seed every run draws the same numbers. Luck is caught by the comparison with the deployed fields below.
  - python-projects unit-02's four random cells are `prelude`.
  - Each emitted block's `probe`, `prelude` and `needs_prelude` equal the frozen deployed block with the same key.
  - Allowed exception: those three fields on the blocks of the four unit-02 cells, and only towards `prelude`.
    A predict card derived from one of those blocks (`tools/export/cards.py:54–69`) may change its `prelude` the same way, and only to equal the corrected block's.
    This exception is not used today, because the deployed export already has them as `prelude`.
- **Export stability:** export python-projects twice from the branch. `site/content/python-projects/` is byte-identical between the two runs.
- **Deployed bundle:**
  - Compare the branch's exported py4kids books with the frozen baseline.
  - The only allowed differences are the release stamps (`pdfs`, `release.tag`, `content_hash`) and the probe exception above (blocks and their predict cards).
  - aio books are not compared: their export re-times lesson runs, and they bypass the probe.
  - Redeploy only if a py4kids bundle differs beyond the stamps.
- `scripts/ci-local.sh` (scoped). The change touches `tools/`, so the site build and every book's site-check run.

## Phases

- **Phase A:** the change (inline, as stated above).
- **Phase B:** the tests.
- **Phase C:** verification.
- **Phase D:** content gate (as the code review), post-execution report, PR, `scripts/pre-merge-guard.sh --pr`, squash-merge, redeploy if needed.

## Out of scope

- **Tooling-only exemption:** this plan ships no units, projects or checkpoints and changes no content; its verification phase is Phase C.
- Draws made after the last cell returns (an `atexit` handler, a non-daemon thread): the flag is already written. They are still deterministic, and no lesson has one.
- Deliberate bypasses of the module API: class-level calls on the shared instance (`random.Random.random(random._inst)`), and a forked child's at-fork reseed. No lesson does this.
- Entropy outside the shared generator `random._inst`: separate `random.Random()` instances, numpy's generator, `secrets`, `time`, `os.urandom`. No site book's probed lesson code uses them (checked in round 1).
- Reproducibility across Python versions or machines: the probe runs under `sys.executable` with wall-clock timeouts. The guarantee is the same results for the same commit on the same toolchain, which is what the export and CI use.
- The aio exporter (`tools/aio/site_export.py`), which does not use this probe.

## Plan Review

### Round 5 (c613f048) — CONSENSUS

- [codex] gpt-6.2-sol: **APPROVE WITH NITS** (1 Should Fix). Rounds 1–4 close. Folded in v5.1:
  1. `[FIXED]` The cached-`gauss` case saved state before filling the cache, so it passed without the `setstate` rule → the cache is filled first; every direct-run case asserts `ok` and its stdout.
- [opus] Opus 5.5: **APPROVE WITH NITS** (2 Nit). It built v5: tests 1–7 pass; `lesson_export` gives 3058 blocks with 0 differences; nothing blocks implementation. Folded in v5.1:
  1. `[FIXED]` The same cached-`gauss` gap (shown with a mutant) → as codex 1.
  2. `[FIXED]` The size estimate is now about 40 lines.

**Plan gate closed:** [codex] APPROVE WITH NITS, [opus] APPROVE WITH NITS; no `[OPEN]` items.

### Round 4 (dbb435d5)

- [codex] gpt-6.2-sol: **REJECT** (1 Must Fix, 2 Should Fix). Rounds 1–3 close. Folded in v5:
  1. `[FIXED]` `getstate()` reads and a restored `gauss` cache bypass the draw primitives → `getstate` while unseeded and every `setstate` count as draws; matching regressions in test 1.
  2. `[FIXED]` Test 1's reseed case could pass without re-seeding → it seeds 5 first, then asserts the reseeded draw equals `Random(SEED)`'s and differs from seed 5's.
  3. `[FIXED]` A corrected block also changes its predict card's `prelude` → the exception covers those cards, equal to the block's.
- [opus] Opus 5.5: **APPROVE WITH NITS** (1 Nit). It built v4: tests 1–7 pass, and each fold's mutant fails its test. `lesson_export` over the four books: 3058 blocks, 0 differences. Nothing blocks implementation. Folded in v5:
  1. `[FIXED]` The one-sentence rule omitted `setstate` → added.

### Round 3 (09f09eab)

- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix, 1 Should Fix). The r1 and r2 folds close; there is no status change outside unit-02. Folded in v4:
  1. `[FIXED]` An entropy reseed left error/mismatch outcomes nondeterministic → `seed()` / `seed(None)` re-seed with the fixed `SEED` and clear `seeded`; test 1 covers both spellings.
  2. `[FIXED]` `setstate` could restore the injected state while still marked seeded → `setstate` clears `seeded`; test 7, with a deliberately matching stored output.
  3. `[FIXED]` Test 6 lacked a stored output and precondition → both specified.
- [opus] Opus 5.5: **APPROVE WITH NITS** (2 Nit). It built v3 as written (Python 3.12.12). Tests 2–6 ran through `probe_cells` with the expected statuses and none passes without the fix. `lesson_export` over the four py4kids books: 3058 blocks, 0 differences. Every r1 and r2 fold closes. Folded in v4:
  1. `[FIXED]` A `setstate` restoring an unseeded state escaped the flag → `setstate` clears `seeded` (as codex 2); test 1 and test 7.
  2. `[FIXED]` Class-level calls and at-fork reseeds skip the wrappers → named in Out of scope.

### Round 2 (616dd859)

- [codex] gpt-6.2-sol: **REJECT** (2 Must Fix, 1 Should Fix). The round-1 inventory, test precondition, seed assertion, ACSL correction and inline note close. Folded in v3:
  1. `[FIXED]` An entropy reseed (`random.seed()`) or a draw undone by `setstate` evades the state comparison → the runner counts draws on the generator's two primitives while unseeded, and an entropy reseed returns to unseeded. Prototyped: all listed cases behave as stated; regressions in test 1.
  2. `[FIXED]` Phase C swept raw cells (the comment-only Coin String starter is excluded by the export) → the sweeps run `lesson_export` and compare emitted block fields with a frozen deployed snapshot. The probe exception is scoped to the same three fields on the four blocks in both comparisons.
  3. `[FIXED]` No test caught a missing prelude-path guard → test 3, a lucky prelude match, must be `mismatch`.
- [opus] Opus 5.5: **APPROVE WITH NITS** (1 Should Fix, 4 Nit). All round-1 folds closed. It built the v2 rule and ran it through `lesson_export` over all four py4kids site books: 3058 blocks, 0 differences from the deployed probe fields. Folded in v3:
  1. `[FIXED]` `random.seed()` reseeds from entropy but counted as an explicit seed → an entropy reseed returns the run to unseeded (as codex 1); test 1 covers it.
  2. `[FIXED]` A missing or unreadable flag counts as `unseeded`.
  3. `[FIXED]` The flag file sits beside `cells.json`, outside the entry copy.
  4. `[FIXED]` The runner's names stay out of the cells' namespace (stated).
  5. `[FIXED]` "Three runs" checks reproducibility only, and luck is caught by the deployed comparison (stated).

### Round 1 (3a9a6449)

- [codex] gpt-6.2-sol: **REJECT** (1 Must Fix, 3 Should Fix). Diagnosis confirmed; no status change outside unit-02. Folded in v2:
  1. `[FIXED]` Two fixed seeds can agree by chance (`randint(1, 6) % 3`) → the exact unseeded-draw flag replaces the two-seed rule; test 3 is that counterexample.
  2. `[FIXED]` `dfe1ea40e81f` is a fourth affected cell, and the sources omitted their imports → table and expected effect corrected.
  3. `[FIXED]` The lucky test could pass without the fix → test 1 asserts the subprocess actually draws from the injected seed; test 2 asserts the lucky standalone run really matches.
  4. `[FIXED]` Comparison against an unseeded baseline → statuses compared over three branch runs and against the deployed `probe` fields with the four cells allowed; aio excluded; redeploy decided by the deployed comparison.
- [opus] Opus 5.5: **REJECT** (1 Must Fix, 1 Should Fix, 3 Nit). Diagnosis and fix design confirmed: all four cells miss under the seed, so they stay `prelude`; unit-08 unchanged; no `mismatch` cell deployed. Folded in v2:
  1. `[FIXED]` Test 1's third cell had no import (NameError alone, so it passed vacuously) → test 2's cell imports, and the lucky precondition is asserted.
  2. `[FIXED]` No test failed on `main` → test 1 checks the subprocess output against `Random(SEED)`; `SEED` is read at call time.
  3. `[FIXED]` ACSL unit-03 mentions `random` only in prose → corrected.
  4. `[FIXED]` Indirect randomness slipped past the regex → the flag watches the shared generator, so no regex.
  5. `[FIXED]` The inline Phase A is justified explicitly.

## Content Review

The code review of this tooling-only plan, against the plan.

### Round 1 (647647fc) — CONSENSUS

- [codex] gpt-6.1-terra: **APPROVE WITH NITS** (1 Should Fix, 1 Nit). Folded:
  1. `[FIXED]` Direct-run tests accepted any nonempty output → each asserts its exact stdout, computed from `random.Random`.
  2. `[FIXED]` The docstring said any `getstate()` disqualifies a run → only while unseeded.
- [opus] Opus 5.6: **APPROVE WITH NITS** (2 Should Fix, 2 Nit). Every Phase A step present; 3058 blocks, 0 differences; 15 of 18 mutants killed (one survivor is harmless). Folded:
  1. `[FIXED]` The new docstring paragraph split the status list → moved below it.
  2. `[FIXED]` Exact stdout → as codex 1.
  3. `[FIXED]` Two untested rules → tests for a missing flag and for the flag file's place.
  4. `[FIXED]` Draws after the last cell returns → named in Out of scope.

**Content gate closed:** [codex] APPROVE WITH NITS, [opus] APPROVE WITH NITS; no `[OPEN]` items.

## Post-Execution Report

Shipped on `feature/export-001-deterministic-probe` from `682ce6a8`.

### What shipped

- **Phases A–B** (`647647fc`): `tools/export/probe.py` seeds every run with `SEED = 20261215`, and a run that drew a random number while no explicit seed was in force never counts as a match. Tests in `tests/test_site_probe.py`.
- **Content-gate folds** (`4223af13`): exact stdout in every direct-run test, tests for a missing flag and for the flag file's place, docstring order.

### Verification (Phase C)

- `scripts/ci-local.sh` (scoped) at `4223af13`: **ALL GREEN**. pytest 3124 passed (2 skipped) and 1873 passed; vitest 722 and 33 passed; Playwright `site` 338, `site-sw` 25 and offline PWA 10 and 5 passed; pre-merge guard OK. The two aio notebook-execution steps were skipped by change routing (no aio input changed).
- Three `lesson_export` sweeps over the four py4kids site books are identical: 3058 blocks, 0 differences from the deployed `probe`, `prelude` and `needs_prelude` fields. The allowed unit-02 exception was not needed, and its four random cells are `prelude`.
- Two exports of python-projects are byte-identical.
- The four exported py4kids bundles equal the deployed ones apart from the release stamps, so **no redeploy is needed**.

### Deviations from the plan

None. The gate models changed during the plan: rounds 1–5 of the plan gate ran on gpt-6.2-sol and Opus 5.5, the content gate on gpt-6.1-terra and Opus 5.6.
