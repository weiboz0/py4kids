# sep-020: the comparison of the tests, before and after

This folder holds the program behind the section "No test lost" of [the plan](../sep-020-sort-tests.md).

| File | What it is |
|---|---|
| `compare_tests.py` | the six checks; its docstring defines the map |
| `sep020_recorder.py` | the pytest plugin that writes down what a run does |
| `plant_faults.py` | the ten faults, planted in a throwaway copy |
| `map.yaml` | made by whoever moves the tests: where each thing went, and why it differs |

## How to run

Everything is written under `--out`, outside the repository.
Both trees need `pnpm install --offline --frozen-lockfile` in `runner/`, and the same packages:

```bash
uv sync -q --offline --frozen --inexact --group aio     # in each tree, never while a pytest runs
```

Without the `aio` group `test_aio_cases_fixture.py` fails (numpy) and one test of `test_runner_programs.py` is skipped (sklearn).
Each recording notes its groups and the hash of its package list, and two trees whose packages differ are not compared.
Only the bookless run (`nobooks`) has a fresh environment with the `dev` group alone; its skips for want of a package of the `aio` group are printed as `READ:`.

```bash
export UV_NO_SYNC=1 TMPDIR=/dev/shm
PY=OLD/.venv/bin/python; C=docs/plans/sep/sep-020-sort/compare_tests.py; OUT=.../sep20-rec
$PY $C record OLD --out $OUT                       # each test file in a process of its own
$PY $C run    OLD --out $OUT --way full --way ci --way release
$PY $C record NEW --out $OUT
$PY $C run    NEW --out $OUT --way full --way ci --way release --way books
for check in cases statements reads outcomes nobooks missing; do
  $PY $C $check OLD NEW --out $OUT --map map.yaml
done
$PY docs/plans/sep/sep-020-sort/plant_faults.py OLD NEW --out $OUT --map map.yaml
```

- A result is kept with the content of the whole tree (without `docs/plans/sep/`), the installed packages and the recorder. If one of them changes, it is made again; if nothing changed, a stopped `record` goes on where it was.
- Recording all 101 old files took just under two hours on a machine that two other CI runs used; four site files take most of it.
- Not to be listed in the map, because the program sees it itself: a path made from `__file__` one folder deeper, a module docstring, an import that is gone. Such an entry is reported as unused.
- `--only tests/test_x.py` limits a check to old files, for work in between. Unused entries of the map are then not reported.
- `cases` and `statements` need no recording and take seconds. Begin with them.
- Only one pytest runs at a time for one `--out`.
- `nobooks`, `missing` and `plant_faults.py` work on copies under `OUT/copies/` and remove them. The trees themselves only get `build/` and caches, which git ignores.

## What each check proves

1. **`cases`**: every old test function and case has its new id, every new one its old one or a reason, and a case of the same id still has the same parameter values. It finds functions in the source too, so a file that skips at import does not hide them.
2. **`statements`**: every top-level statement stands unchanged in the place that the map names, and nothing stands in the new files that no old file says. Position, comments and module docstrings do not count; a path made from `__file__` counts as the place that it names. Every listed difference is printed as a diff (`READ:`). It cannot judge a listed difference: **a person has to read them.** Files outside `tests/` and data files are compared byte for byte.
3. **`reads`**, each old test for itself:
   - the files that it opened and the folders that it listed are opened by its new ids too;
   - no case passes fewer asserts;
   - a test that got the real lexicon gets it still, or its copy if the map lists that; a test in `tests/books/` never gets a copy;
   - each name and fixture that it uses stands for the same thing (functions by their text, constants by their value).
   - A replaced input is proved against the old file: same bytes, a part of it, or each text in a constant.
4. **`outcomes`**: for the full run with and without `PY4KIDS_CI=1`, `tests/books/` alone, and the line in `build-release.sh` (read from each tree's own script): no failure, and no case that passed is skipped or not run.
5. **`nobooks`**: in a copy without the six book folders, and again with a `books.yaml` of three other ids: only functions of `stays_real` do not pass, and all cases are collected. An entry that claims to fail there and passes is a finding.
6. **`missing`**: without each of the four books in turn, every file in `tests/books/` that read the book fails, nothing new is skipped, and a test that read the book and passes without it needs a reason. A file of which every test that opened the book has a reason may pass as a whole.

## Limits

- **Other processes:** what a started process reads is not seen; only its name, the number of starts, and files of the tree that stand in its arguments. That holds for notebook kernels, solutions under the judge, `git`, `bash` and the variant generators. The count of starts is compared, and a fall is printed as `READ:`. `reads` says how many functions are concerned.
- **Caches inside one process:** a file that an earlier test left in a cache is not opened again, so the record names the first test only. A test is therefore compared with what it opened itself in the old tree.
- **Questions without opening:** `exists()`, `is_dir()` and `stat()` leave no trace. Listing a folder does.
- **Asserts** are those of `assert` that passed. `pytest.raises` and `monkeypatch` are not counted; check 2 covers their text.
- **New files** of the map (`new_files`) come from no old one, so nothing is compared. Each Python file among them is printed as `READ:`. A fixture that a test did not have before is a finding of `reads`.
- **Values** are compared by their text (`repr`). An object whose text does not show its content looks the same.
- The recorder uses one private function of pytest 9.1 (`_check_if_assertion_pass_impl`), so that no explanation is made for each passed assert. With another pytest, look first whether `record` still counts asserts.
- The order of statements in a file is not compared; a constant that gets another value by it shows in check 3.
- Outcomes are of this machine: a test that skips for want of a program (Quarto, pandoc, LaTeX, Node) skips on both sides.
