#!/usr/bin/env bash
# Run every lesson block and practice solution of the aio books that the site offers to run, under
# Node with the runner's own Pyodide, packages and harness (plan aio-005; tools/aio/site_runnable.py
# decides what runs, runner/scripts/browser-runs.ts runs it).
#   --check (default): compare with the committed rows, tools/aio/browser_runs.json; change nothing.
#   --write: write the rows, for a change that is meant to alter them. Read the reports afterwards.
# The jobs hold solutions, so they and the reports (what failed, and which blocks print something else
# than their notebook stores) stay in the git-ignored build/browser-runs/.
# Usage: scripts/browser-runs.sh [--check | --write]
set -euo pipefail
cd "$(dirname "$0")/.."

mode=--check
case "${1:---check}" in
  --check | --write) mode="${1:---check}" ;;
  *) echo "usage: scripts/browser-runs.sh [--check | --write]" >&2; exit 2 ;;
esac

# shellcheck source=scripts/site-env.sh
. scripts/site-env.sh
site_node_env || { echo "FAIL: browser-runs: Node >= 22.12 is required (.nvmrc; nvm install)" >&2; exit 1; }
site_pnpm || { echo "FAIL: browser-runs: pnpm not found (corepack enable)" >&2; exit 1; }
"${SITE_PNPM[@]}" -C runner install --frozen-lockfile

books="$(uv run python - <<'PY'
import yaml

for book in yaml.safe_load(open("books.yaml", encoding="utf-8"))["books"]:
    if book.get("site") is True and book.get("content_model") == "aio":
        print(book["id"])
PY
)"
status=0
for book in $books; do
  uv run --group aio python -m tools.aio.site_runnable jobs --book "$book" --out "build/browser-runs/$book.jobs.json"
  node runner/scripts/browser-runs.ts "$mode" "build/browser-runs/$book.jobs.json" || status=1
done
exit "$status"
