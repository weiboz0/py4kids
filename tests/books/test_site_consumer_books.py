"""The real books' half of `tests/test_site_consumer.py` (plan sep-020)."""

import json
import os
from pathlib import Path

import pytest
import site_consumer
from test_site_consumer import Recorder, _assert_declared

ROOT = Path(__file__).resolve().parents[2]
REAL_BOOKS = ["python-projects", "python-concepts", "usaco-bronze", "acsl"]


def _snapshot() -> dict[str, int]:
    out = {}
    for directory, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", ".venv", "__pycache__", ".pytest_cache",
                                                ".ruff_cache")]
        for name in files:
            path = os.path.join(directory, name)
            out[path] = os.stat(path).st_mtime_ns
    return out


@pytest.mark.slow
@pytest.mark.parametrize("book", REAL_BOOKS)
def test_renders_every_real_entry(real_site_bundle, tmp_path, book):
    bundle = real_site_bundle(book)
    before = _snapshot()
    written = site_consumer.render_bundle(bundle, tmp_path / "site")
    assert _snapshot() == before  # nothing written in the repo
    entries = json.loads((bundle / "book.json").read_text())["entries"]
    assert len(written) == len(entries) + 2
    assert all(path.is_relative_to(tmp_path) for path in written)
    assert {p.name for p in (tmp_path / "site").iterdir()} == {p.name for p in written}


@pytest.mark.slow
@pytest.mark.parametrize("book", REAL_BOOKS)
def test_real_bundle_reads_only_declared_keys(real_site_bundle, tmp_path, book):
    recorder = Recorder()
    site_consumer.render_bundle(real_site_bundle(book), tmp_path / "site", load=recorder.load)
    assert _assert_declared(recorder) > 40


AIO_ONLY_BOOK = {"content_model"}
AIO_ONLY_BOOK_FILE = {"notation_md"}
AIO_ONLY_ENTRY = {"review", "mocktest"}
AIO_ONLY_ITEM = {"set", "type", "difficulty", "points", "day", "runnable"}
AIO_ONLY_BLOCK = {"runnable", "images", "summary"}


@pytest.mark.parametrize("book", REAL_BOOKS)
def test_py4kids_bundles_emit_no_aio_fields(real_site_bundle, book):
    """Schema 2.0.0 (plan aio-003 C): every new field is optional and never emitted for py4kids."""
    bundle = real_site_bundle(book)
    data = json.loads((bundle / "book.json").read_text(encoding="utf-8"))
    assert not AIO_ONLY_BOOK & set(data["book"]) and not AIO_ONLY_BOOK_FILE & set(data)
    assert all("entries" not in record for record in data["glossary"])
    for record in data["entries"]:
        assert record["kind"] != "mocktest"
        entry = json.loads((bundle / record["file"]).read_text(encoding="utf-8"))
        assert not AIO_ONLY_ENTRY & set(entry)
        assert entry["lesson"] is None or set(entry["lesson"]) == {"blocks"}
        blocks = [*(entry["lesson"] or {}).get("blocks", []), *entry["intro"], *entry["outro"]]
        for item in entry["items"]:
            assert item["kind"] not in ("practice", "mocktest")
            assert not AIO_ONLY_ITEM & set(item)
            assert "unlock" not in item["check"]
            blocks += item["before"]
        for block in blocks:
            assert block["type"] != "answer-reveal" and not AIO_ONLY_BLOCK & set(block)
