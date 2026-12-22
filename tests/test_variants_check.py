"""`variants-check` over a small book: the build, coverage, the flag gate, the independence scans
and the listings (design 018 D3.5, D7, D10; plan sav-001 Parts 1.7 to 1.9)."""

import copy
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from variants_helpers import only

from tools import cli
from tools.export import answers
from tools.variants.build import book_variants
from tools.variants.check import (
    generator_findings,
    main,
    presence_findings,
    variants_findings,
    verifier_findings,
)

REPO = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "site_variants_book", Path(__file__).parent / "fixtures" / "site" / "variants_book.py")
variants_book = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(variants_book)
BOOK, UNIT, TRYIT = variants_book.BOOK, variants_book.UNIT, variants_book.TRYIT
FLIP, ROUND = f"{BOOK}/{UNIT}/exercises/v7e01", f"{BOOK}/{UNIT}/exercises/v7e03"
CARD = f"{BOOK}/{UNIT}/lesson/{TRYIT}"


@pytest.fixture(scope="module")
def pristine(tmp_path_factory):
    answers.clear_caches()
    return variants_book.build_variants_root(tmp_path_factory.mktemp("variants") / "root")


@pytest.fixture
def root(pristine, tmp_path):
    shutil.copytree(pristine, tmp_path / "root")
    answers.clear_caches()
    return tmp_path / "root"


def spec(**items) -> dict:
    """The fixture's `variants.yaml` with items replaced (None removes one)."""
    data = copy.deepcopy(variants_book.VARIANTS)
    for ident, entry in items.items():
        if entry is None:
            del data["items"][ident]
        else:
            data["items"][ident] = entry
    return data


# --- the build ------------------------------------------------------------------------------------


def test_the_fixture_book_builds(pristine):
    made, findings = book_variants(pristine, BOOK)
    assert findings == []
    assert list(made) == [FLIP, ROUND, CARD]
    assert [len(item.variants) for item in made.values()] == [9, 9, 5]
    for variant in made[CARD].variants:
        n = variant.values["n"]
        assert variant.statement_md == f"A card says {n}₂.\nWhat is {n}₂ in base 10?"
        assert variant.answer == str(int(n, 2))
    # The all-zeros fixture fails the item's invariant.
    assert [b.values for b in made[CARD].boundaries] == [{"n": "111111"}]
    assert variants_findings(pristine, BOOK) == []


def test_fresh_processes_agree(pristine):
    """The same rows, and the same rejected attempts in the same order, whatever the hash seed."""
    script = ("import sys\nfrom pathlib import Path\nfrom tools.variants.build import book_variants\n"
              "print(book_variants(Path(sys.argv[1]), 'demo'))")
    seen = {subprocess.run([sys.executable, "-c", script, str(pristine)], cwd=REPO, text=True,
                           env={**os.environ, "PYTHONHASHSEED": seed}, capture_output=True,
                           check=True).stdout for seed in ("0", "1")}
    made, _ = book_variants(pristine, BOOK)
    assert seen == {f"{(made, [])}\n"}
    assert any(item.rejected for item in made.values())


def test_a_finding_names_the_item(root):
    data = spec()
    data["items"]["v7e01"]["params"]["length"] = 5
    variants_book.write_variants(root, data)
    made, findings = book_variants(root, BOOK)
    assert only(findings) == f"FAIL: {FLIP}: variants: check_params: the length is the operand's"
    assert FLIP not in made


def test_coverage(root):
    variants_book.write_variants(root, spec(v7e03=None, v7t1=None))
    scope = f"FAIL: {UNIT}/variants.yaml"
    assert book_variants(root, BOOK)[1] == [
        f"{scope}: {ident}: a short answer of a complete unit is not listed"
        for ident in ("v7e03", TRYIT)]
    variants_book.write_variants(root, {**spec(v7e03=None), "complete": False})
    assert book_variants(root, BOOK)[1] == []
    variants_book.write_variants(root, spec(v7e07={"exempt": "x"}, nope={"exempt": "x"}))
    assert book_variants(root, BOOK)[1] == [f"{scope}: v7e07: is not a short answer",
                                            f"{scope}: nope: is no item of the unit"]


def test_a_missing_lexicon_fails(root):
    (root / BOOK / "variants" / "lexicon.yaml").unlink()
    assert only(book_variants(root, BOOK)[1]).startswith(
        "FAIL: variants/lexicon.yaml: cannot be read")


# --- the flag gate -----------------------------------------------------------------------------------


def set_books(root: Path, change) -> None:
    path = root / "books.yaml"
    catalog = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(catalog["books"])
    path.write_text(yaml.safe_dump(catalog, sort_keys=False), encoding="utf-8")


def test_variant_sources_need_the_flag(root, capsys):
    assert presence_findings(root) == []
    set_books(root, lambda books: books[0].pop("answer_variants"))
    expected = [f"FAIL: {BOOK}: a variants/ generator package needs the 'answer_variants' book flag",
                f"FAIL: {BOOK}: units/{UNIT}/variants.yaml needs the 'answer_variants' book flag"]
    assert presence_findings(root) == expected
    assert variants_findings(root, BOOK) == expected
    assert book_variants(root, BOOK) == ({}, [])
    assert main(["--root", str(root)]) == 1
    assert capsys.readouterr().out.splitlines() == expected


def test_an_aio_book_never_has_variant_sources(root):
    (root / "olympiad" / "units" / "01").mkdir(parents=True)
    set_books(root, lambda books: books.append(
        {"id": "olympiad", "root": "olympiad", "content_model": "aio", "aio_round": 1,
         "answer_variants": True}))
    assert presence_findings(root) == []
    (root / "olympiad" / "units" / "01" / "variants.yaml").write_text("items: {}\n")
    assert only(presence_findings(root)) == (
        "FAIL: olympiad: units/01/variants.yaml needs the 'answer_variants' book flag")


def test_variants_yaml_belongs_to_a_unit(root):
    path = root / BOOK / "checkpoints" / "checkpoint-01-demo" / "variants.yaml"
    path.write_text("items: {}\n")
    assert "checkpoints/checkpoint-01-demo/variants.yaml is not in a unit" in only(
        presence_findings(root))


def test_stale_bytecode_is_no_generator_package(root):
    set_books(root, lambda books: books[0].pop("answer_variants"))
    (root / BOOK / "units" / UNIT / "variants.yaml").unlink()
    package = root / BOOK / "variants"
    shutil.rmtree(package)
    (package / "__pycache__").mkdir(parents=True)
    (package / "__pycache__" / "base.pyc").write_bytes(b"")
    assert presence_findings(root) == []


def test_ci_local_runs_the_gate_in_step_1_and_the_check_per_flagged_book():
    text = (REPO / "scripts/ci-local.sh").read_text(encoding="utf-8")
    step1 = text[text.index('step "1/7 registry + lint"'):text.index('step "2/7 unit tests"')]
    assert "\nuv run python -m tools.variants.check\n" in step1
    assert ('if has_flag answer_variants "$flags"; then\n    book_run "$book" variants-check\n'
            in text)


# --- the independence scans ------------------------------------------------------------------------------


@pytest.mark.parametrize(("line", "message"), [
    ("import nbformat", "imports nbformat; a generator imports only the standard library"),
    ("import bsf_eval", "imports bsf_eval;"),
    ("import random", "imports random;"),
    ("from random import Random", "imports random.Random;"),
    ("from ..units import x", "imports ..units.x;"),
    ("from tools.export import answers", "imports tools.export.answers;"),
    ('PATH = "units/unit-05-bit-string-flicking"', "names the verifier side: 'units/unit-05"),
    ('PATH = f"{1}/assets/verify"', "names the verifier side: '0/assets/verify'"),
    ('PATH = "solutions.ipynb"', "names the verifier side: 'solutions.ipynb'"),
])
def test_generator_scan(root, line, message):
    path = root / BOOK / "variants" / "base.py"
    assert generator_findings(root, BOOK) == []
    path.write_text(f"{path.read_text()}\n{line}\n")
    finding = only(generator_findings(root, BOOK))
    assert finding.startswith(f"FAIL: {BOOK}/variants/base.py: ") and message in finding
    assert finding in variants_findings(root, BOOK)


def test_generator_scan_allows_the_standard_library_and_siblings(root):
    path = root / BOOK / "variants" / "bits.py"
    path.write_text("import base\nfrom . import base as again\nfrom fractions import Fraction\n"
                    f"{path.read_text()}")
    assert generator_findings(root, BOOK) == []


VERIFIER_LINES = [
    ("from variants.base import to_decimal", "imports the generators: variants.base.to_decimal"),
    ("import demo.variants.base", "imports the generators: demo.variants.base"),
    ("from demo import variants", "imports the generators: demo.variants"),
    ('open("../../variants/base.py")', "names the generators: '../../variants/base.py'"),
    ('open("variants.yaml")', "names the generators: 'variants.yaml'"),
    ('open("/home/someone/x.py")', "names an absolute path: '/home/someone/x.py'"),
    ('open("/tmp")', "names an absolute path: '/tmp'"),
    ('open("~/x.py")', "names an absolute path: '~/x.py'"),
    ('run("python /srv/x.py")', "names an absolute path: 'python /srv/x.py'"),
    ('open("../../../../x.py")', "names a path outside the repository: '../../../../x.py'"),
]


@pytest.mark.parametrize(("line", "message"), VERIFIER_LINES)
def test_solution_notebook_scan(root, line, message):
    assert verifier_findings(root, BOOK) == []
    variants_book.add_solution_code(root, line)
    finding = only(verifier_findings(root, BOOK))
    assert finding == f"FAIL: {BOOK}/units/{UNIT}/solutions.ipynb cell v7s99: {message}"
    assert finding in variants_findings(root, BOOK)


def test_verify_asset_scan(root):
    path = root / BOOK / "units" / UNIT / "assets" / "verify" / "helper.py"
    path.parent.mkdir(parents=True)
    path.write_text("from variants import base\n")
    assert only(verifier_findings(root, BOOK)) == (
        f"FAIL: {BOOK}/units/{UNIT}/assets/verify/helper.py: imports the generators: variants.base")


def test_operators_and_inner_paths_pass_the_scan(root):
    variants_book.add_solution_code(root, (
        'ops = ["/", "~", "/ 8 2", "~A", "7/16"]\nn = 3\nhalf = f"{n}/two"\n'
        'inside = "../unit-05-stdin/lesson.ipynb"\nword = "ten variants"\n'))
    assert verifier_findings(root, BOOK) == []


# --- the command and the listings ---------------------------------------------------------------------------


def run(root: Path, *arguments: str) -> int:
    return cli.main(["--root", str(root), "--book", BOOK, "variants-check", *arguments])


def test_command(root, capsys):
    assert run(root) == 0
    assert capsys.readouterr().out == "variants-check: PASS\n"
    variants_book.write_variants(root, spec(v7e05=None))
    assert run(root) == 1
    assert "a short answer of a complete unit is not listed" in capsys.readouterr().out


def test_listings_keep_the_answers_apart(root, capsys):
    """The Try-it's answers become sentinels no prompt could hold by chance."""
    path = root / BOOK / "variants" / "base.py"
    path.write_text(path.read_text().replace(
        'return str(int(values["n"], params["base"]))',
        'value = int(values["n"], 2)\n        return str(value if value == 45 else value + 70000)'))
    assert run(root, "--list", "--prompts") == 0
    assert run(root, "--list", "--answers") == 0
    prompts, listed = (root / "build/variants" / name
                       for name in (f"{BOOK}-prompts.md", f"{BOOK}-answers.tsv"))
    assert capsys.readouterr().out.splitlines() == [str(prompts), str(listed)]
    made, _ = book_variants(root, BOOK)
    rows = [line.split("\t") for line in listed.read_text().splitlines()]
    expected = [(item.key, prompt.answer) for item in made.values()
                for prompt in (*item.variants, *item.boundaries)]
    assert [(key, answer) for _, key, answer in rows] == expected
    assert [row for row, _, _ in rows] == [str(n) for n in range(1, len(rows) + 1)]
    text = prompts.read_text()
    assert text.count("**Row ") == len(rows)
    for item in made.values():
        for prompt in (*item.variants, *item.boundaries):
            assert prompt.statement_md.strip() in text
    sentinels = [answer for key, answer in expected if key == CARD]
    assert len(sentinels) == 6 and all(answer.startswith("700") for answer in sentinels)
    assert "700" not in text


def test_a_failing_build_writes_no_listing(root, capsys):
    variants_book.write_variants(root, spec(v7e05=None))
    assert run(root, "--list", "--prompts") == 1
    assert "is not listed" in capsys.readouterr().out
    assert not (root / "build" / "variants").exists()


@pytest.mark.parametrize("arguments", [("--list",), ("--prompts",), ("--unit", "checkpoint-01-demo")])
def test_usage_errors(root, capsys, arguments):
    assert run(root, *arguments) == 2
    assert "usage:" in capsys.readouterr().err


def test_the_listing_folder_is_ignored():
    done = subprocess.run(["git", "check-ignore", "-q", "build/variants/acsl-prompts.md"], cwd=REPO,
                          check=False)
    assert done.returncode == 0
