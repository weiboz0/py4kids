#!/usr/bin/env bash
# Trusted-base merge step (design 016 D6 point 4; plan split-002).
#
# Run in the PR branch's checkout, after pushing it. `scripts/pre-merge-guard.sh --pr` runs MAIN's
# copy of this script; by hand:
#   s=$(git show origin/main:scripts/pre-merge-guard-from-main.sh) && [ -n "$s" ] && bash -c "$s" pre-merge-guard-from-main
# It checks that the checkout's HEAD is the pushed branch head, pins that head and origin/main,
# checks the pinned main out into a temporary worktree, and runs THAT checkout's `tools/guard.py`
# against this repository at the pinned head and the proposed merge tree, so a stale branch's own
# guard is never the gate. The temporary worktree is removed on every exit path. The script never relies on its own location.
set -euo pipefail

fail() { echo "FAIL: $*" >&2; exit 1; }

repo=$(git rev-parse --show-toplevel) || fail "not in a git checkout"
git -C "$repo" fetch -q origin +refs/heads/main:refs/remotes/origin/main \
  || fail "origin/main fetch unavailable; the trusted-base guard is unverified"

# The tree the guard checks must be the one that merges: HEAD must equal the pushed branch head.
branch=$(git -C "$repo" symbolic-ref -q --short HEAD) || fail "detached HEAD; check out the PR branch"
git -C "$repo" fetch -q origin "+refs/heads/$branch:refs/remotes/origin/$branch" \
  || fail "origin/$branch fetch unavailable; push the branch first"
head=$(git -C "$repo" rev-parse HEAD)
pushed=$(git -C "$repo" rev-parse "refs/remotes/origin/$branch")
[[ $head == "$pushed" ]] || fail "HEAD $head is not the pushed origin/$branch $pushed; push or pull first"
# The guard's other checks (books.yaml, tracked files, conflict markers) read the checkout, so the
# checkout must BE the pinned head: no staged or unstaged change to a tracked file.
[[ -z $(git -C "$repo" status --porcelain --untracked-files=no) ]] \
  || fail "uncommitted changes to tracked files; the checkout must equal the pushed head"
# Pin main too: the trusted checkout, its retired-root list and the merge tree all use this commit.
base=$(git -C "$repo" rev-parse refs/remotes/origin/main)

tmp=$(mktemp -d "${TMPDIR:-/tmp}/pre-merge-guard-main.XXXXXX")
cleanup() {
  git -C "$repo" worktree remove --force "$tmp/main" >/dev/null 2>&1 || true
  rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 130' INT TERM HUP

git -C "$repo" worktree add -q --detach "$tmp/main" "$base"

# The interpreter is a throwaway uv environment holding only PyYAML (the guard's one dependency),
# never the branch's project environment, so no code from the branch runs. Main's `tools` package
# is imported from the temporary checkout (the working directory and PYTHONPATH).
python=(uv run --isolated --no-project --with pyyaml python)

# Merge only these: `gh pr merge --squash --match-head-commit <head>`, and only while origin/main is still <base>.
echo "trusted-base guard: head $pushed (origin/$branch) base $base (origin/main)" >&2
cd "$tmp/main"
status=0
PYTHONPATH="$tmp/main" "${python[@]}" -m tools.guard --pr --repo "$repo" --base "$base" --head "$pushed" || status=$?
exit "$status"
