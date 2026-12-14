"""The ACSL lesson heading splits (plan acsl-cases-001 Phase A.2; design 015 D7).

Every embedded `###` line of an ACSL lesson was moved to the start of its own markdown cell. A split
moves only a cell boundary: the original cell keeps its id and the text up to the first embedded
heading, and each new cell (`<id>h`, `<id>h2`, ...) follows it directly. Joining the cells back must
reproduce the original cell's source byte for byte, recorded below as its SHA-256 at 6443187e.
Every retired part key maps, in site/ids/acsl-retired.yaml, to a key of the same split cell.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
UNITS = REPO / "acsl" / "units"

# (unit, original cell id, number of new cells, sha256 of the original cell source)
SPLITS = [
    ("unit-01-computer-number-systems", "l-002", 1, "b083b883e7515e8dfda073e2e24881fe10027b5e19c5c04aa2675a39553dea4a"),
    ("unit-01-computer-number-systems", "l-016", 1, "c3a6319536ba44b243bfdd2d54e8d6558efdc3ab9b7f7a0d9bf7bd2e1069890e"),
    ("unit-01-computer-number-systems", "l-028", 1, "619b01c699cf783c37dcb2243e82e81864a5da50600b42165c77aa3991f04284"),
    ("unit-02-recursive-functions", "5f63a1b4", 1, "26ae332a8901923eed44d3a6db1560dbd9b2fdc98723c9d724f53fb7ceeb2f38"),
    ("unit-04-prefix-infix-postfix", "l-002", 2, "54ba927d4de63258f29140a571ee95989c9c4ced70bd8b42e549cb21f1ab8538"),
    ("unit-04-prefix-infix-postfix", "l-007", 1, "ee385fab03bf3e1714fdc30dbe08ce62ee9daadd3e88f14405576ac8e8d80195"),
    ("unit-04-prefix-infix-postfix", "l-022", 1, "10cbdc0c384174d6bed31a908304bba6816c9f1a20dfeb3c229b020e24e067b6"),
    ("unit-04-prefix-infix-postfix", "l-026", 1, "c27fc899fb9951f806b7fef6dda33662b7c16fba221caa01838479ee95194cf3"),
    ("unit-04-prefix-infix-postfix", "l-028", 1, "9e21a8eae24a43b466318c76ff1a950959bcd544cbeeb87efd4fc2ab468e1de1"),
    ("unit-05-bit-string-flicking", "l-002", 2, "debfb69ad1712be9d41dd4c1f874a41e372607a64880c70454c2c4f6586fa824"),
    ("unit-05-bit-string-flicking", "l-003", 1, "64d73fa7f326917c7b1b43f3b3b288a28e2cefa1857bf49a53f85a70809d46aa"),
    ("unit-05-bit-string-flicking", "l-011", 2, "96e81ebcc9d5635285b1660ea492a9a2380550f33bf6b49ff9ed0b7d1bf88bc9"),
    ("unit-05-bit-string-flicking", "l-018", 2, "148f0620b51fb242f16d31dad27d86fb435d5e423fa87ceab929e745d88f6235"),
    ("unit-05-bit-string-flicking", "l-022", 1, "c8b7d6c34e52fe0f0995cafe6ada39b81fd0e2b73fa3bb289e0518fbaf1ffef5"),
    ("unit-07-lisp", "6ce1dcaa", 1, "07eff702506840dc8e510208c55820b60dfa47ba3d9f7c5bb5016342055bd005"),
    ("unit-07-lisp", "9c8999e0", 1, "8c51805ebfa3e49fb05425683c8669b3768e0ed2c0af2a5aabe93f8f05652ade"),
    ("unit-08-boolean-algebra", "l-002", 1, "9a3d09e6161e9082edc089d70a88963865a558a4ab3d4c929f2abd4db15db6d8"),
    ("unit-08-boolean-algebra", "l-004", 1, "ac25496e0a8fa862aa434c6f00ae18c044dc664c2c3af949dbd2241f2c928cc7"),
    ("unit-08-boolean-algebra", "l-011", 3, "75b3db15d4c5ee4ffb009a1cd9ffe7ea8ba7c55ccb060a6375a35137916d8f7e"),
    ("unit-08-boolean-algebra", "l-019", 1, "154c71c6a885ed03fbc0c8968dcc2b3ef13f7729312497aac3a380da8d8cb8a2"),
    ("unit-09-data-structures", "l-002", 3, "c44e8be6d8f3072da44de7388a983117bc0c64a3fd10f63e6103b4a649eab461"),
    ("unit-09-data-structures", "l-006", 1, "4aea5fbc837962869ecd995bd760f135a7a209a1f6cd4c222484fce1f44b0b37"),
    ("unit-09-data-structures", "l-011", 1, "e4c70c18ad7c17dc136c0424fae142f86dc1de7d69e3fbcbc3274b81fa93ac50"),
    ("unit-09-data-structures", "l-016", 2, "dfbd6831c95d02137d2df613fe827c7005fd6a1a959e51a7ac9b212b6315b007"),
    ("unit-09-data-structures", "l-021", 1, "471c487b233ac3109f525d6d69c48158aa6067a009a4fda2d9c119bf56f1c3dc"),
    ("unit-09-data-structures", "l-029", 1, "5104e39e84bff5fd2eaae0d1bfb4fca1f9191603b6b18d0a7160bfbdd3b1656d"),
    ("unit-11-fsas-regular-expressions", "b9ed1505", 1, "2f42ba5d6bc229357f156634474c7845c95683ffbb360a162fc99eaf5f303c4f"),
    ("unit-12-graph-theory", "l-002", 2, "b73c1ee9b46aab1ae58c8a8a7b38cfcc8ef03a621b5411fa4961e6615c6dc0b9"),
    ("unit-12-graph-theory", "l-003", 1, "1f3c0bd42bfaf3772fdb3361c4f2e6e3bd8192b2203835fd4d0e6f7f7068e3c0"),
    ("unit-12-graph-theory", "l-005", 1, "87856bb57721a08adbab7167f69798b4b6dbf6eac7c6a7891c04ed2c693929fc"),
    ("unit-12-graph-theory", "l-008", 2, "bc4ff0390541ebbc491b0c6e46afe8c0ea1aa7bcebd8088cf78b9e5935d050da"),
    ("unit-12-graph-theory", "l-009", 1, "8febcafcbf05ad376feb51f201e19766082f5563bc8f5a0428699f4b1c407f3e"),
    ("unit-12-graph-theory", "l-011", 3, "5516d8a19daacf7833abbbb30d0126d2788c316d057a4556c535d3db1cc900b6"),
    ("unit-12-graph-theory", "l-012", 1, "846a05bf804f55867a6b651d47b9bc3a5a8a8a6a3a5a3c8bd79b895c4860d484"),
    ("unit-12-graph-theory", "l-014", 1, "2b3df6bbf5977592357ed6582e624193fa316079a2eaaa1aa0cfbdd6d912878f"),
    ("unit-13-digital-electronics", "l-002", 1, "f6184d831072070779341c85e45599dbb7a67c12ec29512d1d247797f199fb95"),
    ("unit-13-digital-electronics", "l-003", 1, "4d9a759e70dc08a8224f064acd0e4461a1ff63107b42ed237927eef6a4c02c6a"),
    ("unit-13-digital-electronics", "l-004", 1, "4e4202685a942f64b27a9341e75f65363b3a68842cedce12b0a24ce958747339"),
    ("unit-13-digital-electronics", "l-005", 1, "2722043bcfa5015a328037d68108652659893d2293bbc70524a6dcf2362fd2a7"),
    ("unit-13-digital-electronics", "l-006", 4, "fa380a7705e5969b4ae941c2462269733d8a8f7de064ff91d2872bf70b6b8ce7"),
    ("unit-13-digital-electronics", "l-008", 1, "cefca27db990678fcad5f28985d36ba8f50c5ddcbb622b5e869feba9178e2a78"),
    ("unit-13-digital-electronics", "l-012", 1, "8e11319d1e7b6476e54c511d8dd5b105c4aa9081cd2a00c9b7a0a8d77cbf494f"),
    ("unit-13-digital-electronics", "l-014", 1, "7b6dc4293ba2642233c445518b36914011ec956b9d0222b2aed5bac5c20af460"),
    ("unit-13-digital-electronics", "l-018", 1, "cfcb4ffd726afe9e7d51a9a3506ee18b0967e2f937de12138e517dc305a4f148"),
]


def _cells(unit: str) -> list[dict]:
    # A Try-it and its starter (plan acsl-tryit-001) close a section, so some now sit between the
    # cells of a split; they are new cells, not part of any original one, and the join skips them.
    data = json.loads((UNITS / unit / "lesson.ipynb").read_text(encoding="utf-8"))
    return [cell for cell in data["cells"] if not re.fullmatch(r"u\d\dt\d\ds?", cell["id"])]


def _new_ids(cell_id: str, count: int) -> list[str]:
    return [cell_id + ("h" if n == 1 else f"h{n}") for n in range(1, count + 1)]


# The two opening hooks (unit-00 e036fb67, unit-02 ee5c4a01) were split too, then re-merged: cell 0
# is the opener, rendered whole as one panel (`opener_hook`, `render_chapter`), so its `###` lines
# stay inside it and teaching-check exempts it (content review, [opus] MUST 1).
OPENERS = [("unit-00-acsl-foundations", "e036fb67", "f0561d33c604dfc82cdb339c102dc0dbd12a7b13fcf37d2328dfd727b2fffef7"),
           ("unit-02-recursive-functions", "ee5c4a01", "f4f564483e43a86412a39a88e554a59bc10ccc4827d68cbc6bbef37936cc9a88")]


def test_split_counts():
    assert len(SPLITS) == 44
    assert sum(count for _unit, _cell, count, _sha in SPLITS) == 60


@pytest.mark.parametrize(("unit", "cell_id", "sha"), OPENERS)
def test_openers_are_whole_original_cells(unit, cell_id, sha):
    cells = _cells(unit)
    assert cells[0]["id"] == cell_id
    assert hashlib.sha256("".join(cells[0]["source"]).encode("utf-8")).hexdigest() == sha
    assert not any(cell["id"].startswith(cell_id + "h") for cell in cells)
    ledger = json.loads((REPO / "site" / "ids" / "acsl.json").read_text("utf-8"))
    assert f"acsl/{unit}/lesson/{cell_id}" in ledger
    assert not [key for key in ledger if key.startswith(f"acsl/{unit}/lesson/{cell_id}h")]


@pytest.mark.parametrize(("unit", "cell_id", "count", "sha"), SPLITS,
                         ids=[f"{unit[:7]}-{cell}" for unit, cell, _n, _s in SPLITS])
def test_join_reproduces_the_original_cell(unit, cell_id, count, sha):
    cells = _cells(unit)
    ids = [cell["id"] for cell in cells]
    start = ids.index(cell_id)
    group = cells[start:start + count + 1]
    assert [cell["id"] for cell in group] == [cell_id, *_new_ids(cell_id, count)]
    assert all(cell["cell_type"] == "markdown" for cell in group)
    for cell in group[1:]:
        assert "".join(cell["source"]).startswith("###")
        assert cell["metadata"].keys() <= {"teaches"}
    joined = "".join("".join(cell["source"]) for cell in group)
    assert hashlib.sha256(joined.encode("utf-8")).hexdigest() == sha


def test_retired_keys_map_within_their_split_cell():
    retired = yaml.safe_load((REPO / "site" / "ids" / "acsl-retired.yaml").read_text("utf-8"))
    split = {(unit, cell): count for unit, cell, count, _sha in SPLITS}
    for old, new in retired.items():
        book, unit, notebook, rest = old.split("/")
        cell_id = rest.split("#")[0]
        assert (book, notebook) == ("acsl", "lesson")
        assert (unit, cell_id) in split, old
        new_cell = new.split("/")[3].split("#")[0]
        assert new_cell in _new_ids(cell_id, split[(unit, cell_id)]), (old, new)


@pytest.mark.parametrize(("unit", "cell_id", "_sha"), OPENERS)
def test_the_opener_renders_whole_in_the_book_and_on_the_site(unit, cell_id, _sha):
    """The opener panel holds all of cell 0 (Input, Sample, Constraints and its closing paragraph)
    in the book chapter (`render_chapter`) and in the site's lesson export, as before the splits."""
    from tools.books import publication_config
    from tools.export.lesson import lesson_export
    from tools.publish import render_chapter

    source = "".join(_cells(unit)[0]["source"])
    hook = source.split("\n", 1)[1].strip()
    assert "### Constraints" in hook or "### Input" in hook
    body = render_chapter(UNITS / unit, "unit", "student", publication_config(REPO, "acsl"))[0]
    text = body if isinstance(body, str) else "\n".join(body)
    opener = text.split("::: {.opener}\n", 1)[1].split("\n:::\n", 1)[0]
    last = hook.rstrip().rsplit("\n\n", 1)[1]
    assert opener.startswith(hook.split("\n", 1)[0]) and last in opener
    blocks = lesson_export(REPO, "acsl", UNITS / unit).blocks
    first = blocks[0]
    assert first["type"] == "opener" and first["key"] == f"acsl/{unit}/lesson/{cell_id}"
    assert last in first["md"] and "Constraints" in first["md"]
    assert not any(block["key"].startswith(f"acsl/{unit}/lesson/{cell_id}h") for block in blocks)
