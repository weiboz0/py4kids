"""The Python half of scripts/build-for-compare.sh (plan sep-001; docs/plans/sep/build-record.md).

Each command runs in the environment of the tree under test, with that tree as the working
directory; this file itself comes from the wrapper's checkout.

  books                         one "<id> <dependency_group or -> <folder>" line per `site: true` book
  export BOOK TAG MODULE OUT    export one book with the tree's own CLI; write MODULE.RUNS to OUT
  runs OUT DIR BOOK...          gather DIR/<book>.runs.json of each book in OUT
  digest CONTENT                the content digest of the build record
  record OUT KEY=VALUE...       write OUT (JSON); a value starting with @ is read from that JSON file
  get FILE KEY                  one value of a record; a list is printed space-separated
"""

from __future__ import annotations

import hashlib
import importlib
import json
import sys
from pathlib import Path


def fail(message: str) -> None:
    raise SystemExit(f"FAIL: build-for-compare: {message}")


def books() -> None:
    import yaml

    catalog = yaml.safe_load(Path("books.yaml").read_text(encoding="utf-8"))
    for book in catalog["books"]:
        if book.get("site") is True:
            print(book["id"], book.get("dependency_group") or "-", book.get("root") or book["id"])


def export(book: str, tag: str, module_name: str, out: str) -> None:
    tree = Path.cwd().resolve()
    try:
        module = importlib.import_module(module_name)
    except ImportError as error:
        fail(f"no module {module_name} in {tree}, which holds RUNS (--runs-module): {error}")
    runs = getattr(module, "RUNS", None)
    if not isinstance(runs, list):
        fail(f"{module_name} has no list RUNS")
    from tools import cli

    for loaded in (module, cli):
        if tree not in Path(loaded.__file__).resolve().parents:
            fail(f"{loaded.__name__} comes from {loaded.__file__}, not from the tree {tree}")
    code = cli.main(["--book", book, "export", "--release", tag])
    if code:
        fail(f"{book}: the export ended with {code}")
    # A lesson cell that ran out of time under load changes its block without failing the export.
    report = json.loads((tree / "build" / "site-report" / f"{book}.json").read_text(encoding="utf-8"))
    slow = sorted(key for key, probe in (report.get("probes") or {}).items()
                  if probe.get("status") == "timeout")
    if slow:
        fail(f"{book}: lesson cells timed out (use fewer --jobs): {', '.join(slow)}")
    Path(out).write_text(json.dumps(runs), encoding="utf-8")


def runs(out: str, folder: str, *book_ids: str) -> None:
    gathered = {book: json.loads((Path(folder) / f"{book}.runs.json").read_text(encoding="utf-8"))
                for book in book_ids}
    Path(out).write_text(json.dumps(gathered), encoding="utf-8")


def digest(content: str) -> None:
    root = Path(content)
    if root.is_symlink() or not root.is_dir():
        fail(f"{content} is not a folder")
    lines = []
    for path in root.rglob("*"):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            fail(f"{path} is not a regular file or folder")
        if path.is_file():
            lines.append((path.relative_to(root).as_posix(),
                          hashlib.sha256(path.read_bytes()).hexdigest()))
    if not lines:
        fail(f"{content} has no files")
    text = "".join(f"{path}\0{sha}\n" for path, sha in sorted(lines))
    print(hashlib.sha256(text.encode("utf-8")).hexdigest())


def record(out: str, *pairs: str) -> None:
    data: dict = {"format": 1}
    for pair in pairs:
        key, value = pair.split("=", 1)
        data[key] = (json.loads(Path(value[1:]).read_text(encoding="utf-8"))
                     if value.startswith("@") else value)
    Path(out).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def get(path: str, key: str) -> None:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("format") != 1 or key not in data:
        fail(f"{path} is not a build record of format 1 with {key}")
    value = data[key]
    print(*value) if isinstance(value, list) else print(value)


if __name__ == "__main__":
    command, *arguments = sys.argv[1:]
    {"books": books, "export": export, "runs": runs, "digest": digest, "record": record,
     "get": get}[command](*arguments)
