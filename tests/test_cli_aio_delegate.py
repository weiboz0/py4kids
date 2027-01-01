"""`py4kids-tools aio …` delegates to the ported usaaio CLI (plan aio-001 Phase D), which the
registry of the folder it runs in names (plan sep-004)."""

import os
import subprocess
import sys
import types
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
ROW = 'content_models:\n  aio: {exporter: "aio_tools.site_export:export_aio", cli: "aio_tools.cli:main"}\n'
BOOKS = "books:\n- {id: aio-ml, number: 4, root: aio-ml, depends_on: [], content_model: aio, aio_round: 1}\n"


@pytest.fixture(autouse=True)
def in_the_repository(monkeypatch):
    monkeypatch.chdir(REPO)


def test_importing_tools_cli_does_not_load_the_aio_package():
    probe = "import sys, tools.cli; print(any(m.startswith('aio_tools') for m in sys.modules))"
    result = subprocess.run(
        [sys.executable, "-c", probe], cwd=REPO, capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == "False"


def test_aio_prefix_is_intercepted_before_argparse_and_passes_exit_codes(monkeypatch):
    from tools import cli

    calls = []
    fake = types.ModuleType("aio_tools.cli")
    fake.__file__ = str(REPO / "aio_tools/cli.py")  # the registry's code must lie there

    def fake_main(argv):
        calls.append(argv)
        return 3

    fake.main = fake_main
    monkeypatch.setitem(sys.modules, "aio_tools.cli", fake)

    # No --book, which the py4kids parser would require: the delegate runs first.
    assert cli.main(["aio", "--book", "aio-x", "overlap-scan"]) == 3
    assert calls == [["--book", "aio-x", "overlap-scan"]]


def test_aio_delegate_reads_sys_argv_when_argv_is_none(monkeypatch):
    from tools import cli

    calls = []
    fake = types.ModuleType("aio_tools.cli")
    fake.__file__ = str(REPO / "aio_tools/cli.py")  # the registry's code must lie there
    fake.main = lambda argv: calls.append(argv) or 0
    monkeypatch.setitem(sys.modules, "aio_tools.cli", fake)
    monkeypatch.setattr(sys, "argv", ["py4kids-tools", "aio", "--all", "prereq-check"])

    assert cli.main() == 0
    assert calls == [["--all", "prereq-check"]]


def test_non_aio_arguments_still_use_the_py4kids_parser():
    from tools import cli

    assert cli.main(["--book"]) == 2


@pytest.mark.parametrize(("registry", "said"), [
    (None, "no book registry here"),
    (f"books_version: 2\n{BOOKS}", "content_models has no row for aio"),
    (f"books_version: 2\n{ROW.replace('aio:', 'third:')}{BOOKS}", "no row is allowed for 'third'"),
    (f"books_version: 2\n{ROW.replace('cli:main', 'cli:gone')}{BOOKS}", "aio_tools.cli has no function gone"),
])
def test_without_a_good_row_it_says_so_and_exits_2(tmp_path, monkeypatch, capsys, registry, said):
    from tools import cli

    if registry is not None:
        (tmp_path / "books.yaml").write_text(registry, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert cli.main(["aio", "--book", "aio-ml", "scope-check"]) == 2
    told = capsys.readouterr()
    assert told.out == "" and told.err.startswith("FAIL: ") and said in told.err


def test_the_row_is_of_the_folder_and_root_goes_on(tmp_path):
    """`--root` names the books, as before: here one without a row, and with no book in its folder."""
    (tmp_path / "books.yaml").write_text(f"books_version: 2\n{BOOKS}", encoding="utf-8")
    (tmp_path / "aio-ml").mkdir()
    command = [sys.executable, "-m", "tools.cli", "aio", "--root", str(tmp_path), "--book", "aio-ml", "scope-check"]

    def run(folder: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(command, cwd=folder, capture_output=True, text=True, check=False,
                              env={**os.environ, "PYTHONPATH": str(REPO)})

    done = run(REPO)
    assert done.returncode == 1 and "ERROR aio-ml: aio-ml: missing required tracked file syllabus.md" in done.stderr
    assert run(tmp_path).returncode == 2
