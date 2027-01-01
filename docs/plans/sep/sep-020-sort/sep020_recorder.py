"""pytest plugin of plan sep-020: writes down what a run of tests really does.

compare_tests.py starts pytest with `-p sep020_recorder` and two variables:
`SEP020_OUT` (the JSON file to write) and `SEP020_MODE`:

- `outcomes`: the collected cases and how each one ended. Nothing else is touched, so the run is the
  one that the gate does.
- `collect`: also the parameter values of each case (a digest), for `--collect-only`.
- `record`: also, for each test function,
  - `reads`: the files of the tree that it opens and the folders that it lists (`<dir>/`), through
    an audit hook, so the way of opening does not matter;
  - `asserts` (for each case): how many asserts passed, counted in the test files, the registered
    helper modules and every file under tests/ that is loaded by path;
  - `lexicon`: the file that each lexicon came from which the test loaded or used;
  - `children`: the processes that it started. What they read is NOT seen;
  - `bindings`: a digest of each name that the test, its helpers and its fixtures take from their
    modules. A fixture or helper of the same name that does something else shows here.

`<import>` stands for what happens while the test file is imported and its cases are made.
The functions above `activate` have no side effects; compare_tests.py uses them too.
"""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import json
import os
import re
import sys
import types
from collections import Counter, defaultdict
from pathlib import Path, PurePath, PurePosixPath

IMPORT = "<import>"
SESSION = "<session>"
ADDRESS = re.compile(r"\b0x[0-9a-fA-F]{6,}\b")


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:16]


# --- statements ----------------------------------------------------------------------------------


class _OwnPath(ast.NodeTransformer):
    """`Path(__file__).resolve().parents[2]` and its relatives become the place that they name, so
    that a file may move to another folder and still say the same."""

    def __init__(self, rel: str):
        self.rel = PurePosixPath("/") / rel

    def _value(self, node) -> PurePosixPath | None:
        if isinstance(node, ast.Call):
            name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(
                node.func, "id", "")
            if (name in ("Path", "_Path") and len(node.args) == 1 and not node.keywords
                    and isinstance(node.args[0], ast.Name) and node.args[0].id == "__file__"):
                return self.rel
            if (isinstance(node.func, ast.Attribute) and name in ("resolve", "absolute")
                    and not node.args and not node.keywords):
                return self._value(node.func.value)
        if isinstance(node, ast.Attribute) and node.attr == "parent":
            inner = self._value(node.value)
            return inner.parent if inner is not None and inner != PurePosixPath("/") else None
        if (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute)
                and node.value.attr == "parents" and isinstance(node.slice, ast.Constant)
                and isinstance(node.slice.value, int)):
            inner = self._value(node.value.value)
            if inner is not None and 0 <= node.slice.value < len(inner.parents):
                return inner.parents[node.slice.value]
        return None

    def visit(self, node):
        place = self._value(node)
        if place is not None and place != self.rel:
            return ast.Constant(value=f"<tree>{place}")
        return super().generic_visit(node)


def dump(node: ast.AST, rel: str) -> str:
    """A statement without its position; paths made from the file's own place are resolved."""
    copy = ast.parse(ast.unparse(node)) if isinstance(node, ast.stmt) else node
    return ast.dump(_OwnPath(rel).visit(copy))


# --- values --------------------------------------------------------------------------------------


def canonical(value, tree: str, seen: tuple = ()) -> str:
    """A text for a value that is the same in two runs and in two trees."""
    if id(value) in seen or len(seen) > 12:
        return "<again>"
    deeper = (*seen, id(value))

    def inner(part):
        return canonical(part, tree, deeper)

    if isinstance(value, dict):
        if "cell_type" in value:  # nbformat gives each new cell a random id
            value = {k: v for k, v in value.items() if k != "id"}
        return "{" + ",".join(f"{inner(k)}:{inner(v)}" for k, v in value.items()) + "}"
    if isinstance(value, (set, frozenset)):
        return "set(" + ",".join(sorted(map(inner, value))) + ")"
    if type(value) in (list, tuple):
        return type(value).__name__ + "(" + ",".join(map(inner, value)) + ")"
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return type(value).__qualname__ + "(" + ",".join(
            f"{f.name}={inner(getattr(value, f.name, None))}"
            for f in dataclasses.fields(value)) + ")"
    if isinstance(value, PurePath):
        return f"Path({str(value).replace(tree, '<tree>')})"
    if isinstance(value, types.ModuleType):
        return f"module {value.__name__}"
    if isinstance(value, (types.FunctionType, types.BuiltinFunctionType, type)):
        return f"{value.__module__}.{value.__qualname__}"
    if type(value).__name__ == "ParameterSet":
        return f"param({inner(value.values)},{value.id!r})"
    try:
        text = repr(value)
    except Exception as error:  # an object that cannot show itself
        text = f"<{type(value).__name__}: repr raised {type(error).__name__}>"
    return ADDRESS.sub("0x", text.replace(tree, "<tree>"))


# --- the recorder --------------------------------------------------------------------------------

OFF = object()


class Recorder:
    def __init__(self, tree: str, mode: str, out: str):
        self.tree, self.mode, self.out = tree, mode, out
        self.where = SESSION
        self.case: str | None = None
        self.reads: dict[str, set[str]] = defaultdict(set)
        self.children: dict[str, Counter] = defaultdict(Counter)
        self.lexicon: dict[str, set[str]] = defaultdict(set)
        self.asserts: Counter = Counter()
        self.bindings: dict[str, dict[str, str]] = {}
        self.fixtures: dict[str, dict[str, str]] = {}
        self.cases: dict[str, str | None] = {}
        self.outcomes: dict[str, str] = {}
        self.reasons: dict[str, str] = {}
        self.collect_skips: dict[str, str] = {}
        self.collect_errors: dict[str, str] = {}
        self.config = None
        self.index_cache: dict[str, dict] = {}
        self.exitstatus: int | None = None

    # files

    def relative(self, path) -> str | None:
        """The path in the tree, or None for anything that is no source of the tree."""
        if isinstance(path, int) or path is None:
            return None
        text = os.fsdecode(path)
        prefix = sys.pycache_prefix
        if prefix and text.startswith(prefix + os.sep):
            head, _, tail = text[len(prefix):].rpartition(os.sep)
            text = f"{head}{os.sep}{tail.split('.', 1)[0]}.py"
        if not os.path.isabs(text):
            text = os.path.join(os.getcwd(), text)
        text = os.path.normpath(text)
        if not text.startswith(self.tree + os.sep):
            if text == self.tree:
                return ""
            if text.startswith(("/proc", "/dev/null", sys.prefix, sys.base_prefix)):
                return None
            text = os.path.realpath(text)  # a link in a temporary folder that leads back
            if not text.startswith(self.tree + os.sep):
                return None
        rel = text[len(self.tree) + 1:]
        if rel.split(os.sep, 1)[0] in (".venv", ".git", "build", ".pytest_cache", ".ruff_cache"):
            return None
        if "__pycache__" in rel:
            head, _, tail = rel.partition("__pycache__" + os.sep)
            rel = f"{head}{tail.split('.', 1)[0]}.py" if tail else head
        return rel

    def audit(self, event: str, args) -> None:
        if self.where is OFF:
            return
        try:
            if event == "open":
                path, mode, flags = args
                if isinstance(mode, str) and "r" not in mode:
                    return
                if mode is None and isinstance(flags, int) and flags & os.O_ACCMODE == os.O_WRONLY:
                    return
                rel = self.relative(path)
                if rel and rel not in self.reads[self.where] and os.path.isfile(
                        os.path.join(self.tree, rel)):
                    self.reads[self.where].add(rel)
            elif event in ("os.scandir", "os.listdir"):
                rel = self.relative(args[0] if args[0] is not None else ".")
                if rel:
                    self.reads[self.where].add(rel + "/")
            elif event == "subprocess.Popen":
                self.child(args[1])
            elif event in ("os.posix_spawn", "os.exec", "os.system", "os.fork", "os.forkpty"):
                self.children[self.where][event] += 1
        except (OSError, ValueError, TypeError):  # a path that is none: the call itself will say so
            return

    def child(self, argv) -> None:
        words = [argv] if isinstance(argv, (str, bytes)) else list(argv)
        words = [os.fsdecode(word) for word in words]
        self.children[self.where][os.path.basename(words[0].split()[0])] += 1
        for word in words[1:]:  # a file of the tree that is named to the child counts as read
            if os.sep in word and "\n" not in word:
                rel = self.relative(word)
                if rel and os.path.isfile(os.path.join(self.tree, rel)):
                    self.reads[self.where].add(rel)

    # asserts

    def passed(self) -> bool:
        """Called by pytest's rewritten code after each assert that held."""
        if self.where is not OFF:
            self.asserts[self.case or self.where] += 1
        return False  # so that pytest does not put the explanation together

    # names

    def index(self, path: str) -> dict:
        """Line of a function or class -> digest of its text; `None` -> the whole file."""
        if path not in self.index_cache:
            rel = os.path.relpath(path, self.tree)
            parsed = ast.parse(Path(path).read_text(encoding="utf-8"))
            table: dict = {None: digest("".join(
                dump(node, rel) for node in parsed.body if not is_text(node)))}
            for node in ast.walk(parsed):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    line = min([node.lineno, *(d.lineno for d in node.decorator_list)])
                    table[line, node.name] = digest(dump(node, rel))
                elif isinstance(node, ast.Lambda):
                    key = (node.lineno, "<lambda>")
                    table[key] = digest(table.get(key, "") + ast.dump(node))
            self.index_cache[path] = table
        return self.index_cache[path]

    def ours(self, path: str | None) -> bool:
        return bool(path) and path.startswith(self.tree + "/tests/")

    def closure(self, roots) -> dict[str, str]:
        """Each global name that the functions use, their helpers' names included -> digest."""
        found: dict[str, set[str]] = defaultdict(set)
        todo, done = list(roots), set()
        while todo:
            function = todo.pop()
            code = function.__code__
            if code in done or not self.ours(code.co_filename):
                continue
            done.add(code)
            names, codes = set(), [code]
            while codes:
                one = codes.pop()
                names.update(one.co_names)
                codes += [c for c in one.co_consts if isinstance(c, types.CodeType)]
            for name in sorted(names & set(function.__globals__)):
                if name.startswith("@"):  # pytest's own
                    continue
                value = function.__globals__[name]
                text, more = self.binding(value)
                found[name].add(text)
                todo += more
        return {name: digest("|".join(sorted(texts))) for name, texts in sorted(found.items())}

    def binding(self, value) -> tuple[str, list]:
        plain = plain_function(value)
        if plain is not None:
            code = plain.__code__
            if self.ours(code.co_filename):
                table = self.index(code.co_filename)
                return table.get((code.co_firstlineno, code.co_name), "?"), [plain]
            return f"{plain.__module__}.{plain.__qualname__}", []
        if isinstance(value, types.ModuleType) and self.ours(getattr(value, "__file__", None)):
            return f"module {self.index(value.__file__)[None]}", []
        if isinstance(value, type):
            path = getattr(sys.modules.get(value.__module__), "__file__", None)
            if self.ours(path):
                texts = [d for (key, d) in self.index(path).items()
                         if key and key[1] == value.__name__]
                methods = [m for m in map(plain_function, vars(value).values()) if m]
                return "class " + "|".join(texts), methods
        return canonical(value, self.tree), []


def is_text(node: ast.stmt) -> bool:
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(
        node.value.value, str)


def plain_function(value):
    """The function inside a fixture, a cache or another wrapper."""
    for _ in range(8):
        if isinstance(value, types.FunctionType) and not hasattr(value, "__wrapped__"):
            return value
        if hasattr(value, "_get_wrapped_function"):
            value = value._get_wrapped_function()
        elif isinstance(value, (staticmethod, classmethod)) or (
                callable(value) and not isinstance(value, type) and "__wrapped__" in getattr(
                    value, "__dict__", {})):
            value = value.__wrapped__
        else:
            return value if isinstance(value, types.FunctionType) else None
    return None


def function_id(nodeid: str) -> str:
    return nodeid.split("[", 1)[0]


REC: Recorder | None = None


def activate() -> None:
    """Runs when pytest loads the plugin, before any conftest or test file."""
    global REC
    out = os.environ.pop("SEP020_OUT", None)
    if out is None:
        return
    mode = os.environ.pop("SEP020_MODE", "outcomes")
    tree = os.path.realpath(os.getcwd())
    here = os.path.dirname(os.path.abspath(__file__))
    # The processes that tests start must not see any of this.
    left = [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p and p != here]
    os.environ.pop("PYTHONPATH", None)
    if left:
        os.environ["PYTHONPATH"] = os.pathsep.join(left)
    REC = Recorder(tree, mode, out)
    cache = os.environ.pop("SEP020_PYCACHE", None)
    if mode != "record":
        return
    import importlib.machinery
    import multiprocessing.process as processes

    import pytest
    from _pytest.assertion import rewrite

    # A cache of its own: compiled test files of a usual run hold no counting code.
    sys.pycache_prefix = cache
    helpers = [path.stem for folder in ("tests", "tests/books")
               for path in sorted(Path(tree, folder).glob("*.py"))
               if not path.name.startswith("test_") and path.name != "conftest.py"]
    pytest.register_assert_rewrite(*helpers)
    rewrite._check_if_assertion_pass_impl = REC.passed

    # Files that tests load by path go past pytest's import hook.
    usual = importlib.machinery.SourceFileLoader.source_to_code

    def source_to_code(self, data, path, *args, **kwargs):
        if REC.config is not None and REC.ours(os.fspath(path)) and isinstance(data, bytes):
            parsed = ast.parse(data)
            rewrite.rewrite_asserts(parsed, data, os.fspath(path), REC.config)
            return compile(parsed, path, "exec", dont_inherit=True)
        return usual(self, data, path, *args, **kwargs)

    importlib.machinery.SourceFileLoader.source_to_code = source_to_code

    start = processes.BaseProcess.start

    def started(self):
        REC.children[REC.where]["multiprocessing"] += 1
        return start(self)

    processes.BaseProcess.start = started
    sys.addaudithook(REC.audit)


def watch_lexicon() -> None:
    """Each lexicon remembers the file that it came from; using one writes that down."""
    from tools.variants import spec

    key = "_sep020_origin"
    fields = {"keywords", "symbols", "units", "spans", "for_unit"}
    usual_get, usual_load, usual_unit = (
        spec.Lexicon.__getattribute__, spec.load_lexicon, spec.Lexicon.for_unit)

    def note(origin: str) -> None:
        if REC.where is not OFF:
            REC.lexicon[REC.where].add(origin)

    def get(self, name):
        if name in fields:
            note(self.__dict__.get(key, "<made in code>"))
        return usual_get(self, name)

    def load_lexicon(package, units):
        made, findings = usual_load(package, units)
        rel = REC.relative(Path(package) / spec.LEXICON_FILE)
        origin = rel or "<temporary folder>"
        note(origin)
        if made is not None:
            for one in (made, *made.__dict__["units"].values()):
                object.__setattr__(one, key, origin)
        return made, findings

    def for_unit(self, unit):
        made = usual_unit(self, unit)
        if key in self.__dict__:
            object.__setattr__(made, key, self.__dict__[key])
        return made

    spec.Lexicon.__getattribute__ = get
    spec.Lexicon.for_unit = for_unit
    spec.load_lexicon = load_lexicon


activate()

if REC is not None:
    import pytest

    def pytest_configure(config):
        REC.config = config

    def pytest_sessionstart(session):
        import tools.books

        if not tools.books.__file__.startswith(REC.tree + os.sep):
            pytest.exit(f"tools comes from {tools.books.__file__}, not from {REC.tree}", 3)
        if REC.mode == "record":
            watch_lexicon()

    @pytest.hookimpl(wrapper=True)
    def pytest_make_collect_report(collector):
        before = REC.where
        if isinstance(collector, pytest.Module):
            REC.where = IMPORT
        try:
            report = yield
        finally:
            REC.where = before
        if report.skipped:
            REC.collect_skips[collector.nodeid] = str(report.longrepr)[-300:]
        elif report.failed:
            REC.collect_errors[collector.nodeid] = str(report.longrepr)[-600:]
        return report

    def pytest_collection_finish(session):
        before, REC.where = REC.where, OFF
        for item in session.items:
            callspec = getattr(item, "callspec", None)
            REC.cases[item.nodeid] = None if REC.mode == "outcomes" or callspec is None else digest(
                canonical(dict(sorted(callspec.params.items())), REC.tree))
            name = function_id(item.nodeid)
            if REC.mode == "record" and name not in REC.bindings:
                fixtures = {}
                for fixture, defs in item._fixtureinfo.name2fixturedefs.items():
                    plain = plain_function(defs[-1].func)
                    if plain is not None and REC.ours(plain.__code__.co_filename):
                        fixtures[fixture] = plain
                REC.bindings[name] = REC.closure([item.function, *fixtures.values()])
                REC.fixtures[name] = {fixture: REC.binding(plain)[0]
                                      for fixture, plain in sorted(fixtures.items())}
        REC.where = before

    @pytest.hookimpl(wrapper=True, tryfirst=True)
    def pytest_runtest_protocol(item):
        before = REC.where
        REC.where, REC.case = function_id(item.nodeid), item.nodeid
        try:
            return (yield)
        finally:
            REC.where, REC.case = before, None

    def pytest_runtest_logreport(report):
        ident = report.nodeid
        if report.failed:
            REC.outcomes[ident] = "failed" if report.when == "call" else "error"
            REC.reasons.setdefault(ident, str(report.longrepr)[-400:])
        elif report.skipped:
            if REC.outcomes.get(ident) not in ("failed", "error"):
                REC.outcomes[ident] = "xfailed" if hasattr(report, "wasxfail") else "skipped"
                REC.reasons[ident] = str(report.longrepr)[-300:]
        elif report.when == "call":
            REC.outcomes.setdefault(ident, "passed")

    def pytest_sessionfinish(session, exitstatus):
        REC.exitstatus = int(exitstatus)

    def pytest_unconfigure(config):
        REC.where = OFF
        data = {
            "exitstatus": REC.exitstatus, "cases": REC.cases, "outcomes": REC.outcomes,
            "reasons": REC.reasons, "collect_skips": REC.collect_skips,
            "collect_errors": REC.collect_errors,
        }
        if REC.mode == "record":
            data |= {
                "reads": {k: sorted(v) for k, v in REC.reads.items() if v},
                "lexicon": {k: sorted(v) for k, v in REC.lexicon.items()},
                "children": {k: dict(v) for k, v in REC.children.items()},
                "asserts": dict(REC.asserts), "bindings": REC.bindings, "fixtures": REC.fixtures,
            }
        text = json.dumps(data, ensure_ascii=True, indent=0, sort_keys=True)
        part = Path(REC.out + ".part")
        part.write_text(text, encoding="utf-8")
        part.replace(REC.out)
