#!/usr/bin/env bash
# The merge gate (design 016 D6 point 4; plans split-002, sep-002). Run it in the pull request's
# checkout, after the push. This command counts, because it takes nothing from the branch:
#
#   (unset $(git rev-parse --local-env-vars); export GIT_NO_REPLACE_OBJECTS=1; \
#     git fetch -q --no-recurse-submodules origin +refs/heads/main:refs/remotes/origin/main \
#     && base=$(git rev-parse refs/remotes/origin/main) \
#     && s=$(git show "$base:scripts/pre-merge-guard-from-main.sh") \
#     && [ -n "$s" ] && bash -c "$s" pre-merge-guard-from-main "$base")
#
# Its first line keeps git in this repository and at the remote's commits, as below in this script:
# without it another repository's script could be read here.
# `scripts/pre-merge-guard.sh --pr` does the same, but it is the branch's file: a convenience.
#
# One commit of main is noted before this text is read from it. That commit gives the script, the
# guard, the rules and the main side of the merge; at the end it must still be main. Without a
# commit, as older branches call it, the script notes main itself.
# Merge only what was judged: `gh pr merge --squash --match-head-commit <head>`, one at a time, and
# only while origin/main is still <base>.
#
# Whose word counts: what the branch and main's other files say does not. The operator's own git
# configuration (~/.gitconfig, this clone's .git/config) and programs (git, uv, ssh) are trusted.
set -euo pipefail

fail() { echo "FAIL: $*" >&2; exit 1; }

# A git hook sets GIT_DIR and the like, which would show another repository than the one here; a
# replacement (`git replace`) shows another commit than the remote has.
variables=$(git rev-parse --local-env-vars) || fail "git does not answer"
# shellcheck disable=SC2086 # a list of names
unset $variables
export GIT_NO_REPLACE_OBJECTS=1

repo=$(git rev-parse --show-toplevel) || fail "not in a git checkout"
in_repo() { git -C "$repo" "$@"; }

base=${1:-}
if [[ -z $base ]]; then
  in_repo fetch -q --no-recurse-submodules origin +refs/heads/main:refs/remotes/origin/main \
    || fail "origin/main fetch unavailable; the trusted-base guard is unverified"
  base=$(in_repo rev-parse refs/remotes/origin/main)
fi
[[ $base =~ ^[0-9a-f]{40,64}$ ]] || fail "not a commit id: $base"

# The tree the guard checks must be the one that merges: HEAD must equal the pushed branch head.
branch=$(in_repo symbolic-ref -q --short HEAD) || fail "detached HEAD; check out the PR branch"
in_repo fetch -q --no-recurse-submodules origin "+refs/heads/$branch:refs/remotes/origin/$branch" \
  || fail "origin/$branch fetch unavailable; push the branch first"
head=$(in_repo rev-parse HEAD)
pushed=$(in_repo rev-parse "refs/remotes/origin/$branch")
[[ $head == "$pushed" ]] || fail "HEAD $head is not the pushed origin/$branch $pushed; push or pull first"

tmp=$(mktemp -d "${TMPDIR:-/tmp}/pre-merge-guard-main.XXXXXX")
trap 'rm -rf -- "${tmp:?}"' EXIT
trap 'exit 130' INT TERM HUP

# Two files run, and nothing else can be imported: they are written from main's commit into an empty
# folder and run there. In a checkout of main, a yaml.py or a tools/guard/ would take their place.
mkdir -p "$tmp/guard/tools"
: > "$tmp/guard/tools/__init__.py"
for name in guard.py retired_roots.py; do
  in_repo cat-file blob "$base:tools/$name" > "$tmp/guard/tools/$name" || fail "main has no tools/$name"
done

# The interpreter is a throwaway uv environment holding only PyYAML (the guard's one dependency),
# never a project's environment.
run_guard() {
  (cd "$tmp/guard" && env -u PYTHONPATH -u PYTHONHOME -u PYTHONSAFEPATH \
    uv run --isolated --no-project --python 3.12 --with 'pyyaml>=6' python -m tools.guard "$@")
}

echo "trusted-base guard: head $head (origin/$branch) base $base (origin/main)" >&2
run_guard --pr --repo "$repo" --base "$base" --head "$head" || exit

now=$(in_repo ls-remote origin refs/heads/main | awk '$2 == "refs/heads/main" {print $1}') \
  || fail "cannot ask origin where main is"
[[ $now == "$base" ]] || fail "main moved from $base to $now; run the guard again"
