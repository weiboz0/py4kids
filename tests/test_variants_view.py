"""The verifier view: solution notebooks run where no generator exists (design 018 D10; plan sav-001
Part 2.5)."""

import importlib.util
import shutil
import subprocess
from pathlib import Path

import pytest

from tools.notebooks import exec_solutions_findings
from tools.variants.view import verifier_view

_spec = importlib.util.spec_from_file_location(
    "site_variants_book_for_view",
    Path(__file__).parent / "fixtures" / "site" / "variants_book.py")
variants_book = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(variants_book)
BOOK, UNIT = variants_book.BOOK, variants_book.UNIT

LOOK = ('from pathlib import Path\n'
        'found = [str(p) for p in Path("../../..").rglob("*")\n'
        '         if p.name == "variants.yaml" or (p.name == "variants" and p.is_dir())]\n'
        'assert found == [], found\n')


@pytest.fixture(scope="module")
def pristine(tmp_path_factory):
    return variants_book.build_variants_root(tmp_path_factory.mktemp("view") / "root")


@pytest.fixture
def root(pristine, tmp_path):
    shutil.copytree(pristine, tmp_path / "root")
    return tmp_path / "root"


def test_the_clean_unit_runs(root):
    assert exec_solutions_findings(root, BOOK, UNIT) == []


def test_a_verify_cell_finds_no_generator(root):
    variants_book.add_solution_code(root, LOOK)
    assert exec_solutions_findings(root, BOOK, UNIT) == []


def test_a_process_a_verify_cell_starts_finds_no_generator(root):
    variants_book.add_solution_code(
        root, f"import subprocess, sys\nsubprocess.run([sys.executable, '-c', {LOOK!r}], check=True)\n")
    assert exec_solutions_findings(root, BOOK, UNIT) == []


def test_an_unflagged_book_runs_in_place(root):
    """The control: without the view, the same cell does find the generators."""
    books = root / "books.yaml"
    books.write_text(books.read_text().replace("answer_variants: true", "answer_variants: false"))
    variants_book.add_solution_code(root, LOOK)
    found = exec_solutions_findings(root, BOOK, UNIT)
    assert len(found) == 1 and "solutions.ipynb execution failed" in found[0], found


def test_an_uncommitted_edit_runs(root):
    variants_book.add_solution_code(root, 'raise RuntimeError("the edited cell ran")')
    found = exec_solutions_findings(root, BOOK, UNIT)
    assert len(found) == 1 and "the edited cell ran" in found[0], found


def test_the_view_is_the_working_tree(root):
    unit = root / BOOK / "units" / UNIT
    verifier = unit / "assets" / "verify" / "check_bits.py"
    verifier.parent.mkdir(parents=True)
    verifier.write_text("ANSWER = 1\n")  # new, not added
    (root / ".gitignore").write_text("*.log\n")
    (unit / "run.log").write_text("ignored\n")
    (unit / "cases.yaml").unlink()  # tracked, deleted on disk
    with verifier_view(root) as view:
        shown = view / BOOK / "units" / UNIT
        assert (shown / "assets" / "verify" / "check_bits.py").read_text() == "ANSWER = 1\n"
        assert not (shown / "cases.yaml").exists() and not (shown / "run.log").exists()
        assert (shown / "solutions.ipynb").read_bytes() == (unit / "solutions.ipynb").read_bytes()
        assert not (shown / "variants.yaml").exists()
        assert not (view / BOOK / "variants").exists()
        assert not (view / ".git").exists()
    assert not view.exists()


def test_outside_a_repository_the_view_fails(tmp_path):
    (tmp_path / "x").mkdir()
    assert subprocess.run(["git", "-C", str(tmp_path / "x"), "rev-parse"], check=False,
                          capture_output=True).returncode
    with pytest.raises(ValueError, match="git ls-files failed"), verifier_view(tmp_path / "x"):
        pass
