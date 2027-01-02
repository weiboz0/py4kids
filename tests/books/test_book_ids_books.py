"""The real books' half of `tests/test_book_ids.py` (plan sep-020): the same scan, over the folder of
every registered book."""
from __future__ import annotations

from pathlib import Path

import test_book_ids as shared
import yaml

REPO = Path(__file__).resolve().parents[2]


def _book_roots() -> tuple[str, ...]:
    registry = yaml.safe_load((REPO / "books.yaml").read_text(encoding="utf-8"))
    return tuple(book["root"] + "/" for book in registry["books"])


def test_no_old_book_ids_or_names_in_live_files():
    findings = []
    aio_roots = shared._aio_roots()
    for path in shared.live_files(_book_roots()):
        text = shared._text(path)
        if text is not None:
            findings.extend(shared.findings_for(path, text, aio_roots))
    assert findings == [], "\n".join(findings)


def test_live_file_set_covers_every_scope():
    files = set(shared.live_files(_book_roots()))
    for root in _book_roots():
        assert any(path.startswith(root) for path in files), root
    assert not any(path.startswith(shared.HISTORICAL_PREFIXES) for path in files)
    assert not any(path.endswith("/ERRATA.md") or path == "ERRATA.md" for path in files)
    # the imported aio books are scanned (design 014)
    assert shared._aio_roots() == ("aio-ml/", "aio-dl/")
    for prefix in shared._aio_roots():
        assert any(path.startswith(prefix) for path in files), prefix
