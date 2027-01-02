"""The AI Olympiad books left this repository's CI (plan ci-003): what ci-local.sh still runs for
them, and that the check of their copy can stop it."""

import ast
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
     "tools/aio/tests/test_ci_scope.py tools/aio/tests/test_site_tryits.py "
     "tools/aio/tests/test_tryits.py tools/aio/tests/test_parity_audit.py "
     "tools/aio/tests/test_books.py tools/aio/tests/test_model.py "
     "tools/aio/tests/test_answerkey.py tools/aio/tests/test_publish.py"),
    "uv run --group aio pytest -q tests/test_aio_cases_fixture.py tests/test_runner_programs.py",
]
# What step 2 must run of tools/aio/tests, by itself and not read from the command above: the website's
# export, and the code that grades students and builds their bundles (plan sep-003). Nothing compares
# these tools with py4aio's.
AIO_TESTS = "tools/aio/tests"
NEEDED = ["test_site_export", "test_site_outputs", "test_case_program", "test_case_runs", "test_cases",
          "test_site_cases", "test_site_runnable", "test_ci_scope", "test_site_tryits", "test_tryits",
          "test_parity_audit"]
# A list by hand forgets. So each module that these import, directly or not, has its test file
# (`checks/answerkey.py`: test_answerkey.py) in step 2 as well, or a reason here.
USED_BY_THE_WEBSITE = ["site_export", "site_outputs", "site_cases", "site_runnable", "case_runs"]
EXCUSED = {
    "audit_curriculum": "parity_audit takes its small text and record helpers, which test_parity_audit "
                        "runs; its own test reads py4aio's gate and fails here",
    "checks.schedule": "only audit_curriculum's inventory calls it, and the website does not",
}
FIXTURE_TEST = "tests/test_aio_cases_fixture.py"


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


def run_by(step_2: str) -> set[str]:
    """The test files that the pytest commands under the aio group name."""
    return {name for command in re.findall(r"^uv run --group aio pytest -q (.*)$", step_2, re.MULTILINE)
            for name in command.split()}


def missing(step_2: str) -> list[str]:
    return [name for name in NEEDED if f"{AIO_TESTS}/{name}.py" not in run_by(step_2)]


def test_step_2_runs_the_tests_of_the_export_and_of_the_grading():
    assert missing(step(2)) == []
    assert [name for name in run_by(step(2)) if not (REPO / name).is_file()] == []


@pytest.mark.parametrize("name", NEEDED)
def test_a_file_taken_out_of_step_2_is_missed(name):
    file = f" {AIO_TESTS}/{name}.py"
    assert step(2).count(file) == 1
    assert missing(step(2).replace(file, "")) == [name]


def imports(module: str) -> set[str]:
    """The modules of tools/aio that one of them imports, also inside a function."""
    path = REPO / "tools/aio" / f"{module.replace('.', '/')}.py"
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, f"{path}: a relative import, which this reading does not follow"
            assert node.module != "importlib", f"{path}: an import by another name, which this reading does not follow"
            names |= {node.module, *(f"{node.module}.{alias.name}" for alias in node.names)}
        elif isinstance(node, ast.Call):
            called = getattr(node.func, "attr", getattr(node.func, "id", ""))
            assert called not in ("import_module", "__import__"), f"{path}: an import by name, which this reading does not follow"
    found = {name.removeprefix("tools.aio.") for name in names if name.startswith("tools.aio.")}
    return {name for name in found if (REPO / "tools/aio" / f"{name.replace('.', '/')}.py").is_file()}


def used() -> set[str]:
    found, left = set(), list(USED_BY_THE_WEBSITE)
    while left:
        if (module := left.pop()) not in found:
            found.add(module)
            left += imports(module)
    return found


def untested(step_2: str) -> set[str]:
    """The modules behind the website that have no test file in step 2."""
    return {module for module in used()
            if f"{AIO_TESTS}/test_{module.rsplit('.', 1)[-1]}.py" not in run_by(step_2)}


def test_the_exporter_and_the_browser_runs_start_from_the_named_modules():
    shared = [*(REPO / "tools/export").glob("*.py"), REPO / "scripts/browser-runs.sh"]
    named = {name for path in shared
             for name in re.findall(r"tools\.aio(?:\.| import )(\w+)", path.read_text(encoding="utf-8"))}
    assert named and named <= set(USED_BY_THE_WEBSITE)


def test_the_packages_of_the_ai_tools_import_nothing_by_themselves():
    """`imports` reads modules, not the `__init__.py` of their packages."""
    for path in (REPO / "tools/aio").rglob("__init__.py"):
        nodes = ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        assert not any(isinstance(node, ast.Import | ast.ImportFrom | ast.Call) for node in nodes), path


@pytest.mark.parametrize("line", ['importlib.import_module("tools.aio.x")', '__import__("tools.aio.x")',
                                  'import_module("tools.aio.x")', "from . import x",
                                  'from importlib import import_module as load; load("tools.aio.x")'])
def test_an_import_that_cannot_be_followed_is_refused(line, tmp_path, monkeypatch):
    (tmp_path / "tools/aio").mkdir(parents=True)
    (tmp_path / "tools/aio/new.py").write_text(f"def later():\n    {line}\n", encoding="utf-8")
    monkeypatch.setitem(globals(), "REPO", tmp_path)
    with pytest.raises(AssertionError, match="does not follow"):
        imports("new")


def test_every_module_behind_the_website_has_its_tests_in_step_2_or_an_excuse():
    assert {"tryits", "parity_audit", "cases", "case_program", "checks.answerkey"} <= used()
    assert untested(step(2)) == set(EXCUSED)  # no module without tests, and no excuse that is not needed


@pytest.mark.parametrize("module", ["tryits", "parity_audit", "checks.answerkey"])
def test_a_module_whose_tests_are_taken_out_is_missed(module):
    less = step(2).replace(f" {AIO_TESTS}/test_{module.rsplit('.', 1)[-1]}.py", "")
    assert untested(less) == {*EXCUSED, module}


def test_what_skips_in_py4aio_runs_here():
    """py4aio has no runner, so these tests run in no other gate."""
    skipping = {path.relative_to(REPO).as_posix() for path in (REPO / AIO_TESTS).glob("test_*.py")
                if "this repository has no runner (py4aio)" in path.read_text(encoding="utf-8")}
    assert {Path(name).stem for name in skipping} == {
        "test_case_runs", "test_site_cases", "test_site_runnable", "test_site_tryits"}
    assert skipping <= run_by(step(2))


def test_the_test_that_needs_the_aio_group_runs_with_it_and_not_in_the_plain_run():
    """Without the group it fails, unless an earlier command left the group's packages behind."""
    plain, = re.findall(r"^uv run pytest .*$", CODE, re.MULTILINE)
    assert plain == f"uv run pytest -q --ignore={FIXTURE_TEST}"
    assert FIXTURE_TEST in run_by(step(2))


def test_the_site_tests_run_in_step_2_and_the_site_check_in_step_4():
    assert all(command in step(2) for command in PERMITTED)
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
