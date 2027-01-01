# Plan sep-001 — A comparison of two builds

**v3** (2026-12-31) folds round 2 (both REJECT, details only): the index folder's name in manifests, complete search downloads, a closed list for intended files, a build record, how stage 2 gets its content.
**v2** (2026-12-31) folded plan-review round 1 (both REJECT): two stages, a rule for the search index, derived values checked and not listed, protected data, no mapping of names, more faults. It also follows the author's answer "One site".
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

**The content of stage 2** is copied byte for byte to `site/content` in both worktrees and checked there before and after the build. `PY4KIDS_SITE_CONTENT` stays unset: only Astro reads it, and the offline builder always takes `site/content`.

**Build record.** The wrapper that makes a build writes `build-record.json` beside it: commit of the code and of the books, release tag, book list, target, the origins that `deploy/origins.mjs` resolves, a digest of the content folder, and for stage 2 the release id.
The program ties the record to the build (tag, books, content digest and release id computed again; the site and runner origins found in the two `_headers` files) and refuses two records with another tag, target, origins, book list or book commit.

## Each build is checked on its own first

By its own code, not the builders', the program computes again and compares with what the build says:

| Value | Made by |
|---|---|
| each bundle's `content_hash` | `tools/export/bundle.py` |
| the content-hashed names of the root assets, the name of the search index folder | `site/scripts/fingerprint.ts` |
| each offline manifest: every `url` and `bytes`, `count`, total, `packages`, `content_hash`, its file name | `site/scripts/offline-manifest.ts` |
| all of both `release.json`: shell lists and sizes, book summaries, Pyodide and package sets with sizes, the release id | `deploy/release.mjs` |

It also checks that each book page's `data-content-hash` is that of its bundle in `content/`.
Every manifest must also list its whole book folder and every index file that is not a fragment (loader, worker, WebAssembly, entry, meta, filters, chunks), and no URL twice, or offline search would be broken in both builds alike.
Which fragments and shared assets it lists is compared between the builds.
A build that fails here is refused (exit 2).

## Then the two are compared

**Stage 1**

- `ids/` and `content/`: same files, byte for byte.
- **Noise** may be listed for one thing only: the stored output of a code block in an AI lesson, given by file, JSON pointer and a pattern that both values must match in full. Known candidates are wall-clock lines in aio-ml 01 and 04 and aio-dl B2-024. With noise in a book, its `content_hash` differs; the program says so and has already checked both.
- The program itself refuses a noise entry for any other field, so checks, answers, revisions, keys and ids cannot be excused by a list. The four Python and contest books can have no noise at all.

**Stage 2**

- Every file outside the search index, `_offline/` and `release.json`: same files, byte for byte. In `search/index.html` the verified name of the index folder is replaced first, in its `data-pagefind` attribute only.
- **The search index.** Pagefind 1.5.2 orders the values of its filters differently on each run [tested], so the filter and meta files, their names and the folder's name change between two right builds. It also numbers the pages in the order in which the file system lists them [tested], which changes chunks too. Therefore the index is compared by what it says:
  - loader, worker, WebAssembly and fragments: same names and bytes (a fragment is one page's text);
  - meta, filters and chunks are unpacked (gzip, `pagefind_dcd`, CBOR), and each page number is replaced by the page's fragment: same pages, same values with the same pages in each filter, same words with the same pages, positions and weights in the chunks;
  - `pagefind-entry.json`: equal after the meta file's hash is replaced;
  - what the decoder does not know is a refusal.
- **Manifests and `release.json`**: the lists of `url` and `bytes` are compared as sets, after the verified folder name is replaced in URLs that begin with `/pagefind/<name>/`. Filter, meta and chunk files are left out of this comparison, because each side was already found to list all of its own. Totals and hashes follow from files that are compared, and were checked above.
- **Intended differences:** a list gives a file and the SHA-256 of its content on each side, or its absence on one side, written before the run. Only these may be named: HTML pages outside the book folders, `_headers` and `_redirects`. Never a worker, a script or style (`_astro/`, `sw.js`, root assets), a book's file, a derived file or a runner file. Each use is printed, and its size is taken out of the lists above.

An entry of either list that is not used is an error. There are no wildcards.

**Generated names are not mapped.** If a step changes Astro's names under `_astro/`, the comparison fails, and that step's plan either keeps the names or extends this program with tests of its own.

## Phase A — The program and its tests

`tools/compare_builds.py`, standard library and PyYAML only, with a small decoder for the filter format.
`python -m tools.compare_builds bundles OLD NEW [--noise F]` and `… sites OLD NEW --content C [--intended F]`.
`scripts/build-for-compare.sh` makes one build of either stage, with its record.
Exit 0: the same. 1: differences, each with its file and place. 2: refused.
The last lines count the files compared in each part; a part without files is a refusal.
The comparison always runs from a fixed commit of this program, never from the tree under test.

`tests/test_compare_builds.py` uses small folders, and indexes made by the pinned Pagefind and committed as fixtures: two runs on the same pages, and one on pages written in another order. It checks that the program:
1. passes on equal builds, and on complete small dists (pages, manifests, `release.json`) around each of the three indexes;
2. finds, with dependent hashes made again and the exact file and place named: a changed check file, a deleted page, an added page, a changed page, a changed item revision in `mastery.json`, a changed `data-revision` in a page alone, a changed runner file, a page's asset missing from one manifest;
3. finds a page moved to another book in the index, a changed fragment, and a word that lost a page; refuses a manifest without a filter, without a chunk, or with a URL twice, the filter still being in the dist;
4. refuses each wrong derived value alone;
5. accepts listed noise, finds a second change in the same file, and refuses noise for a check, a revision, a hash, a key or a book that is not an AI book;
6. accepts an intended page with exactly the given content and its changed size in `release.json`; refuses one for `sw.js`, an `_astro/` script, a book's file, a derived file and a runner file;
7. refuses a stale entry, another tag, target, origin, book list or book commit, a record that does not fit its build, an empty part, and a symbolic link.

## Phase B — Two builds of today's code

1. Two worktrees at this branch's base commit, in folders of different names, each set up from nothing: no `site/.astro`, `node_modules/.astro` or `node_modules/.vite`. Both get the git-ignored AI `reference/cache` folders, `build/aio-outputs` and `build/pyodide-packages` from the main checkout.
2. **Stage 1:** both export all six books with the release tag. The wrapper calls the exporter in one process per book and saves `site_outputs.RUNS` at its end: for every AI notebook that was asked for outputs, whether they came from the cache, were stored, or cannot be cached. Notebooks with stored outputs never ask; the export report lists them. Every difference is explained before it is listed.
3. **Stage 2:** both build site and runner for production from the first one's `content/`, copied to their `site/content`, by the commands of `build-site.sh` after its export, with the guards of `build-release.sh`: no test hooks, no origin overrides.
4. **Faults put in on purpose**, in copies of the second build, with the dependent values made again by `writeBookManifests(dist, content)` and `deploy/release.mjs`: those of test 2. The missing manifest entry has a helper of its own (remove it, redo count, bytes, hash and name, then the release), because `writeBookManifests` would put it back. The program must answer 1 and name the changed file, not only what follows from it.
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
4. `[FIXED]` [both] A copied cache does not make the AI lesson outputs equal: some notebooks are never cached and the key holds `uv.lock`. → Record hits and misses; one cold run for a change of the executor.
5. `[FIXED]` [codex] Exceptions must never reach checks, progress maps, revisions or ids, whatever a list says.
6. `[FIXED]` [both] Mapping of generated names: one simultaneous one-to-one mapping, only in recognised references, chunks that import each other and equal stems included; or no mapping until a step needs it. v2: no mapping.
7. `[FIXED]` [both] More faults put in on purpose, each found by the comparison with its exact place, not by the self-check.
8. `[FIXED]` Nits: two build folders; clean caches; `reference/cache` and `build/pyodide-packages` in the setup; release guards of the build; pages tied to their bundle; no comparison of release ids with live; the program runs from a fixed commit.

### Round 2 (7430198a, v2)
- **[codex] gpt-6.3-astra: REJECT.** Six must-fix, one nit. Two stages, cache, names and setup closed.
- **[opus] Opus 5.6: REJECT** for one must-fix; would approve with it; six nits. Round-1 findings closed.

1. `[FIXED]` [both] The index folder's name is in every manifest URL → replaced there too; tests with complete dists.
2. `[FIXED]` [codex] A filter missing from a manifest could pass → each manifest must list every index file but fragments, once.
3. `[FIXED]` [codex; opus nit] Intended differences could excuse a worker or script → closed list: HTML pages outside books, `_headers`, `_redirects`.
4. `[FIXED]` [both] The override does not reach the offline builder → the same content copied to both `site/content`.
5. `[FIXED]` [both] The manifest fault was repaired by its own procedure → own helper.
6. `[FIXED]` [codex] No evidence of the target → build record tied to the build.
7. `[FIXED]` Nits: `RUNS` is per process; page order follows the file system [opus, by experiment], so the index is compared by page; "frozen outputs" removed. The revised design's version is added here when it exists.
