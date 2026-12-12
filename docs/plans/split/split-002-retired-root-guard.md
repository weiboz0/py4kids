# Plan split-002 — Retired-root guard and the trusted-base merge step

**v1** (2026-12-12), drafted for the plan gate.
**Spec:** design 016 **D6, "Retired-root guard"**, points (1)–(4) (draft v2.10 on `feature/design-016-repo-split`; the design is not merged).
**Record:** `docs/plans/split/split-001-move-recsys-roar-aio.md`, "Post-split sanity (follow-up)", third bullet.
**Author decisions:** decision 7 ("trusted-base merge step") and the governance edit to `docs/development-workflow.md` that it names are author-authorized.
No other governance file is edited.
**Autopilot** per AGENTS.md.

## Goal

recsys and roar left py4kids on 2026-12-11 (PR #190).
A branch cut before that, or a careless new branch, could still add a file under `recsys/` or `roar/`.
Merged, that file would land outside both repositories: py4kids no longer builds or checks those books, and py4rec/py4roar never see it.
This plan makes py4kids refuse such a path, three ways:

1. a standing group-free test on every ci-local run;
2. `tools/guard.py --pr` checks the **proposed merge tree** against the retired-root list read from **`origin/main`**;
3. a **trusted-base merge step**: the guard that gates a merge is always `origin/main`'s, never the branch's own.

## Design

### Matching rule

A path is under a retired root `R` exactly when it equals `R` or starts with `R/` (whole leading segment, anchored at the start).
So `recsys/x.md` and `roar/a/b.py` match; `recsys-notes.md`, `roarer/x`, `docs/plans/recsys/MOVED.md` and `docs/designs/011-recsys-book.md` do not.

### Phase A — the list and the matcher

- `tools/retired_roots.txt`: the list as data, one root per line, `#` comments and blank lines ignored.
  Content: `recsys`, `roar`.
- `tools/retired_roots.py` (stdlib only):
  - `parse(text) -> list[str]`: strips comments and blanks; rejects (raises `ValueError`) an entry that is empty after stripping slashes, contains `/`, or is `.`/`..`, so a malformed list fails loudly instead of silently matching nothing or everything.
  - `is_retired(path, roots) -> bool` and `retired_paths(paths, roots) -> list[str]` (sorted) per the rule above.
  - `LIST_PATH = "tools/retired_roots.txt"`.

### Phase B — the standing test

`tests/test_retired_roots.py` (group-free, runs in ci-local's plain `uv run pytest tests/`):
- matcher unit cases: the positive and negative examples above, the exact-root path, `parse` comments/blanks, and each rejected malformed entry;
- the list file parses and contains `recsys` and `roar`;
- **standing check:** `git ls-files` of the repository matches no retired root.

### Phase C — `tools/guard.py --pr` checks the proposed merge tree

New function `merge_tree_failures(root)` called from `main` only under `--pr`, after the existing fresh fetch of `origin/main`:
- **List from main:** `git show origin/main:tools/retired_roots.txt`.
  The roots used are main's list **united with** the branch's own list (`root/tools/retired_roots.txt` if present).
  Main's list is the authority the spec names (a branch cannot shrink it); the union only makes the check stricter, never weaker.
  If main has no list file (true only until this PR merges), main contributes nothing.
  A list that fails to parse is a guard failure (fail closed).
- **Merge tree:** `git merge-tree --write-tree origin/main HEAD` (git ≥ 2.38; this machine has 2.39).
  Exit 0: the first output line is the merged tree; exit 1: conflicts — the guard reports `proposed merge with origin/main has conflicts` as a failure and still scans the tree it wrote; any other exit fails closed.
- `git ls-tree -r --name-only <tree>`; every path under a retired root is a failure `path under retired root: <path>`.
- **Target repository:** `guard.py` gains an optional `--repo PATH` (only meaningful with `--pr`; default: the repository the guard file lives in, as today).
  All of the guard's checks — the existing collision/secret/conflict-marker checks and the new merge-tree check — run against that repository.
  This is what lets main's guard, run from a temporary checkout, gate a branch's checkout (Phase D).
  The usage line becomes `pre-merge-guard.sh [--pr [--repo PATH]]`; unknown arguments still exit 2.

Tests (in `tests/test_guard_retired.py`, group-free, using temporary real git repositories: a bare `origin` plus a clone):
- a branch adding `recsys/new-file.md` fails `--pr`;
- a clean branch passes;
- a branch whose own list file is empty, while main's lists `recsys`, adding `recsys/new-file.md` still fails;
- a branch that adds `recsys-notes.md` and `docs/plans/recsys/MOVED.md` passes;
- main without a list file: a branch adding `recsys/x.md` whose own list names `recsys` fails (union), and a branch with no list passes;
- a conflicting merge fails with the conflict message;
- `--repo` with a missing path, and `--repo` without `--pr`, exit 2.

### Phase D — `scripts/pre-merge-guard-from-main.sh`

The trusted-base merge step (D6 point 4).
Run from the PR branch's checkout:
1. `repo=$(git rev-parse --show-toplevel)`; fetch `+refs/heads/main:refs/remotes/origin/main` (fail closed if the fetch fails).
2. `git worktree add --detach <tmp>/main origin/main` in a `mktemp -d` directory; a `trap … EXIT` removes the worktree (`git worktree remove --force`, then `rm -rf`, then `git worktree prune`) on every exit path.
3. From that checkout, run **its** guard against the branch: `python -m tools.guard --pr --repo "$repo"`, with the working directory at the temporary checkout so `tools` imports from main's copy.
   The interpreter is the branch repository's uv environment (`uv run --project "$repo" python`), which avoids a second `uv sync` in the temporary checkout; the guard needs only `pyyaml` and the stdlib.
   `PRE_MERGE_GUARD_PYTHON` overrides the interpreter (used by the tests, which have no uv project).
   `PYTHONPATH` is set to the temporary checkout so main's `tools` wins over any installed copy.
4. The script's exit status is the guard's.

Because a stale branch may carry an old or edited copy of this script too, the workflow runs **main's copy of the script**, not the branch's:
`git fetch origin main && bash <(git show origin/main:scripts/pre-merge-guard-from-main.sh)`.
The script therefore never relies on `$0`'s location.

Tests (in `tests/test_guard_retired.py`): build an `origin` whose `main` holds the new `tools/guard.py`, `tools/retired_roots.{py,txt}`, `tools/__init__.py`, a minimal `books.yaml` and the script; then a branch cut **before** the mechanism (an old guard that always prints OK, its own old `pre-merge-guard.sh`, no list) that adds `recsys/x.md`:
- the branch's own old wrapper passes (demonstrating the staleness problem);
- main's script run in the branch checkout fails with `path under retired root: recsys/x.md`;
- a clean stale branch passes through main's script;
- after each run no extra worktree is registered (`git worktree list`) and the temp directory is gone.

### Phase E — workflow and records

- `docs/development-workflow.md` Step 6 item 4 (author-authorized governance edit): the required merge guard becomes main's trusted-base script, run as above; `bash scripts/pre-merge-guard.sh --pr` stays as the quick branch-local check.
- split-001's follow-up list: mark the D6 bullet done by split-002, and record that the author dropped ci-001/ci-002 on 2026-12-11.

### Omitted: D6 point (2)

Point (2) (the prepared guard also fails a branch lacking the preparatory commit, by `git merge-base --is-ancestor`) is omitted.
The design itself calls it weak: a branch running the prepared guard almost always contains that commit.
Here it is also superseded: the merge gate is main's guard (Phase D), whatever the branch contains.
Point (1)'s "preparatory PR before removal" ordering is moot: the removal already happened (split-001); this PR lands the mechanism with the list already filled.
Point (3)'s cutover sweep was split-001's to do; a check now: `git for-each-ref refs/remotes` and open PRs are swept once in Phase F and the result recorded in the report.

### Phase F — verification

- `uv run pytest tests/test_retired_roots.py tests/test_guard_retired.py tests/test_guard.py tests/test_guard_aio.py` green; `ruff check` clean.
- One full `bash scripts/ci-local.sh --all-books` (aio overlap corpus copied into the worktree's git-ignored paths, verified with `git check-ignore`, never committed).
- Live dry run of the real merge step on this branch: `bash <(git show origin/main:scripts/pre-merge-guard-from-main.sh)` cannot run before merge (main lacks it), so the branch's copy is run directly as `bash scripts/pre-merge-guard-from-main.sh` and must print `pre-merge-guard: OK`; plus `bash scripts/pre-merge-guard.sh --pr`.
- Sweep: list remote branches and open PRs whose diff against `origin/main` adds paths under `recsys/` or `roar/`; record the result.

## Acceptance criteria

1. `tools/retired_roots.txt` lists `recsys` and `roar`; the matcher rejects `recsys-notes.md` and `docs/plans/recsys/MOVED.md`.
2. The standing test passes on this branch and would fail if any tracked path were under a retired root.
3. `guard.py --pr` fails a branch adding `recsys/new-file.md`, including when the branch's own list is empty; passes a clean branch.
4. Main's `pre-merge-guard-from-main.sh` fails a stale branch (old guard, no list) adding `recsys/x.md`, and leaves no worktree behind.
5. The workflow's merge step names the trusted-base script.
6. ci-local `--all-books` green.

## Out of scope

- **Tooling-only plan: exempt from a content verification phase.** It ships no units, projects or checkpoints; Phase F is its verification.
- Anything aio (the pinned site import needs its own design), lock/output parity, any content change.
- D6 point (2) (see above); a server-side GitHub check (the gate stays local, per AGENTS.md).
- Editing AGENTS.md, `docs/content-review-gate.md` or `decisions.md`.

## Plan Review

(gate verdicts recorded here)

## Content Review

(gate verdicts recorded here)

## Post-execution report

(written before shipping)
