#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# The merge gate (`--pr`) is MAIN's guard, not this branch's (design 016 D6 point 4; plan split-002):
# hand off to origin/main's trusted-base script. Only while origin/main has no such script (before
# split-002 merged) does the branch's own guard run, with a notice.
if [[ $# -eq 1 && $1 == --pr ]]; then
  trusted=scripts/pre-merge-guard-from-main.sh
  git fetch -q origin +refs/heads/main:refs/remotes/origin/main \
    || { echo "FAIL: origin/main fetch unavailable; --pr union is unverified" >&2; exit 1; }
  listed=$(git ls-tree --name-only refs/remotes/origin/main -- "$trusted") \
    || { echo "FAIL: cannot read origin/main" >&2; exit 1; }
  if [[ -n $listed ]]; then
    script=$(git show "refs/remotes/origin/main:$trusted") && [[ -n $script ]] \
      || { echo "FAIL: cannot read origin/main:$trusted" >&2; exit 1; }
    exec bash -c "$script" pre-merge-guard-from-main
  fi
  echo "note: origin/main has no $trusted yet; running this branch's guard" >&2
fi
exec uv run python -m tools.guard "$@"
