#!/usr/bin/env bash
# Run every lesson block and practice solution of the `runs_code` books (books.yaml) that the site offers to run, under
# Node with the runner's own Pyodide, packages and harness (plan aio-005; aio_tools/site_runnable.py
# decides what runs, runner/scripts/browser-runs.ts runs it), and the test cases of its items (plan
# aio-006; aio_tools/case_runs.py, runner/scripts/case-runs.ts).
#   --check (default): compare with the committed rows, aio_tools/browser_runs.json; change no tracked file.
#   --check --report: the same, and write the reports.
#   --write: write the rows and the reports, for a change that is meant to alter them. Read the reports afterwards.
# The jobs hold solutions, so they and the reports (what failed, and which blocks print something else
# than their notebook stores) stay in the book's git-ignored build/browser-runs/.
# Usage: scripts/browser-runs.sh [--check [--report] | --write]
set -euo pipefail
cd "$(dirname "$0")/.."

mode=(--check)
case "$*" in
  '' | --check) ;;
  '--check --report') mode=(--check --report) ;;
  --write) mode=(--write) ;;
  *) echo "usage: scripts/browser-runs.sh [--check [--report] | --write]" >&2; exit 2 ;;
esac

# shellcheck source=scripts/site-env.sh
. scripts/site-env.sh
site_node_env || { echo "FAIL: browser-runs: Node >= 22.12 is required (.nvmrc; nvm install)" >&2; exit 1; }
site_pnpm || { echo "FAIL: browser-runs: pnpm not found (corepack enable)" >&2; exit 1; }
"${SITE_PNPM[@]}" -C runner install --frozen-lockfile

books="$(uv run python - <<'PY'
import yaml

for book in yaml.safe_load(open("books.yaml", encoding="utf-8"))["books"]:
    if book.get("site") is True and book.get("runs_code") is True:
        print(book["id"], book.get("root", book["id"]))
PY
)"
[[ -n "$books" ]] || { echo "FAIL: browser-runs: no book in books.yaml has site: true and runs_code: true" >&2; exit 1; }
status=0
while read -r book root; do
  jobs="$root/build/browser-runs/$book.jobs.json"
  uv run --group aio python -m aio_tools.site_runnable jobs --book "$book" --out "$jobs" < /dev/null
  node runner/scripts/browser-runs.ts "${mode[@]}" "$jobs" < /dev/null || status=1
  # The items with test cases (plan aio-006 Phase E): every case has the verdict that it has in CPython.
  cases="$root/build/browser-runs/$book.cases.json"
  uv run --group aio python -m aio_tools.case_runs jobs --book "$book" --out "$cases" < /dev/null || status=1
  node runner/scripts/case-runs.ts "${mode[@]}" "$cases" < /dev/null || status=1
done <<< "$books"
exit "$status"
