"""The site's fixture of items with test cases is what the book exports now."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAKE = "site/test/fixtures/make_aio_cases.py"
FIXTURE = ROOT / "site" / "test" / "fixtures" / "aio-cases" / "aio-ml"


def _files(folder: Path) -> dict[str, bytes]:
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def test_the_fixture_of_cased_items_is_current(tmp_path: Path) -> None:
    subprocess.run([sys.executable, MAKE, "--out", str(tmp_path / "out")], cwd=ROOT, check=True)
    made, kept = _files(tmp_path / "out"), _files(FIXTURE)
    stale = sorted(name for name in made.keys() | kept.keys() if made.get(name) != kept.get(name))
    assert not stale, f"stale: {stale}; run .venv/bin/python {MAKE} and review the difference"
