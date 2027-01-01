"""The small search indexes for tests/test_compare_builds.py (plan sep-001).

    uv run python -m tests.fixtures.compare_builds.make_indexes

makes `a`, `b` and `c` beside this file again, with the pinned Pagefind in site/node_modules:
`a` and `b` are two runs on the same pages, `c` is a run on the same pages written in another order.
Pagefind orders filter values differently on each run, so `b` is made until its filters differ
from `a`'s. It numbers pages in the order in which the file system lists them, so the pages are
written to /dev/shm, where that order follows the order of writing.

Only what holds data is kept: entry, meta, filters, chunks and fragments. The tests write
stand-ins for the loader, the worker and the WebAssembly, which are large and always the same.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGEFIND = HERE.parents[2] / "site" / "node_modules" / ".bin" / "pagefind"
KEPT = {".json", ".pf_meta", ".pf_filter", ".pf_index", ".pf_fragment"}

# Page folder: (book title, heading, text). The long run of one word fills a first chunk, so that
# the index has two.
PAGES = {
    "pybook/u1": ("Python Book", "Loops", "apple " * 21000),
    "pybook/u2": ("Python Book", "Names", "zebra apple Café mango zebra"),
    "aibook/l1": ("AI Book", "Models", "mango tensor Café cafe banana"),
    "aibook/l2": ("AI Book", "Vectors", "tensor banana zebra vector tensor"),
}


def main_element(folder: str) -> str:
    """The indexed part of a page; the tests put it into their pages too."""
    book, heading, text = PAGES[folder]
    number = list(PAGES).index(folder)
    return (f'<main data-pagefind-body data-pagefind-sort="place:{number}">'
            f'<h1>{heading}</h1><p data-pagefind-filter="book:{book}">{text}</p>'
            f'<p data-pagefind-filter="kind">{folder[-2:]}</p></main>')


def run(folders: list[str], out: Path) -> None:
    with tempfile.TemporaryDirectory(dir="/dev/shm") as temporary:
        root = Path(temporary)
        for folder in folders:
            (root / folder).mkdir(parents=True)
            (root / folder / "index.html").write_text(
                f'<!doctype html><html lang="en"><body>{main_element(folder)}</body></html>',
                encoding="utf-8")
        subprocess.run([PAGEFIND, "--site", root, "--quiet"], check=True)
        shutil.rmtree(out, ignore_errors=True)
        for path in sorted((root / "pagefind").rglob("*")):
            if path.suffix in KEPT:
                target = out / path.relative_to(root / "pagefind")
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(path, target)


def names(index: str, pattern: str) -> set[str]:
    return {path.name for path in (HERE / index).rglob(pattern)}


def main() -> None:
    folders = list(PAGES)
    run(folders, HERE / "a")
    for _ in range(200):
        run(folders, HERE / "b")
        if not names("a", "*.pf_filter") & names("b", "*.pf_filter"):
            break
    else:
        raise SystemExit("no run gave other filters")
    run([folders[i] for i in (2, 0, 3, 1)], HERE / "c")
    if names("a", "*.pf_index") == names("c", "*.pf_index"):
        raise SystemExit("the other order of writing changed no chunk")


if __name__ == "__main__":
    main()
