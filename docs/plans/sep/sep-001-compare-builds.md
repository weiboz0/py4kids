# Plan sep-001 — A comparison of two builds

**v1** (2026-12-31), first draft.

**Origin:** the author, 2026-12-31: full separation of the AI Olympiad books, confirmed in both sessions.
**Design:** design 020 of weiboz0/py4aio (v6, gate closed), step 0 and "Same bundles and site".
**Autopilot** per AGENTS.md.

## Goal

A program that says whether two builds of this repository carry the same books, check data and website, and names every difference.
Steps 1, 4 and 9 of design 020 move or reconfigure the shared code; each must leave the four Python and contest books as they are.
The session that moves the code does not write this check.

## What is compared

A **build** is a folder with `content/` (the exported bundles), `site/` and `runner/` (the two dists) and `ids/` (the id ledgers).
Both builds come from the same commit of the books, the same release tag, target and book list, and the same cached AI lesson outputs.
The program refuses to compare when the release tag or the book list differ.

| Part | Rule |
|---|---|
| `ids/` | byte for byte |
| `content/` | same files, byte for byte, but for the listed noise |
| `site/`, `runner/` | same files, byte for byte, but for `release.json`, the listed noise and the intended differences |
| `release.json` | equal after the release id is taken out |

**Hashes are computed again, never skipped.**
For each build on its own the program computes, by its own code and not by importing the builders': each bundle's `content_hash`, each offline manifest's file list sizes and `content_hash` with the name of the manifest, the Pagefind folder's name, the ten-digit names of the root assets, and the release id.
A build whose own hashes do not agree with its files is refused.

**Generated names.** With `--map-names` only (step 4, if a moved source path changes Astro's names), a file under `_astro/` that exists on one side only is paired with one of the same stem and extension on the other.
A pair counts only when the two files are equal after every paired name in them is replaced; a file left without a partner, or with two possible ones, is a difference.
The names that follow from contents (manifests, Pagefind, root assets, release id) are paired in the same way, after the computation above.
Every pair is printed.

**Listed noise and intended differences** are two files in YAML, given by path.
A noise entry names one file, one place in it and a pattern that both values must match in full.
An intended entry names one file and the SHA-256 of its content on each side, or its absence on one side.
An entry that matches nothing is an error, so no list can grow stale.
There is no wildcard for files.

## Phase A — The program and its tests

`tools/compare_builds.py`, standard library and PyYAML only; `python -m tools.compare_builds OLD NEW [--noise F] [--intended F] [--map-names]`.
Exit 0: the same; 1: differences, each on one line with its file and place; 2: refused.
The last line counts the files compared in each part, so an empty comparison cannot look like a good one; zero files in any part is a refusal.

`tests/test_compare_builds.py` builds two small folders and checks that the program:
1. passes on equal builds, and counts every file;
2. names a changed check file, a missing file, an added file, and a changed item revision (the three faults of the design, and one more);
3. refuses a wrong `content_hash`, manifest, Pagefind name and release id, each alone;
4. accepts noise only where listed and only in the listed form; refuses a list entry that matches nothing;
5. accepts an intended file with exactly the given content, and no other;
6. maps a renamed `_astro` file with its importers, and refuses a renamed file whose content changed too, and an ambiguous pair;
7. refuses another tag, another book list, an empty part, and a symbolic link.

## Phase B — Two builds of today's code

1. In one worktree, at this branch's base commit, build twice from nothing: `scripts/build-release.sh`'s production build of all six books (`build-site.sh --release pdfs-2026-12-10`, `PY4KIDS_TARGET=production`). `content/`, both dists and `site/ids/` are copied away after each. The AI outputs cache is copied in from the main checkout before the first and is the same for both.
2. Compare. Each difference is looked at and explained; the known ones come from wall-clock times. What cannot be explained is a defect of its own, not noise.
3. **Faults put in on purpose**, each in a copy of the second build: a changed check file, a deleted page, a changed item revision in `mastery.json`, with the dependent hashes computed again, so that the comparison and not the self-check must find them.
4. The second build is compared with the live site's release: the same release id, or a list of why not.
5. **File counts** of both dists against the host's limit of 20,000 files and 25 MiB a file.

The builds run only when the py4aio session has said that its release build is over.
Nothing is deployed.

## Phase C — Use

`docs/plans/sep/compare-builds.md` says in one page how steps 1, 4 and 9 make the two builds and run the comparison.
The noise list is committed beside it.

## Verification

- `uv run pytest tests/test_compare_builds.py`; Phase B's comparison, faults and counts, recorded in this file.
- `scripts/ci-local.sh --all-books` before the PR.

## Out of scope

- Any change of the exporter, site, runner or books. This plan ships tooling only: no unit, project or checkpoint, so no notebook verification phase is needed.
- Saved books from an old build and runner message versions 2 to 5: the offline suite has them (`site/e2e-pwa/update.spec.ts`); step 4's plan runs it.
- A demo book, the contract suite and the sorting of tests (step 2).

## Risks

- **The program repeats rules of the builders** (how a hash is made). A change of such a rule makes it refuse, which is the safe side.
- **A noise list can hide a fault.** Hence one place, one pattern, no wildcard, and an error for a stale entry.

## Plan Review

### Round 1 (5dd1bbc0, v1)
- **[codex] gpt-6.3-astra: REJECT.** Four must-fix, two nits.
- **[opus] Opus 5.6: REJECT.** Seven must-fix, five nits.

All `[OPEN]` until v2. v2 waits for the author's answer whether there is one website or two, since that decides which later steps the comparison serves.

1. `[OPEN]` [opus, by experiment] Pagefind 1.5.2 writes another filter and meta file on every run from equal pages, so the folder name, every offline manifest and the release id differ between two right builds. → A rule of its own for the index: fragments and index chunks byte for byte, filters decoded and compared as sets.
2. `[OPEN]` [both] Derived names and values (bundle hash, index folder, manifests, sizes, release description) → always checked in each build on its own, then compared as derived; a listed intended change may move only what follows from it.
3. `[OPEN]` [opus] Simpler: two stages. First the exported bundles; then both websites built from **the same** bundle folder (`PY4KIDS_SITE_CONTENT`), so that no noise of the content reaches pages, index or hashes.
4. `[OPEN]` [both] A copied cache does not make the AI lesson outputs equal: some notebooks are never cached and the key holds `uv.lock`. → Record hits and misses; frozen outputs; one cold run for a change of the executor.
5. `[OPEN]` [codex] Exceptions must never reach checks, progress maps, revisions or ids, whatever a list says.
6. `[OPEN]` [both] Mapping of generated names: one simultaneous one-to-one mapping, only in recognised references, chunks that import each other and equal stems included; or no mapping until a step needs it.
7. `[OPEN]` [both] More faults put in on purpose, each found by the comparison with its exact place, not by the self-check.
8. `[OPEN]` Nits: two build folders; clean caches; `reference/cache` and `build/pyodide-packages` in the setup; release guards of the build; pages tied to their bundle; no comparison of release ids with live; the program runs from a fixed commit.
