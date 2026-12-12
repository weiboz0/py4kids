# split-001 — Move recsys, roar and the aio books into their own repositories (quick split)

**Status:** executed 2026-12-11 as a **quick split** at the author's direction, ahead of design 016's gate consensus.
Design: `docs/designs/016-repo-split.md` (draft v2.10 on `feature/design-016-repo-split`; [opus] APPROVE, [codex] REJECT in round 11).

## Author direction

- "let's quick action to split repositories, it is not worty to continue this time consuming ci all together"
- "ok, quick split, we can always resume sanity check post splitting"

The author waived, for this split, the full `ci-local.sh --all-books` run and the remaining design-gate rounds.
The fuller safeguards of design 016 (lock and output parity, the cutover freeze procedure, the retired-root guard, the trusted-base merge step) become post-split sanity work.

## What was done

Source commit `S` = `5969d300` (py4kids `main`).

| Repository | Books | History kept with `git filter-repo --path` | First push |
|---|---|---|---|
| `weiboz0/py4rec` | recsys | `recsys/`, `docs/plans/recsys/`, `docs/designs/011-recsys-book.md`, `docs/designs/009-recsys-book.md` | `60caee8` |
| `weiboz0/py4roar` | roar | `roar/`, `docs/plans/roar/`, `docs/designs/013-roar-book.md`, `docs/plans/107-labs-test-group-free.md` | `baad734` |
| `weiboz0/py4aio` | aio-ml, aio-dl | `aio-ml/`, `aio-dl/`, `tools/aio/`, `scripts/aio/`, `docs/plans/aio/`, `docs/designs/014-aio-books.md` | `6864791` |

Each new repository then got one import commit with copies from `S`: `tools/` (without `tools/aio` and `tools/export` for py4rec and py4roar),
`runner/py/case_norm.py` (all of `runner/py` for py4aio), `scripts/ci-local.sh`, `build-pdf.sh`, `build-book.sh`, `pre-merge-guard.sh`,
the governance docs, `books.yaml` with only its books, `pyproject.toml` with only its dependency group, `uv.lock` re-locked without upgrades,
and for py4rec and py4roar the frozen prerequisite contract `python-projects/curriculum/{coverage-map,concepts}.yaml` (design 016 D8).

Before each push: a path scan of every commit's tree and a credential-pattern scan of the history (two NLP lesson names matched "token"; no secrets).

Quick checks run in each new repository (fresh `uv sync --frozen --group <group>`):
- py4rec, py4roar: `py4kids-tools --book <book>` hygiene-check, prereq-check, coverage-check, manifest-check: all PASS (prereq resolves through the frozen contract).
- py4aio: `py4kids-tools aio --book <book>` hygiene-check and prereq-check for both books: all pass.

## This PR (py4kids)

Removes recsys and roar: their folders, plan directories (replaced by `MOVED.md`), designs 011 and 013 and plan 107 (replaced by pointer stubs),
`tools/glove_integrity.py` and its ci-local call, their ruff paths, `books.yaml` entries, dependency groups, uv sources and racekit ruff rules (lock re-locked),
and their `output/README.md` sections. AGENTS.md's design-011 example now names `weiboz0/py4rec` (author-authorized governance edit, design 016 §1 decision 6).
Tests: `tests/test_books.py` and `tests/test_labs.py` updated for the registry without recsys and roar.

Verification run: `ruff check tools/ tests/ scripts/ runner/py` clean; the eight test files that name recsys or roar
(`test_book_ids`, `test_books`, `test_ci_scope`, `test_guard`, `test_labs`, `test_milestone_notebooks`, `test_site_cli`, `test_tools`) pass, plus `test_publication_editions`.
The full `ci-local.sh` was **not** run (author waiver).

**The aio books stay in py4kids for now.** The live site (learn.futurespark.cc) builds their pages from the local aio folders;
removing them before the pinned site import (design 016 D9) exists would drop them from the site at the next redeploy.
py4aio is pushed; py4kids' aio copy is the one the site uses until that import lands.

## Post-split sanity (follow-up)

- In each new repository: reduce `ci-local.sh` to its steps, prune and adapt the copied tests, then one full `ci-local.sh` run.
- Lock and output parity against py4kids at `S` (design 016 D2, §5).
- The retired-root guard and trusted-base merge step (design 016 D6) in py4kids: done by split-002.
- aio: the pinned site import (design 016 D9, v3 amendment), then remove aio from py4kids.
- ci-001 / ci-002 are unmerged; with the split they matter less. Decide whether to land them.
  Decided: the author dropped ci-001 and ci-002 on 2026-12-11.

## Post-execution report

Done as above on 2026-12-11. Deviation from the process: the design gate did not reach consensus and the full ci-local was not run, both by the author's explicit direction.
