# Plan aio-005 — The runner: scientific packages, plots and data files; runnable aio code

**Status:** draft v1, for the plan gate.
**Spec:** design 019 v6 D1, D2, D11, and §3 row aio-005 (it replaces design 014's aio-003b).
**Repository:** py4kids (runner, site, export); the shared `tools/aio/` part is mirrored to py4aio.
**Autopilot** per AGENTS.md. **Depends on:** aio-004 (the shipping inventory). Rebase on runner-001 (stop signal), which edits `runner/src/worker.ts`.

## Goal

A student opens an aio lesson, presses Run on a numpy, pandas, scikit-learn or matplotlib block, and sees its output and plots, online or offline.
Blocks that need torch, torchvision, gensim or seaborn stay read-only and say why. Practice items whose code can run get an editor and Run, and keep their self-check until aio-006.
The Python books download nothing new and behave as before.

**Measured** (Node, local disk, core + load + import): numpy 2.3 s; with pandas 4.5 s; with scikit-learn 5.8 s; with matplotlib 4.2 s; all five 9.3 s and 188 MB of heap. Three such workers fit a desktop, not every phone (Phase B).

## Phase A — packages in the build

- `runner/packages.json`: the five names and the import names each provides. `runner/scripts/packages.ts` closes them over `pyodide-lock.json`, downloads each file once from jsDelivr's `pyodide/v<pin>/full/`,
  verifies the lock's sha256 (a mismatch fails the build), and caches in the git-ignored `build/pyodide-packages/<pin>/`. A complete cache needs no network.
- They are copied to `runner/dist/pyodide-packages/<pin>/`. `deploy/release.mjs` `describeRunner` puts them in a new `packages` section: `{dir, cache, sets: {numpy: {files, bytes}, …}}`, in neither the shell nor `pyodide`. The 25 MiB check covers them.
- The site's release info gains each book's package bytes, so the download button states the true size.

## Phase B — envelope 4 and workers

- **Envelope 4** (N−1: version 3 is still served, version 2 no longer): optional `packages: string[]` (closed names, sorted, unique) on `run`, `reset` and `ping`; optional `cwd` (a relative path, no dot segments) on `run`; optional `images: {png: base64, width, height}[]` on `result`.
  The JSON schemas, the hand-written validators and their agreement test change together. The site client sends 4.
- **Loading.** `boot` carries the package list. The worker calls `loadPackage` with `packageBaseUrl` set to our directory and hash checking on, imports each package's listed modules, sets `MPLBACKEND=Agg`, then seals. Nothing is fetched after the seal.
- **Choosing a worker.** A `PyWorker` has its set. A request takes the spare if the spare holds a superset; otherwise the spare is retired and one is booted for the union of the sets this page has asked for. At most three workers, as now; at most two when the union holds scikit-learn or pandas.
  A lesson session boots with the lesson's whole set. A reset keeps it.
  An empty set boots exactly today's worker.
- **Undeclared package.** `ModuleNotFoundError` for one of the five gains one line: "This exercise does not provide pandas."
- **Images.** After a run, the harness saves each open figure as PNG (at most 6, 1600 px on the longer side, 4 MB in all; the rest are counted in a note), then closes it. `plt.show()` is a no-op. A figure left open by an earlier block is not shown again.
- **`cwd`.** The harness makes the directory and runs there; mounted paths stay rooted at the session directory. So `data/x.csv` mounted beside `practice/` is `../data/x.csv` to the program.
- **One worker per Check** (design 019 D11): the harness gains `run_cases`, taking a list of cases, with the per-case resets D11 lists. This plan ships and tests the harness function and its envelope message (`run` with `cases`, replies streamed one per case); aio-006 is its first caller on the site.

## Phase C — offline

- `offline.ts` gains the cache kind `packages-<dir>`. `homeOf` puts a fetched wheel there; `lookup` serves it; `cleanupPlan` treats it like `pyodide`.
- `precache` gains `packages`, the book's sets, sent by the site only for a book that has any. Its confirmed record stores them (records without the field mean none).
- An installing worker completes the package files of the sets that confirmed records name, and no others.

## Phase D — runnable classification and data

- `tools/aio/site_export.py`: a block is runnable unless its notebook, up to and including it, imports a package outside the five and the standard library, launches a process, or reads a file outside the shipping inventory. An item uses the same rule over its statement **and** its solution; only the boolean and package list leave the solution.
- A runnable block exports `prelude` (every earlier runnable code block of its part, since notebook cells share state), `packages` and `files`. Schema step (additive): `packages` on a block, item and entry, `cwd` on an entry.
- An item's `starter` becomes its whole program (given cells and slots, in order), so Run works. Its check stays `self-check`.
- Provenance paragraphs in lessons and the same-book link rewrite (deferred from aio-003) land here, as does the `## Task` requirement route for aio-dl.
- The read-only line now says what is missing: "This code needs PyTorch, which a browser can't run. Run it in Jupyter."

## Phase E — the site

- `lesson-run.ts`, `practice.ts` and `run-support.ts` pass packages and `cwd`, show images under the output with alt text ("Plot 1 of 2 from your code"), and say "Loading numpy and pandas (first time only)…" while the set boots.
- The budget for a run with packages is 20 s; the Python books keep 5 s.

## Phase F — verification (named)

- **Unit:** package closure and a wrong hash; envelope 4 and 3; worker choice (superset, union, retire, limits); offline plans; the classification rule, with a negative fixture for each clause; the harness's images, `cwd` and `run_cases` resets.
- **Contamination:** every runnable `aio-ml` solution of units 01 and 09 through `run_cases` in order, in reverse and alone gives the same observations.
- **Both runtimes:** a CI script runs every runnable lesson block and item solution under Node with the same Pyodide and wheels. Each passes, or the block is marked not runnable with a listed reason; the list is reviewed.
- **Playwright:** a numpy block, a pandas block reading `../data`, an sklearn fit, a two-figure plot; an undeclared package; a torch block's read-only line; Stop during package loading; network sealed after packages load.
- **PWA:** download `aio-ml`, go offline, run a plot; upgrade the release offline; download a Python book and assert that no wheel is fetched or cached.
- **Targets** (design D11), on this machine, warm: ten cases under 5 s for numpy and under 10 s for all five.
- **Regression:** the four Python books' bundles are byte-identical except the schema version and release stamps; their e2e suites pass unchanged.
- `scripts/ci-local.sh --all-books` green in py4kids, and in py4aio for the mirror. Then deploy, and check one block live.

## Out of scope

- Cases and scoring (aio-006), Try-its (aio-007). Any notebook change.
- **Verification-phase exemption:** none claimed; Phase F is the named phase.

## Plan Review

## Content Review

## Post-Execution Report
