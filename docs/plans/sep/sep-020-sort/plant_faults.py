"""Plan sep-020, "Faults put in on purpose": each has to be found, for its own reason.

    plant_faults.py OLD TREE --out DIR [--map map.yaml] [--fault N ...]

Makes a throwaway copy of TREE under DIR, checks that the copy has no finding (the control), then
plants one fault after the other in the copy and runs the checks of compare_tests.py against OLD.
OLD and TREE are only read. OLD has to be recorded under DIR (`compare_tests.py record OLD`).
TREE may be OLD itself. Each fault names old tests; the map says where they are in TREE.
"""

from __future__ import annotations

import argparse
import ast
import shutil
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_tests as ct


class Copy:
    """The throwaway copy, and edits of it by the OLD name of a test."""

    def __init__(self, root: Path, old: ct.Tree, map_path: Path | None):
        self.root, self.old, self.map_path = root, old, map_path
        self.sort = ct.Map(map_path, old, ct.Tree(root))

    def place(self, ident: str, books: bool = False) -> str:
        """Where an old test (the half in tests/books/ if asked) or another statement is now."""
        rel, _, key = ident.partition("::")
        target = self.sort.target(ident) if key.startswith("test_") else None
        found = target.new if target else [
            f"{h}::{key}" for h in self.sort.homes(rel) if ct.Tree(self.root).find(f"{h}::{key}")]
        if books:
            found = [f for f in found if f.startswith("tests/books/")] or found
        if not found:
            raise ct.Stop(f"{ident} is not in {self.root}")
        return found[0]

    def edit(self, ident: str, change: Callable[[str], str], books: bool = False) -> str:
        """Changes the text of one statement; the change has to change something."""
        now = self.place(ident, books)
        path = self.root / now.partition("::")[0]
        node = ct.Tree(self.root).find(now)[0].node
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        start = min([node.lineno, *(d.lineno for d in getattr(node, "decorator_list", []))]) - 1
        before = "".join(lines[start:node.end_lineno])
        after = change(before)
        if after == before:
            raise ct.Stop(f"the fault does not fit {now} any more")
        text = "".join(lines[:start]) + after + "".join(lines[node.end_lineno:])
        ast.parse(text)
        path.write_text(text, encoding="utf-8")
        return now

    def append(self, rel: str, text: str) -> None:
        with (self.root / rel).open("a", encoding="utf-8") as stream:
            stream.write(text)

    def restore(self) -> None:
        ct.git(self.root, "checkout", "-q", ".")
        ct.git(self.root, "clean", "-fdq")


def without_line(part: str) -> Callable[[str], str]:
    def change(text: str) -> str:
        lines = text.splitlines(keepends=True)
        hits = [n for n, line in enumerate(lines) if part in line]
        return "".join(line for n, line in enumerate(lines) if n not in hits[:1])
    return change


PIP, BSF, FSA, LISP = (f"tests/test_acsl_eval_{n}.py" for n in ("pip", "bsf", "fsa", "lisp"))
CONCEPTS = "tests/test_acsl_short_answer_concepts.py"
OPERATORS = "tests/test_variants_operators.py"
WDTPD = "tests/test_variants_programs_wdtpd.py"
TIMING = "tests/test_site_timing.py"
COPIED = "tests/fixtures/variants/lexicon.yaml"


def left_out(copy: Copy) -> None:
    copy.edit(f"{PIP}::test_wiki_expression_values", lambda text: "")


def renamed(copy: Copy) -> None:
    copy.edit(f"{PIP}::test_wiki_expression_values",
              lambda text: text.replace("def test_wiki_expression_values", "def test_wiki_values"))


def cut_short(copy: Copy) -> None:
    copy.edit(f"{PIP}::test_evaluations", without_line('"8 4 / 2 *"'))


def assert_out_of_test(copy: Copy) -> None:
    copy.edit(f"{BSF}::test_wiki_shift_table", without_line("RCIRC-1"))


def assert_out_of_helper(copy: Copy) -> None:
    copy.edit("tests/variants_helpers.py::only", without_line("assert len(problems) == 1"))


def expected_value(copy: Copy) -> None:
    copy.edit(f"{BSF}::SHIFT_TABLE", lambda text: text.replace('"1101101")', '"1101100")'))


def skips_at_import(copy: Copy) -> None:
    rel = copy.place(f"{LISP}::{first_test(copy.old, LISP)}").partition("::")[0]
    copy.append(rel, '\nimport pytest  # noqa: E402\n\npytest.skip("no", allow_module_level=True)\n')


def emptied_glob(copy: Copy) -> None:
    copy.edit(f"{CONCEPTS}::test_acsl_pseudocode_only_where_the_student_reads_it",
              lambda text: text.replace('glob("unit-*")', 'glob("units-*")'))


def copied_lexicon(copy: Copy) -> None:
    target = copy.root / COPIED
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(copy.root / ct.LEXICON, target)
    copy.edit(f"{WDTPD}::test_units_03_and_14_have_more_words_and_signs", lambda text: (
        'COPIED = load_lexicon(ROOT / "tests/fixtures/variants", [\n'
        '    path.name for path in (ROOT / "acsl/units").iterdir()])[0]\n\n\n'
        + text.replace("LEXICON.for_unit", "COPIED.for_unit")), books=True)


def other_fixture(copy: Copy) -> None:
    now = copy.place(f"{TIMING}::test_real_books_without_fixtures_need_no_cache", books=True)
    rel = now.partition("::")[0]
    if rel.startswith("tests/books/") and (copy.root / "tests/books/conftest.py").exists():
        rel = "tests/books/conftest.py"
    copy.append(rel, '''

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def real_site_bundle(tmp_path_factory):
    from tools.export.bundle import export_book

    out = tmp_path_factory.mktemp("site") / "bundle"
    export_book(Path(__file__).resolve().parents[PARENTS], "python-projects", out)
    return lambda book: out
'''.replace("PARENTS", str(rel.count("/"))))
    text = (copy.root / rel).read_text(encoding="utf-8")
    if "from pathlib import Path" not in text:
        copy.append(rel, "\n\nfrom pathlib import Path  # noqa: E402\n")


def alphabetical(copy: Copy) -> None:
    path = copy.root / "tools/books.py"
    text = path.read_text(encoding="utf-8")
    line = "return [book for book in book_entries(root) if book_flag(root, book, flag)]"
    if text.count(line) != 1:
        raise ct.Stop("books_with_flag is written in another way")
    path.write_text(text.replace(line, line.replace("book_entries(root)",
                                                    "sorted(book_entries(root))")))


def first_test(tree: ct.Tree, rel: str) -> str:
    return next(s.key for s in tree.statements(rel) if s.is_test)


@dataclass
class Fault:
    name: str
    plant: Callable[[Copy], None]
    files: tuple[str, ...]  # old test files whose checks are run again
    # (check, code, part of the subject) that have to be found
    expected: tuple[tuple[str, str, str], ...]
    absent: tuple[tuple[str, str, str], ...] = ()
    # Text that the statement check has to print, as a finding or as a listed difference to read: a
    # statement that the map lists is never a finding, and people read what it prints.
    shown: str = ""


FAULTS = {
    "1": Fault("a function left out", left_out, (PIP,),
               (("cases", "cases.function-missing", "test_wiki_expression_values"),)),
    "2": Fault("a function renamed", renamed, (PIP,),
               (("cases", "cases.function-missing", "test_wiki_expression_values"),
                ("cases", "cases.function-unexplained", "test_wiki_values"))),
    "3": Fault("a parameter list cut short", cut_short, (PIP,),
               (("cases", "cases.case-missing", "test_evaluations[* / 8 4 2"),
                ("statements", "statements.changed", "test_evaluations"))),
    "4a": Fault("an assert taken out of a test", assert_out_of_test, (BSF,),
                (("statements", "statements.changed", "test_wiki_shift_table"),
                 ("reads", "asserts.fell", "test_wiki_shift_table"))),
    "4b": Fault("an assert taken out of a helper", assert_out_of_helper,
                (OPERATORS, "tests/variants_helpers.py"),
                (("statements", "statements.changed", "tests/variants_helpers.py::only"),
                 ("reads", "asserts.fell", OPERATORS),
                 ("reads", "bindings.changed", OPERATORS))),
    "5": Fault("an expected value changed under an explicit case name", expected_value, (BSF,),
               (("cases", "cases.values-differ", "test_wiki_shift_table[1011011]"),
                ("statements", "statements.changed", "SHIFT_TABLE"))),
    "6": Fault("a file that skips at import", skips_at_import, (LISP,),
               (("cases", "cases.file-not-collected", "test_acsl_eval_lisp"),
                ("cases", "cases.case-missing", "test_acsl_eval_lisp"))),
    "7": Fault("an emptied glob", emptied_glob, (CONCEPTS,),
               (("reads", "reads.", "test_acsl_pseudocode_only_where"),), shown="units-*"),
    "8": Fault("a book test on the copied lexicon beside one on the real one", copied_lexicon,
               (WDTPD,),
               (("reads", "lexicon.copied", "test_units_03_and_14_have_more_words_and_signs"),),
               (("reads", "lexicon.copied", "test_the_words_and_signs_are_operators_of_the_unit"),
                ("reads", "reads.lost", "<import>"))),
    "9": Fault("a fixture of the same name that returns something else", other_fixture, (TIMING,),
               # Only the reads tell: tests/books/conftest.py is a new file, which the statement check
               # compares with nothing.
               (("reads", "fixture.changed", "test_real_books_without_fixtures_need_no_cache"),)),
    "10": Fault("books_with_flag sorted by the alphabet", alphabetical, (),
                (("shared tests", "failed", "tests/test_books.py::"),)),
}


def check(copy: Copy, old: ct.Store, checks: list[str], files: tuple[str, ...]
          ) -> tuple[list[tuple[str, str, str]], str]:
    """The findings, and everything that the statement check prints."""
    tree = ct.Tree(copy.root)
    store = ct.Store(old.out, tree, "faults")
    sort = ct.Map(copy.map_path, old.tree, tree)
    if "reads" in checks:
        again = {h for f in files for h in sort.homes(f) if h in tree.test_files()}
        if (copy.root / "tests/books/conftest.py").exists():
            pass  # inherited by these files; nothing of its own to record
        for rel in sorted(again):
            shutil.rmtree(copy.root / "build/site-check", ignore_errors=True)
            store.record(rel)
    found, printed = [], ""
    for one in checks:
        report = ct.compare(one, old, store, sort, files)
        found += [(one, code, subject) for code, subject, _ in report.fails]
        if one == "statements":
            printed = "\n".join([*report.reads, *(text for _, _, text in report.fails)])
    return found, printed


def shared_order(copy: Copy, old: ct.Store) -> list[tuple[str, str, str]]:
    """The shared half of test_books.py alone, as the base will run it."""
    data = ct.pytest_run(copy.root, old.out / "faults/shared-books.json", "outcomes",
                         ["tests/test_books.py"], out=old.out)
    return [("shared tests", "failed", i) for i, end in data["outcomes"].items() if end == "failed"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("old", type=Path)
    parser.add_argument("tree", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--map", type=Path)
    parser.add_argument("--fault", nargs="+", choices=FAULTS, default=list(FAULTS))
    args = parser.parse_args()
    out = args.out.resolve()
    tree, old = ct.Tree(args.tree), ct.Store(out, ct.Tree(args.old), None)
    if any(out.is_relative_to(t.root) for t in (tree, old.tree)):
        raise ct.Stop("--out has to be outside the trees")
    map_path = args.map.resolve() if args.map else None
    copy = Copy(ct.make_copy(tree, out / "copies/faults"), old.tree, map_path)
    chosen = {n: FAULTS[n] for n in args.fault}
    bad = 0
    files = tuple(sorted({f for fault in chosen.values() for f in fault.files}))
    if files:
        control, printed = check(copy, old, ["cases", "statements", "reads"], files)
        print(f"control, {len(files)} files without a fault: "
              + (f"{len(control)} FINDINGS {control[:5]}" if control else "no finding"), flush=True)
        early = [n for n, fault in chosen.items() if fault.shown and fault.shown in printed]
        if early:  # then seeing it later would say nothing
            raise ct.Stop(f"without a fault, the text of these is printed already: {early}")
        bad += bool(control)
    if "10" in chosen:
        control = shared_order(copy, old)
        print("control, tests/test_books.py: " + (f"FAILS {control}" if control else "passes"),
              flush=True)
        bad += bool(control)
    for number, fault in chosen.items():
        copy.restore()
        fault.plant(copy)
        if fault.files:
            found, printed = check(copy, old, ["cases", "statements", "reads"], fault.files)
        else:
            found, printed = shared_order(copy, old), ""

        def hits(rule, found=found):
            return [f for f in found if f[0] == rule[0] and f[1].startswith(rule[1])
                    and rule[2] in f[2]]

        missed = [rule for rule in fault.expected if not hits(rule)]
        if fault.shown and fault.shown not in printed:
            missed.append(("statements", "printed", fault.shown))
        wrong = [rule for rule in fault.absent if hits(rule)]
        bad += bool(missed or wrong)
        print(f"fault {number}, {fault.name}: " + ("FOUND" if not missed and not wrong else
              f"NOT AS EXPECTED: missing {missed}, should not be there {wrong}")
              + "; " + ", ".join(f"{code} x{n}" for (_, code), n in sorted(
                  Counter(f[:2] for f in found).items()))
              + (f"; the statement check prints {fault.shown}" if fault.shown and fault.shown in printed else "")
              + "; for example " + "; ".join(
                  hits(rule)[0][2] for rule in fault.expected if hits(rule)), flush=True)
    shutil.rmtree(copy.root)
    print("every fault was found for its own reason" if not bad else f"{bad} lines are not right")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
