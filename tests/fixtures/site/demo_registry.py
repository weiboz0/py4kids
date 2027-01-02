"""A registry with two Python books and two AI books, and a made-up package for the AI books' model
(plan sep-005, A2).

`build_registry_root(path)` writes `books.yaml`, the folder of each book and the package. It is never
exported: the books are empty, and the package's exporter makes nothing. `copy_build_script` and
`link_venv` add what `scripts/build-book.sh` needs to run there.

`books-header.txt` holds the comment of `books.yaml` that explains every key; it stands in the registry
of the root at the same place. `tests/books/` compares it with the real one.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[3]
HEADER = (Path(__file__).parent / "books-header.txt").read_text(encoding="utf-8")

PACKAGE = "models_of_a_test"
EXPORTER, CLI = f"{PACKAGE}.site:export", f"{PACKAGE}.site:main"
CODE = '''
from tools.export.bundle import ExportError

made = None
class OwnError(ExportError):
    """As `AioExportError`: no `__init__`."""
def export(root, book):
    return made(root, book)
def main(argv):
    return argv
'''

BOOKS = [
    {"id": "demo-first", "number": 1, "root": "demo-first", "title": "First Demo Book", "depends_on": [],
     "publication": True, "site": True, "patterns": True},
    {"id": "demo-contest", "number": 2, "root": "demo-contest", "title": "Demo Contest Book",
     "depends_on": ["demo-first"], "judge": True, "acsl": True, "site": True, "test_cases": True},
    {"id": "demo-aio-one", "number": 3, "root": "demo-aio-one", "title": "Demo AI Book, Round 1",
     "depends_on": [], "content_model": "aio", "aio_round": 1, "dependency_group": "aio",
     "publication": True, "site": True, "runs_code": True, "test_cases": True},
    {"id": "demo-aio-two", "number": 3, "root": "demo-aio-two", "title": "Demo AI Book, Round 2",
     "depends_on": ["demo-aio-one"], "content_model": "aio", "aio_round": 2, "dependency_group": "aio",
     "publication": True, "site": True, "runs_code": True, "test_cases": True},
]


# --- the made-up package ------------------------------------------------------------------------


def write_model_row(root: Path, exporter: str = EXPORTER, cli: str = CLI) -> None:
    """Name the code of the model `aio` in the registry of `root`, which is made if it is not there."""
    path = root / "books.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else {"books_version": 2, "books": []}
    data["content_models"] = {"aio": {"exporter": exporter, "cli": cli}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data), encoding="utf-8")


def write_package(folder: Path, code: str = CODE) -> None:
    (folder / PACKAGE).mkdir(parents=True)
    (folder / PACKAGE / "__init__.py").write_text("")
    (folder / PACKAGE / "site.py").write_text(code)


def forget_package() -> None:
    """The next import reads the package anew."""
    for name in [name for name in sys.modules if name.split(".")[0] == PACKAGE]:
        del sys.modules[name]


# --- the registry root --------------------------------------------------------------------------


def header_of(text: str) -> str:
    """The comment lines of a `books.yaml` between `books_version:` and the first key after it."""
    lines = text.splitlines(keepends=True)
    start = next(n for n, line in enumerate(lines) if line.startswith("books_version:")) + 1
    end = next(n for n in range(start, len(lines)) if lines[n].strip() and not lines[n].startswith("#"))
    return "".join(lines[start:end])


def build_registry_root(root: Path) -> Path:
    root = Path(root)
    for book in BOOKS:
        (root / book["root"]).mkdir(parents=True)
    rest = {"content_models": {"aio": {"exporter": EXPORTER, "cli": CLI}}, "books": BOOKS}
    (root / "books.yaml").write_text("books_version: 2\n" + HEADER + yaml.safe_dump(rest, sort_keys=False),
                                     encoding="utf-8")
    write_package(root)
    return root


def copy_build_script(root: Path) -> None:
    """`scripts/build-book.sh` works in the folder above its own, so a root needs its own copy."""
    (root / "scripts").mkdir()
    shutil.copy2(REPO / "scripts" / "build-book.sh", root / "scripts")


def link_venv(root: Path) -> None:
    """The script starts `.venv/bin/python` in that folder: this repository's."""
    (root / ".venv").symlink_to(REPO / ".venv", target_is_directory=True)
