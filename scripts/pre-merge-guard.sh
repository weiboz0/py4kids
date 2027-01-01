#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# The merge gate (`--pr`) is MAIN's guard, not this branch's (design 016 D6 point 4; plans split-002,
# sep-002): note main's commit, take the trusted script from it and hand the commit over. This file
# is the branch's, so it is a convenience; the command that counts stands in that script's header.
# Only while origin/main has no such script does the branch's own guard run, with a notice.
if [[ $# -eq 1 && $1 == --pr ]]; then
  # Only this repository, and its commits as the remote has them; the trusted script says why.
  # shellcheck disable=SC2046 # a list of names
  unset $(git rev-parse --local-env-vars)
  export GIT_NO_REPLACE_OBJECTS=1
  trusted=scripts/pre-merge-guard-from-main.sh
  git fetch -q --no-recurse-submodules origin +refs/heads/main:refs/remotes/origin/main \
    || { echo "FAIL: origin/main fetch unavailable; --pr union is unverified" >&2; exit 1; }
  base=$(git rev-parse refs/remotes/origin/main)
  listed=$(git ls-tree --name-only "$base" -- "$trusted") \
    || { echo "FAIL: cannot read origin/main" >&2; exit 1; }
  if [[ -n $listed ]]; then
    script=$(git show "$base:$trusted") && [[ -n $script ]] \
      || { echo "FAIL: cannot read origin/main:$trusted" >&2; exit 1; }
    exec bash -c "$script" pre-merge-guard-from-main "$base"
  fi
  echo "note: origin/main has no $trusted yet; running this branch's guard" >&2
fi
exec uv run python -m tools.guard "$@"
