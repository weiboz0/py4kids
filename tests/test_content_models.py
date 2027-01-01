"""The exporter of a content model is found through the registry (plan sep-004, phase A): which code a row
may name, what an exporter must return, and that each of its failures is one for `site-check` too."""

import ast
import json
import re
import sys
import types
from pathlib import Path

import pytest
import yaml
from test_site_bundle import demo_book, git

from tools.books import ContentModelError, model_code, model_package
from tools.cli import main
from tools.export import answers, bundle, check
from tools.export.bundle import REPORT_KEYS, Assembly, BookExport, ExportError, export_book
from tools.export.timing import TimingCache

REPO = Path(__file__).resolve().parents[1]
PACKAGE = "models_of_a_test"
CODE = '''
from tools.export.bundle import ExportError

made = None
class OwnError(ExportError):
    """As `AioExportError`: no `__init__`."""
def export(root, book):
    return made(root, book)
def main(argv):
    return argv
'''


def registry(root: Path, exporter: str = f"{PACKAGE}.site:export", cli: str = f"{PACKAGE}.site:main") -> None:
    path = root / "books.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else {"books_version": 2, "books": []}
    data["content_models"] = {"aio": {"exporter": exporter, "cli": cli}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data), encoding="utf-8")


def package(folder: Path, code: str = CODE) -> None:
    (folder / PACKAGE).mkdir(parents=True)
    (folder / PACKAGE / "__init__.py").write_text("")
    (folder / PACKAGE / "site.py").write_text(code)


@pytest.fixture(autouse=True)
def forgotten():
    """Each test imports its package anew."""
    yield
    for name in [name for name in sys.modules if name.split(".")[0] == PACKAGE]:
        del sys.modules[name]


# --- which code is run -----------------------------------------------------------------------------


def test_the_repositorys_own_row():
    assert model_package(REPO, "aio") == "aio_tools"
    assert model_code(REPO, "aio", "cli").__module__ == "aio_tools.cli"


def test_a_fixture_repository_takes_the_code_from_here_or_from_itself(tmp_path, monkeypatch):
    registry(tmp_path, cli="aio_tools.cli:main")
    assert model_code(tmp_path, "aio", "cli").__module__ == "aio_tools.cli"
    package(tmp_path)
    monkeypatch.syspath_prepend(tmp_path)
    assert model_code(tmp_path, "aio", "exporter").__code__.co_filename == str(tmp_path / PACKAGE / "site.py")


@pytest.mark.parametrize(("name", "said"), [
    ("gone_of_a_test.site:export", "no package gone_of_a_test is found"),
    (f"{PACKAGE}.gone:export", f"no module {PACKAGE}.gone is found"),
    (f"{PACKAGE}.site.gone:export", f"no module {PACKAGE}.site.gone is found"),
    (f"{PACKAGE}.site:gone", f"{PACKAGE}.site has no function gone"),
    (f"{PACKAGE}.site:made", f"{PACKAGE}.site has no function made"),
])
def test_a_row_that_names_nothing(tmp_path, monkeypatch, name, said):
    package(tmp_path)
    monkeypatch.syspath_prepend(tmp_path)
    registry(tmp_path, exporter=name)
    with pytest.raises(ContentModelError) as raised:
        model_code(tmp_path, "aio", "exporter")
    assert str(raised.value) == f"FAIL: books.yaml: content_models: aio: exporter: {name}: {said}"


def test_a_package_that_the_module_lacks_is_not_taken_for_the_module(tmp_path, monkeypatch):
    package(tmp_path, "import gone_of_a_test\n")
    monkeypatch.syspath_prepend(tmp_path)
    registry(tmp_path)
    with pytest.raises(ModuleNotFoundError, match="gone_of_a_test"):
        model_code(tmp_path, "aio", "exporter")


def test_an_installed_package_is_refused_with_both_paths(tmp_path, monkeypatch):
    """Also one below the repository, as in its `.venv/`."""
    installed = tmp_path / "repo/.venv/site-packages"
    package(installed, "raise SystemExit('it was run')\n")
    monkeypatch.syspath_prepend(installed)
    registry(tmp_path / "repo")
    with pytest.raises(ContentModelError) as raised:
        model_code(tmp_path / "repo", "aio", "exporter")
    assert str(raised.value).endswith(
        f"the package comes from {installed / PACKAGE / '__init__.py'}, and may come only from {tmp_path / 'repo' / PACKAGE} "
        f"or {REPO / PACKAGE}")


def test_a_second_root_does_not_get_the_first_ones_code(tmp_path, monkeypatch):
    for name in ("one", "two"):
        package(tmp_path / name)
        registry(tmp_path / name)
    monkeypatch.syspath_prepend(tmp_path / "one")
    assert callable(model_code(tmp_path / "one", "aio", "exporter"))
    monkeypatch.syspath_prepend(tmp_path / "two")
    with pytest.raises(ContentModelError, match=f"comes from {re.escape(str(tmp_path / 'one'))}"):
        model_code(tmp_path / "two", "aio", "exporter")


@pytest.mark.parametrize("how", ["loaded before", "loaded, without a file", "a link", "it replaces itself"])
def test_a_module_from_outside_its_package_is_refused_with_both_paths(tmp_path, monkeypatch, how):
    """The package is the right one, and the module in it is not. One that is not loaded yet is not run."""
    outside = tmp_path / "outside/site.py"
    outside.parent.mkdir()
    outside.write_text("raise SystemExit('it was run')\n")
    package(tmp_path / "repo")
    registry(tmp_path / "repo")
    monkeypatch.syspath_prepend(tmp_path / "repo")
    inside = tmp_path / "repo" / PACKAGE
    fake = types.ModuleType(f"{PACKAGE}.site")
    fake.export = lambda *_args: "the wrong code"
    said = f"the module {PACKAGE}.site comes from {outside}, and may come only from {inside}"
    if how == "a link":
        (inside / "site.py").unlink()
        (inside / "site.py").symlink_to(outside)
    elif how == "it replaces itself":
        (inside / "site.py").write_text(
            f"import sys, types\nnew = types.ModuleType(__name__)\nnew.__file__ = {str(outside)!r}\n"
            "new.export = print\nsys.modules[__name__] = new\n")
    else:
        monkeypatch.setitem(sys.modules, f"{PACKAGE}.site", fake)
        if how == "loaded before":
            fake.__file__ = str(outside)
        else:
            said = f"no module {PACKAGE}.site is found"
    with pytest.raises(ContentModelError) as raised:
        model_code(tmp_path / "repo", "aio", "exporter")
    assert str(raised.value) == f"FAIL: books.yaml: content_models: aio: exporter: {PACKAGE}.site:export: {said}"


def test_no_shared_tool_imports_the_ai_tools():
    """The shared code becomes a repository without books, where the package is not there."""
    found = []
    for path in sorted((REPO / "tools").rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            elif isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", "")) in (
                    "import_module", "__import__", "find_spec", "run_module"):
                names = [str(getattr(arg, "value", "")) for arg in node.args]
            found += [f"{path.relative_to(REPO)}:{node.lineno}" for name in names if name.split(".")[0] == "aio_tools"]
    assert found == []


# --- what an exporter returns ------------------------------------------------------------------------


class Guard:
    def check(self, contents):
        pass


def whole(root: Path, book: str) -> Assembly:
    """A valid export by the Python path, with a guard."""
    made = bundle.assemble_book(root, book, "unreleased", TimingCache(root, book), {})
    made.guard = Guard()
    return made


@pytest.fixture
def packaged(tmp_path, monkeypatch):
    """The demo book as one of the model `aio`, in a commit, with a package that exports it by `made`."""
    answers.clear_caches()
    root = demo_book.build_site_root(tmp_path / "root")
    data = yaml.safe_load((root / "books.yaml").read_text())
    data["books"][0] |= {"content_model": "aio", "aio_round": 1}
    (root / "books.yaml").write_text(yaml.safe_dump(data))
    registry(root)
    package(root)
    monkeypatch.syspath_prepend(root)
    (root / ".gitignore").write_text("build/\n__pycache__/\n")
    for name in ("tools/x.py", "runner/py/case_norm.py", "runner/packages.json", "runner/package.json", "uv.lock"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "fixture")

    def use(made):
        module = sys.modules.get(f"{PACKAGE}.site") or __import__(f"{PACKAGE}.site").site
        monkeypatch.setattr(module, "made", made)
        return root, module

    return use


def refused(root: Path, capsys) -> list[str]:
    """What `site-check` prints, with exit 1 and nothing stored."""
    assert main(["--root", str(root), "--book", "demo", "site-check"]) == 1
    assert not (root / "build/site-check/demo/findings.json").exists()
    said = capsys.readouterr().out.splitlines()
    assert "site-check: PASS" not in said
    return said


def test_a_whole_export_passes_and_is_stored(packaged, capsys):
    root, _module = packaged(whole)
    assert check.cache_key(root, "demo").count(f";{PACKAGE}=") == 1
    main(["--root", str(root), "--book", "demo", "site-check"])
    stored = json.loads((root / "build/site-check/demo/findings.json").read_text())["findings"]
    assert stored == [line for line in capsys.readouterr().out.splitlines() if line != "site-check: PASS"]


@pytest.mark.parametrize("name", [*BookExport.__annotations__, "guard.check"])
def test_an_export_without_one_of_its_fields(packaged, capsys, name):
    def made(root, book):
        export = whole(root, book)
        if name == "guard.check":
            export.guard = object()
        else:
            delattr(export, name)
        return export

    root, _module = packaged(made)
    assert refused(root, capsys) == [f"FAIL: demo: its exporter returns no {name}"]


@pytest.mark.parametrize("key", REPORT_KEYS)
def test_an_export_without_one_of_the_reports_keys(packaged, capsys, key):
    def made(root, book):
        export = whole(root, book)
        del export.report[key]
        return export

    root, _module = packaged(made)
    assert refused(root, capsys) == [f"FAIL: demo: its exporter returns no report['{key}']"]


def test_the_reports_keys_are_the_ones_that_site_check_reads():
    nodes = list(ast.walk(ast.parse(Path(check.__file__).read_text(encoding="utf-8"))))
    read = {node.slice.value for node in nodes if isinstance(node, ast.Subscript)
            and isinstance(node.value, ast.Name) and node.value.id == "report"}
    assert read == set(REPORT_KEYS)
    assert not any(isinstance(node, ast.Attribute) and node.attr == "get" and isinstance(node.value, ast.Name)
                   and node.value.id == "report" for node in nodes)


@pytest.mark.parametrize("own", [True, False], ids=["a subclass", "ExportError"])
@pytest.mark.parametrize("where", ["assembling", "the guard"])
def test_a_failure_of_the_exporter_is_told_in_whole_lines(packaged, capsys, where, own):
    lines = ["FAIL: demo: one thing is wrong", "FAIL: demo: and another"]

    def fail(*_args):
        raise (module.OwnError if own else ExportError)(lines)

    def made(root, book):
        export = whole(root, book)
        export.guard.check = fail
        return export

    root, module = packaged(fail if where == "assembling" else made)
    assert refused(root, capsys) == lines


@pytest.mark.parametrize(("error", "lines"), [
    (ExportError([]), ["FAIL: demo: export: ExportError without a message"]),
    (ExportError(["it is wrong", "", "so is this"]), ["FAIL: demo: export: it is wrong", "FAIL: demo: export: so is this"]),
    (ExportError(["WARN: first", "FAIL: demo: then"]), ["WARN: first", "FAIL: demo: then"]),
    (ValueError(""), ["FAIL: demo: export: ValueError without a message"]),
    (ValueError("it is wrong"), ["FAIL: demo: export: it is wrong"]),
], ids=["no lines", "lines without the word", "one line with it", "no text", "a text"])
def test_a_failure_that_does_not_say_so_is_one_all_the_same(packaged, capsys, error, lines):
    def fail(*_args):
        raise error

    root, _module = packaged(fail)
    assert refused(root, capsys) == lines
    assert main(["--root", str(root), "--book", "demo", "export", "--out", str(root / "build/out")]) == 1
    assert capsys.readouterr().out.splitlines() == lines


@pytest.mark.parametrize("report", [None, ["tag_findings"], "text"])
def test_a_report_that_is_no_mapping(packaged, capsys, report):
    def made(root, book):
        export = whole(root, book)
        export.report = report
        return export

    root, _module = packaged(made)
    assert refused(root, capsys) == ["FAIL: demo: its exporter returns a report that is no mapping"]


def test_the_ai_books_error_keeps_its_lines():
    """An `__init__` of its own, that joins them first, would leave single letters."""
    from aio_tools.site_export import AioExportError

    lines = ["FAIL: one", "FAIL: two"]
    assert issubclass(AioExportError, ExportError) and AioExportError(lines).findings == lines


def test_a_book_without_its_row_is_no_python_book(packaged, capsys):
    root, _module = packaged(whole)
    data = yaml.safe_load((root / "books.yaml").read_text())
    del data["content_models"]
    (root / "books.yaml").write_text(yaml.safe_dump(data))
    said = f"FAIL: {root / 'books.yaml'}: content_models has no row for aio"
    assert refused(root, capsys) == [said]
    with pytest.raises(ContentModelError, match="no row for aio"):
        export_book(root, "demo", root / "build/out")
    assert main(["--root", str(root), "--book", "demo", "export", "--out", str(root / "build/out")]) == 1
    assert capsys.readouterr().out == f"{said}\n" and not (root / "build/out").exists()
