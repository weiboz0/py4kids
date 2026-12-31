"""Makes site/test/fixtures/aio-cases/aio-ml: aio-ml's real pilot items with trial test cases.

The books' own `cases.yaml` files come with plan aio-006 Phase F; these inputs are test data. The
exporter does the rest (statements, projection, hashes, revision fields), so the fixture is what a
bundle holds. The lessons are cut to a paragraph, and every unit keeps only the items below.

    F1-p01 (Set A)  several parts, inputs in the Given code       C1-p10 (Set B)  functions, arguments
    F1-p03 (Set B)  a ban and required answers that are not scored
    F1-p13 (Set C)  a ban on one function                         C4-p16 (Set C)  one input set, two cases, a file

Usage, from the repository's root: .venv/bin/python site/test/fixtures/make_aio_cases.py
"""

from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tools.aio import site_outputs
from tools.export.bundle import export_book

BOOK = "aio-ml"
OUT = Path(__file__).parent / "aio-cases" / BOOK
UNITS = {"01-F1-scientific-python": ["F1-p01", "F1-p03", "F1-p13"], "06-C1-ml-fundamentals": ["C1-p10"],
         "09-C4-classical-ml-practice": ["C4-p16"]}
CASES = {
    "F1-p01": {"sets": [{"temps": "5 + (np.arange(7 * 24).reshape(7, 24) * 11) % 17"},
                        {"temps": "12 + (np.arange(168).reshape(7, 24) * 5) % 11"}]},
    "F1-p03": {"sets": [
        {"a": f"np.array([{a}])", "b": f"np.array([{b}])", "weights": f"np.array([{w}])"} for a, b, w in (
            ("1.5, 6.25, 3.0, 8.75", "0.5, 4.75, 9.0", "2.65, 0.75, 4.15, 1.5, 7.35, 3.0"),
            ("3.25, 0.5, 5.0, 11.75", "7.5, 2.25, 1.0", "1.0, 5.55, 2.25, 0.5, 2.0, 6.85"),
            ("10.0, 2.75, 6.5, 0.25", "5.25, 8.0, 3.5", "3.15, 2.0, 0.4, 9.65, 1.25, 2.45"),
            ("4.5, 7.75, 1.25, 9.5", "2.0, 6.75, 11.25", "0.9, 8.35, 2.0, 2.15, 5.95, 1.75"),
            ("8.25, 5.5, 12.0, 3.75", "9.75, 1.5, 6.0", "6.45, 1.0, 3.85, 2.0, 0.6, 4.75"))]},
    "F1-p13": {"sets": [
        {"seats": f"np.pad((np.random.default_rng({seed}).random((12, 16)) < 0.4).astype(int), 1)"}
        for seed in range(1, 11)]},
    "C1-p10": {"sets": [{"labels": f"np.array({y})", "calls": f"np.array({p})"} for y, p in (
        ([1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 0], [1, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0]),
        ([0, 0, 1, 1, 1, 0, 0, 1, 0, 1, 0, 0, 0], [1, 1, 1, 1, 0, 0, 1, 1, 0, 1, 0, 0, 0]),
        ([1, 1, 1, 0, 1, 1, 1, 0, 1], [1, 0, 1, 1, 0, 1, 0, 1, 0]),
        ([0, 1, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 1], [1, 1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1]),
        ([1, 1, 0, 1, 0, 0, 0, 1, 0, 1, 1, 0], [0, 1, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0]))]},
    "C4-p16": {},
}
#: The table gains `presence` with Phase F; the fixture needs one now.
PRESENCE = {"F1-p03": {"same_a": "bool", "same_b": "bool", "close_count": "number", "cheap_fraction": "number"}}


def repo(tmp: Path) -> Path:
    """This repository by links, with a copy of the book in which the items have cases."""
    root = tmp / "repo"
    root.mkdir()
    for path in ROOT.iterdir():
        if path.name.startswith("aio-"):  # a book's root may not be a link
            shutil.copytree(path, root / path.name)
        elif path.name not in {"books.yaml", ".git", "site"}:
            (root / path.name).symlink_to(path)
    catalog = yaml.safe_load((ROOT / "books.yaml").read_text(encoding="utf-8"))
    next(book for book in catalog["books"] if book["id"] == BOOK)["test_cases"] = True
    (root / "books.yaml").write_text(yaml.safe_dump(catalog, sort_keys=False), encoding="utf-8")
    path = root / BOOK / "curriculum" / "parity-audit.yaml"
    table = yaml.safe_load(path.read_text(encoding="utf-8"))
    for unit in table["units"]:
        for row in unit["items"]:
            for answer in row.get("answers", []):
                if kind := PRESENCE.get(row["id"], {}).get(answer["what"]):
                    answer["presence"] = {"name": answer["what"], "kind": kind}
    path.write_text(yaml.safe_dump(table, sort_keys=False, allow_unicode=True), encoding="utf-8")
    for folder, items in UNITS.items():
        (root / BOOK / "units" / folder / "cases.yaml").write_text(yaml.safe_dump(
            {"cases_version": 1, "unit": folder.split("-", 1)[1],
             "items": {item: copy.deepcopy(CASES[item]) for item in items}}, sort_keys=False), encoding="utf-8")
    for command in (["init", "-q"], ["add", "aio-ml", "aio-dl"]):  # the exporter reads the index
        subprocess.run(["git", "-C", str(root), *command], check=True, capture_output=True)
    return root


def empty_outputs(_root: Path, _book: str, path: Path) -> list[list[dict]]:
    cells = json.loads(Path(path).read_text(encoding="utf-8"))["cells"]
    return [[] for cell in cells if cell["cell_type"] == "code"]


def main() -> None:
    site_outputs.notebook_outputs = empty_outputs  # the lessons are cut anyway
    shutil.rmtree(OUT, ignore_errors=True)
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
                (OUT / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(full / name, OUT / name)
    for name, document in documents.items():
        (OUT / name).parent.mkdir(parents=True, exist_ok=True)
        (OUT / name).write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
