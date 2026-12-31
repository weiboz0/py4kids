"""The AI Olympiad books left this repository's CI (plan ci-003): what ci-local.sh still runs for
them, and that the check of their copy can stop it."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts/ci-local.sh"
TEXT = SCRIPT.read_text(encoding="utf-8")
CODE = "\n".join(line for line in TEXT.splitlines() if not line.lstrip().startswith("#"))

# Every command of the gate that runs aio code. A plan that adds one names it here.
PERMITTED = [
    ("uv run --group aio pytest -q tools/aio/tests/test_site_export.py "
     "tools/aio/tests/test_site_outputs.py tools/aio/tests/test_site_runnable.py"),
    # Plan aio-005: which of those books' code runs on the website. The Python runner, its packages and
    # its harness are in this repository, so py4aio cannot run this.
    "bash scripts/browser-runs.sh --check",
]
# What that script runs of the aio tools.
BROWSER_RUNS = ('uv run --group aio python -m tools.aio.site_runnable jobs --book "$book" '
                '--out "$jobs"')


def step(number: int) -> str:
    after = CODE.split(f'step "{number}/7', 1)[1]
    return re.split(r'\nstep "\d/7', after)[0]


def test_only_the_permitted_aio_commands_are_left():
    rest = CODE
    for command in PERMITTED:
        assert rest.count(command) == 1, command
        rest = rest.replace(command, "")
    found = re.findall(r"tools\.aio\b(?!_)|tools/aio/|scripts/aio|py4kids-tools aio|--group aio", rest)
    assert found == []


def test_the_browser_run_uses_one_aio_command_and_is_scoped_in_step_6():
    script = (REPO / "scripts/browser-runs.sh").read_text(encoding="utf-8")
    code = "\n".join(line for line in script.splitlines() if not line.lstrip().startswith("#"))
    assert code.count(BROWSER_RUNS) == 1
    assert not re.search(r"tools\.aio\b|tools/aio/|scripts/aio|--group aio", code.replace(BROWSER_RUNS, ""))
    assert re.search(r'ci_scope --browser-runs .*\n.*\nif \[\[ "\$decision" == render:\* \]\]; then\n\s+'
                     + re.escape(PERMITTED[1]), step(6))


def test_the_site_tests_run_in_step_2_and_the_site_check_in_step_4():
    assert PERMITTED[0] in step(2)
    assert re.search(r'if is_aio "\$book"; then\s+if has_flag site "\$flags"; then\s+'
                     r'book_run "\$book" site-check\s+fi\s+continue', step(4))


@pytest.mark.parametrize("number", [2, 3, 5])
def test_an_aio_book_is_skipped_in_the_loops_of(number):
    assert 'is_aio "$book" && continue' in step(number)


def test_step_1_names_each_aio_book_from_the_registry_and_checks_its_copy():
    first = step(1)
    assert 'echo "NOTE: $mid: its content is verified in weiboz0/py4aio, not here (plan ci-003)"' in first
    assert "\nuv run python -m tools.aio_mirror\n" in first  # a line of its own, under no condition


@pytest.mark.parametrize("name", [
    "AIO_IDS", "AIO_ROUNDS", "AIO_ROOTS", "AIO_EXEC", "ROUND", "aio_tools", "aio_registry_records",
    "run_solution_notebook", "aio_edition_routes", "all_books", "registry_probe", "solution_probe",
    "repo_root=$(pwd",
])
def test_nothing_of_the_removed_parts_is_left(name):
    assert not re.search(rf"(?<![A-Za-z_]){re.escape(name)}", TEXT)


STAND_IN = """#!/usr/bin/env bash
# Answers step 1 as the real commands would, and fails the mirror check.
echo "$*" >> "$CALLS"
case "$*" in
  *tools.aio_mirror*) echo "FAIL: aio-mirror: planted" >&2; exit 7 ;;
  "run python -") cat | "$REAL_PYTHON" - ;;
  *) exit 0 ;;
esac
"""


@pytest.mark.parametrize("arguments", [[], ["--all-books"]], ids=["ordinary", "all books"])
def test_a_failing_mirror_check_ends_the_gate_before_step_2(tmp_path, arguments):
    stand_in = tmp_path / "bin/uv"
    stand_in.parent.mkdir()
    stand_in.write_text(STAND_IN, encoding="utf-8")
    stand_in.chmod(0o755)
    calls = tmp_path / "calls"
    environment = {**os.environ, "PATH": f"{stand_in.parent}:{os.environ['PATH']}",
                   "CALLS": str(calls), "REAL_PYTHON": sys.executable}
    done = subprocess.run(["bash", str(SCRIPT), *arguments], env=environment, capture_output=True,
                          text=True, timeout=60, check=False)
    assert done.returncode == 7, done.stdout + done.stderr
    assert "FAIL: aio-mirror: planted" in done.stderr
    assert "2/7" not in done.stdout
    assert calls.read_text().splitlines()[-1] == "run python -m tools.aio_mirror"
    books = yaml.safe_load((REPO / "books.yaml").read_text(encoding="utf-8"))["books"]
    for book in books:
        noted = f"NOTE: {book['id']}: its content is verified in weiboz0/py4aio" in done.stdout
        assert noted == (book.get("content_model") == "aio")


def test_an_unknown_option_is_refused():
    done = subprocess.run(["bash", str(SCRIPT), "--registry-probe"], capture_output=True, text=True,
                          timeout=60, check=False)
    assert done.returncode == 2 and "usage: scripts/ci-local.sh [--all-books]" in done.stderr
