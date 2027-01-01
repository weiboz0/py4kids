# sep-004 — The exporter finds a book's own code through the registry

**Status:** draft v1.
Part of design 020 (py4aio `docs/designs/020-full-separation.md`), step 1. Stacked on sep-003 B. Tooling only; no unit or mock test changes.

## Goal

1. Shared code (`tools/`) names no package of the AI books. A book's content model names its exporter, in `books.yaml`.
2. A book whose code runs on the site says so. If the runner is then missing, the export **fails**; today it silently makes read-only pages.
3. `site-check` never repeats a failure whose cause is gone, and its key covers every committed file that it reads.

The exported bundles stay the same bytes. Every exception would be a finding.

## Why now

The shared code becomes a repository without books (design D4). There, `from aio_tools.site_export import ...` would be an import of something that is not there, and a missing runner would be the normal case for a while in py4aio.
The third point cost two full runs in sep-002 A: a failure from a folder that was not copied yet was repeated after it had been copied.

## Phase A — the exporter and the command line

**Registry.** `books.yaml` gets one new top-level key:

```yaml
content_models:
  aio: {exporter: "aio_tools.site_export:export_aio", cli: "aio_tools.cli:main"}
```

- `py4kids` is built in and may not be listed. A book with another `content_model` needs its row here.
- `tools/books.py` gets one reader of a row, which returns the two entry points, loaded only when used (`importlib`). It checks the form `package.module:name`, and that the package is a folder of this repository, never something that happens to be installed.
- **One place says which models exist:** `CONTENT_MODELS` in `tools/books.py` and the same list inside `ci-local.sh` step 1 ask the registry. `tools/guard.py` keeps its own list on purpose: main's guard must not learn a model from a branch. So a third model needs a change of the guard first.

**The contract of an exporter:** `exporter(root, book) -> Assembly`, with the fields that `bundle.py` reads today (`book_doc`, `documents`, `files`, `keys`, `report`, `guard.check(contents)`), written down as a `Protocol` in `tools/export/bundle.py`. Its errors are `ExportError`; `AioExportError` becomes a subclass of it, so the two `try` blocks in `_export_aio` go.
A missing field is an error with its name and not an empty value.

**Uses changed:** `tools/export/bundle.py` (the branch on `"aio"`), `tools/cli.py` (`py4kids-tools aio ...` runs the row's `cli`; the command stays), `tools/export/check.py` (the package in the key is the exporter's top folder).
**Uses kept:** tests on `content_model` in `tools/books.py`, `concept_scan.py`, `variants/check.py`, `compare_builds.py`, `check.py:129` and the site. They ask what kind of book this is, not where its code lies. `tools/ci_scope.py` names `aio_tools/` still; scope has its own plan (STEP1, part 9).

## Phase B — `runs_code`

- New flag `runs_code: true` on `aio-ml` and `aio-dl`. `Runnable.enabled` is this flag, no longer "is there a `runner/packages.json`".
- Flag set and no runner: `FAIL: aio-ml: runs_code is set, and runner/packages.json is missing`. Runner there and flag not set: read-only pages, as today without a runner, and rows of `browser_runs.json` for that book are findings.
- The flag is allowed only on a model that has an exporter row. Python books run through the same runner without it, as today; `books.yaml` says so beside the flag.
- **py4aio must not set the flag before design step 5:** it has no runner. Until then the two registries differ in this one key. `tools/aio_mirror.py` compares folders, not the registry, so nothing else changes.
- **Counts as a record.** `tests/data/runnable-counts.yaml` holds for each book: runnable blocks, runnable items, scored items, Try-its, cases. A test compares them with the export that `site-check` has just made. An intended change edits the record in the same commit. Without it a fault that turns off half of the blocks is no difference that any test names.

## Phase C — `site-check`'s memory

`build/site-check/<book>/findings.json`:

1. **A list with a `FAIL:` is not stored.** It is computed again until it passes. A committed failure stops CI anyway, so nothing that passes gets slower.
2. **A pass is not stored if a notebook's run was `uncacheable`** (`site_outputs.RUNS`): that run read something that no key covers. Counted first; if a book has such runs as a rule, the plan comes back for a round.
3. **The key covers what is read.** Added: `pyproject.toml`, `.python-version`, and the folders of other registered books that the export reads. Those are the book's `depends_on`, transitively, its `variant_of`, its `peers`, and for an aio book the round 1 aio book (`site_outputs.py` reads its `curriculum/artifacts.yaml`). Today a changed concept list of `python-projects` leaves the key of `acsl` as it was. Whole folders, not single files: a key that is too wide costs an export, one that is too narrow hides a fault.
4. **Ignored folders are not in the key, on purpose.** `reference/cache/`: each file that a run may read has its SHA-256 in the committed `artifacts.yaml` and is compared before use, so a stored pass says something about committed input only. `build/aio-outputs/` is keyed by content. If one of them is missing later, the real export says so itself: `build-site.sh` does not read `findings.json`. A test holds that last sentence.
5. `CACHE_VERSION` 13.

## Verification (named)

- **Comparison:** bundles, ids, progress maps and check files of all six books from sep-003 B's result and from this branch, with the script of split-001 and an empty output cache once: the same.
- **Tests:** no row for a model; a row for `py4kids`; a row whose module, name or form is wrong, or whose package is installed but not a folder here; an exporter that leaves out a field; an exporter for a made-up model in a throwaway repository with one tiny book, exported to a valid bundle. `py4kids-tools aio` with its exit codes, 3 included. A scan that no file under `tools/` imports `aio_tools`.
- Flag without runner, runner without flag, flag on a Python book. The record of counts: one block turned off is noticed.
- Memory: a failure from a missing ignored file passes after the file is there, without deleting anything; a pass is read again; each input of the key changed alone (committed, uncommitted, untracked) refuses the stored list, for a Python book with and without `depends_on` and for both aio books; an uncacheable run is not stored.
- `scripts/browser-runs.sh --check`; `scripts/ci-local.sh --all-books`.
- py4aio takes the same change to `tools/` and `aio_tools/` in a pull request of its own, without the flag: its bundles of both books are the same before and after, and `ci-local.sh --all-books`.

## Way back

Revert the pull request; then an old stored list cannot be mistaken, because its `CACHE_VERSION` is another.

## Out of scope

The scope table and its silent gaps (own plan), separate roots for code and books, the schema's version range, archives, demo books.

## Plan Review
