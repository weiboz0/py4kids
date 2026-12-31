"""Makes site/test/fixtures/aio-cases/aio-ml: some of aio-ml's items with their test cases.

The book's own statements, table and `cases.yaml` files, exported as for the site, so the fixture is
what a bundle holds. The lessons are cut to a paragraph, and every unit keeps only the items below.

    F1-p01 (Set A)  several parts, inputs in the Given code       C1-p10 (Set B)  functions, arguments
    F1-p03 (Set B)  a ban and required answers that are not scored
    F1-p13 (Set C)  a ban on one function                         F1-p20 (Set C)  tests on an answer, one input set
    C4-p16 (Set C)  one input set, a file

A change to one of these items makes the fixture stale; `tests/test_aio_cases_fixture.py` says so.

Usage, from the repository's root: .venv/bin/python site/test/fixtures/make_aio_cases.py [--out FOLDER]
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tools.aio import site_outputs
from tools.export.bundle import export_book

BOOK = "aio-ml"
OUT = Path(__file__).parent / "aio-cases" / BOOK
UNITS = {"01-F1-scientific-python": ["F1-p01", "F1-p03", "F1-p13", "F1-p20"], "06-C1-ml-fundamentals": ["C1-p10"],
         "09-C4-classical-ml-practice": ["C4-p16"]}


def repo(tmp: Path) -> Path:
    """This repository by links, with a copy of the books: the exporter reads a book's own folder and the index."""
    root = tmp / "repo"
    root.mkdir()
    for path in ROOT.iterdir():
        if path.name.startswith("aio-"):  # a book's root may not be a link
            shutil.copytree(path, root / path.name)
        elif path.name not in {".git", "site"}:
            (root / path.name).symlink_to(path)
    for command in (["init", "-q"], ["add", "aio-ml", "aio-dl"]):
        subprocess.run(["git", "-C", str(root), *command], check=True, capture_output=True)
    return root


def empty_outputs(_root: Path, _book: str, path: Path) -> list[list[dict]]:
    cells = json.loads(Path(path).read_text(encoding="utf-8"))["cells"]
    return [[] for cell in cells if cell["cell_type"] == "code"]


def main(out: Path = OUT) -> None:
    site_outputs.notebook_outputs = empty_outputs  # the lessons are cut anyway
    for old in (path for path in out.rglob("*") if path.is_file()):
        old.unlink()
    with tempfile.TemporaryDirectory() as tmp:
        full = Path(tmp) / "bundle"
        export_book(repo(Path(tmp)), BOOK, full)
        book = json.loads((full / "book.json").read_text(encoding="utf-8"))
        book["entries"] = [entry for entry in book["entries"] if entry["id"] in UNITS]
        documents = {"book.json": book}
        for record in book["entries"]:
            document = json.loads((full / record["file"]).read_text(encoding="utf-8"))
            document["items"] = [item for item in document["items"] if item["label"] in UNITS[record["id"]]]
            if [item["label"] for item in document["items"] if "program" in item] != UNITS[record["id"]]:
                raise SystemExit(f"{record['id']}: an item has no cases")
            document["files"] = sorted({name for item in document["items"] for name in item["files"]})
            part = document["lesson"]["parts"][0]  # a bundle has a lesson: its first words will do
            text = next(block for block in part["blocks"] if block["type"] == "prose")
            document["lesson"]["parts"] = [{key: value for key, value in part.items() if key not in {"cwd", "session"}}
                                           | {"blocks": [text]}]
            documents[record["file"]] = document
            for name in document["files"]:
                (out / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(full / name, out / name)
    for name, document in documents.items():
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    options = argparse.ArgumentParser()
    options.add_argument("--out", type=Path, default=OUT)
    main(options.parse_args().out)
