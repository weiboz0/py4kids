# sep-002 — The merge guard, ready for a shared base

**Status:** plan gate, v1.
**Design:** 020 v11 (weiboz0/py4aio, `docs/designs/020-full-separation.md`), step 1, first part. It binds here; this plan does not repeat it.
**Repositories:** py4kids (phases A and B), py4aio (phase C, its own branch and pull request, same plan).
**Kind:** tooling only. No unit, test paper or book content; no change of what is built.
**Autopilot** per AGENTS.md. The py4kids session reviews each pull request before its merge.

## Why first

Every later step is judged by this guard. Three things stand in the way today:
1. The guard demands that each retired root stays listed at one fixed path. A pull request that moves the list is refused. [tried]
2. Once `tools/` comes from a submodule, a fresh checkout of main has no guard in it, and the wrapper would fall back to the branch's own.
3. **A hole that exists today:** the guard takes the books and their content models from the branch alone. A pull request that deletes an AI book's entry from `books.yaml` can track a file under its `reference/` folder, and the guard passes it. With the entry in place the same file is refused. [tried] So the rule that keeps raw papers out can be switched off by the pull request it should stop.

## Phase A (pull request 1, py4kids) — two places, and rules that a branch cannot drop

- `tools/retired_roots.py`, `tools/guard.py`: the retired list is read at `retired_roots.txt` and at `tools/retired_roots.txt` and united. Required on main: at least one of them.
- **Rules come from main and branch together.**
  - What forbids is united: retired roots, ignored files, and the folders of a book with the content model of either side. A book that changes from `aio` to another model keeps the rules of both.
  - What allows is intersected: the list of files that may be tracked under `reference/`. United, a branch could allow a raw paper for itself.
- `TRANSITION` (old book names, meant for one release) goes, with the six tracked leftovers in `book1/`, which no code reads; the py4kids session agrees. Before that the report lists every open branch that touches an old name, and why none needs the entry. The ignored folder `book1/build/` in the main checkout holds the owner's old PDFs: nothing touches it, and it stays ignored.

**Tests:** the list at the new place, at both, at neither; move; move with a dropped root; an entry removed from `books.yaml` with a file under `reference/`; a content model changed; a longer allow list in the branch; a path under an old name. Each through the function and once through the real script on a temporary repository.

## Phase B (pull request 2, py4kids) — the list moves, the wrapper knows a base

- `git mv tools/retired_roots.txt retired_roots.txt`.
- `scripts/pre-merge-guard-from-main.sh`, always main's copy:
  1. holds the base's address in its own text and never reads it from `.gitmodules`; a head whose `.gitmodules` names another address is refused;
  2. reads the pin `base` from `origin/main` and from the pushed head;
  3. while main has no pin: runs main's own `tools/guard.py`, which is what happens today. This state returns if an adoption is reverted;
  4. main has a pin: checks out that commit of the base and runs its guard. No fallback: an unreadable base stops the merge;
  5. the head's pin exists in the base repository, carries a tag `vX.Y.Z` and lies on its main branch or on `release/*`. A release candidate is refused with its own message;
  6. a head with neither a pin nor `tools/guard.py` is refused, because no later pull request could be checked.
- **The fallback to the branch's own guard is deleted** from `scripts/pre-merge-guard.sh`.
- The base repository does not exist yet. Until then points 4 and 5 run only in tests, against a dummy base whose address the test hands in by a variable that the script accepts only for a local path and only when the remote of the repository itself is a local path.

**Tests,** on throwaway repositories with a dummy base and the real scripts: ordinary pull request without a base; adoption of a final tag, of an rc, of a stray commit; a foreign address; a pin move; a forbidden file after the adoption; dropping the guard; an unreachable base; the way back, also after a pin move (git stops with a conflict on `base`: both commits are reverted in order, written down in the script's message).

## Phase C (pull request in py4aio) — the trusted guard for py4aio

Today py4aio runs the branch's own guard and has no check of the merged tree.
- `tools/guard.py`, `tools/retired_roots.py` and both scripts as py4kids has them after phase B; an empty `retired_roots.txt`; the tests, with py4aio's own expectations.
- This one pull request is judged by the old guard and by both reviewers; from the next one on, main's guard judges.
- py4aio's own rules stay: whatever its present guard refuses, the new one refuses. A table of every rule, before and after, is part of the report.

## Governance

`docs/development-workflow.md` names the list's path in both repositories. The owner is asked for that one-line change; without it the phase merges with the old sentence and a note here.

## Verification (named)

- The tests above; `tests/test_guard*.py`, `tests/test_retired_roots.py`; ruff.
- **Old against new:** the guard of main and the new one run over the last 40 merged pull requests of each repository, with equal verdicts, and over a list of forged ones, where only the named differences appear.
- `scripts/ci-local.sh` in each repository (plain run: no book content changes).
- After each merge: one harmless pull request passes, one forged one is refused, through `pre-merge-guard.sh --pr`.

## Way back

Revert the pull request. After phase B the list exists once, at the new place; the guard of phase A reads both, so the revert of B alone is safe.

## Out of scope

Creating the base, the submodule itself, scope and caches, paths inside the packages (later sep- plans).

## Plan Review
