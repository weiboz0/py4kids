"""`site-check`: the bundle's ids, answer model and coverage (design 012 D3-D5, D7; plan 101 E).

`site_check_findings(root, book)` exports the book to `build/site-check/<book>/` and returns, in
this order:

1. `site.yaml` errors (then nothing else: the export needs the config);
2. schema errors, then missing and duplicate ids (the export fails on them, so nothing follows);
3. continuity against the committed ledger (`site/ids/<book>.json`);
4. `tag_findings` (misplaced, unknown or several `check-*` tags), then the statement tie
   (`statement_tie_findings`: an authored `also_check` or `requirements` entry not in the item's
   statement, or `also_check` on a self-check item; plan 102 Phase 0);
5. concept-override `FAIL:`s (unregistered `metadata.concepts` ids on lesson cells and items;
   a malformed or blockless `metadata.teaches` marker, schema 2.1.0);
6. the answer-model findings (`answer_model_findings`, plan 101 Phase F; check 8, a converted
   `stdin-cases` item's check, timing and structural leak, plan acsl-cases-001; check 9, the
   variants and the variant-free projection, plan sav-001); run for
   the `py4kids` books only: another model's exporter brings its own leak guard (plan aio-003 H.5);
7. classification coverage: with `classification: confirmed`, a `FAIL:` per item without a
   `check-*` tag; then one `INFO:` line with the confirmed/total count and the kinds (Try-its stay
   out of it: their kind is `cases.yaml`'s, `report["tryits"]`);
8. a `FAIL:` per real-lesson probe `error` or `timeout`, naming the cell key;
9. `WARN:` per over-budget fixture item, per unmatched sample, per probe `mismatch`.

Only `FAIL:` lines fail. A list without one is stored in `build/site-check/<book>/findings.json` and
given again while its key is the same (plan sep-004). A list with one is never stored: its cause may be
outside the key, such as a folder that was not copied yet, and would be repeated when it is gone.

The key (`cache_key`) is the committed git hash of everything committed that the findings depend on:

- `<book>/`, and the other books that its export reads: `depends_on`, `variant_of` and `peers`, and
  theirs; for an aio book also the one of round 1, whose `curriculum/artifacts.yaml` is for both;
- `tools/`, `runner/py/` (the case module `case_norm.py` and `fake_turtle.py`, which the case
  observations run), `books.yaml`, `uv.lock`, `pyproject.toml`, `.python-version`, `site/ids/<book>*`;
- for an aio book its exporter's package (`books.yaml` `content_models`), the runner's two files, which
  decide what runs, and the names in the repository's top folder, each with its kind, because the
  catalog refuses a book's folder that is not registered.

The stored list is read and written only when `git status` shows no change in those paths.

What a stored pass does **not** promise, because git does not see it: the outputs of notebook runs that
the recorder calls uncacheable (`site_outputs.py`; 18 notebooks of aio-ml, which read the system's time
zone file), and what a notebook reads in the places that the recorder allows without a hash (`~/.cache`,
the temporary folder, matplotlib's settings, site-packages). Every real export runs the former again,
and reads no `findings.json`. The files under `reference/cache/` are compared with their committed
SHA-256 before a notebook uses them.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tools.books import (
    ContentModelError,
    aio_round,
    book_entry,
    books_with_content_model,
    content_model,
    model_package,
    peers,
    site_config,
    site_config_errors,
    variant_of,
)

from .bundle import ExportError, dumps, export_book
from .ids import continuity_findings

CACHE_VERSION = 13  # 2: the answer-model checks (plan 101 F); 3: the statement tie (plan 102);
# 4: runner/py joins the key (the case module and the fake turtle; plan cases-001 B.4);
# 5: schema 3.0.0, Try-it items and panels (plan tryit-001 B);
# 6: schema 3.1.0, the stdin-cases kind and answer-model check 8 (plan acsl-cases-001);
# 7: schema 3.2.0, ten cases a minimum (plan acsl-cases-002);
# 8: uv.lock joins the key: markdown-it-py decides the variants (plan sav-001);
# 9: schema 3.3.0, an item's variants and answer-model check 9 (plan sav-001);
# 10: schema 3.4.0, what runs in an aio book, and its browser runs (plan aio-005 D)
# 11: schema 3.5.0, an aio item's program cases (plan aio-006 C)
# 12: schema 3.6.0, an aio book's Try-its (plan aio-007 D);
# 13: no failure is stored, and the key covers every committed file that is read (plan sep-004 C)


def answer_model_findings(root: Path, book: str, bundle_dir: Path) -> list[str]:
    """The answer-model checks (D5) over the written bundle in `bundle_dir`: leaks of hidden code,
    text and prose; odd answers; hashes; visibility (`tools/export/answer_model.py`)."""
    from .answer_model import answer_model_findings as findings

    return findings(root, book, bundle_dir)


def _git(root: Path, *args: str) -> str | None:
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                            check=False)
    return result.stdout if result.returncode == 0 else None


def _books_read(root: Path, book: str) -> list[str]:
    """The other books whose folders the export of `book` reads (see the module docstring)."""
    found, left = {book}, [book]
    while left:
        current = left.pop()
        named = [*(book_entry(root, current).get("depends_on") or []), variant_of(root, current), *peers(root, current)]
        if content_model(root, current) == "aio":
            named += [other for other in books_with_content_model(root, "aio") if aio_round(root, other) == 1]
        new = [name for name in dict.fromkeys(named) if isinstance(name, str) and name not in found]
        found.update(new)
        left += new
    return sorted(found - {book})


def _top_names(root: Path) -> list[str] | None:
    """What stands in the top folder, each name with its kind, without what git ignores: `build/`, which
    `site-check` itself makes, is no reason to compute again."""
    listing = _git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if listing is None:
        return None
    out = []
    for name in sorted({path.split("/", 1)[0] for path in listing.split("\0") if path}):
        path = root / name
        if path.is_symlink() or path.exists():  # a deleted file is still in the index
            out.append(f"{name}:{'link' if path.is_symlink() else 'folder' if path.is_dir() else 'file'}")
    return out


def cache_key(root: Path, book: str) -> str | None:
    """The committed hashes of what the findings depend on (see the module docstring), or None when one
    of these paths has a change that is not committed (or there is no git)."""
    paths = [book, *_books_read(root, book), "tools", "runner/py", "books.yaml", "uv.lock"]
    may_lack = ["pyproject.toml", ".python-version"]  # absent, each is in the key as absent
    names: list[str] | None = []
    if (model := content_model(root, book)) != "py4kids":
        try:
            paths.append(model_package(root, model))
        except ContentModelError:
            return None
        # Also without `runs_code`: that they are there makes findings then.
        may_lack += ["runner/packages.json", "runner/package.json"]
        names = _top_names(root)
    # --no-renames: of a renamed file, git would else name only the new path.
    status = _git(root, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", "--",
                  *paths, *may_lack, "site/ids")
    if status is None or names is None:
        return None
    for line in filter(None, status.split("\0")):
        path = line[3:]
        if not path.startswith("site/ids/") or Path(path).name.startswith(book):
            return None
    parts = []
    for path in [*paths, *may_lack]:
        tree = _git(root, "rev-parse", f"HEAD:{path}")
        # A file that is there and not in HEAD is one that git ignores: nothing shows its changes.
        if tree is None and (path not in may_lack or (root / path).exists()):
            return None
        parts.append(f"{path}={'absent' if tree is None else tree.strip()}")
    listing = _git(root, "ls-tree", "HEAD", "--", "site/ids/")
    if listing is None:
        return None
    for line in sorted(listing.splitlines()):
        meta, _, name = line.partition("\t")
        if Path(name).name.startswith((f"{book}.", f"{book}-")):
            parts.append(f"{name}={meta.split()[2]}")
    parts += [f"top={json.dumps(names)}"] if names else []
    return f"v{CACHE_VERSION};" + ";".join(parts)


def _probe_detail(detail: str) -> str:
    lines = [line.strip() for line in (detail or "").splitlines() if line.strip()]
    return lines[-1] if lines else "no detail"


def _classification_findings(book: str, mode: str, report: dict) -> list[str]:
    counts = report["classification"]
    findings = []
    if mode == "confirmed":
        findings += [f"FAIL: {key}: no check-* tag (site.yaml classification: confirmed)"
                     for key in counts["unconfirmed"]]
    kinds = ", ".join(f"{kind} {n}" for kind, n in sorted(counts["by_kind"].items()))
    findings.append(f"INFO: {book}: classification {mode}: {counts['confirmed']}/{counts['total']} "
                    f"items confirmed by check-* tags ({kinds or 'no items'})")
    return findings


def _compute(root: Path, book: str, out_dir: Path) -> list[str]:
    try:
        result = export_book(root, book, out_dir)
    except ExportError as error:
        return list(error.findings)
    except ValueError as error:
        lines = [line for line in str(error).splitlines() if line.strip()]
        return [line if line.startswith("FAIL:") else f"FAIL: {book}: export: {line}"
                for line in lines]
    report = result.report
    findings = continuity_findings(root, book, result.keys)
    findings += report["tag_findings"]
    findings += report["metadata_findings"]
    findings += report["concept_findings"]
    findings += report["browser_runs"]  # of an aio book (plan aio-005 Phase D)
    if content_model(root, book) == "py4kids":
        # Its `entries()` path reads only these. An aio book's exporter has its structural answer
        # rule and its D.10 leak scan for this role (plan aio-003 H.5).
        findings += answer_model_findings(root, book, out_dir)
    findings += _classification_findings(book, site_config(root, book).classification, report)
    for key, probe in sorted(report["probes"].items()):
        if probe["status"] in ("error", "timeout"):
            findings.append(f"FAIL: {key}: lesson probe {probe['status']}: "
                            f"{_probe_detail(probe['detail'])}")
    for key, cases in sorted(report["over_budget"].items()):
        findings.append(f"WARN: {key}: fixture case(s) {', '.join(map(str, cases))} over the "
                        f"{site_config(root, book).fixture_budget_kb} KB budget")
    findings += [f"WARN: {key}: no fixture pair matches the statement's Sample Input"
                 for key in sorted(report["unmatched_samples"])]
    findings += [f"WARN: {key}: lesson probe mismatch (not card-eligible)"
                 for key, probe in sorted(report["probes"].items()) if probe["status"] == "mismatch"]
    return findings


def site_check_findings(root: Path, book: str) -> list[str]:
    """The ordered site-check findings for `book` (see the module docstring)."""
    root = Path(root)
    config = site_config_errors(root, book)
    if config:
        return config
    out_dir = root / "build" / "site-check" / book
    cache = out_dir / "findings.json"
    key = cache_key(root, book)
    if key is not None and cache.is_file():
        try:
            cached = json.loads(cache.read_text(encoding="utf-8"))
        except ValueError:
            cached = {}
        if cached.get("key") == key and isinstance(cached.get("findings"), list):
            return cached["findings"]
    cache.unlink(missing_ok=True)  # it stands in the bundle's folder, where only the bundle may be
    findings = _compute(root, book, out_dir)
    failed = any(line.startswith("FAIL:") for line in findings)
    if key is not None and not failed and key == cache_key(root, book):
        out_dir.mkdir(parents=True, exist_ok=True)
        cache.write_text(dumps({"key": key, "findings": findings}), encoding="utf-8")
    return findings
