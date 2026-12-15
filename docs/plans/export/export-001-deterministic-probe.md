# Plan export-001 — A deterministic standalone-cell probe

**v1** (2026-12-15) is the first draft.

**Origin:** the author, 2026-12-15: "fix the unit-02 export nondeterminism".
The flip was recorded as a follow-up in acsl-tryit-001's and variants-001's post-execution reports.
**Design:** design 012 D3, D6 (the standalone-cell probe); plan 101 C.
**Autopilot** per AGENTS.md.

## The defect

`tools/export/probe.py` runs every executed lesson cell on its own, then (on a miss) after a prelude of earlier cells, and compares its stdout with the stored output.
The interpreter's `random` is seeded from the OS, so a cell that draws a random number can match its stored output **by luck**.

python-projects unit-02 (`unit-02-number-detective/lesson.ipynb`):

| Cell | Source | Stored | Alone matches by luck |
|---|---|---|---|
| `c90724f9` | `import random` | — | (no output: always standalone) |
| `u02-seed` | `random.seed(1)` | — | — |
| `f262cac4` | `import random` / `print(random.randint(1, 6))` | `2` | 1 in 6 |
| `176e2ead` | `print(random.randint(1, 100))` | `73` | 1 in 100 |
| `790cafe0` | `secret = random.randint(1, 10)` … | `2` | 1 in 10 |

When `f262cac4` rolls a 2 alone, the probe records it `standalone` with `prelude: []`, not `prelude` with `[c90724f9, u02-seed]`.
That changes the exported bundle, so `content_hash` and the bundle bytes differ between two exports of the same commit.
On the site, the lucky outcome also makes the cell's Run produce a random number instead of the lesson's seeded `2`.

## Goal

The probe's result is a function of the commit alone, and a cell counts as matching only when its output does not depend on the interpreter's random state.

## Change (Phase A)

1. `tools/export/probe.py`:
   - `_RUNNER` seeds `random` before the first cell, from a seed given on its command line: `import random; random.seed(int(sys.argv[3]))`.
     A cell's own `import random` gets the same, seeded module; a cell's own `random.seed(…)` overrides it as before.
   - A module constant `SEEDS = (20261215, 42)`: two fixed, distinct seeds.
   - `_Runner.run(sources, seed)` passes the seed.
   - In `probe_cells`, one helper decides a match for a list of sources: run under `SEEDS[0]`; on a match, **when the joined sources contain the word `random`** (`\brandom\b`), run again under `SEEDS[1]` and require that to match too.
     The outcome reported (ok / error / timeout, and the detail) is the last run's.
     The standalone pass (the thread pool) uses `SEEDS[0]`; the second run happens in the sequential loop, only for standalone matches that mention `random`.
     The prelude attempts use the same helper.
   - The module docstring states the rule: every run is seeded, and a cell mentioning `random` must match under both seeds.
2. Nothing else: `sandbox_env` (also used by answer-model runs) is unchanged; no schema, site or content change.

Cost: one extra run per matching cell that mentions `random` (a handful per book).

## Expected effect on the bundles

- python-projects unit-02: `f262cac4`, `176e2ead` and `790cafe0` are always `prelude` (as in the currently deployed build, which happened to miss); `u02-seed` and `c90724f9` unchanged.
- Every other book: no change. python-concepts unit-08 (randomness) and ACSL unit-03 mention `random`; their cells are verified by the export comparison below.

## Tests (Phase B, `tests/test_site_probe.py`)

1. **Lucky match rejected:** monkeypatch `probe.SEEDS` to `(1, 2)`; a notebook `import random` / `random.seed(1)` / `print(random.randint(1, 10**9))` with the stored output the seed-1 value.
   The third cell alone matches under seed 1 (the lucky case), and its status must be `prelude` with both earlier cells.
   A guard asserts seeds 1 and 2 give different values, so the test cannot pass vacuously.
2. **Self-seeded cell stays standalone:** `import random` / `random.seed(5)` / `print(random.randint(1, 10**9))` in one cell is `standalone`.
3. **Unseeded cell is a mismatch:** a cell printing `random.random()` with an arbitrary stored value and no seeding cell is `mismatch`.
4. The existing determinism test (`test_probe_is_deterministic`) and the rest of the file pass unchanged.

## Verification (Phase C — the named verification phase)

- `uv run pytest tests/test_site_probe.py tests/test_site_lesson.py`.
- **Export stability:** export python-projects twice from the branch; `site/content/python-projects/` is byte-identical between the two runs, and unit-02's three random cells are `prelude`.
- **Export comparison** against `main` (`682ce6a8`, release `pdfs-2026-12-10` deployed): every `site: true` book's exported `site/content/<book>/` identical except the release stamps (`pdfs`, `release.tag`, `content_hash`); python-projects unit-02 identical to the deployed bundle.
- `scripts/ci-local.sh` (scoped; the change touches `tools/`, so the site build and every book's site-check run).
- Redeploy only if the deployed bundle differs from the branch's (it should not).

## Phases

- **Phase A:** the change (inline: a trivially scoped tooling edit, about 20 lines).
- **Phase B:** the tests.
- **Phase C:** verification.
- **Phase D:** content gate (as the code review), post-execution report, PR, `scripts/pre-merge-guard.sh --pr`, squash-merge, redeploy if needed.

## Out of scope

- **Tooling-only exemption:** this plan ships no units, projects or checkpoints and changes no content; its verification phase is Phase C.
- numpy's global generator and other entropy sources (`time`, `os.urandom`): no site book's lesson draws from them.
  A cell that does would still be detected by the two-seed rule only if it mentions `random` (as `np.random` does), and would then need its own seed to match.
- The aio exporter (`tools/aio/site_export.py`), which does not use this probe.

## Plan Review

## Content Review

## Post-Execution Report
