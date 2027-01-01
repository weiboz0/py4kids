#!/usr/bin/env bash
# Authoritative local gate for py4kids.
set -euo pipefail
script_repo_root=$(cd "$(dirname "$0")/.." && pwd)
export PY4KIDS_CI=1

# --all-books renders every publication book's editions (required before a release); without it,
# step 5 renders only the books the change touches and step 6 builds the site only when the change
# touches it (design 010 D7).
# The AI Olympiad books (content_model: aio) are verified in weiboz0/py4aio, not here (plan ci-003).
# This gate checks that their copy here equals a verified one (tools/aio_mirror.py), and the
# website's side of them: their export, their pages, that no answer leaks, and the code that grades
# students' programs.
usage="usage: scripts/ci-local.sh [--all-books]"
scope_args=()
while (($#)); do
  case "$1" in
    --all-books) scope_args=(--all-books) ;;
    *) echo "$usage" >&2; exit 2 ;;
  esac
  shift
done

cd "$script_repo_root"

step() { echo; echo "=== $1 ==="; }

step "1/7 registry + lint"
# The book list and each book's feature flags come from books.yaml (design 008); nothing here pins
# a book id. One line per book: "<id> <flag> <flag> ...".
books="$(uv run python - <<'PY'
import sys
from pathlib import Path

import yaml

from tools.books import content_model_findings

catalog = yaml.safe_load(open("books.yaml", encoding="utf-8"))
if catalog.get("books_version") != 2:
    sys.exit("FAIL: books.yaml books_version must be 2")
for book in catalog["books"]:
    if book.get("root") != book["id"] or not Path(book["root"]).is_dir():
        sys.exit(f"FAIL: book {book['id']!r}: root must equal the id and exist")
    # content_model / aio_round (design 014 D1): an `aio` book is an imported olympiad book.
    model = book.get("content_model", "py4kids")
    if model not in ("py4kids", "aio"):
        sys.exit(f"FAIL: book {book['id']!r}: content_model must be 'py4kids' or 'aio', got {model!r}")
    if model == "aio":
        rnd = book.get("aio_round")
        if not isinstance(rnd, int) or isinstance(rnd, bool) or rnd < 1:
            sys.exit(f"FAIL: book {book['id']!r}: an aio book requires a positive integer aio_round")
        forbidden = [flag for flag in ("judge", "patterns", "acsl", "labs", "answer_variants") if flag in book]
        if forbidden:
            sys.exit(f"FAIL: book {book['id']!r}: flags not allowed on an aio book: {', '.join(forbidden)}")
    elif "aio_round" in book:
        sys.exit(f"FAIL: book {book['id']!r}: aio_round is allowed only on a content_model: aio book")
    # try_its_complete (plan tryit-004 Phase 0.2): book-wide Try-it completeness, a boolean that
    # needs both the test_cases and teaching_markers flags (a quoted "true" must not disable it).
    if "try_its_complete" in book:
        if not isinstance(book["try_its_complete"], bool):
            sys.exit(f"FAIL: book {book['id']!r}: try_its_complete must be a boolean")
        if book["try_its_complete"] and not (book.get("test_cases") is True
                                             and book.get("teaching_markers") is True):
            sys.exit(f"FAIL: book {book['id']!r}: try_its_complete requires test_cases and teaching_markers")
    # runs_code (plan sep-004): a quoted "true" would silently make every page read-only.
    if "runs_code" in book:
        if not isinstance(book["runs_code"], bool):
            sys.exit(f"FAIL: book {book['id']!r}: runs_code must be a boolean")
        if model != "aio":
            sys.exit(f"FAIL: book {book['id']!r}: runs_code is allowed only on a content_model: aio book")
    flags = [flag for flag in ("publication", "judge", "patterns", "acsl", "site", "runs_code", "labs", "teaching_markers", "test_cases", "try_its_complete", "answer_variants") if book.get(flag) is True]
    print(book["id"], *flags)
# content_models (plan sep-004): where the code of a model that is a package of its own lies. It adds
# no model to the two above.
if problems := content_model_findings(Path(".")):
    sys.exit("\n".join(problems))
PY
)"
echo "registry: $(cut -d' ' -f1 <<< "$books" | paste -sd' ')"
# Variant sources only in a book with `answer_variants` (design 018 D7). It covers every registered
# book here, because the per-book loop below skips aio books and unflagged checks.
uv run python -m tools.variants.check
uv run ruff check tools/ aio_tools/ tests/ scripts/ runner/py

# `dependency_group` is a routing VALUE (design 011 §7), read as a SEPARATE line from the boolean
# feature flags above: "<id> <group-or-empty>". A book with a group runs its heavy notebook/exec
# and test commands under `uv run --group <group>`; a group-free book runs plain `uv run`.
groups="$(uv run python - <<'PY'
import yaml

catalog = yaml.safe_load(open("books.yaml", encoding="utf-8"))
for book in catalog["books"]:
    print(book["id"], book.get("dependency_group") or "")
PY
)"
declare -A GROUP
while read -r gid ggrp; do GROUP["$gid"]="$ggrp"; done <<< "$groups"

# `content_model` (design 014 D1/D2) is likewise a VALUE read on its own line: "<id> <model>"
# (py4kids when absent; validated in the registry check above, with aio_round). Steps 2-5 route on
# MODEL: of their checks, an aio book runs only the website's.
models="$(uv run python - <<'PY'
import yaml

catalog = yaml.safe_load(open("books.yaml", encoding="utf-8"))
for book in catalog["books"]:
    print(book["id"], book.get("content_model") or "py4kids")
PY
)"
declare -A MODEL
while read -r mid mmodel; do MODEL["$mid"]="$mmodel"; done <<< "$models"
is_aio() { [[ "${MODEL[$1]:-py4kids}" == aio ]]; }

# The AI Olympiad books (plan ci-003). Their exporter needs the `aio` dependency group (design 014
# D8), and their copy here must equal a commit that py4aio verified when a branch changes it.
while read -r mid _; do
  is_aio "$mid" || continue
  if [[ "${GROUP[$mid]:-}" != aio ]]; then
    echo "FAIL: book '$mid': a content_model: aio book requires dependency_group: aio" >&2; exit 1
  fi
  echo "NOTE: $mid: its content is verified in weiboz0/py4aio, not here (plan ci-003)"
done <<< "$models"
uv run python -m tools.aio_mirror

has_flag() { [[ " $2 " == *" $1 "* ]]; }

# Run a py4kids-tools check for a book, routed through its dependency group when it declares one.
book_run() {
  local book="$1"; shift
  local grp="${GROUP[$book]:-}"
  if [[ -n "$grp" ]]; then
    uv run --group "$grp" py4kids-tools --book "$book" "$@"
  else
    uv run py4kids-tools --book "$book" "$@"
  fi
}

step "2/7 unit tests"
# The global suite stays GROUP-FREE: it must not require any book's dependency group (design 011
# §7). A routed book's own tests live OUTSIDE tests/ (under its <root>/**/tests/) precisely so this
# run does not import that book's heavy stack. One test there exports an aio book: it is left out by
# name and runs with the aio suite below.
uv run pytest -q --ignore=tests/test_aio_cases_fixture.py

# Routed per-book suites: a book with a dependency_group runs its own tests under that group. For a
# book that ships a data/ generator substrate (design 011 §6/§9), CI first REGENERATES the seeded
# catalog + interactions (nothing is committed — output is gitignored), then runs the invariant +
# package tests against fresh output, so the substrate is verified every run without tracked data.
# PYTHONHASHSEED pins hash-dependent iteration for the routed (heavy/ML) commands (design 011 §7
# determinism contract); the seeded generators already thread one numpy rng and normalise gzip mtime.
while read -r book grp <&3; do
  [[ -n "$grp" ]] || continue
  # aio books have no per-book suite: the website's tests of them run below.
  is_aio "$book" && continue
  echo "routed suite: $book (uv run --group $grp)"
  # A book with a single generator driver (design 013 §4.3) regenerates through it; the driver
  # generates every output twice in-process and fails on a checksum mismatch. Otherwise the
  # catalog + interactions generator pair runs, unchanged.
  if [[ -f "$book/data/generate.py" ]]; then
    PYTHONHASHSEED=0 uv run --group "$grp" python "$book/data/generate.py"
  elif [[ -f "$book/data/gen_catalog.py" && -f "$book/data/gen_interactions.py" ]]; then
    PYTHONHASHSEED=0 uv run --group "$grp" python "$book/data/gen_catalog.py"
    PYTHONHASHSEED=0 uv run --group "$grp" python "$book/data/gen_interactions.py"
  fi
  # A book's seeded model cache (design 011 §9; the U14 plan): regenerated-only like the data and
  # rebuilt from that fresh data every run, BEFORE the suite whose required check validates it.
  for build_models in "$book"/projects/*/scripts/build_models.py; do
    if [[ -f "$build_models" ]]; then
      PYTHONHASHSEED=0 uv run --group "$grp" python "$build_models"
    fi
  done
  PYTHONHASHSEED=0 uv run --group "$grp" pytest -q "$book"
done 3<<< "$groups"

# The website's side of the aio books: that their export is right and leaks no answer, against this
# repository's exporter; and the code that grades students' programs, builds their test cases and
# decides what runs. No comparison ties these tools to py4aio's any more (plan sep-003), and py4aio
# has no runner: test_case_runs, test_site_cases, test_site_runnable and test_site_tryits skip there
# and run only here. tests/test_ci_aio.py says which files must stand in these commands, and why any
# other module that the website uses has none.
echo "routed suite: aio site export and grading"
uv run --group aio pytest -q aio_tools/tests/test_site_export.py aio_tools/tests/test_site_outputs.py \
  aio_tools/tests/test_case_program.py aio_tools/tests/test_case_runs.py aio_tools/tests/test_cases.py \
  aio_tools/tests/test_site_cases.py aio_tools/tests/test_site_runnable.py aio_tools/tests/test_ci_scope.py \
  aio_tools/tests/test_site_tryits.py aio_tools/tests/test_tryits.py aio_tools/tests/test_parity_audit.py \
  aio_tools/tests/test_books.py aio_tools/tests/test_model.py aio_tools/tests/test_answerkey.py \
  aio_tools/tests/test_publish.py aio_tools/tests/test_runs_code.py
# By themselves: two conftest.py in one run would take each other's place. The second file runs in the
# plain run too, where one of its tests skips without scikit-learn.
uv run --group aio pytest -q tests/test_aio_cases_fixture.py tests/test_runner_programs.py

step "3/7 notebook structure + execution"
while read -r book flags <&3; do
  # aio books run none of the py4kids-model step-3 commands.
  is_aio "$book" && continue
  for check in hygiene-check structure-check noexec-check cell-lint milestone-check exec-solutions exec-lessons; do
    book_run "$book" "$check"
  done
  if has_flag publication "$flags"; then
    book_run "$book" lesson-outputs-check
  fi
  # Real-simulator labs (design 013 §7.2): static lab rules, then the analysis cells executed
  # against the book's generated sample CSV, under the book's dependency group.
  if has_flag labs "$flags"; then
    book_run "$book" lab-check
  fi
done 3<<< "$books"

step "4/7 curriculum + assets"
# Per-entry checks iterate existing dirs, so they cover authored entries and are inert for
# unauthored ones. Flag-gated checks follow each book's books.yaml flags (see the comments there);
# books without `judge` run the turtle checks. Fastforward relaxation keys on prereq_policy.
while read -r book flags <&3; do
  if is_aio "$book"; then
    # aio books run none of the py4kids-model curriculum checks above or below, turtle checks
    # included; only the site export check keeps its meaning (design 014 D2).
    if has_flag site "$flags"; then
      book_run "$book" site-check
    fi
    continue
  fi
  for check in manifest-check prereq-check coverage-check concept-scan; do
    book_run "$book" "$check"
  done
  if has_flag patterns "$flags"; then
    for check in technique-spiral pattern-marker patterns-doc-check; do
      book_run "$book" "$check"
    done
  fi
  book_run "$book" stretch-check
  if has_flag judge "$flags"; then
    book_run "$book" judge-check
    book_run "$book" source-policy
  else
    book_run "$book" turtle-check
    book_run "$book" turtle-real-check
  fi
  if has_flag acsl "$flags"; then
    book_run "$book" acsl-check
  fi
  # Lesson teaching markers (design 015 D4): fails on FAIL:, prints its WARN: cross-checks.
  if has_flag teaching_markers "$flags"; then
    book_run "$book" teaching-check
  fi
  # Ten test cases per exercise (design 015 D1-D3): a unit's cases.yaml against its reference
  # solution (the eight case rules and completeness); fails on FAIL:.
  if has_flag test_cases "$flags"; then
    book_run "$book" cases-check
  fi
  # Short-answer variants (design 018): the build of every unit's variants.yaml and the
  # independence scans; fails on FAIL:.
  if has_flag answer_variants "$flags"; then
    book_run "$book" variants-check
  fi
  # The learning-website export (design 012; plan 101): prints its INFO:/WARN: lines and fails on
  # FAIL:. A pass is stored by committed tree hashes, so the one of the unit-test run above (which
  # checks the same books) is not repeated on a clean tree. A failure is never stored.
  if has_flag site "$flags"; then
    book_run "$book" site-check
  fi
done 3<<< "$books"

step "5/7 PDF build"
# Handouts and the syllabus for every py4kids-model book, judge books included (design 010 D5); build-pdf.sh
# fails on a missing glyph. A publication book's editions render only when the change touches the
# book, or anything under tools/, aio_tools/ or scripts/, or books.yaml (design 010 D7, tools/ci_scope.py), or
# with --all-books. publish-audit needs the render, so it is skipped with it; never silently.
# An aio book's PDFs and editions are built and audited in py4aio (plan ci-003).
rendered=()
skipped=()
while read -r book flags <&3; do
  # Neither PDF command below may see an aio book: they build the py4kids content model.
  is_aio "$book" && continue
  bash scripts/build-pdf.sh --book "$book"
  if has_flag publication "$flags"; then
    decision="$(uv run python -m tools.ci_scope --book "$book" "${scope_args[@]}")"
    echo "book editions: $book: $decision"
    if [[ "$decision" == render:* ]]; then
      bash scripts/build-book.sh --book "$book"
      uv run py4kids-tools --book "$book" publish-audit
      rendered+=("$book")
    else
      echo "SKIP: $book: book editions and publish-audit (${decision#skip: })"
      skipped+=("$book")
    fi
  fi
done 3<<< "$books"
echo "book editions rendered: ${rendered[*]:-none}; skipped: ${skipped[*]:-none}"

step "6/7 site"
# The learning website (design 012 part B; plan 103): build-site.sh exports every `site: true`
# book and builds site/ with Astro, then the site's vitest suite and its browser tests run (plan 103
# Phase F: `pnpm -C site e2e`, Playwright on Chromium). It needs Node >= 22.12
# (.nvmrc; activated through nvm when the shell's default is older), pnpm and a Chromium. The
# build is scoped like the editions (design 010 D7): it runs when the change touches site/, tools/, aio_tools/,
# runner/, scripts/, books.yaml, .nvmrc or a site book (tools/ci_scope.py --site), or with --all-books.
# A site change with a missing tool fails; an out-of-scope change skips, printed, never silent.
. scripts/site-env.sh
# Scope is resolved first. A change in the site's scope MUST be verified: a missing tool then fails
# the gate (plan 103 content review). Only an out-of-scope change skips, and the skip is printed.
decision="$(uv run python -m tools.ci_scope --site "${scope_args[@]}")"
echo "site: $decision"
if [[ "$decision" == render:* ]]; then
  if ! site_node_env; then
    echo "FAIL: site in scope but node >= 22.12 is missing (.nvmrc; nvm install)" >&2; exit 1
  elif ! site_pnpm; then
    echo "FAIL: site in scope but pnpm is missing (corepack enable)" >&2; exit 1
  elif ! site_chromium; then
    echo "FAIL: site in scope but no Chromium was found" >&2; exit 1
  fi
  bash scripts/build-site.sh
  "${SITE_PNPM[@]}" -C site test
  # The Python runner's envelope tests (plan 104; its harness is tested by pytest in step 2).
  "${SITE_PNPM[@]}" -C runner test
  # Phase F: Playwright end-to-end, axe, the no-network and header proofs (again with the service
  # workers active: project site-sw), then Lighthouse, against the built dist/ served by
  # site/scripts/serve.mjs; then the installable, offline site (plan 105 Phase E,
  # site/playwright.pwa.config.ts: every book offline with both servers stopped, the update path,
  # installability, axe on the new UI) on dist/, and its hook tests on a PY4KIDS_TEST_HOOKS=1 build
  # made into build/site-hooks/ (site/scripts/hooks-build.ts), never into the dists.
  "${SITE_PNPM[@]}" -C site e2e
  # Plan 104 Phase D (slow): every reference solver of every `judge: true` book runs in Pyodide through
  # the runner against all its fixtures, and every verdict must equal tools/judge.py's.
  "${SITE_PNPM[@]}" -C site e2e:solvers
else
  echo "SKIP: site (${decision#skip: })"
fi

step "7/7 pre-merge guard"
bash scripts/pre-merge-guard.sh

echo
echo "ci-local: ALL GREEN"
