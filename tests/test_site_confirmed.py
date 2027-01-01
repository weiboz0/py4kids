"""A checked solution that reads a file which the statement does not ask the student to write (plan 102
Phase E): the detector, on the findings of a real sandbox run. The tests over the real books are in
`tests/books/test_site_confirmed_books.py`."""

from __future__ import annotations

from tools.export import answers


def missing_file_findings(runs) -> list[str]:
    """`runs`: (key, RunResult) pairs; a FileNotFoundError or NameError in any run is a finding
    (a name only an earlier item defines, like checkpoint-04 Question 5's `loaded`)."""
    return [f"{key}: {result.stderr.strip().splitlines()[-1]}" for key, result in runs
            if result.status != "ok"
            and ("FileNotFoundError" in result.stderr or "NameError" in result.stderr)]


def test_missing_file_finding_from_a_real_sandbox_run(tmp_path):
    entry = tmp_path / "unit-00-scratch"
    entry.mkdir()
    (entry / "finale.txt").write_text("untracked scratch\n", encoding="utf-8")  # not git-tracked
    result = answers._run_once(entry, "print(open('finale.txt').read())\n", 20)
    assert result.status == "error"
    [finding] = missing_file_findings([("demo/key", result)])
    assert finding.startswith("demo/key: FileNotFoundError")
    undefined = answers._run_once(entry, "print(loaded)\n", 20)
    [name_finding] = missing_file_findings([("demo/name", undefined)])
    assert "NameError" in name_finding
    ok = answers._run_once(entry, "print('fine')\n", 20)
    assert missing_file_findings([("demo/ok", ok)]) == []
