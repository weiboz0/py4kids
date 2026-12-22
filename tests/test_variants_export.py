"""Short-answer variants in the bundle and in the answer-model audit (design 018 D3.6, D4; plan
sav-001 Part 2).

One small book is exported and audited once. Each audit test spoils a private copy of its bundle in
one place and names the finding that must follow, so a removed guard fails its own test.
"""

import copy
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tools import cli
from tools.export import answer_model, answers, bundle
from tools.export.answer_model import AnswerModel, Bundle, load_bundle
from tools.export.bundle import (
    ExportError,
    _shippable_source,
    dumps,
    export_book,
    schema_findings,
    write_variant_text,
)
from tools.publish import allowed_source, is_hidden_solution_file
from tools.variants.build import ItemVariants, Variant
from tools.variants.markdown import Slot

REPO = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "site_variants_book_for_export",
    Path(__file__).parent / "fixtures" / "site" / "variants_book.py")
variants_book = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(variants_book)
BOOK, UNIT, TRYIT = variants_book.BOOK, variants_book.UNIT, variants_book.TRYIT
FLIP, ROUND = f"{BOOK}/{UNIT}/exercises/v7e01", f"{BOOK}/{UNIT}/exercises/v7e03"
WHICH, GREETER = f"{BOOK}/{UNIT}/exercises/v7e05", f"{BOOK}/{UNIT}/exercises/v7e07"
CARD = f"{BOOK}/{UNIT}/lesson/{TRYIT}"
COPIED = "files/unit-01-demo/assets/count_helper.py"
NOT_EQUAL = "differs from the variant-free projection"


class Made:
    def __init__(self, root: Path, base: Path):
        answers.clear_caches()
        self.root, self.bundle = root, base / "bundle"
        self.result = export_book(root, BOOK, self.bundle)
        self.model = AnswerModel(root, BOOK)

    def answer(self, key: str, n: int = 2) -> str:
        return self.variant(key, n).answer

    def variant(self, key: str, n: int = 2) -> Variant:
        return next(v for v in self.model.variant_build[0][key].variants if v.n == n)


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    base = tmp_path_factory.mktemp("variants-export")
    return Made(variants_book.build_variants_root(base / "root"), base)


@pytest.fixture
def spoiled(made, tmp_path):
    """A private copy of the bundle to spoil."""
    shutil.copytree(made.bundle, tmp_path / "bundle")
    return tmp_path / "bundle"


@pytest.fixture
def root(made, tmp_path):
    """A private copy of the book, for a test that changes its sources."""
    shutil.copytree(made.root, tmp_path / "root")
    answers.clear_caches()
    yield tmp_path / "root"
    answers.clear_caches()


def edit(bundle_dir: Path, change, entry: str = UNIT) -> None:
    path = bundle_dir / "entries" / f"{entry}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(dumps(data), encoding="utf-8")


def item_of(document: dict, key: str) -> dict:
    return next(item for item in document["items"] if item["key"] == key)


def exported(bundle_dir: Path, key: str) -> dict:
    return item_of(json.loads((bundle_dir / "entries" / f"{UNIT}.json").read_text()), key)


def has(findings: list[str], *parts: str) -> bool:
    return any(all(part in finding for part in parts) for finding in findings)


# --- the export -----------------------------------------------------------------------------------


def test_registered_items_ship_exactly_their_rows(made):
    for key, count in ((FLIP, 10), (ROUND, 10), (CARD, 6)):
        rows = exported(made.bundle, key)["variants"]
        assert [row["n"] for row in rows] == list(range(2, count + 1))
        assert all(set(row) == {"n", "statement_md", "hash"} for row in rows)
    assert "variants" not in exported(made.bundle, WHICH)
    assert "variants" not in exported(made.bundle, GREETER)


def test_a_row_holds_the_statement_and_its_own_salted_hash(made):
    row = exported(made.bundle, FLIP)["variants"][0]
    operand = made.variant(FLIP).values["x"]
    flipped = operand.translate(str.maketrans("01", "10"))
    assert row["statement_md"].strip() == f"Evaluate `NOT {operand}`."
    assert row["hash"] == answers.answer_hash(f"{FLIP}#v2", flipped, case="sensitive")
    assert row["hash"] != answers.answer_hash(f"{FLIP}#v3", flipped, case="sensitive")


def test_a_variants_finding_stops_the_export(root, tmp_path):
    data = copy.deepcopy(variants_book.VARIANTS)
    data["items"]["v7e01"]["invariants"] = []
    data["items"]["v7e01"]["answer_pattern"] = "^[2-3]{4}$"
    variants_book.write_variants(root, data)
    with pytest.raises(ExportError) as error:
        export_book(root, BOOK, tmp_path / "out")
    assert has(error.value.findings, "FAIL:", "variants")
    assert not (tmp_path / "out").exists()


def test_the_visible_text_vectors(made, root, tmp_path, capsys):
    vectors = made.result.variant_text
    assert set(vectors) == {"book", "content_hash", "rows"}
    assert vectors["content_hash"] == made.result.content_hash
    assert [(row["key"], row["n"]) for row in vectors["rows"]] == [
        (key, n) for key, count in ((FLIP, 10), (ROUND, 10), (CARD, 6))
        for n in range(2, count + 1)]
    assert vectors["rows"][0]["text"] == f"Evaluate NOT {made.variant(FLIP).values['x']}."

    # The default export writes them beside `site/content`; one to another directory does not.
    path = root / "site" / "variant-text" / f"{BOOK}.json"
    command = ["--root", str(root), "--book", BOOK, "export"]
    assert cli.main([*command, "--out", str(tmp_path / "content" / BOOK)]) == 0
    assert not path.exists() and not (tmp_path / "variant-text").exists()
    assert cli.main(command) == 0
    assert json.loads(path.read_text(encoding="utf-8")) == vectors
    write_variant_text(root / "site" / "content", BOOK, None)  # a book without variants
    assert not path.exists()


def exported_twice(root: Path, book: str, base: Path) -> list[dict[str, bytes]]:
    """Two exports in fresh processes side by side, under `PYTHONHASHSEED` 0 and 1."""
    outs = [base / f"seed-{seed}" for seed in "01"]
    runs = [subprocess.Popen([sys.executable, "-m", "tools.cli", "--root", str(root), "--book",
                              book, "export", "--out", str(out)], cwd=REPO,
                             stdout=subprocess.DEVNULL,
                             env={**os.environ, "PYTHONHASHSEED": out.name[-1]}) for out in outs]
    assert [run.wait() for run in runs] == [0, 0]
    return [{path.relative_to(out).as_posix(): path.read_bytes()
             for path in out.rglob("*") if path.is_file()} for out in outs]


def test_two_exports_are_byte_identical(root, tmp_path):
    first, second = exported_twice(root, BOOK, tmp_path)
    assert first and first == second


@pytest.mark.slow
def test_two_acsl_exports_are_byte_identical(tmp_path):
    first, second = exported_twice(REPO, "acsl", tmp_path)
    assert len(first) > 1 and [name for name in {**first, **second}
                               if first.get(name) != second.get(name)] == []


# --- the schema -----------------------------------------------------------------------------------


def _drop(rows, size):
    del rows[size:]


@pytest.mark.parametrize(("key", "change", "message"), [
    (FLIP, lambda item: _drop(item["variants"], 2), "is too short"),
    (FLIP, lambda item: item["variants"].append(dict(item["variants"][0])), "is too long"),
    (FLIP, lambda item: item["variants"][0].update(answer="0010"), "'answer' was unexpected"),
    (FLIP, lambda item: item["variants"][0].pop("hash"), "'hash' is a required property"),
    (FLIP, lambda item: item["variants"][0].update(n=1), "less than the minimum"),
    (ROUND, lambda item: item.update(kind="challenge"), "'challenge' is not one of"),
    (ROUND, lambda item: item.update(kind="checkpoint"), "'checkpoint' is not one of"),
    (GREETER, lambda item: item.update(variants=[
        {"n": n, "statement_md": "x", "hash": "sha256:" + "0" * 64} for n in (2, 3, 4)]),
     "'answer' was expected"),
])
def test_the_schema_refuses(made, key, change, message):
    document = json.loads((made.bundle / "entries" / f"{UNIT}.json").read_text())
    assert schema_findings("entry", document, "entry_file") == []
    change(item_of(document, key))
    assert has(schema_findings("entry", document, "entry_file"), message)


# --- hidden sources ---------------------------------------------------------------------------------


def test_variant_sources_are_hidden(made, tmp_path):
    base = made.root / BOOK
    for path in (base / "variants" / "base.py", base / "variants" / "deep" / "x.txt",
                 base / "units" / UNIT / "variants.yaml", Path("variants/base.py"),
                 Path("assets/variants/l1_card.py"), Path("variants.yaml")):
        assert is_hidden_solution_file(path), path
    shown = made.root / BOOK / "units" / UNIT / "assets" / "l1_card.py"
    assert allowed_source(shown, "student")
    assert not allowed_source(shown.parent / "variants" / "l1_card.py", "student")
    assert not is_hidden_solution_file(base / "units" / UNIT / "assets" / "variants.py")


def test_a_checkout_under_a_variants_directory_hides_nothing(tmp_path):
    repo = tmp_path / "variants" / "py4kids"
    repo.mkdir(parents=True)
    (repo / "books.yaml").write_text("books: []\n")
    assert not is_hidden_solution_file(repo / "acsl" / "units" / "unit-01" / "lesson.ipynb")
    assert is_hidden_solution_file(repo / "acsl" / "variants" / "base.py")


def test_a_variants_yaml_is_not_shippable(made):
    entry = made.root / BOOK / "units" / UNIT
    with pytest.raises(ValueError, match="a solution source never ships"):
        _shippable_source("files/x", entry / "variants.yaml", {"variants.yaml"}, entry, True)


def test_a_shipped_generator_is_leaked_code(made, spoiled):
    source = (made.root / BOOK / "variants" / "bits.py").read_text()
    edit(spoiled, lambda d: item_of(d, GREETER).update(starter=source))
    assert has(made.model.findings(spoiled), "solution code leaked", "items/3/starter",
               "(from demo/variants/bits.py)")


@pytest.mark.parametrize("name", ["variants.yaml", "variants/base.py"])
def test_a_shipped_variant_source_is_no_file_of_the_projection(made, spoiled, name):
    path = spoiled / "files" / UNIT / name
    path.parent.mkdir(parents=True)
    source = made.root / BOOK / ("units/" + UNIT if name == "variants.yaml" else "") / name
    shutil.copy2(source, path)
    assert has(made.model.findings(spoiled),
               f"files/{UNIT}/{name}: is not in the variant-free projection")


# --- the audit: equality, inventory and hashes ----------------------------------------------------


def test_the_clean_bundle_passes(made):
    assert made.model.findings(made.bundle) == []


def test_a_poisoned_statement_fails(made, spoiled):
    def poison(document):
        item_of(document, ROUND)["variants"][1]["statement_md"] += " (" + made.answer(ROUND, 3) + ")"
    edit(spoiled, poison)
    assert has(made.model.findings(spoiled),
               f"FAIL: {ROUND}: variant 3's statement_md is not its reconstruction")


def test_a_wrong_and_a_swapped_hash_fail(made, spoiled):
    def swap(document):
        rows = item_of(document, FLIP)["variants"]
        rows[0]["hash"], rows[1]["hash"] = rows[1]["hash"], rows[0]["hash"]
        item_of(document, CARD)["variants"][4]["hash"] = "sha256:" + "0" * 64
    edit(spoiled, swap)
    found = made.model.findings(spoiled)
    for key, n in ((FLIP, 2), (FLIP, 3), (CARD, 6)):
        assert has(found, f"FAIL: {key}: variant {n}'s hash does not match")
    assert not has(found, f"FAIL: {FLIP}: variant 4's hash")


def test_a_missing_an_extra_and_an_unregistered_row_fail(made, spoiled):
    def change(document):
        rows = item_of(document, FLIP)["variants"]
        del rows[3]
        card = item_of(document, CARD)["variants"]
        card.append({**card[-1], "n": 7})
        del item_of(document, ROUND)["variants"]
        item_of(document, WHICH)["variants"] = rows[:3]
    edit(spoiled, change)
    found = made.model.findings(spoiled)
    assert has(found, f"FAIL: {FLIP}: ships variants [2, 3, 4, 6, 7, 8, 9, 10], its variants.yaml")
    assert has(found, f"FAIL: {CARD}: ships variants [2, 3, 4, 5, 6, 7], its variants.yaml")
    assert has(found, f"FAIL: {ROUND}: ships variants [], its variants.yaml")
    assert has(found, f"FAIL: {WHICH}: ships variants, but no variants.yaml registers it")


def test_a_registered_item_missing_from_the_bundle_fails(made, spoiled):
    edit(spoiled, lambda d: d["items"].remove(item_of(d, ROUND)))
    assert has(made.model.findings(spoiled),
               f"FAIL: {ROUND}: registered in variants.yaml, but missing from the bundle")


def test_the_audit_reports_its_own_build(made, root):
    """An item the audit cannot build again fails, whatever the bundle holds."""
    data = copy.deepcopy(variants_book.VARIANTS)
    data["items"]["v7e01"]["answer_pattern"] = "^[2-3]{4}$"
    variants_book.write_variants(root, data)
    found = AnswerModel(root, BOOK).findings(made.bundle)
    assert has(found, f"FAIL: {FLIP}: variants: ", "answer_pattern")


def test_the_export_and_the_audit_reject_the_same_draws(root, tmp_path):
    """Every amount drawn is a whole turn, or none is: a whole turn's answer is its operand."""
    generator = root / BOOK / "variants" / "bits.py"
    text = generator.read_text()
    old = 'str(1 + draw.below(params["most"]))'
    assert old in text
    generator.write_text(text.replace(old, 'str(7 + 5 * draw.below(2))'))
    built = []
    real = bundle.book_variants

    def record(*args):
        built.append(real(*args)[0])
        return built[-1], []

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(bundle, "book_variants", record)
        export_book(root, BOOK, tmp_path / "out")
    model = AnswerModel(root, BOOK)
    rejected = {key: item.rejected for key, item in model.variant_build[0].items()}
    assert rejected == {key: item.rejected for key, item in built[0].items()}
    assert "shows its answer" in {reason for _, attempt, reason in rejected[ROUND] if attempt == 0}
    assert model.findings(tmp_path / "out") == []


# --- the audit: exact equality with the variant-free projection -----------------------------------------


def _hint(item, text):
    item["check"]["answer_format"]["hint"] += text


def _lesson(document, text):
    next(b for b in document["lesson"]["blocks"] if "md" in b)["md"] += text


@pytest.mark.parametrize(("plant", "where"), [
    (lambda d, a: _hint(item_of(d, WHICH), f" {a}"), "items/2/check/answer_format/hint"),
    (lambda d, a: _hint(item_of(d, WHICH), f" <!-- {a} -->"), "items/2/check/answer_format/hint"),
    (lambda d, a: _hint(item_of(d, WHICH), " 8"), "items/2/check/answer_format/hint"),
    (lambda d, a: item_of(d, GREETER)["check"]["requirements"].__setitem__(
        0, f"[x]: {a[:2]}**{a[2:]}**"), "items/3/check/requirements/0"),
    (lambda d, a: _lesson(d, f"\n\n| n | text |\n|---|---|\n| 1 | {a} |"), "lesson/blocks/"),
    (lambda d, a: _lesson(d, f"\n\n```text\n{a}\n```"), "lesson/blocks/"),
    (lambda d, a: item_of(d, FLIP).update(title=f"Flip {a}"), "items/0/title"),
], ids=["hint", "comment in a hint", "digit in a hint", "checklist", "table", "fence", "title"])
def test_a_planted_generated_answer_fails(made, spoiled, plant, where):
    edit(spoiled, lambda document: plant(document, made.answer(ROUND)))
    assert has(made.model.findings(spoiled), f"FAIL: {BOOK}: entries/{UNIT}.json:{where}", NOT_EQUAL)


def test_a_generated_answer_in_a_copied_file_fails(made, spoiled):
    path = spoiled / COPIED
    path.write_text(path.read_text() + f"# {made.answer(ROUND)}\n")
    assert has(made.model.findings(spoiled), f"FAIL: {BOOK}: {COPIED}: {NOT_EQUAL}")


@pytest.mark.parametrize("name", ["variants.yaml", "variants/base.py", "entries/notes.txt"])
def test_a_stray_file_in_the_bundle_directory_fails(made, spoiled, name):
    (spoiled / name).parent.mkdir(exist_ok=True)
    (spoiled / name).write_text("answer: 1\n", encoding="utf-8")
    assert has(made.model.findings(spoiled), f"{name}: is not a bundle document or a copied file")


def test_a_field_on_one_side_only_fails(made, spoiled):
    def change(document):
        item_of(document, WHICH)["note"] = "x"
        del item_of(document, FLIP)["check"]["answer_format"]["hint"]
    edit(spoiled, change)
    (spoiled / COPIED).unlink()
    found = made.model.findings(spoiled)
    assert has(found, f"entries/{UNIT}.json:items/2/note: is not in the variant-free projection")
    assert has(found, f"entries/{UNIT}.json:items/0/check/answer_format/hint: is missing")
    assert has(found, f"{COPIED}: is missing")


def test_true_is_not_one(made, spoiled):
    edit(spoiled, lambda d: item_of(d, WHICH).update(number=3.0))
    assert has(made.model.findings(spoiled), f"entries/{UNIT}.json:items/2/number: {NOT_EQUAL}")


def test_the_release_tag_is_the_shipped_one(made, tmp_path):
    """A released bundle's PDF links are its own tag's, and only `release` is left out."""
    export_book(made.root, BOOK, tmp_path / "out", release="pdfs-2026-12-10")
    assert made.model.findings(tmp_path / "out") == []


def test_the_projection_has_no_variant_runs_no_lesson_and_writes_nothing(made, monkeypatch):
    def never(*_args, **_options):
        raise AssertionError("the projection ran a lesson or wrote a bundle")

    report = made.root / "build" / "site-report" / f"{BOOK}.json"
    before = report.stat().st_mtime_ns
    monkeypatch.setattr("tools.export.lesson.probe_cells", never)
    monkeypatch.setattr(bundle, "_finish", never)
    projection = AnswerModel(made.root, BOOK).projection(load_bundle(made.bundle))
    assert not any("variants" in item for name, document in projection.items()
                   if name.startswith("entries/") for item in document["items"])
    assert any(card["kind"] == "predict" for name, document in projection.items()
               if name.startswith("entries/") for card in document["cards"])
    assert report.stat().st_mtime_ns == before


def test_one_projection_per_audit(made, monkeypatch):
    calls = []
    real = answer_model.assemble_book
    monkeypatch.setattr(answer_model, "assemble_book",
                        lambda *args: calls.append(args) or real(*args))
    model = AnswerModel(made.root, BOOK)
    assert model.findings(made.bundle) == model.findings(made.bundle) == []
    assert len(calls) == 1


def test_a_book_without_the_flag_builds_no_projection(root, spoiled, monkeypatch):
    def never(*_args):
        raise AssertionError("the projection was built")

    books = root / "books.yaml"
    books.write_text(books.read_text().replace("answer_variants: true", "answer_variants: false"))
    monkeypatch.setattr(answer_model, "assemble_book", never)
    found = AnswerModel(root, BOOK).findings(spoiled)
    assert has(found, f"FAIL: {FLIP}: ships variants, but no variants.yaml registers it")
    assert not has(found, "projection")


# --- the audit: slot edges ------------------------------------------------------------------------


STATEMENT = "Shift `LCIRC-5 7` in base 10, then `7/8`."


def _slots(source: str, *values: tuple[str, str]) -> tuple[Slot, ...]:
    return tuple(Slot(name, source.index(text), source.index(text) + len(text))
                 for name, text in values)


def straddles(source: str, slots: tuple[Slot, ...], hidden: str) -> int:
    """How often check 2 counts `hidden` in one shipped variant `source` of `STATEMENT`."""
    model = AnswerModel.__new__(AnswerModel)
    authored = _slots(STATEMENT, ("k", "-5"), ("f", "7/8"))
    variant = Variant(2, {}, source, slots, "", "x")
    model.variant_build = ({"k": ItemVariants("k", "", STATEMENT, authored, {}, [variant])}, [])
    model.canonicals = {"other": ("answer", hidden, "insensitive")}
    documents = {"book.json": {"entries": [{"id": "u", "file": "entries/u.json"}]},
                 "entries/u.json": {"items": [{"key": "k", "variants": [
                     {"n": 2, "statement_md": source, "hash": ""}]}]}}
    where = model._straddles(Bundle(Path(), documents, {})).get("other", [])
    assert set(where) <= {"entries/u.json:items/0/variants/0/statement_md"}
    return len(where)


@pytest.mark.parametrize(("hidden", "count"), [
    ("-2", 0),  # wholly inside a slot: an operand
    ("7/16", 0),
    ("base 10", 0),  # fixed text, which the baseline already holds
    ("LCIRC-2", 1),  # across the start of `k`
    ("lcirc-2", 1),  # in the answer's own case mode
    ("2 7", 1),  # across its end
    ("then `7/16", 1),
    ("then `7", 0),  # the authored `7/8` has it across the same edge
    ("then", 0),
])
def test_a_hidden_text_across_a_slot_edge_is_counted(hidden, count):
    source = "Shift `LCIRC-2 7` in base 10, then `7/16`."
    assert straddles(source, _slots(source, ("k", "-2"), ("f", "7/16")), hidden) == count


def test_a_straddle_the_authored_statement_has_too_is_allowed():
    source = "Shift `LCIRC-5 7` in base 10, then `7/16`."
    slots = _slots(source, ("k", "-5"), ("f", "7/16"))
    assert straddles(source, slots, "LCIRC-5") == 0
    assert straddles(source, slots, "5 7") == 0
    # The same text across another edge earns nothing.
    moved = "Shift `LCIRC-2 7` in base 10, then `LCIRC-5`."
    assert straddles(moved, _slots(moved, ("k", "-2"), ("f", "LCIRC-5")), "`LCIRC-5") == 1


def test_check_2_counts_a_straddle_and_names_it(made, monkeypatch):
    variant = made.variant(FLIP)
    operand = variant.values["x"]
    hidden = {**made.model.canonicals, "demo/x/exercises/op": ("answer", operand, "sensitive")}
    model = AnswerModel(made.root, BOOK)
    model.canonicals = hidden
    before = {key: counts for key, *counts in model.canonical_counts(load_bundle(made.bundle))}
    assert before["demo/x/exercises/op"] == [0, 0]  # another item's answer as an operand
    model.canonicals = {**hidden, "demo/x/exercises/op": ("answer", f"NOT {operand}", "sensitive")}
    found = model._text_findings(load_bundle(made.bundle), [])
    assert has(found, "demo/x/exercises/op: hidden answer text leaked", "(1 occurrence(s), 0 in",
               "items/0/variants/0/statement_md across a slot edge")


def test_variant_statements_are_tied_not_counted(made):
    """Checks 1 and 2 never read them; an unknown string in a row would be counted."""
    strings = [s for s in load_bundle(made.bundle).strings
               if "/variants/" in s.where and s.field == "statement_md"]
    assert len(strings) == 23
    assert all(answer_model.tie_of(s) == "variant statements" and answer_model.tied(s)
               and not answer_model.counted(s) for s in strings)
    where = strings[0].where.replace("statement_md", "note")
    assert answer_model.counted(answer_model.BundleString(where, FLIP, "note", "x"))


def test_authored_text_repeated_in_variants_is_not_counted(made):
    """Check 6: a hidden paragraph that quotes the fixed text gets no copies from the variants."""
    model = AnswerModel(made.root, BOOK)
    text = "What is"
    paragraph = answers.HiddenSource(UNIT, "Exercise 1", "x#1", f"{text}", False)
    model.hidden_prose = [paragraph]
    model.canonicals = {**model.canonicals, FLIP: ("answer", text, "sensitive")}
    shown = load_bundle(made.bundle)
    allowed = sum(s.value.count(text) for s in shown.strings if "/variants/" not in s.where)
    assert allowed and any(text in s.value for s in shown.strings if "/variants/" in s.where)
    baseline = [answer_model.Source("s", text)] * allowed
    assert model._prose_findings(shown, baseline) == []
    assert model._prose_findings(shown, baseline[1:]) != []
