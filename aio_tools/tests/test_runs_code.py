"""Whether a book's code runs is its flag `runs_code`, and how much of it runs is on record (plan sep-004,
phase B). No test here needs the runner's own packages, so a repository without them runs these too."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest
import yaml
from conftest import ROOT
from site_fixture import empty_outputs, site_book, write_notebook, write_yaml

from aio_tools import site_export, site_outputs, site_runnable
from aio_tools.books import load_book_catalog
from aio_tools.cli import main
from aio_tools.site_export import AioSiteExporter
from tools.export.bundle import ExportError, export_book
from tools.export.check import _compute

BOOK, ENTRY = "aio-ml", "entries/01-F1-alpha.json"
FILES = {"packages.json": {"numpy": {"provides": ["numpy"]}}, "package.json": {"devDependencies": {"pyodide": "1"}}}


@pytest.fixture
def repo(tmp_path, monkeypatch) -> Path:
    """The synthetic book, with two blocks that can run, and neither flag nor runner."""
    monkeypatch.setattr(site_outputs, "notebook_outputs", empty_outputs)
    monkeypatch.setattr(site_runnable, "RUNS", tmp_path / "runs.json")
    monkeypatch.setattr(site_runnable, "COUNTS", tmp_path / "counts")
    repo = site_book(tmp_path)
    write_notebook(repo / BOOK / "units/01-F1-alpha/lessons/01-first.ipynb", "s1", [
        ("markdown", "# F1-alpha — Session 1: First Steps\n\nText."), ("code", "x = 1"), ("code", "print(x)")])
    for command in (["init", "-q"], ["add", "-A"]):
        subprocess.run(["git", "-C", str(repo), *command], check=True)
    return repo


def flag(repo: Path, value: object) -> None:
    books = yaml.safe_load((repo / "books.yaml").read_text(encoding="utf-8"))
    books["books"][0]["runs_code"] = value
    write_yaml(repo / "books.yaml", books)


def runner(repo: Path, *names: str) -> None:
    (repo / "runner").mkdir(exist_ok=True)
    for name in names or FILES:
        (repo / "runner" / name).write_text(json.dumps(FILES[name]), encoding="utf-8")


def verified(repo: Path) -> None:
    """The rows that a browser run would write."""
    parts, items = AioSiteExporter(repo, BOOK).browser_jobs()
    jobs = [*(job for part in parts for job in part.blocks), *(row[0] for row in items)]
    site_runnable.RUNS.write_text(json.dumps({"rows": {
        job.key: {"digest": job.digest, "result": "ok"} for job in jobs}}), encoding="utf-8")


@pytest.fixture
def running(repo) -> Path:
    flag(repo, True)
    runner(repo)
    verified(repo)
    return repo


def runs(repo: Path) -> tuple[list[bool], list[str]]:
    made = AioSiteExporter(repo, BOOK).export()
    blocks = made.documents[ENTRY]["lesson"]["parts"][1]["blocks"]
    return [block["runnable"] for block in blocks if block["type"] == "code"], made.report["browser_runs"]


def findings(repo: Path) -> list[str]:
    return [line for line in _compute(repo, BOOK, repo / "build/out") if line.startswith("FAIL:")]


# --- the flag --------------------------------------------------------------------------------------


def test_without_the_flag_and_the_runner_every_page_is_read_only(repo):
    """py4aio: it has committed rows of its books, `runner/py/`, and no runner."""
    site_runnable.RUNS.write_text('{"rows": {"aio-ml/x": {"digest": "1", "result": "ok"}}}', encoding="utf-8")
    (repo / "runner/py").mkdir(parents=True)
    assert runs(repo) == ([False, False], [])
    export_book(repo, BOOK, repo / "build/out")
    entry = json.loads((repo / "build/out" / ENTRY).read_text(encoding="utf-8"))
    assert "packages" not in entry and not any(item["runnable"] for item in entry["items"])


@pytest.mark.parametrize(("there", "lacking"), [
    ([], "no runner/packages.json and no runner/package.json"), (["packages.json"], "no runner/package.json"),
    (["package.json"], "no runner/packages.json")])
def test_with_the_flag_a_missing_runner_is_one_failure_before_anything_is_read(repo, monkeypatch, there, lacking):
    flag(repo, True)
    if there:
        runner(repo, *there)

    def read(*_args):
        raise AssertionError("an item was read")

    monkeypatch.setattr(AioSiteExporter, "unit_entry", read)
    said = f"FAIL: aio-ml: runs_code is true in books.yaml, and the runner is missing: {lacking}"
    assert findings(repo) == [said]
    with pytest.raises(ExportError) as raised:
        export_book(repo, BOOK, repo / "build/other")
    assert raised.value.findings == [said] and not (repo / "build/other").exists()


def test_a_runner_and_rows_without_the_flag_are_findings(running):
    assert runs(running)[0] == [True, True]
    keys = sorted(json.loads(site_runnable.RUNS.read_text())["rows"])
    flag(running, False)
    shown, found = runs(running)
    assert shown == [False, False] and len(keys) > 2
    assert found == [f"FAIL: {key}: a row in aio_tools/browser_runs.json, and aio-ml has no `runs_code: true` in "
                     "books.yaml" for key in keys]
    site_runnable.RUNS.write_text('{"rows": {"aio-dl/x": {}}}', encoding="utf-8")  # another book's
    assert runs(running) == ([False, False], [])


def test_a_quoted_flag_is_refused(repo):
    flag(repo, "true")
    with pytest.raises(ValueError, match="runs_code must be a boolean"):
        load_book_catalog(repo)
    assert len(findings(repo)) == 1


# --- the record --------------------------------------------------------------------------------------


def test_the_record_is_asked_for_written_and_compared(running, capsys):
    command = ["--root", str(running), "--book", BOOK, "runnable-counts"]
    assert runs(running)[1] == [("FAIL: aio-ml: no record of how much runs, aio_tools/runnable_counts/aio-ml.json: "
                                "run `py4kids-tools aio --book aio-ml runnable-counts --write`")]
    for name in ("syllabus.md", "curriculum/course-schedule.yaml", "curriculum/coverage-map.yaml",
                 "curriculum/material-inventory.yaml", "curriculum/official-topics.yaml",
                 "curriculum/source-manifest.yaml", "mocktests/blueprint.yaml", "docs/course-structure.md",
                 "reference/.gitkeep"):  # the structure that the command line asks for
        (running / BOOK / name).parent.mkdir(parents=True, exist_ok=True)
        (running / BOOK / name).touch()
    assert main(command) == 1 and not site_runnable.COUNTS.exists()
    assert main([*command, "--write"]) == 0
    record = json.loads((site_runnable.COUNTS / "aio-ml.json").read_text(encoding="utf-8"))
    # Two blocks of the lesson and one of the overview; p02 and p03 are the items with a program.
    assert record == {"runnable_blocks": 3, "runnable_items": 2, "scored_items": 0, "cases": 0, "try_its": 0}
    assert main(command) == 0 and "INFO runnable-counts: aio-ml: runnable_blocks: 3" in capsys.readouterr().out
    assert runs(running)[1] == []


def test_numbers_beside_a_stale_row_are_not_written(running):
    write_notebook(running / BOOK / "units/01-F1-alpha/lessons/01-first.ipynb", "s1", [
        ("markdown", "# F1-alpha — Session 1: First Steps\n\nText."), ("code", "x = 2"), ("code", "print(x)")])
    report = site_runnable.check_runnable_counts(running, BOOK, write=True)
    assert not report.ok and "nothing is written" in report.errors[-1] and not site_runnable.COUNTS.exists()
    flag(running, False)
    assert "no `runs_code: true`" in site_runnable.check_runnable_counts(running, BOOK, write=True).errors[0]


def test_numbers_beside_a_row_for_nothing_are_not_written(running):
    rows = json.loads(site_runnable.RUNS.read_text(encoding="utf-8"))
    rows["rows"]["aio-ml/gone"] = {"digest": "1", "result": "ok"}
    site_runnable.RUNS.write_text(json.dumps(rows), encoding="utf-8")
    report = site_runnable.check_runnable_counts(running, BOOK, write=True)
    assert report.errors == ["aio-ml/gone: a row in aio_tools/browser_runs.json for nothing that could run",
                             "aio-ml: nothing is written while the browser runs are not in order"]
    assert not site_runnable.COUNTS.exists()


def test_the_command_says_what_it_does_not_look_at(running):
    """An old row of an item's test cases is known only by a run of the item."""
    for write in (True, False):
        report = site_runnable.check_runnable_counts(running, BOOK, write=write)
        assert report.ok and "not looked at here: scripts/browser-runs.sh --check says it" in report.notes[-1]


@pytest.mark.parametrize("text", ["", "{", "[1]", "null", "3"])
def test_a_record_that_cannot_be_read_is_a_finding(running, text):
    site_runnable.COUNTS.mkdir()
    (site_runnable.COUNTS / "aio-ml.json").write_text(text, encoding="utf-8")
    assert findings(running) == [("FAIL: aio-ml: aio_tools/runnable_counts/aio-ml.json is no JSON mapping: run "
                                  "`py4kids-tools aio --book aio-ml runnable-counts --write`")]


def test_a_block_turned_off_in_the_documents_is_noticed_though_the_counters_stay(running, monkeypatch):
    site_runnable.write_counts(BOOK, AioSiteExporter(running, BOOK).export().documents)
    real = site_export._dollars

    def faulty(value, key=""):
        value = real(value, key)
        if isinstance(value, dict) and (value.get("entry") or {}).get("kind") == "unit":
            value["lesson"]["parts"][1]["blocks"][-1]["runnable"] = False
        return value

    monkeypatch.setattr(site_export, "_dollars", faulty)
    made = AioSiteExporter(running, BOOK).export()
    assert made.report["runnable"]["blocks"] == 3
    assert findings(running) == [
        ("FAIL: aio-ml: runnable_blocks: 2 in the export, 3 in aio_tools/runnable_counts/aio-ml.json; if the change "
        "is meant, run `py4kids-tools aio --book aio-ml runnable-counts --write`")]


def test_what_is_counted():
    def block(**more):
        return {"type": "code", "code": "x", "runnable": True, **more}

    entry = {"lesson": {"parts": [{"blocks": [
        block(), block(type="tryit"), block(runnable=False), block(code=" \n"), block(type="prose"),
        {"type": "code", "code": "x"}]}, {"blocks": [block()]}]},
        "items": [{"kind": "practice", "runnable": True, "cases": [{}, {}]}, {"kind": "practice", "runnable": False},
                  {"kind": "try-it", "runnable": True, "cases": [{}]}, {"kind": "try-it", "runnable": False}]}
    assert site_runnable.counted({"a": entry, "b": {"lesson": None, "items": []}}) == {
        "runnable_blocks": 4, "runnable_items": 2, "scored_items": 2, "cases": 3, "try_its": 2}


def test_the_sites_rule_is_the_one_counted_by():
    path = ROOT / "site/src/lib/checks.ts"
    if not path.is_file():
        pytest.skip("this repository has no site")
    text = path.read_text(encoding="utf-8")
    listed, = re.findall(r"RUNNABLE = new Set<Block\['type'\]>\(\[([^]]*)\]\)", text)
    assert set(re.findall(r"'([\w-]+)'", listed)) == site_runnable.RUNNABLE_TYPES
    assert ("block.runnable !== false && RUNNABLE.has(block.type) && (block.code ?? '').trim() !== '';") in text


def test_each_book_with_the_flag_has_its_record_and_no_other_file_is_there():
    books = yaml.safe_load((ROOT / "books.yaml").read_text(encoding="utf-8"))["books"]
    flagged = {f"{book['id']}.json" for book in books if book.get("runs_code")}
    assert {path.name for path in site_runnable.COUNTS.glob("*")} == flagged
    for name in flagged:
        record = json.loads((site_runnable.COUNTS / name).read_text(encoding="utf-8"))
        assert record.keys() == site_runnable.counted({}).keys() and record["runnable_blocks"] > 0
