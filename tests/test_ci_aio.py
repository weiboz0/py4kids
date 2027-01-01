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
CODE = re.sub(r" \\\n\s+", " ", CODE)  # a command over several lines is one

# Every command of the gate that runs aio code. A plan that adds one names it here.
PERMITTED = [
    ("uv run --group aio pytest -q tools/aio/tests/test_site_export.py "
     "tools/aio/tests/test_site_outputs.py tools/aio/tests/test_case_program.py "
     "tools/aio/tests/test_case_runs.py tools/aio/tests/test_cases.py "
     "tools/aio/tests/test_site_cases.py tools/aio/tests/test_site_runnable.py "
     "tools/aio/tests/test_ci_scope.py"),
]
# What step 2 must run of tools/aio/tests, by itself and not read from the command above: the website's
# export, and the code that grades students and builds their bundles (plan sep-003). py4aio's gate
# tests its own copy of these, and nothing compares the two copies.
NEEDED = ["test_site_export", "test_site_outputs", "test_case_program", "test_case_runs", "test_cases",
          "test_site_cases", "test_site_runnable", "test_ci_scope"]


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


def missing(step_2: str) -> list[str]:
    """The needed test files that no pytest command under the aio group names."""
    run = {name for command in re.findall(r"^uv run --group aio pytest -q (.*)$", step_2, re.MULTILINE)
           for name in command.split()}
    return [name for name in NEEDED if f"tools/aio/tests/{name}.py" not in run]


def test_step_2_runs_the_tests_of_the_export_and_of_the_grading():
    assert missing(step(2)) == []
    assert [name for name in NEEDED if not (REPO / f"tools/aio/tests/{name}.py").is_file()] == []


@pytest.mark.parametrize("name", NEEDED)
def test_a_file_taken_out_of_step_2_is_missed(name):
    file = f" tools/aio/tests/{name}.py"
    assert step(2).count(file) == 1
    assert missing(step(2).replace(file, "")) == [name]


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
