# Plan split-002 — Retired-root guard and the trusted-base merge step

**v3** (2026-12-12). v2 folded plan-review round 1 ([codex] REJECT, 4 MUST + 2 SHOULD; [opus] REJECT, 2 MUST + 4 SHOULD + NITs); v3 folds round 2 ([codex] REJECT, 2 MUST; [opus] APPROVE WITH NITS).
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
  - `parse(text) -> list[str]`: strips comments and blanks; rejects (raises `ValueError`) an entry that contains `/` or a backslash or whitespace, or is `.`/`..`, so a malformed list fails loudly instead of silently matching nothing or everything.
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
- **Retirement is permanent:** the list in the merged tree must keep every root of main's list; a dropped root is a failure `retired root dropped from tools/retired_roots.txt: <root>` (content gate, [codex] finding 1).
- `git ls-tree -r -z --name-only <tree>` (NUL-delimited, so a name git would quote, e.g. one with a tab, is matched verbatim); every path under a retired root is a failure `path under retired root: <path>`.
- **Trusted run:** `guard.py --pr --repo PATH --base SHA --head SHA` (all four required together).
  The collision union is over `head` and `base`, the list is read from `base`, and the merge tree is `merge-tree --write-tree <base> <head>`; nothing is re-resolved or re-fetched, and the list must exist on `base`.
  The guard's remaining checks (`books.yaml`, tracked secret/student-data/aio files, conflict markers) also read the pinned head (`git show <head>:books.yaml`, `git ls-tree -r -z <head>`, `git grep <head>`), never the checkout, and the branch's own list is read from `<head>` too.
  Each SHA must be a full object id naming a commit.
  Malformed or partial argument sets, a missing directory, or a non-commit SHA exit 2.

Tests (`tests/test_guard_retired.py`, group-free, real temporary git repositories: a bare `origin`, a `seed` clone publishing `main`, a `work` clone with the branch):
- a branch adding `recsys/new-file.md` fails; a clean branch (including `recsys-notes.md`, `docs/plans/recsys/MOVED.md`) passes;
- a branch whose own list is emptied while main's lists `recsys` still fails;
- a file already on main under a retired root fails; a tab-containing name under `recsys/` fails;
- a stale edit of a `recsys/` file main deleted reports both the conflict and the path; a plain conflict fails;
- main's list malformed fails; trusted run with no list on main fails;
- bootstrap (branch-local guard, no list on main): the branch's own list is enforced; no list anywhere passes;
- the guard scans the pinned head even after the checkout moves elsewhere;
- bad arguments exit 2 (partial trusted sets, non-commit SHAs, missing directory).

### Phase D — the trusted-base merge step

`scripts/pre-merge-guard-from-main.sh` (D6 point 4). Run in the PR branch's checkout after pushing:
1. `repo=$(git rev-parse --show-toplevel)`; fetch `+refs/heads/main:refs/remotes/origin/main` (fail closed).
2. **Pin both commits.** HEAD must be on a branch; fetch `origin/<branch>`; fail closed unless `HEAD` equals it ("push or pull first").
   `head` = that pushed SHA and `base` = the fetched `origin/main` SHA; the temporary checkout, the list and the merge tree all use them, and the script prints both.
   The merge is bound to them (workflow text): `git fetch origin main && test "$(git rev-parse origin/main)" = <base> && gh pr merge --squash --match-head-commit <head>`, one merge at a time; if main moved, the guard is rerun.
   Residual: the seconds between that `test` and GitHub's squash; a retirement landing in that window is caught by the standing test at the next ci-local (D6's stated residual).
3. `git worktree add --detach <mktemp -d>/main <base>`; traps on `EXIT` (and `INT TERM HUP` → exit) remove **only this run's** worktree (`git worktree remove --force`) and temp directory — no repository-wide prune.
4. From that checkout, run **its** guard: `python -m tools.guard --pr --repo "$repo" --base <base> --head <head>` with the working directory and `PYTHONPATH` at the temporary checkout.
   **Trusted interpreter:** `uv run --isolated --no-project --python 3.12 --with 'pyyaml>=6' python` — a throwaway environment with only PyYAML (the guard's one dependency), never the branch's project or venv, so no branch code runs.
   The tests use this same production invocation (no interpreter override).
5. The exit status is the guard's.

**Who runs main's copy.** AGENTS.md (not edited here) names `bash scripts/pre-merge-guard.sh --pr` as the merge guard.
So the wrapper changes: with exactly `--pr`, it fetches `origin/main` and, if main has `scripts/pre-merge-guard-from-main.sh`, reads it (checked: a failed or empty read fails closed) and `exec`s **main's copy**.
Only while main has no such script (before this PR merges) does it fall back to the branch's guard, with a notice; a standing test asserts the script stays tracked, so that bootstrap fallback cannot reappear on main's history unnoticed.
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

- `docs/development-workflow.md` Step 6 item 4 (author-authorized governance edit): main's guard is the required merge guard; the wrapper's hand-off, the explicit command for stale branches, and the merge bound to the pinned `head` and `base`, one at a time.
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

### Round 2 (plan v2 + draft, `ab336168`)

- [codex] **REJECT** (gpt-6.2-sol). Round-1 MUSTs closed. MUST: pin the head through the scan (Python re-resolved `HEAD`) → v3: the script passes the pushed SHA as `--head`, the guard scans it; test with the checkout moved away. MUST: bind the checked base to the merge → v3: `--base` pinned for checkout, list and merge tree; the workflow merges only while `origin/main` = `base`, one merge at a time, with `--match-head-commit <head>`.
- [opus] **APPROVE WITH NITS** (Opus 5.5). Round-1 MUSTs resolved, no new blocker. NITs folded: print the checked SHAs; standing test that the trusted script stays tracked (bootstrap fallback); Phase A wording. NITs noted: the uv-based tests need PyYAML in the uv cache or network (both true here); main refetch window (now gone: base is pinned).

### Round 3 (plan v3 + draft, `00a86bc4`) — round cap reached; closed by author decision

- [codex] **REJECT** (gpt-6.2-sol).
  - [FIXED — see confirmatory passes below] MUST (partly closed): the guard's other trusted checks (`books.yaml`, `git ls-files`, `git grep`) still read the checkout, so a checkout that differs from the pinned head could hide a tracked-file violation → first a clean-checkout requirement, then (after confirmatory pass A) replaced by reading every guard input from the pinned head; see below.
  - **[WONTFIX — author decision 2026-12-12] MUST: bind the checked base to the merge.** `main` can advance between the workflow's `test "$(git rev-parse origin/main)" = <base>` and GitHub's squash; `--match-head-commit` pins only the head. GitHub's merge API has no expected-base check, so closing this needs either a server-side mechanism (a required status check or merge queue — outside this plan's local-gate scope) or a rule that every writer to `main` is serialized. D6 itself states this residual (caught after the fact by the standing test). **Author decision (2026-12-12, option (a) "Accept the risk"):** the race between the base check and the squash is accepted as design 016 D6 states it; a stray file that lands that way is caught afterwards by the standing test (`tests/test_retired_roots.py`) at the next ci-local.
- [opus] **APPROVE WITH NITS** (Opus 5.5). Round-2 MUSTs closed for the retired-root check; no fail-open path. SHOULD: the plan overstated what is pinned (only the collision union and the retired-root scan) → addressed by the clean-checkout requirement above. NIT: `--pr --pr` raised `StopIteration` → fixed, exits 2 (test added). NITs noted: the branch list is read from the working tree (harmless, union-only); messages name `origin/main` rather than the pinned SHA; the script could print a ready merge command.

### Confirmatory passes on the author-resolved cap (requested by the coordinator, 2026-12-12)

- [codex] pass A on `d45c88b1` (clean-checkout fix) — **REJECT** (gpt-6.2-sol). MUST: the checkout can still change between the cleanliness check and Python's reads → [FIXED] in the trusted run every guard input is read from the pinned `--head` commit (`git show <head>:books.yaml`, `git ls-tree -r -z <head>`, `git grep … <head>`, the branch list from `<head>`); test `test_trusted_checks_read_the_pinned_head_not_the_checkout` (secret unstaged from the index, conflict marker edited away, registry corrupted in the working tree — all still judged from the head). MUST (new): `[[ -z $(git status …) ]]` ignored git's exit status → [FIXED] moot: the cleanliness check is removed, since nothing reads the checkout any more. The `--pr --pr` fix was confirmed.
- [codex] pass B on `352ccfce` — **APPROVE** (gpt-6.2-sol). Both pass-A findings closed; no new blocker.

**Plan gate closed:** [codex] APPROVE (pass B) and [opus] APPROVE WITH NITS (round 3), with the round-3 base-to-squash MUST closed by the author's decision.

## Content Review

Tooling-only plan: conventional code review by the gate roster (`docs/content-review-gate.md`).

### Review 1 — [codex] gpt-6.1-terra (2026-12-12), on `d917de63`
- **Verdict**: REJECT
1. `[FIXED]` A branch could drop a later retired root from the list (adding no file under it), and later merges would lose that protection. Priority: Must Fix.
   → Response: `merge_tree_failures` now requires the merged tree's list to keep every root of main's list (`retired root dropped from tools/retired_roots.txt: <root>`); tests drop one root, delete the whole list, and add a root (allowed). Commit `0bf9d1f5`.

### Review 1 — [opus] Opus 5.5 (2026-12-12), on `d917de63`
- **Verdict**: APPROVE WITH NITS
1. `[FIXED]` The isolated interpreter names no Python version. Priority: Nice to Have. → `--python 3.12 --with 'pyyaml>=6'`.
2. `[WONTFIX]` The collision union's `_paths` lists without `-z`. Priority: Nice to Have. → Pre-existing, affects only id-collision matching (not the retired-root scan); out of this plan's scope.
3. `[FIXED]` The main-lacks-script test asserted only a nonzero exit; the wrapper's bootstrap fallback was untested. Priority: Nice to Have. → Asserts no OK and clean-up; new test `test_wrapper_falls_back_to_the_branch_guard_while_main_lacks_the_script`.
4. `[FIXED]` Round-3 record still described the superseded clean-checkout fix. Priority: Nice to Have. → Reworded.

### Review 2 — [codex] gpt-6.1-terra (2026-12-12), on `c16eae3b`
- **Verdict**: APPROVE — round-1 finding closed; no new findings.

### Review 2 — [opus] Opus 5.5 (2026-12-12), on `c16eae3b`
- **Verdict**: APPROVE — the drop check holds against deleting, renaming or replacing the list with a directory; a conflicted list fails closed; bootstrap correct.
1. `[FIXED]` The fallback test did not assert the exit status. Priority: Nice to Have. → `assert result.returncode == 1`.

**Content gate closed:** [codex] APPROVE, [opus] APPROVE; no `[OPEN]` items.

## Post-execution report

**Shipped (2026-12-12).** Phases A–F as planned, plus what the gates added:
- `tools/retired_roots.txt` (`recsys`, `roar`) and `tools/retired_roots.py` (whole-leading-segment matcher; a malformed entry fails).
- `tools/guard.py --pr` checks the proposed merge tree: main's list united with the branch's, NUL-delimited listing, conflicts reported and still scanned, and the merged list must keep every root of main's list (content gate).
  The trusted run `--pr --repo PATH --base SHA --head SHA` pins both commits and reads every input (`books.yaml`, tracked paths, conflict markers, the branch list) from the pinned head, never from the checkout (plan gate, confirmatory pass A).
- `scripts/pre-merge-guard-from-main.sh`: HEAD must equal the pushed branch head; pins head and `origin/main`; runs main's `tools` from a temporary worktree under `uv run --isolated --no-project --python 3.12 --with 'pyyaml>=6'`; removes only its own worktree on every exit path.
- `scripts/pre-merge-guard.sh --pr` hands off to main's copy of that script (falls back to the branch's guard, with a notice, only while main lacks it), so the command AGENTS.md names is the trusted step for every branch cut from now on.
- `docs/development-workflow.md` Step 6 (author-authorized governance edit); split-001's follow-ups updated (D6 done; ci-001/ci-002 dropped by the author on 2026-12-11).

**Deviations.**
- **Process: implementation committed before the plan gate approved.** The draft implementation was committed with plan v2 (`ab336168`), while round 1 was still being folded and before any APPROVE.
  It stayed on the feature branch and every later round reviewed it, but it is out of lifecycle order (plan gate before implementation).
- **Plan-gate round cap.** Round 3 ended with [codex] REJECT. The author resolved its open MUST (main may move between the base check and GitHub's squash) by accepting the risk as design 016 D6 states it (2026-12-12, option (a)); the standing test catches such a landing at the next ci-local.
  Two [codex] confirmatory passes followed on the other round-3 MUST: pass A rejected the first fix (a clean-checkout check) and found a status-exit hole in it; the fix was replaced by reading every input from the pinned head, and pass B approved.
- **D6 point (2)** (ancestry check) omitted, with the author's leave; superseded by the trusted-base step.
- **Clean-checkout check removed** in favour of pinned-head reads (see above), so the trusted step no longer refuses a dirty checkout; it does not need to.

**CI.** One full `bash scripts/ci-local.sh --all-books`, started on `00a86bc4`: **ALL GREEN**, exit 0, 18 760 s (5 h 13 min on a shared, loaded machine), no SKIP lines (the aio overlap corpus was present in the worktree's git-ignored paths, never committed); no reruns.
Steps 1–5 ran on the `00a86bc4` code. The guard changes after it (`d45c88b1` … `aebf5d7d`) landed while the run was in step 5, so steps 6 (site) and 7 (pre-merge guard) ran on the final guard code.
The final head is covered by: that run's steps 3–7 (the later commits touch only `tools/guard.py`, the two guard scripts, guard tests and docs, none of which steps 3–5 read), plus a rerun on the final head of step 1's lint (`ruff check tools/ tests/ scripts/ runner/py`), the step-2 tests that import the guard or the list (`test_retired_roots`, `test_guard_retired`, `test_guard`, `test_guard_aio`, `test_book_ids`: 84 passed), and step 7 (`pre-merge-guard: OK`).

**Verification.** Targeted guard tests at the final head: the five test files that import the guard or the list (`test_retired_roots`, `test_guard_retired`, `test_guard`, `test_guard_aio`, `test_book_ids`).
Sweep (D6 point 3): no remote branch adds or modifies anything under `recsys/` or `roar/` (the only hit, the merged split-001 branch, only deletes); no open PRs.

**Limitations / residual risks.**
- The base-to-squash race (author-accepted; standing test catches it after the fact).
- A merge made by hand without the workflow step, or a stale branch merged through its own pre-split-002 wrapper instead of the workflow's explicit command: the standing test fails on main at the next ci-local.
- The trusted step needs uv able to provide Python 3.12 and PyYAML (cache or network); without them it fails closed.
- `_paths` (collision union) still lists without `-z` (pre-existing; WONTFIX here).

**Follow-ups.**
- Run the real trusted step once on the repository right after merge (main's guard gains `--repo` only on merge).
- When the aio books leave py4kids, add `aio-ml`/`aio-dl` to the list in the removal PR.
