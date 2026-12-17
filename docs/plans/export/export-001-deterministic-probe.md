# Plan export-001 — A deterministic standalone-cell probe

**v2** (2026-12-17) folds plan-review round 1 ([codex] REJECT, [opus] REJECT): an exact unseeded-draw rule replaces the two-seed rule.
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
A run that **drew from that injected state** (before any explicit `random.seed(…)` call in the run) never counts as a match, because its output depends on the probe's seed and not on the lesson.

1. `tools/export/probe.py`:
   - A module constant `SEED = 20261215`, read by `_Runner.run` at call time (not as a default argument), so a test can monkeypatch it.
   - `_RUNNER`, before the first cell:
     - `import random`, `random.seed(seed)` (the seed from its command line), and the initial state `start = random.getstate()`.
     - It replaces `random.seed` with a wrapper. On the run's first explicit call, the wrapper records `drew = random.getstate() != start` (were numbers drawn from the injected state first?), then seeds as before.
     - At exit, a run that never called `random.seed` records `drew = random.getstate() != start`.
     - It writes `drew` to a flag file named on its command line, in a `finally` block.
   - Every module-level `random` function (`randint`, `choice`, `shuffle`, … and `from random import …` names) draws from the one shared generator, `random._inst`, so the flag sees draws however the module was reached: a cell, a helper module, `__import__`.
   - `_Runner.run(sources)` returns a fourth value, `unseeded` (the flag).
   - In `probe_cells`, a run **matches** only when it finished, its stdout equals the stored output, and `unseeded` is false. This applies to the standalone pass and to each prelude attempt.
     The status names and the order of attempts are unchanged.
   - The module docstring states the rule.
2. Nothing else changes:
   - `sandbox_env` (shared with answer-model runs) is unchanged.
   - There is no schema, site or content change.
   - There is no extra run: the flag comes from the same run.

**Conservative cases:**
- A cell that draws, then seeds, then prints only seeded numbers is treated as unseeded. It gets the prelude path, and is a `mismatch` if that fails.
- No site lesson does this; the verification below asserts every status.

**Inline:** Phase A is about 25 lines in one module, a "trivially-scoped edit" under AGENTS.md "Agent dispatch", so the active session writes it. The content gate reviews it.

## Expected effect on the bundles

- python-projects unit-02:
  - `f262cac4`, `176e2ead`, `790cafe0` and `dfe1ea40e81f` are always `prelude`. That is their status in the currently deployed build.
  - `c90724f9` and `u02-seed` are unchanged.
- python-concepts unit-08 (randomness): its cells seed themselves, or need a prelude because `random` is not defined when they run alone. They are unchanged.
- ACSL unit-03 mentions `random` only in prose, which the probe never runs.
- aio does not use this probe.

## Tests (Phase B, `tests/test_site_probe.py`)

1. **The runner reports draws (direct `_Runner` runs):**
   - `import random\nprint(random.randint(1, 10**9))` prints `random.Random(SEED).randint(1, 10**9)` with `unseeded` true.
     This also proves the injected seed reaches the subprocess.
   - `import random\nrandom.seed(5)\nprint(random.randint(1, 10**9))` gives `unseeded` false.
   - `from random import choice\nprint(choice("ab"))` gives `unseeded` true.
   - `print(1)` gives `unseeded` false.
2. **A lucky match is rejected:**
   - Monkeypatch `probe.SEED = 1`.
   - Cells: `a` `import random`, `b` `random.seed(1)`, `c` `import random\nprint(random.randint(1, 10**9))`, with the stored output `random.Random(1).randint(1, 10**9)`.
   - A precondition asserts that a direct standalone run of `c` prints exactly the stored output: the lucky case really occurs.
   - Assert `c` is `prelude` with `[a, b]`.
3. **Small output spaces:** a lone cell `import random\nprint(random.randint(1, 6) % 3)` is `mismatch` for each stored value `0`, `1` and `2`. This is codex r1's counterexample.
4. **Self-seeded cell:** `import random\nrandom.seed(5)\nprint(random.randint(1, 10**9))`, stored the seed-5 value, is `standalone`.
5. **Draw, then seed:** `import random\nrandom.random()\nrandom.seed(5)\nprint(random.randint(1, 10**9))` is `mismatch`. This documents the conservative case.
6. **Unchanged behaviour:** the existing tests, including `test_probe_is_deterministic`, pass unchanged.

## Verification (Phase C — the named verification phase)

- `uv run pytest tests/test_site_probe.py tests/test_site_lesson.py`.
- **Probe statuses:**
  - Run `probe_cells` over every `site: true` py4kids book's lessons, three times.
  - The results are identical across the three runs.
  - python-projects unit-02's four random cells are `prelude`.
  - Every cell's status equals the deployed bundle's `probe` (main checkout `site/content/`). The only allowed differences are those four cells, if the deployed export happened to be lucky (it is not today).
- **Export stability:** export python-projects twice from the branch. `site/content/python-projects/` is byte-identical between the two runs.
- **Deployed bundle:**
  - Compare the branch's exported py4kids books with the deployed `site/content/` (release `pdfs-2026-12-10`). The only allowed differences are the release stamps (`pdfs`, `release.tag`, `content_hash`).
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
- Entropy outside `random`'s shared generator: separate `random.Random()` instances, numpy's generator, `secrets`, `time`, `os.urandom`. No site book's probed lesson code uses them (checked in round 1).
- Reproducibility across Python versions or machines: the probe runs under `sys.executable` with wall-clock timeouts. The guarantee is the same results for the same commit on the same toolchain, which is what the export and CI use.
- The aio exporter (`tools/aio/site_export.py`), which does not use this probe.

## Plan Review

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

## Post-Execution Report
