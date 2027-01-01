# sep-002 — The merge guard, ready for a shared base

**Status:** plan gate, v2.
**Design:** 020 v11 (weiboz0/py4aio, `docs/designs/020-full-separation.md`), step 1, first part. It binds here; this plan does not repeat it.
**Repositories:** py4kids (phases A and B), py4aio (phase C, its own branch and pull request, same plan).
**Kind:** tooling only. No unit, test paper or book content; no change of what is built.
**Autopilot** per AGENTS.md. The py4kids session reviews each pull request before its merge.

## Why first

Every later step is judged by this guard. In the way today:
1. It demands that each retired root stays listed at one fixed path, so the list cannot move.
2. Once `tools/` comes from a submodule, a fresh checkout of main has no guard in it.
3. **Holes that exist today** [all tried on throwaway repositories]:
   - The books and their content models are read from the branch alone. Deleting an AI book's entry, or renaming its folder, switches off the rule that keeps raw papers out, in one pull request or spread over two.
   - A branch brings its own wrapper. One that only prints "OK" is never stopped by the wrapper's own command; py4kids' workflow knows the safe command, py4aio's does not.
   - A symbolic link or another spelling (`aio-ml/Reference/`) gets past the path rules.

## The command that counts

In both repositories one command is the gate; the wrapper `pre-merge-guard.sh --pr` is a convenience and runs the same thing.
It fetches main, **notes its commit once**, takes the trusted script from that commit and hands the commit to it. The script uses this commit for everything, does not fetch main again, and fails if `origin/main` has moved when it ends.
Merges go one at a time, with `--match-head-commit` and a last look that main is still the noted commit, as py4kids' workflow already says.

## Phase A (pull request 1, py4kids) — rules that no branch can drop

- **The retired list** is read at `retired_roots.txt` and `tools/retired_roots.txt` and united. Main needs at least one.
- **A registered book stays what it is.** Each book of main's `books.yaml` is in the merged tree's with the same id, root and content model, unless its root is in the merged retired list. That covers deletion, renaming and a change of model, in one pull request or several, and the collision rules too. A real rename or change of model is then a deliberate change of the guard first.
- `books.yaml` is read strictly: known models, one plain folder name as root, no id or root twice, no key twice. What cannot be read is refused.
- **Path rules** look at the head and at the merged tree, list names with `-z`, compare without regard to case, and refuse `reference` if it is anything but a folder, and any symbolic link or submodule below an AI book's root.
- **The merged tree can run the next guard.** It holds, as ordinary files: the trusted script, `tools/guard.py` and `tools/retired_roots.py` (or a pin, phase B), at least one retired list, even an empty one, and a readable `books.yaml`. Else the pull request is refused, because every later one would be.
- The lists of allowed and ignored files stay in the guard's code, where main's copy alone decides. A new allowed file needs two pull requests: the permission, then the file. The message says so. `aio_tracked_path_failures` keeps its name and form; `tools/aio` uses it.
- The map of old book names and `book1/` stay as they are: removing them closes no hole and would need its own rules.

## Phase B (pull request 2, py4kids) — the list moves, the script knows a base

- `git mv tools/retired_roots.txt retired_roots.txt`.
- `scripts/pre-merge-guard-from-main.sh`, always main's copy, at the noted commit:
  1. holds the base's address in its own text;
  2. **main has no pin:** runs main's own `tools/guard.py`, as today;
  3. **main has a pin:** checks out that commit of the base and runs its guard. The commit must only exist; a tag that moved later does not stop the repository. No fallback;
  4. **the head's pin is new or changed:** the commit exists in the base repository, carries a tag `vX.Y.Z`, and lies on its main branch or on `release/*`. An rc is refused with its own message;
  5. **`.gitmodules`,** read with `git config --blob`: exactly one section, `base`, with `path = base`, one `url` with the expected relative address, and nothing else; no other submodule in the tree; no pin without the file and no file without a pin;
  6. **the way back** (a pin removed) is allowed only if `tools/guard.py`, `tools/retired_roots.py` and the script are byte for byte a version that main had before. A pin that moves backward prints that two reviewers are needed.
- All fetches with `--no-recurse-submodules`.
- **The fallback to the branch's own guard is deleted.**
- There is no switch for tests in the script. Tests point git itself elsewhere (`GIT_CONFIG_GLOBAL` with `url.<dummy>.insteadOf`).

## Phase C (pull request in py4aio) — the trusted guard for py4aio

- The guard, `retired_roots.py`, both scripts and the tests as py4kids has them after phase B, with py4aio's own expectations; an empty `retired_roots.txt`.
- **Its own merge,** once, because main has no trusted script yet: (a) main's present `guard.py` is laid over a temporary checkout of the branch and run; (b) the new guard runs on the same commit from a temporary repository whose main already has it. Both must pass. Both reviewers see the output.
- **Open branches** of py4aio (aio-011 to aio-013, design 020) are listed, and main is merged into each before its gate; until then the command that counts judges them, not their wrapper.
- A table of every rule before and after. Known loss: the old `--pr` also looked at files that were not committed; the ordinary CI run still does.

## Governance: the owner's yes is a condition of phase C

py4aio's `docs/development-workflow.md` says nothing of the command that counts, of `--match-head-commit`, or of main standing still. It gets py4kids' paragraph. py4kids' own paragraph changes in one place: the commit of main is noted before the script is read. The exact words are shown to the owner. Phases A and B can merge before that.

## Verification (named)

**Tests through the real command,** on throwaway repositories with a dummy base; each refusal asserts its reason and has a passing twin; the guards of main and of each dummy base version print different marks, so that the test knows which one ran:
- entry deleted, folder renamed, model changed: each in one pull request and over two; a legal retirement;
- list at the new place, at both, at neither; moved; moved with a dropped root; an empty list deleted;
- trusted script, guard or `retired_roots.py` deleted, turned into a link, or a folder;
- link, submodule and other spelling under an AI root; quoted names in collision checks;
- a wrapper that only prints OK; main moving between note and end;
- adoption of a final tag, an rc, a stray commit; a second `.gitmodules` section, a second `url`, another address, a missing file, a second submodule; a pin moved forward and backward; a moved or deleted tag of main's pin; an unreachable base; a file under a retired root after the adoption;
- the way back with an old guard and with a forged one; after a pin move (newest pin first, each step judged by the guard then in force);
- the revert of B, then of A; A's revert while B stands is refused with the order in its message.

**Old against new,** comparing each line of output, not only verdicts: py4kids' pull requests since main has a retired list (14 commits), py4aio's five own ones with an empty list supplied; heads from `refs/pull/N/head`, the missing ones counted. `tests/test_guard_retired.py`'s test of the fallback becomes its opposite.
`scripts/ci-local.sh` in each repository (plain run). Trials after each merge run on a throwaway clone with a local remote, never as a pull request in public.

## Way back

B, then A. C: its revert restores the guard that a branch brings itself; it needs the command that counts and both reviewers.

## Out of scope

Creating the base, the submodule itself, scope and caches, paths inside the packages (later sep- plans); `book1/` and the map of old names.

## Plan Review

### Round 1 (d0ad728a, v1)
- **[codex] gpt-6.3-astra: REJECT.** Six blocking, three further findings; all `[FIXED]` in v2.
- **[opus] Opus 5.6: REJECT,** after attacks on throwaway repositories. Three must-fix, nine should-fix, five small; all `[FIXED]` in v2.
- The py4kids session: APPROVE WITH NITS; five points, all in v2.
- Found by more than one: rules dropped over two pull requests; phase C's own merge; branches that bring their own wrapper; harmless-looking deletions that block every later merge; a comparison that could not be made.
