# Plan sep-001 — A comparison of two builds

**v2** (2026-12-31) folds plan-review round 1 (both REJECT): two stages, a rule for the search index, derived values checked and not listed, protected data, no mapping of names, more faults. It also follows the author's answer "One site".
**v1** (2026-12-31) was the first draft.

**Origin:** the author, 2026-12-31: full separation of the AI Olympiad books, with one website at learn.futurespark.cc built from the shared repository.
**Design:** design 020 of weiboz0/py4aio, step 0 and "Same bundles and site". It is being revised to one website; this step stays in it.
**Autopilot** per AGENTS.md.

## Goal

A program that says whether two versions of the shared code make the same books, check data and website from the same book sources, and names every difference.
Each step of the separation that moves or reconfigures shared code must leave the books as they are.
The session that moves the code does not write this check.

## Two stages

**Stage 1, the exporter.** Old and new code each export the books from the same commit. The two `content/` folders and the id ledgers are compared.
**Stage 2, the website.** Old and new code each build site and runner from **one and the same** `content/` folder, the old one's. The two dists are compared.
So nothing that varies in the export can reach pages, the search index or a hash in stage 2, and no list of exceptions for it is needed there.

Release tag, target and book list are the same on both sides; the program refuses anything else.

## Each build is checked on its own first

By its own code, not the builders', the program computes again and compares with what the build says:

| Value | Made by |
|---|---|
| each bundle's `content_hash` | `tools/export/bundle.py` |
| the content-hashed names of the root assets, the name of the search index folder | `site/scripts/fingerprint.ts` |
| each offline manifest: every `url` and `bytes`, `count`, total, `packages`, `content_hash`, its file name | `site/scripts/offline-manifest.ts` |
| all of both `release.json`: shell lists and sizes, book summaries, Pyodide and package sets with sizes, the release id | `deploy/release.mjs` |

It also checks that each book page's `data-content-hash` is that of its bundle in `content/`.
Which files a manifest must list is not derived again from the pages: the lists of both builds are compared instead.
A build that fails here is refused (exit 2).

## Then the two are compared

**Stage 1**

- `ids/` and `content/`: same files, byte for byte.
- **Noise** may be listed for one thing only: the stored output of a code block in an AI lesson, given by file, JSON pointer and a pattern that both values must match in full. Known candidates are wall-clock lines in aio-ml 01 and 04 and aio-dl B2-024. With noise in a book, its `content_hash` differs; the program says so and has already checked both.
- The program itself refuses a noise entry for any other field, so checks, answers, revisions, keys and ids cannot be excused by a list. The four Python and contest books can have no noise at all.

**Stage 2**

- Every file outside the search index, `_offline/` and `release.json`: same files, byte for byte. In `search/index.html` the verified name of the index folder is replaced first, in its `data-pagefind` attribute only.
- **The search index.** Pagefind 1.5.2 orders its filters differently on each run, so filter and meta files and their names change between two right builds. Therefore: fragments and index chunks have the same names and bytes; loader, worker and WebAssembly too; each filter is unpacked and decoded, and has the same values with the same sets of pages; `pagefind-entry.json` and the meta file are equal after the names of filter and meta are replaced by what they stand for.
- **Manifests and `release.json`**: the lists of `url` and `bytes`, as sets, without the entries of the index's filter and meta files and of intended files. Totals and hashes follow from files that are compared already, and were checked above.
- **Intended differences:** a list gives a file and the SHA-256 of its content on each side, or its absence on one side, written before the run. It may name only pages and files outside the book folders, never a book's file, a check, `mastery.json` or a runner file. Each use is printed.

An entry of either list that is not used is an error. There are no wildcards.

**Generated names are not mapped.** If a step changes Astro's names under `_astro/`, the comparison fails, and that step's plan either keeps the names or extends this program with tests of its own.

## Phase A — The program and its tests

`tools/compare_builds.py`, standard library and PyYAML only, with a small decoder for the filter format.
`python -m tools.compare_builds bundles OLD NEW [--noise F]` and `… sites OLD NEW --content C [--intended F]`.
Exit 0: the same. 1: differences, each with its file and place. 2: refused.
The last lines count the files compared in each part; a part without files is a refusal.
The comparison always runs from a fixed commit of this program, never from the tree under test.

`tests/test_compare_builds.py` uses small folders, and an index made by the pinned Pagefind and committed as a fixture (two runs on the same pages). It checks that the program:
1. passes on equal builds, and on the two index runs;
2. finds, with dependent hashes made again and the exact file and place named: a changed check file, a deleted page, an added page, a changed page, a changed item revision in `mastery.json`, a changed `data-revision` in a page alone, a changed runner file, a file missing from one manifest;
3. finds a page moved to another book in the index, and a changed fragment;
4. refuses each wrong derived value alone;
5. accepts listed noise, finds a second change in the same file, and refuses noise for a check, a revision, a hash, a key or a book that is not an AI book;
6. accepts an intended page with exactly the given content and its changed size in `release.json`; refuses one for a protected file;
7. refuses a stale entry, another tag or book list, an empty part, and a symbolic link.

## Phase B — Two builds of today's code

1. Two worktrees at this branch's base commit, in folders of different names, each set up from nothing: no `site/.astro`, `node_modules/.astro` or `node_modules/.vite`. Both get the git-ignored AI `reference/cache` folders, `build/aio-outputs` and `build/pyodide-packages` from the main checkout.
2. **Stage 1:** both export all six books with the release tag. For every AI notebook the run records whether its output came from the cache, was stored, or cannot be cached (`site_outputs.RUNS`). Every difference is explained before it is listed.
3. **Stage 2:** both build site and runner for production from the first one's `content/`, by the commands of `build-site.sh` after its export, with the guards of `build-release.sh`: no test hooks, no origin overrides.
4. **Faults put in on purpose**, in copies of the second build, with the dependent values made again by `writeBookManifests` and `deploy/release.mjs`: those of test 2. The program must answer 1 and name the changed file, not only what follows from it.
5. **File counts** of both dists against the host's 20,000 files and 25 MiB a file.

The builds wait until the py4aio session has said that its release build is over. Nothing is deployed.

## Phase C — Use

`docs/plans/sep/compare-builds.md`: in one page, how a later step makes the folders and runs both stages.
It says too that a change of `uv.lock` or of a notebook's path makes the AI notebooks run again, and that a change of the code that runs them needs one export with an empty outputs cache.
The noise list is committed beside it.

## Verification

- `uv run pytest tests/test_compare_builds.py`; Phase B's comparisons, faults and counts, recorded in this file.
- `scripts/ci-local.sh --all-books` before the PR.

## Out of scope

- Any change of the exporter, site, runner or books. This plan ships tooling only: no unit, project or checkpoint, so no notebook verification phase is needed.
- A fixed order in the search index, which would also stop needless downloads of saved books: a small change of the site with its own plan.
- Saved books from an old build and runner message versions 2 to 5: the offline suite has them; the plan of the step that needs them runs it.

## Risks

- **The program repeats rules of the builders.** A change of such a rule makes it refuse, which is the safe side.
- **A new Pagefind may change its format.** The decoder then refuses.

## Plan Review

### Round 1 (5dd1bbc0, v1)
- **[codex] gpt-6.3-astra: REJECT.** Four must-fix, two nits.
- **[opus] Opus 5.6: REJECT.** Seven must-fix, five nits.

All `[FIXED]` in v2.

1. `[FIXED]` [opus, by experiment] Pagefind 1.5.2 writes another filter and meta file on every run from equal pages, so the folder name, every offline manifest and the release id differ between two right builds. → A rule of its own for the index: fragments and index chunks byte for byte, filters decoded and compared as sets.
2. `[FIXED]` [both] Derived names and values (bundle hash, index folder, manifests, sizes, release description) → always checked in each build on its own, then compared as derived; a listed intended change may move only what follows from it.
3. `[FIXED]` [opus] Simpler: two stages. First the exported bundles; then both websites built from **the same** bundle folder (`PY4KIDS_SITE_CONTENT`), so that no noise of the content reaches pages, index or hashes.
4. `[FIXED]` [both] A copied cache does not make the AI lesson outputs equal: some notebooks are never cached and the key holds `uv.lock`. → Record hits and misses; frozen outputs; one cold run for a change of the executor.
5. `[FIXED]` [codex] Exceptions must never reach checks, progress maps, revisions or ids, whatever a list says.
6. `[FIXED]` [both] Mapping of generated names: one simultaneous one-to-one mapping, only in recognised references, chunks that import each other and equal stems included; or no mapping until a step needs it. v2: no mapping.
7. `[FIXED]` [both] More faults put in on purpose, each found by the comparison with its exact place, not by the self-check.
8. `[FIXED]` Nits: two build folders; clean caches; `reference/cache` and `build/pyodide-packages` in the setup; release guards of the build; pages tied to their bundle; no comparison of release ids with live; the program runs from a fixed commit.
