# Plan split-002 — Retired-root guard and the trusted-base merge step

**v2** (2026-12-12). v2 folds plan-review round 1 ([codex] REJECT, 4 MUST + 2 SHOULD; [opus] REJECT, 2 MUST + 4 SHOULD + NITs).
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

New function `merge_tree_failures(root, trusted=...)`, called from `main` only under `--pr`, after the existing fresh fetch of `origin/main`:
- **List from main:** `git ls-tree origin/main -- tools/retired_roots.txt` decides presence (a git error raises and fails closed); if present, `git show origin/main:tools/retired_roots.txt`.
  The roots used are main's list **united with** the branch's own list (`root/tools/retired_roots.txt` if present).
  Main's list is the authority the spec names (a branch cannot shrink it); the union only makes the check stricter.
  **Absent on main:** in the trusted run (`--repo`, Phase D) that is a failure; in the branch-local run it contributes nothing — the bootstrap state, true only until this PR merges.
  A list that fails to parse is a failure (fail closed).
- **Merge tree:** `git merge-tree --write-tree origin/main HEAD` (git ≥ 2.38; this machine has 2.39).
  Exit 0: line 1 is the merged tree; exit 1: conflicts — reported as `proposed merge with origin/main has conflicts`, and the tree it wrote (which keeps a branch's edit of a file main deleted) is still scanned; any other exit, or a line 1 that is not an object id, fails closed.
- `git ls-tree -r -z --name-only <tree>` (NUL-delimited, so a name git would quote, e.g. one with a tab, is matched verbatim); every path under a retired root is a failure `path under retired root: <path>`.
- **Target repository:** `guard.py` gains `--pr --repo PATH`.
  All of the guard's checks run against that repository, and `--repo` marks the **trusted** run (list required on main).
  The usage line becomes `pre-merge-guard.sh [--pr [--repo PATH]]`; unknown arguments, `--repo` without `--pr`, and a missing directory exit 2.

Tests (`tests/test_guard_retired.py`, group-free, real temporary git repositories: a bare `origin`, a `seed` clone publishing `main`, a `work` clone with the branch):
- a branch adding `recsys/new-file.md` fails; a clean branch (including `recsys-notes.md`, `docs/plans/recsys/MOVED.md`) passes;
- a branch whose own list is emptied while main's lists `recsys` still fails;
- a file already on main under a retired root fails; a tab-containing name under `recsys/` fails;
- a stale edit of a `recsys/` file main deleted reports both the conflict and the path; a plain conflict fails;
- main's list malformed fails; trusted run with no list on main fails;
- bootstrap (branch-local guard, no list on main): the branch's own list is enforced; no list anywhere passes;
- bad arguments exit 2.

### Phase D — the trusted-base merge step

`scripts/pre-merge-guard-from-main.sh` (D6 point 4). Run in the PR branch's checkout after pushing:
1. `repo=$(git rev-parse --show-toplevel)`; fetch `+refs/heads/main:refs/remotes/origin/main` (fail closed).
2. **The checked commit is the pushed PR head:** HEAD must be on a branch; fetch `origin/<branch>`; fail closed unless `HEAD` equals it ("push or pull first").
   The merge then uses `gh pr merge --squash --match-head-commit <HEAD>`, so GitHub refuses if the PR head moved after the check.
   If `main` moves after the check, the guard is run again (workflow text).
3. `git worktree add --detach <mktemp -d>/main origin/main`; traps on `EXIT` (and `INT TERM HUP` → exit) remove **only this run's** worktree (`git worktree remove --force`) and temp directory — no repository-wide prune.
4. From that checkout, run **its** guard: `python -m tools.guard --pr --repo "$repo"` with the working directory and `PYTHONPATH` at the temporary checkout.
   **Trusted interpreter:** `uv run --isolated --no-project --with pyyaml python` — a throwaway environment with only PyYAML (the guard's one dependency), never the branch's project or venv, so no branch code runs.
   The tests use this same production invocation (no interpreter override).
5. The exit status is the guard's.

**Who runs main's copy.** AGENTS.md (not edited here) names `bash scripts/pre-merge-guard.sh --pr` as the merge guard.
So the wrapper changes: with exactly `--pr`, it fetches `origin/main` and, if main has `scripts/pre-merge-guard-from-main.sh`, reads it (checked: a failed or empty read fails closed) and `exec`s **main's copy**.
Only while main has no such script (before this PR merges) does it fall back to the branch's guard, with a notice.
Every branch cut after this PR therefore gets the trusted path through the command AGENTS.md names.
A branch whose wrapper predates this PR is covered by the workflow's explicit command, which never fails open:
`s=$(git show origin/main:scripts/pre-merge-guard-from-main.sh) && [ -n "$s" ] && bash -c "$s" pre-merge-guard-from-main` (a failed `git show` stops the chain; unlike `bash <(git show …)`, which runs an empty script and exits 0).
Residual: a stale branch merged with its own old `pre-merge-guard.sh --pr` instead of the workflow command; the standing test then fails on main at the next ci-local (design D6's stated residual), and the Phase F sweep found no such branch today.

Tests (`tests/test_guard_retired.py`): an `origin` whose history has a pre-mechanism commit (old guard printing OK, old wrapper, no list) and then main's mechanism; main's `tools/__init__.py` copy prints its own `__file__`, so each test asserts main's package (under the temp directory) ran:
- a stale branch adding `recsys/x.md` passes its own old wrapper, and fails main's script run by the workflow command;
- a clean stale branch passes; a post-PR branch's new wrapper hands `--pr` to main's script and fails `recsys/x.md`;
- main without the script: the workflow command exits nonzero;
- unpushed local commit, unpublished branch, unreachable origin, no list on main: each fails closed;
- after each run (success or failure) `git worktree list` shows only the checkout and the temp directory is empty.

### Phase E — workflow and records

- `docs/development-workflow.md` Step 6 item 4 (author-authorized governance edit): main's guard is the required merge guard; the wrapper's hand-off, the explicit command for stale branches, `--match-head-commit`, and rerun-if-main-moves.
- split-001's follow-up list: the D6 bullet marked done by split-002; ci-001/ci-002 recorded as dropped by the author on 2026-12-11.

### Omitted: D6 point (2)

Point (2) (the prepared guard also fails a branch lacking the preparatory commit, by `git merge-base --is-ancestor`) is omitted, with the author's leave (the task brief for this plan permits it because the design calls it weak).
The design itself calls it weak: a branch running the prepared guard almost always contains that commit.
Here it is also superseded: the merge gate is main's guard (Phase D), whatever the branch contains.
Point (1)'s "preparatory PR before removal" ordering is moot: the removal already happened (split-001); this PR lands the mechanism with the list already filled.
Point (3)'s cutover sweep was split-001's to do; it is run now in Phase F over `git for-each-ref refs/remotes` and `gh pr list`.
Each hit (a branch adding or modifying a path under `recsys/` or `roar/` relative to its merge base with main) is reconciled: the work is moved to py4rec/py4roar, or the author is told in the report.

### Phase F — verification

- `uv run pytest tests/test_retired_roots.py tests/test_guard_retired.py tests/test_guard.py tests/test_guard_aio.py` green; `ruff check` clean.
- One full `bash scripts/ci-local.sh --all-books` (aio overlap corpus copied into the worktree's git-ignored paths, verified with `git check-ignore`, never committed).
- Live run of the branch-local path on this branch: `bash scripts/pre-merge-guard.sh --pr` (main has no trusted script yet, so this is the bootstrap fallback) must print `pre-merge-guard: OK`.
  The trusted path cannot run here before merge (main's guard lacks `--repo`); it is exercised end to end by the temp-repository tests, and once on the real repository right after merge (recorded in the PR thread / handback).
- Sweep (point 3): remote branches and open PRs, with each hit reconciled; result recorded in the report.

## Acceptance criteria

1. `tools/retired_roots.txt` lists `recsys` and `roar`; the matcher rejects `recsys-notes.md` and `docs/plans/recsys/MOVED.md`.
2. The standing test passes on this branch and would fail if any tracked path were under a retired root.
3. `guard.py --pr` fails a branch adding `recsys/new-file.md`, including when the branch's own list is empty; passes a clean branch.
4. Main's `pre-merge-guard-from-main.sh` fails a stale branch (old guard, no list) adding `recsys/x.md`, runs main's `tools` under a branch-free interpreter, refuses an unpushed HEAD, and leaves no worktree behind; the post-PR wrapper hands `--pr` to it.
5. The workflow's merge step names the trusted-base script.
6. ci-local `--all-books` green.

## Out of scope

- **Tooling-only plan: exempt from a content verification phase.** It ships no units, projects or checkpoints; Phase F is its verification.
- Anything aio (the pinned site import needs its own design), lock/output parity, any content change.
- D6 point (2) (see above); a server-side GitHub check (the gate stays local, per AGENTS.md).
- Editing AGENTS.md, `docs/content-review-gate.md` or `decisions.md`.

## Plan Review

### Round 1 (plan v1, `98fec778`)

- [codex] **REJECT** (gpt-6.2-sol). MUST: check the pushed PR head, not local HEAD, and pin it at merge → v2 Phase D step 2 (HEAD = fetched `origin/<branch>`, `--match-head-commit`). MUST: `bash <(git show …)` fails open; require main's list in trusted mode → checked extraction (`s=$(…) && [ -n "$s" ] && bash -c "$s"`), trusted run requires the list, tests for both. MUST: `ls-tree` without `-z` quotes odd names → `-z` everywhere, tab-name test. MUST: the branch's uv project is outside the trust boundary → `uv run --isolated --no-project --with pyyaml`, tests use the production invocation. SHOULD: cleanup local to this run, no repo-wide prune → done. SHOULD: record author leave for omitting point (2) and reconcile sweep hits → done.
- [opus] **REJECT** (Opus 5.5). MUST: merge step fails open on a failed `git show` → as above. MUST: guard checks local HEAD, not the PR head → as above. SHOULD: AGENTS.md still names `pre-merge-guard.sh --pr` → the wrapper hands `--pr` to main's script (option b). SHOULD: `uv run --project` may rewrite the branch's lock → superseded by the isolated interpreter. SHOULD: tell absence from error for main's list → `ls-tree` presence check; trusted mode requires it. SHOULD: signal traps and cleanup after failure → `INT TERM HUP` traps; failure-path tests assert cleanup. NITs: package-origin marker test (added), modify/delete conflict test (added), post-merge smoke run of the real command (Phase F).

## Content Review

(gate verdicts recorded here)

## Post-execution report

(written before shipping)
