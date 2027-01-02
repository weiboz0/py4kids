"""The real books' half of `tests/test_site_answer_model.py` (plan sep-020)."""
# ruff: noqa: F811  (`real` is a fixture: imported, and an argument)

from pathlib import Path

import pytest
from test_site_answer_model import (  # noqa: F401  (fixtures)
    _acsl_copy,
    _assert_counted_or_tied,
    edit_item,
    real,
)

from tools.export.answer_model import load_bundle

ROOT = Path(__file__).resolve().parents[2]
REAL_BOOKS = ["python-projects", "python-concepts", "usaco-bronze", "acsl"]


@pytest.mark.slow
@pytest.mark.parametrize("book", REAL_BOOKS)
def test_every_real_string_field_is_counted_or_tied(real, book):
    _assert_counted_or_tied(real(book)[1])


@pytest.mark.slow
@pytest.mark.parametrize("book", REAL_BOOKS)
def test_real_books_have_no_answer_model_fail(real, book):
    model, out = real(book)
    findings = model.findings(out)
    assert [f for f in findings if f.startswith("FAIL:")] == [], findings[:20]
    stats = model.stats
    assert stats["hidden_code"] > 0 and stats["canonicals"] >= 0 and stats["hidden_prose"] > 0


@pytest.mark.slow
def test_real_acsl_variants_are_audited(real, tmp_path):
    """Plan sav-001: the clean bundle equals its variant-free projection, its 148 prediction cards
    included, and one generated answer planted in a hint does not."""
    model, bundle = _acsl_copy(real, tmp_path)
    shipped = load_bundle(bundle)
    documents = [d for name, d in shipped.documents.items() if name != "book.json"]
    assert sum(card["kind"] == "predict" for d in documents for card in d["cards"]) == 148
    made, findings = model.variant_build
    assert findings == [] and len(made) == 246
    assert {item["key"] for d in documents for item in d["items"] if "variants" in item} == set(made)
    assert model._projection_findings(shipped) == []
    # `8` also stands in the notebook's `## Exercise 8`, so counting it would leave slack.
    for answer in (made["acsl/unit-05-bit-string-flicking/lesson/u05t01"].variants[0].answer, "8"):
        edit_item(bundle, "unit-01-computer-number-systems", "Exercise 2",
                  lambda item, text=answer: item["check"]["answer_format"].update(
                      hint=f"Like {text}."))
        found = model._projection_findings(load_bundle(bundle))
        assert len(found) == 1 and "/check/answer_format/hint: differs" in found[0], found
