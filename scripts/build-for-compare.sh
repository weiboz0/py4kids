#!/usr/bin/env bash
# One build of a tree for tools/compare_builds.py (plan sep-001), with its build record
# (docs/plans/sep/build-record.md).
#
#   scripts/build-for-compare.sh --stage bundles --tag TAG [options] TREE OUT
#   scripts/build-for-compare.sh --stage sites --content DIR [options] TREE OUT
#
# It runs from its own checkout, never from TREE's copy of it: call it from a fixed commit.
#
#   --stage bundles   export every `site: true` book of TREE with the release tag, as build-site.sh
#                     does, one process per book; OUT gets content/, ids/ and the record
#   --stage sites     build site and runner from the content folder DIR, with build-site.sh's commands
#                     after its export; OUT gets content/, site/, runner/ and the record
#   --tag TAG         bundles: the release tag (the PDF links)
#   --books-commit C  bundles: the full SHA that the record names for the books (default: TREE's own
#                     commit). Use it when old and new code are two commits with the same books: give
#                     both builds the same C. TREE's book folders must be those of C.
#   --content DIR     sites: OUT/content of a "bundles" build; the record beside it gives the tag,
#                     the books and the books' commit, and must fit the folder
#   --target T        production (default) or local: the pair of origins in deploy/origins.json
#   --jobs N          bundles: books exported at once (default 3; each one starts up to 8 processes)
#   --runs-module M   bundles: the module that holds RUNS (default aio_tools.site_outputs; a TREE from
#                     before plan sep-003's phase B has it as tools.aio.site_outputs)
#
# TREE is a linked worktree (git worktree add), never a main checkout: a release may wait in the
# dists of that one for its deploy. TREE is set up: `uv sync` with the books' dependency groups,
# `pnpm install` in site/ and runner/, the AI books' reference caches, build/pyodide-packages. It
# must have no
# uncommitted change, before and after. Its generated folders (site/content, site/variant-text,
# both dists, Astro's and Vite's caches) are replaced: do not use a tree that someone works in.
# Nothing is deployed, and only TREE, OUT and temporary files are written. OUT must not exist; it
# gets its final name when it is complete. Logs of the exports: TREE/build/compare/.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
helper="$here/build_for_compare.py"

usage() { sed -n '5,6s/^# *//p' "$here/build-for-compare.sh" >&2; exit 2; }
refuse() { echo "FAIL: build-for-compare: $*" >&2; exit 2; }
die() { echo "FAIL: build-for-compare: $*" >&2; exit 1; }

stage="" tag="" content="" target=production jobs=3 books_commit="" runs_module=aio_tools.site_outputs
while [[ $# -gt 0 && "$1" == --* ]]; do
  [[ $# -ge 2 ]] || usage
  case "$1" in
    --stage) stage="$2" ;;
    --tag) tag="$2" ;;
    --content) content="$2" ;;
    --target) target="$2" ;;
    --jobs) jobs="$2" ;;
    --books-commit) books_commit="$2" ;;
    --runs-module) runs_module="$2" ;;
    *) usage ;;
  esac
  shift 2
done
[[ $# -eq 2 ]] || usage
case "$target" in
  production) PY4KIDS_TARGET=production ;;
  local) PY4KIDS_TARGET=local ;;
  *) usage ;;
esac
[[ "$jobs" =~ ^[1-9][0-9]*$ ]] || usage
case "$stage" in
  bundles)
    [[ -z "$content" ]] || usage
    [[ -z "$books_commit" || "$books_commit" =~ ^[0-9a-f]{40}$ ]] || refuse "--books-commit needs a full SHA"
    [[ "$tag" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || refuse "--stage bundles needs a release tag (--tag)" ;;
  sites)
    [[ -z "$tag" && -z "$books_commit" && -n "$content" ]] || usage
    [[ -d "$content" && ! -L "$content" ]] || refuse "no content folder $content"
    content="$(cd "$content" && pwd -P)" ;;
  *) usage ;;
esac

# The guards of build-release.sh, and every other setting that changes what or where a build writes.
for name in PY4KIDS_TEST_HOOKS PY4KIDS_SITE_ORIGIN PY4KIDS_RUNNER_ORIGIN PY4KIDS_SITE_CONTENT \
            PY4KIDS_RUNNER_OUT PY4KIDS_TEST_PYODIDE_DIR PY4KIDS_TEST_PACKAGES_DIR; do
  [[ -z "${!name:-}" ]] || refuse "$name is set"
  unset "$name"
done
unset PYTHONPATH VIRTUAL_ENV
# A git hook exports GIT_DIR and the like: git would then answer for another repository than TREE.
# shellcheck disable=SC2046
unset $(git rev-parse --local-env-vars)
export PY4KIDS_TARGET ASTRO_TELEMETRY_DISABLED=1

[[ -d "$1" ]] || refuse "no tree $1"
tree="$(cd "$1" && pwd -P)"
[[ "$(git -C "$tree" rev-parse --show-toplevel 2>/dev/null)" == "$tree" ]] || refuse "$tree is not the top of a git worktree"
dirs="$(git -C "$tree" rev-parse --path-format=absolute --git-dir --git-common-dir)" || refuse "no git folder of $tree"
[[ "$(sed -n 1p <<< "$dirs")" != "$(sed -n 2p <<< "$dirs")" ]] || refuse "$tree is a main checkout, whose site/dist, runner/dist and build/compare a build would replace; make a linked worktree for it (git worktree add --detach DIR COMMIT)"
[[ ! -e "$2" && ! -L "$2" ]] || refuse "$2 exists"
mkdir -p "$(dirname "$2")"
out="$(cd "$(dirname "$2")" && pwd -P)/$(basename "$2")"
[[ "$out" != "$tree"/* ]] || refuse "$out is inside the tree"
part="$out.part"
[[ ! -e "$part" ]] || refuse "$part exists: another build, or the rest of one that failed"

cd "$tree"
clean() {
  local status
  status="$(git status --porcelain --untracked-files=normal)" || die "git status failed"
  [[ -z "$status" ]] || die "$tree has uncommitted changes $1 the build:"$'\n'"$status"
}
clean before
commit="$(git rev-parse HEAD)"
# shellcheck source=scripts/site-env.sh
. "$here/site-env.sh"
site_node_env || die "Node >= 22.12 is required"
site_pnpm || die "pnpm not found"

work="$tree/build/compare"
rm -rf "$work"
mkdir -p "$work"
py() { uv run --no-sync python "$helper" "$@"; }

node --input-type=module -e '
  const { resolveOrigins, isPlaceholder } = await import(process.argv[1]);
  const { primary } = resolveOrigins();
  if (isPlaceholder(primary)) { console.error(`the origin is a placeholder: ${primary.site}`); process.exit(1); }
  console.log(JSON.stringify({ site: primary.site, runner: primary.runner }));
' "$tree/deploy/origins.mjs" > "$work/origins.json" || die "no origins for target $target"

site_books="$(py books)"
[[ -n "$site_books" ]] || die "no book in books.yaml has site: true"
mapfile -t books < <(cut -d' ' -f1 <<< "$site_books")
if [[ "$stage" == bundles ]]; then
  books_commit="${books_commit:-$commit}"
  mapfile -t roots < <(cut -d' ' -f3 <<< "$site_books")
  git cat-file -e "$books_commit^{commit}" 2>/dev/null || die "no commit $books_commit in $tree"
  git diff --quiet "$books_commit" "$commit" -- "${roots[@]}" || die "the book folders of $tree are not those of $books_commit"
fi

echo "build-for-compare: $stage of $tree ($commit), target $target"
if [[ "$stage" == bundles ]]; then
  # Parallel exports are safe: each book has its own content folder, report, variant text and AI
  # outputs cache (written by rename), and the exporter's temporary folders have random names.
  # Syncing is not, so no process syncs: TREE's environment holds every group already.
  rm -rf site/content site/variant-text
  export_one() {
    local book="$1" group="$2" started=$SECONDS with=()
    [[ "$group" == "-" ]] || with=(--group "$group")
    if uv run --no-sync "${with[@]}" python "$helper" export "$book" "$tag" "$runs_module" \
        "$work/$book.runs.json" > "$work/$book.log" 2>&1; then
      echo "build-for-compare: $book exported in $((SECONDS - started)) s"
    else
      echo "FAIL: build-for-compare: $book ($work/$book.log):" >&2
      tail -n 40 "$work/$book.log" >&2
      return 1
    fi
  }
  failed=0 running=0
  while read -r book group _; do
    if (( running >= jobs )); then wait -n || failed=1; running=$((running - 1)); fi
    export_one "$book" "$group" < /dev/null &
    running=$((running + 1))
  done <<< "$site_books"
  while (( running > 0 )); do wait -n || failed=1; running=$((running - 1)); done
  (( failed == 0 )) || die "an export failed"
  clean after

  [[ "$(LC_ALL=C ls site/content)" == "$(printf '%s\n' "${books[@]}" | LC_ALL=C sort)" ]] || die "site/content does not hold exactly the site books"
  content_digest="$(py digest site/content)"
  py runs "$work/runs.json" "$work" "${books[@]}"
  extra=("notebook_runs=@$work/runs.json")
  mkdir "$part"
  cp -a site/content "$part/content"
  cp -a site/ids "$part/ids"
else
  source_record="$(dirname "$content")/build-record.json"
  [[ -f "$source_record" ]] || die "$source_record is missing: --content takes the content folder of a build"
  tag="$(py get "$source_record" release_tag)"
  books_commit="$(py get "$source_record" books_commit)"
  content_digest="$(py get "$source_record" content_digest)"
  [[ "$(py get "$source_record" books)" == "${books[*]}" ]] || die "$source_record lists other books than $tree/books.yaml"
  [[ "$(py digest "$content")" == "$content_digest" ]] || die "$content does not fit its record"

  rm -rf site/content site/variant-text site/dist runner/dist \
    site/.astro site/node_modules/.astro site/node_modules/.vite
  cp -a "$content" site/content
  [[ "$(py digest site/content)" == "$content_digest" ]] || die "site/content is not a true copy"

  # build-site.sh, steps 2 to 7.
  "${SITE_PNPM[@]}" -C site install --frozen-lockfile
  "${SITE_PNPM[@]}" -C site build
  "${SITE_PNPM[@]}" -C site structure-report
  "${SITE_PNPM[@]}" -C site search-index
  "${SITE_PNPM[@]}" -C site slide-audit
  "${SITE_PNPM[@]}" -C site pwa-build
  "${SITE_PNPM[@]}" -C runner install --frozen-lockfile
  "${SITE_PNPM[@]}" -C runner build
  node deploy/release.mjs site/dist runner/dist

  [[ "$(py digest site/content)" == "$content_digest" ]] || die "the build changed site/content"
  clean after
  read_id() { node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).release_id)' "$1"; }
  release_id="$(read_id site/dist/release.json)"
  [[ "$release_id" =~ ^[0-9a-f]{64}$ && "$release_id" == "$(read_id runner/dist/release.json)" ]] || die "the two release.json have no common release id"
  extra=("release_id=$release_id")
  mkdir "$part"
  cp -a site/content "$part/content"
  cp -a site/dist "$part/site"
  cp -a runner/dist "$part/runner"
fi

[[ "$(py digest "$part/content")" == "$content_digest" ]] || die "$part/content is not a true copy"
[[ "$(git rev-parse HEAD)" == "$commit" ]] || die "$tree moved to another commit during the build"
node -e 'console.log(JSON.stringify(process.argv.slice(1)))' "${books[@]}" > "$work/books.json"
py record "$part/build-record.json" "stage=$stage" "code_commit=$commit" "books_commit=$books_commit" \
  "release_tag=$tag" "target=$target" "origins=@$work/origins.json" "books=@$work/books.json" \
  "content_digest=$content_digest" "${extra[@]}"
mv -T "$part" "$out"
echo "build-for-compare: $stage of $commit in $out (${SECONDS} s)"
