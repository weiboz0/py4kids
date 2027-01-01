"""The real books' half of `tests/test_book_ids.py` (plan sep-020): the same scan, over the folder of
every registered book."""
from __future__ import annotations

from pathlib import Path

import yaml
from test_book_ids import HISTORICAL_PREFIXES, _aio_roots, _text, findings_for, live_files

REPO = Path(__file__).resolve().parents[2]


def _book_roots() -> tuple[str, ...]:
    registry = yaml.safe_load((REPO / "books.yaml").read_text(encoding="utf-8"))
    return tuple(book["root"] + "/" for book in registry["books"])


def test_no_old_book_ids_or_names_in_live_files():
    findings = []
    aio_roots = _aio_roots(REPO)
    for path in live_files(_book_roots(), repo=REPO):
        text = _text(path, REPO)
        if text is not None:
            findings.extend(findings_for(path, text, aio_roots))
    assert findings == [], "\n".join(findings)


def test_live_file_set_covers_every_scope():
    files = set(live_files(_book_roots(), repo=REPO))
    for root in _book_roots():
        assert any(path.startswith(root) for path in files), root
    assert not any(path.startswith(HISTORICAL_PREFIXES) for path in files)
    assert not any(path.endswith("/ERRATA.md") or path == "ERRATA.md" for path in files)
    # the imported aio books are scanned (design 014)
    assert _aio_roots(REPO) == ("aio-ml/", "aio-dl/")
    for prefix in _aio_roots(REPO):
        assert any(path.startswith(prefix) for path in files), prefix
