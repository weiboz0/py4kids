"""`variants-check` (design 018 D3, D7, D10; plan sav-001 Part 1.8).

- `variants_findings`: the build of every opted-in unit, then the independence scans.
- `presence_findings`: the registry-wide check that no other book holds variant sources.
  `scripts/ci-local.sh` runs it once, in step 1 (`python -m tools.variants.check`), because the
  per-book loop skips aio books and unflagged checks.
- `write_listing`: the content gate's listings under the untracked `build/variants/`, prompts and
  answers apart, so a blind solver never opens an answer.

**Independence** (D10). A generator and the verifiers that prove the authored answers never share a
computation. The scans read imports and string literals; the confined run (generators) and the
verifier view (notebook execution) hold the same line at run time. Both guard against accidental
reuse by cooperative authors, the threat model the author accepted on 2026-12-22.
"""

from __future__ import annotations

import argparse
import ast
import os
import re
import sys
from collections.abc import Iterator
from pathlib import Path

import nbformat

from tools.books import book_entries, book_flag, book_path, content_model

from .build import FLAG, PACKAGE, ItemVariants, book_variants
from .spec import VARIANTS_FILE

SOLUTION_NOTEBOOKS = ("solutions.ipynb", "lesson-solutions.ipynb")
# Generators draw only through the sampler (D2).
CHANCE_MODULES = frozenset({"random", "secrets"})
VERIFIER_PATH = re.compile(r"assets/verify|\bunits/unit-|\bsolutions\w*\.(?:ipynb|py)\b")
VARIANT_SOURCE = re.compile(r"(?:^|[./\\])variants(?:[./\\]|$)|variants\.yaml")
# `/` or `~` before a path component: a whole string such as "/tmp", or two components anywhere in a
# longer one (a command line). The operator "/" and prefix text such as "/ 8 2" are not paths.
ABSOLUTE_PATH = re.compile(r"""^/[A-Za-z_.][\w.-]*/?$|(?:^|[\s'"=(])(?:/[A-Za-z_.][\w.-]*|~[\w.-]*)/[\w.]""")


# --- where variant sources may be ------------------------------------------------------------------


def _package_files(base: Path) -> bool:
    return any("__pycache__" not in path.parts
               for path in (base / PACKAGE).rglob("*") if path.is_file())


def presence_findings(root: Path) -> list[str]:
    """`FAIL:` per `variants.yaml` or generator package in a book without `answer_variants` (an
    aio book never has it), and per `variants.yaml` outside a flagged book's units."""
    root = Path(root)
    findings = []
    for book in book_entries(root):
        base = book_path(root, book)
        flagged = book_flag(root, book, FLAG) and content_model(root, book) != "aio"
        if not flagged and _package_files(base):
            findings.append(f"FAIL: {book}: a {PACKAGE}/ generator package needs the {FLAG!r} "
                            "book flag")
        for folder, _folders, files in os.walk(base):
            if VARIANTS_FILE not in files:
                continue
            path = Path(folder).relative_to(base)
            if not flagged:
                findings.append(f"FAIL: {book}: {path.as_posix()}/{VARIANTS_FILE} needs the "
                                f"{FLAG!r} book flag")
            elif len(path.parts) != 2 or path.parts[0] != "units":
                findings.append(f"FAIL: {book}: {path.as_posix()}/{VARIANTS_FILE} is not in a unit "
                                "(only a unit's short answers have variants)")
    return sorted(findings)


# --- the independence scans ------------------------------------------------------------------------


def _strings(tree: ast.AST) -> Iterator[str]:
    """Every string the code spells: a literal, and an f-string whole, with `0` for each value, so
    `f"{n}/hex"` does not read as the path `/hex`."""
    inside = {id(part) for node in ast.walk(tree) if isinstance(node, ast.JoinedStr)
              for part in node.values}
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            yield "".join(part.value if isinstance(part, ast.Constant) else "0"
                          for part in node.values)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in inside:
            yield node.value


def _imports(tree: ast.AST) -> Iterator[tuple[int, str]]:
    """(relative level, dotted name) of every import; `from a import b` gives `a.b`."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from ((0, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            yield from ((node.level, ".".join(filter(None, (node.module, alias.name))))
                        for alias in node.names)


def generator_findings(root: Path, book: str) -> list[str]:
    """A generator module imports only the standard library (without its random sources) and its
    siblings, and names no solution, verifier or unit path."""
    package = book_path(Path(root), book) / PACKAGE
    siblings = {path.stem for path in package.glob("*.py")}
    findings = []
    for path in sorted(package.rglob("*.py")):
        scope = f"FAIL: {path.relative_to(root).as_posix()}"
        if path.parent != package:
            findings.append(f"{scope}: generator modules sit directly in {PACKAGE}/")
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as error:
            findings.append(f"{scope}: cannot be parsed: {error}")
            continue
        for level, name in _imports(tree):
            top = name.split(".")[0]
            allowed = top in siblings or (
                level == 0 and top in sys.stdlib_module_names - CHANCE_MODULES)
            if level > 1 or not allowed:
                findings.append(f"{scope}: imports {'.' * level}{name}; a generator imports only "
                                "the standard library (never random) and its sibling modules")
        findings += [f"{scope}: names the verifier side: {text!r}" for text in _strings(tree)
                     if VERIFIER_PATH.search(text)]
    return findings


def _notebook_code(path: Path) -> Iterator[tuple[str, str]]:
    for cell in nbformat.read(path, as_version=4).cells:
        if cell.cell_type == "code":
            yield f" cell {cell.get('id')}", cell.source


def verifier_findings(root: Path, book: str) -> list[str]:
    """No solution notebook or `assets/verify` module imports or names the generators, an absolute
    path, or a `..` path that climbs out of the repository from its own directory."""
    root = Path(root).resolve()
    base = book_path(root, book)
    sources = [(path, list(_notebook_code(path))) for name in SOLUTION_NOTEBOOKS
               for path in base.rglob(name)]
    sources += [(path, [("", path.read_text(encoding="utf-8"))])
                for path in base.rglob("assets/verify/**/*.py")]
    findings = []
    for path, cells in sorted(sources, key=lambda source: source[0]):
        for where, code in cells:
            scope = f"FAIL: {path.relative_to(root).as_posix()}{where}"
            try:
                tree = ast.parse(code)
            except SyntaxError as error:
                findings.append(f"{scope}: cannot be parsed: {error}")
                continue
            findings += [f"{scope}: imports the generators: {name}" for _, name in _imports(tree)
                         if PACKAGE in name.split(".")]
            for text in _strings(tree):
                if VARIANT_SOURCE.search(text):
                    findings.append(f"{scope}: names the generators: {text!r}")
                if ABSOLUTE_PATH.search(text):
                    findings.append(f"{scope}: names an absolute path: {text!r}")
                if ".." in text.split("/"):
                    target = os.path.normpath(path.parent / text)
                    if os.path.commonpath([target, root]) != str(root):
                        findings.append(f"{scope}: names a path outside the repository: {text!r}")
    return findings


def variants_findings(root: Path, book: str, unit: str | None = None) -> list[str]:
    """`variants-check` for one book (or one unit's items; the scans always cover the book)."""
    if not book_flag(root, book, FLAG):
        return [finding for finding in presence_findings(root)
                if finding.startswith(f"FAIL: {book}: ")]
    _made, findings = book_variants(root, book, unit)
    return findings + generator_findings(root, book) + verifier_findings(root, book)


# --- the review listings -----------------------------------------------------------------------------


def _rows(made: dict[str, ItemVariants]) -> Iterator[tuple[int, ItemVariants, str, str, str]]:
    """(row number, item, group, statement, answer): each item's drawn variants, then its boundary
    fixtures, numbered through the listing."""
    row = 0
    for item in made.values():
        for group, prompts in (("Drawn variants", item.variants),
                               ("Boundary fixtures", item.boundaries)):
            for prompt in prompts:
                row += 1
                yield row, item, group, prompt.statement_md, prompt.answer


def listing(made: dict[str, ItemVariants], kind: str) -> str:
    """The `prompts` listing (statements, titles and hints, never an answer) or the `answers`
    listing (row numbers and answers), D3.5."""
    if kind == "answers":
        return "".join(f"{row}\t{item.key}\t{answer}\n"
                       for row, item, _group, _statement, answer in _rows(made))
    out, item_shown, group_shown = [], None, None
    for row, item, group, statement, _answer in _rows(made):
        if item is not item_shown:
            out.append(f"# {item.key}: {item.title}\n\nAnswer format: {item.answer_format['hint']}\n")
        if item is not item_shown or group != group_shown:
            out.append(f"## {group}\n")
        item_shown, group_shown = item, group
        out.append(f"**Row {row}**\n\n{statement.strip()}\n")
    return "\n".join(out)


def write_listing(root: Path, book: str, kind: str, unit: str | None = None
                  ) -> tuple[Path | None, list[str]]:
    """Write one listing (`prompts` or `answers`) to `build/variants/`, unless the build fails."""
    made, findings = book_variants(root, book, unit)
    if findings:
        return None, findings
    path = Path(root) / "build" / "variants" / f"{book}-{kind}.{'md' if kind == 'prompts' else 'tsv'}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(listing(made, kind), encoding="utf-8")
    return path, []


def main(argv: list[str] | None = None) -> int:
    """The registry step's presence check."""
    parser = argparse.ArgumentParser(prog="python -m tools.variants.check")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    findings = presence_findings(parser.parse_args(argv).root)
    print("\n".join(findings) or "variant sources: PASS")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
