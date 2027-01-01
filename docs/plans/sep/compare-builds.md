# How to compare two builds

Use this when a step moves or changes shared code and the books must stay as they are.
It compares the old code and the new code on the same books.
Nothing here deploys anything.

## 1. Make the folders

Make two linked worktrees (`git worktree add --detach`) in folders with different names: one at the old commit, one at the new commit.
The wrapper refuses a main checkout, because a release may wait there for its deploy.
The books must be the same in both: the program refuses two records with different book commits.
While books and code share a repository, give both bundle builds the same `--books-commit`, the full SHA of the old commit.
The wrapper stops if a book folder of the tree is not the one of that commit.

Set up each worktree from nothing:

```
uv sync --frozen --group aio
pnpm -C site install --frozen-lockfile --offline
pnpm -C runner install --frozen-lockfile --offline
```

Then copy these git-ignored folders from the main checkout, where they exist: `aio-ml/reference/cache`, `aio-dl/reference/cache`, `build/aio-outputs` and `build/pyodide-packages`.

## 2. Run both stages

Run both programs from one fixed commit that holds this plan, never from the trees that you compare.
`OLD` and `NEW` are the two worktrees, `SHA` is the old commit, and `CMP` is a folder outside both.

```
scripts/build-for-compare.sh --stage bundles --tag pdfs-2026-12-10 --books-commit SHA OLD CMP/a-bundles
scripts/build-for-compare.sh --stage bundles --tag pdfs-2026-12-10 --books-commit SHA NEW CMP/b-bundles
uv run python -m tools.compare_builds bundles CMP/a-bundles CMP/b-bundles

scripts/build-for-compare.sh --stage sites --content CMP/a-bundles/content OLD CMP/a-sites
scripts/build-for-compare.sh --stage sites --content CMP/a-bundles/content NEW CMP/b-sites
uv run python -m tools.compare_builds sites CMP/a-sites CMP/b-sites --content CMP/a-bundles/content
```

Both websites are built from the old content, so a difference in stage 2 comes from the site or runner code.
Builds of two different trees can run at the same time.
On this machine, two at once took 6 minutes for the bundles and 42 seconds for the sites.
The module that holds `RUNS` is `aio_tools.site_outputs`.
A tree from before phase B of sep-003 has it under its old name: build that one with `--runs-module tools.aio.site_outputs`.

Exit code 0 means the same, 1 means differences, and 2 means refused.
If both builds are of the same code commit, a line says so: then the run shows only that builds repeat.
The program refuses one folder given twice.
A refusal is not an answer: a build or a list is wrong, and it must be put right first.

## 3. The two lists

Use a list only for a difference that you have explained.
An entry that is not used is refused.

**Noise** (`bundles --noise FILE`) is for a number that changes on each run, such as a time, in the output of a lesson's code block in an AI book.
Everything outside the places `<<name>>` must be equal.

```yaml
- file: content/aio-ml/entries/01-F1-scientific-python.json
  pointer: /lesson/parts/1/blocks/3/output
  template: |
    list comprehension: <<loop>> seconds
    whole-array math:   <<array>> seconds
    same first five results? True
  reason: the lesson measures its own running time
```

**Intended differences** (`sites --intended FILE`) are for HTML pages outside the books, `_headers` and `_redirects`.
Write the list before the run, with the SHA-256 of the file on each side, or `absent`.

```yaml
- file: site/about/index.html
  old: <SHA-256 of the old file>
  new: <SHA-256 of the new file>
  reason: the page names the new repository
```

These entries are examples.
Today's two builds needed no entry in either list.

## 4. The outputs of the AI notebooks

The export runs an AI notebook that has no stored outputs, and keeps the result in `build/aio-outputs`.
It finds a result again by the notebook, `uv.lock`, the unit's files, the book's `curriculum/` and `data/`, and the downloaded files that the unit uses.

- **`uv.lock` changes:** every one of these notebooks runs again.
- **A notebook's path changes:** it runs again, because the paths of the unit's files count too.
- **The code that runs notebooks changes:** nothing runs again by itself, and old results would hide a fault.
  Make one export of each tree with an empty `build/aio-outputs`.

When notebooks run again, measured times differ, and the noise list may be needed.
The record counts the runs: `hit` came from the folder, `stored` ran and was kept, `uncacheable` runs every time.
Today that is 119 `hit` and 18 `uncacheable`.
The 119 were equal because both trees had the same copied results, so this does not show what a fresh run gives.

## 5. What the program does not say

`sep-001-faults/make_faults.py` puts faults in on purpose, and `sep-001-faults/results.txt` holds what the program said.

- The words of the search index must be sorted and their page numbers must rise, or the build is refused.
  A word in another chunk than before is a difference.
  The order of a word's accented variants is not compared, because it changes with the page numbers between two right builds.
- If many words and filter values differ and all the lines name the same few pages, look at the index's page list: those pages have probably changed places in it.
- If an id is lost from a ledger, every later line of the ledger is reported too: read the line with the lowest number.
