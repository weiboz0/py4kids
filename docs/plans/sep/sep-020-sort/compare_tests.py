"""Plan sep-020, "No test lost": compares the Python tests of two trees.

    compare_tests.py record   TREE --out DIR [--name N] [--only tests/test_x.py ...]
    compare_tests.py run      TREE --out DIR [--name N] --way full|ci|books|release
    compare_tests.py cases      OLD NEW --out DIR [--map map.yaml]    check 1
    compare_tests.py statements OLD NEW --out DIR [--map map.yaml]    check 2
    compare_tests.py reads      OLD NEW --out DIR [--map map.yaml]    check 3 (needs `record`)
    compare_tests.py outcomes   OLD NEW --out DIR [--map map.yaml]    check 4 (needs `run`)
    compare_tests.py nobooks    OLD NEW --out DIR [--map map.yaml]    check 5 (runs a copy)
    compare_tests.py missing    OLD NEW --out DIR [--map map.yaml]    check 6 (needs `record` and
                                                                      `run --way books`; runs a copy)

Exit status 1 and a line `FAIL: <code>: <subject>: <text>` for each finding; `READ:` lines are for a
person and do not fail. README.md says what each check proves.

The map
-------
Only what the two trees do not show themselves has to stand in it. Paths are from the root of the
tree, a test is `tests/test_x.py::test_name` without its case. A key that no check uses, a target
that does not exist and a missing reason are findings. Every section may be left out.

    files:                     # an old file under tests/ whose content goes elsewhere -> all homes
      tests/test_x.py: [tests/test_x.py, tests/books/test_x_books.py]
    new_files:                 # new files that come from no old one: path -> reason
      tests/books/conftest.py: says where the shared helpers are
    tests:                     # needed for: renamed, twice, split. Allowed for: moved.
      - old: tests/test_x.py::test_a      # moved = same name, found in one home of its file
        new: [tests/test_x.py::test_a, tests/books/test_x_books.py::test_a_books]
        kind: twice            # moved | renamed | twice (every case in each) | split (together)
        reason: ...            # not needed for moved
        cases:                 # only where the case ids change: every old one -> full new ids
          "[acsl]": ["tests/books/test_x_books.py::test_a_books[acsl]"]    # "" = has no case id
    new_tests:                 # tests that come from no old one: test -> reason
      tests/test_books.py::test_order: the registry's order
    statements:                # top-level statements that differ; `old` or `new` may be null
      - old: tests/test_x.py::circuit     # function, class, `A, B` of an assignment, or the
        new: tests/test_x.py::circuit     # statement's own text as the finding prints it
        reason: gets the lexicon as an argument
    copies:                    # helpers that stand in more files than before: `file::name` -> reason
    values:                    # same statement, other value: constant or test (its parameters)
      tests/test_x.py::NAMES: reason
    data:                      # files under tests/ that are no Python and that changed -> reason
    other_files:               # changed files outside tests/ and docs/ -> reason
    replaced:                  # replaced inputs, the one exception of check 3
      - tests: [tests/test_x.py::test_a, "tests/test_x.py::<import>"]      # OLD ids
        old: acsl/variants/lexicon.yaml   # one path, or a list; a listed folder ends in `/`
        new: tests/fixtures/variants/lexicon.yaml    # a file, or file::CONSTANT (or ::function)
        proof: same-bytes      # same-bytes | part-of (the file's text stands in the old file)
                               # | literals (each text in the constant stands in the old file)
                               # | by-hand (a person has to read it; needs the reason)
        reason: ...            # always for by-hand and for <import>
    stays_real:                # the list for sep-021, NEW ids
      - test: tests/test_x.py::test_c
        needs: a demo registry
        from: [table, no-books, other-registry]      # where it shows; a run named here has to fail
    passes_without:            # check 6: {book: {NEW id: reason}}
      acsl: {"tests/books/test_x_books.py::test_d": reads the committed baseline only}
"""

from __future__ import annotations

import argparse
import ast
import difflib
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from sep020_recorder import IMPORT, dump, function_id, is_text

BOOKS = ("python-projects", "python-concepts", "usaco-bronze", "acsl")
AIO = ("aio-ml", "aio-dl")
LEXICON = "acsl/variants/lexicon.yaml"
GO_ON = "--continue-on-collection-errors"  # else one broken file would stop all the others
# How pytest.importorskip speaks of the packages that only the aio group installs.
NO_PACKAGE = re.compile(r"could not import '(numpy|sklearn|pandas|torch|scipy)")
WAYS = ("full", "ci", "books", "release")
OTHER_REGISTRY = """\
# Written by compare_tests.py: three books with other ids, and no folder for any of them.
books:
- id: demo-projects
  number: 1
  root: demo-projects
  title: Demo Projects
  subtitle: A small book
  depends_on: []
  publication: true
  site: true
- id: demo-contest
  number: 2
  root: demo-contest
  title: Demo Contest
  subtitle: A small contest book
  depends_on:
  - demo-projects
  judge: true
- id: demo-aio
  number: 3
  root: demo-aio
  title: Demo AIO
  subtitle: A small olympiad book
  depends_on: []
  content_model: aio
  aio_round: 1
"""


class Stop(SystemExit):
    def __init__(self, text: str):
        super().__init__(f"compare_tests: {text}")


# --- findings ------------------------------------------------------------------------------------


@dataclass
class Report:
    fails: list[tuple[str, str, str]] = field(default_factory=list)
    reads: list[str] = field(default_factory=list)
    facts: list[str] = field(default_factory=list)

    def fail(self, code: str, subject: str, text: str) -> None:
        self.fails.append((code, subject, text))

    def read(self, text: str) -> None:
        self.reads.append(text)

    def fact(self, text: str) -> None:
        self.facts.append(text)


def few(values, limit: int = 6) -> str:
    values = sorted(map(str, values))
    more = f" and {len(values) - limit} more" if len(values) > limit else ""
    return ", ".join(values[:limit]) + more


# --- trees ---------------------------------------------------------------------------------------


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True,
                          text=True).stdout


@dataclass
class Statement:
    key: str
    node: ast.stmt
    text: str  # without its position, own paths resolved

    @property
    def is_def(self) -> bool:
        return isinstance(self.node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))

    @property
    def is_test(self) -> bool:
        return isinstance(self.node, ast.FunctionDef) and self.node.name.startswith("test_")

    def named(self, name: str, rel: str) -> str:
        """The same text under another function name."""
        other = ast.parse(ast.unparse(self.node)).body[0]
        other.name = name
        return dump(other, rel)


def statement_key(node: ast.stmt) -> str:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return node.name
    if isinstance(node, ast.Assign) and all(
            isinstance(n, ast.Name) for t in node.targets
            for n in (t.elts if isinstance(t, ast.Tuple) else [t])):
        return ", ".join(n.id for t in node.targets
                         for n in (t.elts if isinstance(t, ast.Tuple) else [t]))
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return node.target.id
    return " ".join(ast.unparse(node).split())[:90]


class Tree:
    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        if not (self.root / "tests").is_dir():
            raise Stop(f"{root} has no tests/")

    @cached_property
    def files(self) -> dict[str, str]:
        """Every tracked or new file -> its digest."""
        names = git(self.root, "ls-files", "-co", "--exclude-standard", "-z").split("\0")
        return {name: hashlib.sha256((self.root / name).read_bytes()).hexdigest()
                for name in sorted(set(names)) if name and (self.root / name).is_file()}

    @cached_property
    def packages(self) -> list[str]:
        """The installed packages with their versions."""
        return sorted(p.name for p in self.root.glob(
            ".venv/lib/python3*/site-packages/*.dist-info"))

    @cached_property
    def environment(self) -> dict[str, str]:
        """Is written into each recording; two that differ are not compared."""
        return {"packages": hashlib.sha256(str(self.packages).encode()).hexdigest()[:20],
                "groups": "dev, aio" if any(
                    name.startswith("numpy-") for name in self.packages) else "dev"}

    @cached_property
    def state(self) -> str:
        """Names the content that a recording was made from, and the packages that it ran with; the
        plans do not count."""
        plugin = (HERE / "sep020_recorder.py").read_bytes()
        text = json.dumps([(k, v) for k, v in self.files.items()
                           if not k.startswith("docs/plans/sep/")])
        if not any(name.startswith("numpy-") for name in self.packages):
            raise Stop(f"{self.root}: first `uv sync -q --offline --frozen --inexact --group aio`; "
                       "without it one test fails and one is skipped (numpy, sklearn)")
        return hashlib.sha256(text.encode() + plugin + str(self.packages).encode()).hexdigest()[:20]

    def python(self) -> list[str]:
        return [f for f in self.files if f.startswith("tests/") and f.endswith(".py")]

    def test_files(self) -> list[str]:
        return [f for f in self.python() if Path(f).name.startswith("test_")
                and not f.startswith("tests/fixtures/")]

    def statements(self, rel: str) -> list[Statement]:
        made = self.__dict__.setdefault("_statements", {})
        if rel not in made:
            made[rel] = []
            if rel in self.files:
                body = ast.parse((self.root / rel).read_text(encoding="utf-8")).body
                made[rel] = [Statement(statement_key(n), n, dump(n, rel)) for n in body
                             if not is_text(n)]
        return made[rel]

    def find(self, ident: str) -> list[Statement]:
        rel, _, key = ident.partition("::")
        return [s for s in self.statements(rel) if s.key == key]

    @cached_property
    def functions(self) -> dict[str, Statement]:
        """`file::test_name` -> statement, for every test function that is written down."""
        return {f"{f}::{s.key}": s for f in self.test_files() for s in self.statements(f)
                if s.is_test}


# --- the map -------------------------------------------------------------------------------------

SECTIONS = {"files": dict, "new_files": dict, "tests": list, "new_tests": dict, "statements": list,
            "copies": dict, "values": dict, "data": dict, "other_files": dict, "replaced": list,
            "stays_real": list, "passes_without": dict}
KEYS = {"tests": {"old", "new", "kind", "reason", "cases"}, "statements": {"old", "new", "reason"},
        "replaced": {"tests", "old", "new", "proof", "reason"},
        "stays_real": {"test", "needs", "from"}}


@dataclass
class Target:
    new: list[str]
    kind: str
    cases: dict[str, list[str]] | None = None


class Map:
    def __init__(self, path: Path | None, old: Tree, new: Tree):
        self.old, self.new = old, new
        data = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path else {}
        for name, kind in SECTIONS.items():
            value = data.pop(name, None) or kind()
            if not isinstance(value, kind):
                raise Stop(f"map: {name}: is no {kind.__name__}")
            for entry in value if name in KEYS else []:
                if not isinstance(entry, dict) or set(entry) - KEYS[name]:
                    raise Stop(f"map: {name}: {entry}: only the keys {sorted(KEYS[name])}")
            setattr(self, name, value)
        if data:
            raise Stop(f"map: unknown sections {sorted(data)}")
        for name in ("new_files", "new_tests", "copies", "values", "data", "other_files"):
            for key, reason in getattr(self, name).items():
                if not isinstance(reason, str) or not reason.strip():
                    raise Stop(f"map: {name}: {key}: no reason")
        for entry in self.tests:
            if entry.get("kind") not in ("moved", "renamed", "twice", "split"):
                raise Stop(f"map: tests: {entry}: kind is moved, renamed, twice or split")
            if entry["kind"] != "moved" and not entry.get("reason"):
                raise Stop(f"map: tests: {entry['old']}: no reason")
            if isinstance(entry.get("new"), str):
                entry["new"] = [entry["new"]]
            if not entry.get("new") or (len(entry["new"]) > 1) != (
                    entry["kind"] in ("twice", "split")):
                raise Stop(f"map: tests: {entry['old']}: {entry['kind']} with {entry.get('new')}")
        for entry in self.statements:
            if not entry.get("reason") or not (entry.get("old") or entry.get("new")):
                raise Stop(f"map: statements: {entry}: needs a reason and `old` or `new`")
        for entry in self.replaced:
            if isinstance(entry.get("old"), str):
                entry["old"] = [entry["old"]]
            if not entry.get("tests") or not entry.get("old") or not entry.get("new"):
                raise Stop(f"map: replaced: {entry}: needs `tests`, `old` and `new`")
            if entry.get("proof") not in ("same-bytes", "part-of", "literals", "by-hand"):
                raise Stop(f"map: replaced: {entry['old']}: unknown proof")
            if not entry.get("reason") and (entry["proof"] == "by-hand" or any(
                    t.endswith(IMPORT) for t in entry["tests"])):
                raise Stop(f"map: replaced: {entry['old']}: no reason")
        for entry in self.stays_real:
            if not entry.get("needs") or not set(entry.get("from") or ["?"]) <= {
                    "table", "no-books", "other-registry"}:
                raise Stop(f"map: stays_real: {entry}: needs `needs` and `from`")
        self.entries = {}
        for entry in self.tests:
            if entry["old"] in self.entries:
                raise Stop(f"map: tests: {entry['old']} stands there twice")
            self.entries[entry["old"]] = entry
        self.used: set[tuple] = set()

    def homes(self, rel: str) -> list[str]:
        return self.files.get(rel, [rel])

    def origins(self, rel: str) -> list[str]:
        found = [old for old, homes in self.files.items() if rel in homes]
        if rel in self.old.files and rel not in self.files:
            found.append(rel)
        return found

    def target(self, old: str) -> Target | None:
        """Where an old test function is now; None if the trees do not show it."""
        entry = self.entries.get(old)
        if entry:
            return Target(entry["new"], entry["kind"], entry.get("cases"))
        rel, _, name = old.partition("::")
        found = [f"{home}::{name}" for home in self.homes(rel)
                 if f"{home}::{name}" in self.new.functions]
        return Target(found, "moved") if len(found) == 1 else None


# --- running pytest ------------------------------------------------------------------------------


def environment(**more: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items()
           if k not in ("PY4KIDS_CI", "PYTEST_ADDOPTS", "VIRTUAL_ENV", "PYTHONPATH",
                        "PYTHONDONTWRITEBYTECODE")}
    env |= {"PYTHONPATH": str(HERE), "UV_NO_SYNC": "1", "PYTHONHASHSEED": "0", **more}
    return env


def pytest_run(tree: Path, target: Path, mode: str, args: list[str], *, out: Path,
               env: dict[str, str] | None = None, shell: str | None = None) -> dict:
    """One run of pytest under the recorder; returns what it wrote down."""
    target.parent.mkdir(parents=True, exist_ok=True)
    target.unlink(missing_ok=True)
    more = {"SEP020_OUT": str(target), "SEP020_MODE": mode, **(env or {})}
    if mode == "record":
        more["SEP020_PYCACHE"] = str(out / "pycache")
    plugin = ["-p", "no:cacheprovider", "-p", "sep020_recorder"]
    if shell:  # the line of a script, its patterns included
        command = ["bash", "-c", shell.replace("pytest", "pytest " + " ".join(plugin), 1)]
    else:
        command = ["uv", "run", "pytest", "-q", *plugin, *args]
    if mode == "record":
        command += ["-o", "enable_assertion_pass_hook=true"]
    log = target.with_suffix(".log")
    with (out / "one-pytest.lock").open("w") as lock, log.open("w") as stream:
        fcntl.flock(lock, fcntl.LOCK_EX)
        began = time.monotonic()
        done = subprocess.run(command, cwd=tree, env=environment(**more), stdout=stream,
                              stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    if not target.exists():
        raise Stop(f"pytest wrote no record (status {done.returncode}), see {log}")
    data = json.loads(target.read_text())
    data["seconds"] = round(time.monotonic() - began, 1)
    return data


class Store:
    """The results of one tree under `<out>/<name>/`, each with the state that it was made from."""

    def __init__(self, out: Path, tree: Tree, name: str | None):
        self.tree, self.out = tree, out
        self.folder = out / (name or tree.root.name)
        self.folder.mkdir(parents=True, exist_ok=True)

    def load(self, key: str) -> dict | None:
        path = self.folder / f"{key}.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text())
        if data.get("state") != self.tree.state:
            return None
        # The state holds the packages, so a recording without the key had these too.
        data.setdefault("environment", self.tree.environment)
        return data

    def need(self, key: str, command: str) -> dict:
        data = self.load(key)
        if data is None:
            raise Stop(f"{self.folder}: no result `{key}` for the tree as it is now; "
                       f"first run `{command}`")
        return data

    def make(self, key: str, mode: str, args: list[str], **more) -> dict:
        data = self.load(key)
        if data is None:
            path = self.folder / f"{key}.json"
            data = pytest_run(self.tree.root, path, mode, args, out=self.out, **more)
            if Tree(self.tree.root).state != self.tree.state:
                raise Stop(f"{self.tree.root} changed while pytest ran; the result is not kept")
            data["state"] = self.tree.state
            data["environment"] = self.tree.environment
            path.write_text(json.dumps(data, indent=0, sort_keys=True))
        return data

    def collected(self) -> dict:
        return self.make("collect", "collect", ["--collect-only", "tests"])

    def record(self, rel: str) -> dict:
        return self.make("files/" + rel.replace("/", "+"), "record", [rel])

    def recorded(self, rel: str) -> dict:
        return self.need("files/" + rel.replace("/", "+"), f"record {self.tree.root}")


def record(tree: Tree, store: Store, only: list[str]) -> int:
    files = only or tree.test_files()
    bad, total = 0, 0.0
    for number, rel in enumerate(files, 1):
        kept = store.load("files/" + rel.replace("/", "+")) is not None
        if not kept:
            shutil.rmtree(tree.root / "build/site-check", ignore_errors=True)
        data = store.record(rel)
        total += data["seconds"]
        ends = Counter(data["outcomes"].values())
        problems = {**data["collect_errors"], **data["collect_skips"]}
        bad += bool(ends["failed"] or ends["error"] or data["collect_errors"])
        print(f"[{number}/{len(files)}] {rel}: {dict(ends)}"
              f"{' NOT COLLECTED: ' + few(problems) if problems else ''}, "
              f"{sum(n for k, n in data['asserts'].items() if k in data['cases'])} asserts, {data['seconds']} s"
              f"{' (kept)' if kept else ''}", flush=True)
    print(f"{len(files)} files, {total / 60:.1f} minutes of pytest, {bad} with failures; "
          f"results in {store.folder}")
    return 1 if bad else 0


def release_line(tree: Tree) -> str:
    text = (tree.root / "scripts/build-release.sh").read_text(encoding="utf-8")
    lines = re.findall(r"^\s*(uv run pytest .*)$", text, re.MULTILINE)
    if len(lines) != 1:
        raise Stop(f"scripts/build-release.sh has {len(lines)} lines that start pytest, not one")
    return lines[0]


def run_way(tree: Tree, store: Store, way: str) -> dict:
    shutil.rmtree(tree.root / "build/site-check", ignore_errors=True)
    if way == "release":
        return store.make("release", "outcomes", [], shell=release_line(tree))
    env = {"PY4KIDS_CI": "1"} if way == "ci" else None
    return store.make(way, "outcomes", ["tests/books"] if way == "books" else [], env=env)


# --- check 1: cases ------------------------------------------------------------------------------


def by_function(cases) -> dict[str, dict[str, str]]:
    """test function -> case ("[its id]", or "" without parameters) -> full id"""
    found: dict[str, dict[str, str]] = defaultdict(dict)
    for ident in cases:
        name = function_id(ident)
        found[name][ident[len(name):]] = ident
    return found


def pairs(target: Target, old_cases: dict, new_cases: dict) -> dict[str, list[str]]:
    """Old case -> the full new ids that are to stand for it (they may not exist)."""
    if target.cases is not None:
        return {case: target.cases.get(case, []) for case in old_cases}
    found = {}
    for case in old_cases:
        ids = [new + case for new in target.new]
        if target.kind == "split":
            ids = [i for i in ids if i in new_cases.get(function_id(i), {}).values()]
        found[case] = ids
    return found


def wanted(only: list[str], ident: str) -> bool:
    return not only or ident.partition("::")[0] in only


def unused(report: Report, only, section: str, names) -> None:
    if not only:
        for name in sorted(names):
            report.fail("map.unused", str(name), f"nothing needs this entry of `{section}`")


def check_cases(old: Store, new: Store, sort: Map, only: list[str], report: Report) -> None:
    was, now = old.collected(), new.collected()
    was_cases, now_cases = by_function(was["cases"]), by_function(now["cases"])
    for rel, text in {**now["collect_skips"], **now["collect_errors"]}.items():
        if rel not in was["collect_skips"] and (not only or set(sort.origins(rel)) & set(only)
                                                or rel in only):
            report.fail("cases.file-not-collected", rel, text.strip()[-200:])
    for rel in {**was["collect_skips"], **was["collect_errors"]}:
        report.fail("cases.old-not-collected", rel, "the old tree itself does not collect it")
    explained: set[str] = set()
    targets: set[str] = set()
    values_used = set()
    count = 0
    for ident in sorted(old.tree.functions):
        if not wanted(only, ident):
            continue
        target = sort.target(ident)
        if target is None:
            rel, _, name = ident.partition("::")
            places = [h for h in sort.homes(rel) if f"{h}::{name}" in new.tree.functions]
            report.fail("cases.function-ambiguous" if places else "cases.function-missing", ident,
                        f"stands in {few(places)}; the map has to say which kind" if places else
                        f"stands in none of {few(sort.homes(rel))}, and the map does not say where")
            continue
        entry = sort.entries.get(ident)
        if entry and entry["kind"] == "moved" and entry["new"] == [ident]:
            report.fail("map.unused", ident, "moved to where it was")
        absent = [n for n in target.new if n not in new.tree.functions]
        if absent:
            report.fail("cases.function-missing", ident, f"the map names {few(absent)}: not there")
        targets.update(target.new)
        cases = was_cases.get(ident, {})
        count += len(cases)
        if target.cases is not None and set(target.cases) != set(cases):
            report.fail("cases.map-cases", ident, "`cases` names other old cases than there are: "
                        + few(set(target.cases) ^ set(cases)))
        for case, ids in pairs(target, cases, now_cases).items():
            lost = [i for i in ids if i not in now["cases"]]
            explained.update(ids)
            if lost or not ids:
                report.fail("cases.case-missing", cases[case], f"no case {few(lost) or 'anywhere'}")
            for one in ids:
                if one in now["cases"] and now["cases"][one] != was["cases"][cases[case]]:
                    if ident in sort.values:
                        values_used.add(ident)
                    else:
                        report.fail("cases.values-differ", cases[case],
                                    f"{one} has the same id and other parameter values")
    relevant = {h for rel in only for h in sort.homes(rel)}
    for ident in sorted(new.tree.functions):
        if only and ident.partition("::")[0] not in relevant:
            continue
        if ident not in targets and ident not in sort.new_tests:
            report.fail("cases.function-unexplained", ident,
                        "comes from no old test and is not in `new_tests`")
        elif ident not in sort.new_tests:
            more = set(now_cases.get(ident, {}).values()) - explained
            if more:
                report.fail("cases.case-unexplained", ident, f"new cases {few(more)}")
    for ident in sort.new_tests:
        if ident not in new.tree.functions or ident in targets:
            report.fail("map.unused", ident, "`new_tests`: is no new test function")
    unused(report, only, "tests", set(sort.entries) - set(old.tree.functions))
    sort.used.update(("values", v) for v in values_used)
    report.fact(f"cases: {count} old cases in {len(old.tree.functions)} functions; "
                f"{len(now['cases'])} new cases in {len(new.tree.functions)} functions")


# --- check 2: statements -------------------------------------------------------------------------


def aliases(tree: Tree, rel: str) -> dict[tuple[str, str | None, str], str]:
    """(module, name, local name) -> the text of an import that brings this one name"""
    found = {}
    for statement in tree.statements(rel):
        node = statement.node
        if isinstance(node, ast.Import):
            for a in node.names:
                text = f"import {a.name}" + (f" as {a.asname}" if a.asname else "")
                found[a.name, None, a.asname or a.name.split(".")[0]] = text
        elif isinstance(node, ast.ImportFrom):
            module = "." * node.level + (node.module or "")
            for a in node.names:
                text = f"from {module} import {a.name}" + (f" as {a.asname}" if a.asname else "")
                found[module, a.name, a.asname or a.name] = text
    return found


def module_file(tree: Tree, module: str) -> str | None:
    """The file under tests/ that `import module` finds there."""
    for folder in ("tests/books", "tests"):
        if f"{folder}/{module.replace('.', '/')}.py" in tree.files:
            return f"{folder}/{module.replace('.', '/')}.py"
    return None


def difference(old: Tree, new: Tree, was: str | None, now: str | None) -> str:
    def text(tree, ident):
        return [line for s in (tree.find(ident) if ident else [])
                for line in ast.unparse(s.node).splitlines()]

    return "\n".join(difflib.unified_diff(text(old, was), text(new, now), str(was), str(now),
                                          lineterm="", n=2))


def check_statements(old: Store, new: Store, sort: Map, only: list[str], report: Report) -> None:
    was, now = old.tree, new.tree
    listed_old: dict[str, list[dict]] = defaultdict(list)
    listed_new: dict[str, list[dict]] = defaultdict(list)
    for entry in sort.statements:
        if entry.get("old"):
            listed_old[entry["old"]].append(entry)
        if entry.get("new"):
            listed_new[entry["new"]].append(entry)
    needed: set[int] = set()
    for entry in sort.statements:  # an entry names statements that exist
        for side, tree in (("old", was), ("new", now)):
            if entry.get(side) and not tree.find(entry[side]):
                report.fail("map.no-statement", entry[side], f"the {side} tree has no such statement")

    def allowed(entries, other=None) -> bool:
        for entry in entries:
            if other is None or other in (entry.get("old"), entry.get("new")):
                needed.add(id(entry))
                return True
        return False

    same = resolved = 0
    used_files, used_new_files, used_copies = set(), set(), set()
    for rel in was.python():
        if only and rel not in only:
            continue
        homes = sort.homes(rel)
        if homes != [rel]:
            used_files.add(rel)
        if homes == [rel] and was.files[rel] == now.files.get(rel):
            same += len(was.statements(rel))
            continue
        gone = [h for h in homes if h not in now.files]
        if gone:
            report.fail("statements.file-missing", rel, f"{few(gone)} is not in the new tree")
        there = {h: now.statements(h) for h in homes if h not in gone}
        used_names = {n.id for h in there for s in there[h] for n in ast.walk(s.node)
                      if isinstance(n, ast.Name)}
        was_names = {n.id for s in was.statements(rel) for n in ast.walk(s.node)
                     if isinstance(n, ast.Name)}
        for statement in was.statements(rel):
            ident = f"{rel}::{statement.key}"
            if isinstance(statement.node, (ast.Import, ast.ImportFrom)):
                continue
            if statement.is_test and rel in was.test_files():
                target = sort.target(ident)
                for one in target.new if target else []:
                    home, _, name = one.partition("::")
                    texts = [s.named(statement.key, rel) if name != statement.key else s.text
                             for s in now.statements(home) if s.key == name]
                    if statement.text in texts or (name != statement.key and statement.named(
                            statement.key, rel) in texts):
                        same += 1
                    elif texts and not allowed(listed_old[ident], one):
                        report.fail("statements.changed", ident,
                                    f"{one} says something else and is not listed\n"
                                    + difference(was, now, ident, one))
                continue  # a missing one is check 1's finding
            hits = [h for h, found in there.items() if any(s.text == statement.text for s in found)]
            if hits:
                same += 1
                resolved += not any(ast.dump(s.node) == ast.dump(statement.node)
                                    for h in hits for s in there[h])
                copied = [h for h in hits if statement.is_def]
                if len(copied) > 1:
                    if ident in sort.copies:
                        used_copies.add(ident)
                    else:
                        report.fail("statements.copied", ident, f"stands in {few(copied)}; "
                                    "what both halves need is imported")
            elif not allowed(listed_old[ident]):
                places = [f"{h}::{statement.key}" for h in there
                          if any(s.key == statement.key for s in there[h])]
                report.fail("statements.changed" if places else "statements.missing", ident,
                            "stands unchanged in no new file and is not listed"
                            + "".join("\n" + difference(was, now, ident, p) for p in places))
        now_local = {key[2] for h in there for key in aliases(now, h)}
        for (_, _, local), text in aliases(was, rel).items():
            ident = f"{rel}::{text}"
            if local not in now_local and (local in used_names or local not in was_names):
                defined = any(s.key == local for h in there for s in there[h])
                if not defined and not allowed(listed_old[ident]):
                    report.fail("statements.missing", ident, "this import stands in no new file")
    # the other way: nothing in the new files that no old file says
    relevant = {h for rel in only for h in sort.homes(rel)}
    for rel in now.python():
        if only and rel not in relevant:
            continue
        origins = sort.origins(rel)
        if was.files.get(rel) == now.files[rel]:
            continue
        if rel in sort.new_files:
            used_new_files.add(rel)
            if origins:
                report.fail("map.unused", rel, f"`new_files`, but {few(origins)} goes there")
            report.read(f"new file {rel}, compared with nothing: {sort.new_files[rel]}")
            continue
        if not origins:
            report.fail("statements.file-unexplained", rel, "comes from no old file")
            continue
        known = {s.text for o in origins for s in was.statements(o)}
        old_imports = {key for o in origins for key in aliases(was, o)}
        names = {s.key: s for o in origins for s in was.statements(o)}
        for statement in now.statements(rel):
            if isinstance(statement.node, (ast.Import, ast.ImportFrom)):
                continue
            if statement.is_test and rel in now.test_files():
                continue
            ident = f"{rel}::{statement.key}"
            if statement.text not in known and not allowed(listed_new[ident]):
                report.fail("statements.unexplained", ident, "no old file of this one says so, "
                            "and it is not listed\n" + difference(
                                was, now, next((f"{o}::{statement.key}" for o in origins
                                                if was.find(f"{o}::{statement.key}")), None), ident))
        for (module, name, local), text in aliases(now, rel).items():
            if (module, name, local) in old_imports:
                continue
            place = module_file(now, module)
            if place and name:  # imported instead of copied: the same statement, or the same import
                there_now = [s for s in now.statements(place) if s.key == name]
                if name in names and any(s.text == names[name].text for s in there_now):
                    continue
                if any(key[1:] == (name, local) and (module_file(was, key[0]) is not None)
                       and [s.text for s in was.find(f"{module_file(was, key[0])}::{name}")]
                       == [s.text for s in there_now] and there_now for key in old_imports):
                    continue
            ident = f"{rel}::{text}"
            if not allowed(listed_new[ident]):
                report.fail("statements.unexplained", ident,
                            "a new import that is not the old name from its new place")
    check_other_files(was, now, sort, only, report)
    if not only:
        unused(report, only, "files", {f for f in set(sort.files) - used_files
                                        if f.endswith(".py") or f not in was.files
                                        or sort.homes(f) == [f]})
        unused(report, only, "new_files", {f for f in set(sort.new_files) - used_new_files
                                            if f.endswith(".py") or f not in now.files
                                            or f in was.files})
        unused(report, only, "copies", set(sort.copies) - used_copies)
        unused(report, only, "statements", [f"{e.get('old')} -> {e.get('new')}"
                                            for e in sort.statements if id(e) not in needed])
    for entry in sort.statements:
        if id(entry) in needed:
            before = entry.get("old")
            if not before:  # the old statement of the same name, if there is one
                rel, _, key = entry["new"].partition("::")
                before = next((f"{o}::{key}" for o in sort.origins(rel) if was.find(f"{o}::{key}")),
                              None)
            report.read(f"statement {entry.get('old')} -> {entry.get('new')}: {entry['reason']}\n"
                        + difference(was, now, before, entry.get("new")))
    report.fact(f"statements: {same} unchanged, {resolved} of them only after their own path was "
                f"resolved; {len(needed)} listed differences to read")


def check_other_files(was: Tree, now: Tree, sort: Map, only, report: Report) -> None:
    """Data of the tests, and everything outside tests/ (which this plan hardly touches)."""
    if only:
        return
    used = {"data": set(), "other_files": set()}
    inputs = {n.partition("::")[0] for e in sort.replaced for n in [e["new"]]}
    for rel in sorted(set(was.files) | set(now.files)):
        if rel.endswith(".py") and rel.startswith("tests/") or rel.startswith("docs/"):
            continue
        section = "data" if rel.startswith("tests/") else "other_files"
        if rel in was.files:
            homes = sort.homes(rel)
            if all(now.files.get(h) == was.files[rel] for h in homes):
                continue
            text = "changed or gone"
        else:
            if any(was.files[o] == now.files[rel] for o in sort.origins(rel) if o in was.files):
                continue
            if rel in inputs or rel in sort.new_files:
                continue
            text = "new"
        if rel in getattr(sort, section):
            used[section].add(rel)
            report.read(f"{text} file {rel}: {getattr(sort, section)[rel]}")
        else:
            report.fail("files.changed", rel, f"{text}, and not in `{section}`")
    for section, names in used.items():
        unused(report, only, section, set(getattr(sort, section)) - names)


# --- check 3: what each test reads and asserts -----------------------------------------------------


def old_text(tree: Tree, rel: str) -> str:
    """The text of a book file; a notebook's cells, a YAML file's texts as they are read."""
    raw = (tree.root / rel).read_text(encoding="utf-8")
    parts = [raw]
    if rel.endswith(".ipynb"):
        parts += ["".join(cell["source"]) for cell in json.loads(raw)["cells"]]
    elif rel.endswith((".yaml", ".yml")):
        todo = [yaml.safe_load(raw)]
        while todo:
            value = todo.pop()
            if isinstance(value, dict):
                todo += [*value.keys(), *value.values()]
            elif isinstance(value, list):
                todo += value
            elif value is not None:
                parts.append(str(value))
    return "\0".join(parts)


def proof(old: Tree, new: Tree, entry: dict) -> str | None:
    """What is wrong with a replaced input, or None."""
    rel, _, name = entry["new"].partition("::")
    if rel not in new.files:
        return f"{rel} is not in the new tree"
    sources = [o for o in entry["old"] if not o.endswith("/")]
    for one in sources:
        if one not in old.files:
            return f"{one} is not in the old tree"
    kind = entry["proof"]
    if kind == "same-bytes":
        if name or len(sources) != 1 or old.files[sources[0]] != new.files[rel]:
            return f"{rel} is not {few(sources)} byte for byte"
    elif kind == "part-of":
        text = (new.root / rel).read_text(encoding="utf-8").strip()
        if name or not text or not any(text in old_text(old, o) for o in sources):
            return f"the text of {rel} does not stand in {few(sources)}"
    elif kind == "literals":
        found = new.find(entry["new"])
        if not name or not found:
            return f"{entry['new']} is no top-level statement"
        texts = []
        for statement in found:
            doc = {id(s.value) for n in ast.walk(statement.node)
                   if isinstance(n, (ast.FunctionDef, ast.ClassDef)) for s in n.body if is_text(s)}
            texts += [n.value for n in ast.walk(statement.node) if isinstance(n, ast.Constant)
                      and isinstance(n.value, str) and id(n) not in doc]
        if not texts:
            return f"{entry['new']} holds no text"
        whole = "\0".join(old_text(old, o) for o in sources)
        absent = [t for t in texts if t not in whole]
        if absent:
            return f"{entry['new']}: not in {few(sources)}: {few([t[:60] for t in absent], 3)}"
    return None


def counted(path: str) -> bool:
    return not path.startswith("tests/")


def check_reads(old: Store, new: Store, sort: Map, only: list[str], report: Report) -> None:
    was_cases = by_function(old.collected()["cases"])
    now_cases = by_function(new.collected()["cases"])
    replaced: dict[tuple[str, str], dict] = {}
    for entry in sort.replaced:
        for test in entry["tests"]:
            for path in entry["old"]:
                replaced[test, path] = entry
        wrong = proof(old.tree, new.tree, entry)
        if wrong:
            report.fail("replaced.no-proof", entry["new"], wrong)
        if entry["proof"] == "by-hand":
            report.read(f"replaced by hand: {few(entry['old'])} -> {entry['new']} for "
                        f"{few(entry['tests'])}: {entry['reason']}")
    used: set[tuple[str, str]] = set()
    used_values: set[str] = set()
    differing = {e[side].partition("::")[2] for e in sort.statements for side in ("old", "new")
                 if e.get(side)}
    differing |= {Path(e[side].partition("::")[0]).stem for e in sort.statements
                  for side in ("old", "new") if e.get(side)}
    differing |= {name.strip() for key in differing for name in key.split(",")}
    valued = {v.partition("::")[2]: v for v in sort.values}
    copies = {e["new"].partition("::")[0]: e for e in sort.replaced
              if "::" not in e["new"] and e["proof"] != "by-hand"}
    totals = Counter()
    unseen: set[str] = set()

    def read_by(record: dict) -> set[str]:
        return {p for paths in record["reads"].values() for p in paths}

    for rel in old.tree.test_files():
        if only and rel not in only:
            continue
        before = old.recorded(rel)
        homes = {h: new.recorded(h) for h in sort.homes(rel)
                 if h in new.tree.files and h in new.tree.test_files()}
        bad = [i for i, end in before["outcomes"].items() if end in ("failed", "error")]
        if bad:
            report.fail("reads.old-fails", rel, f"fails in its own process: {few(bad, 3)}")
        for home, after in homes.items():
            bad = [i for i, end in after["outcomes"].items() if end in ("failed", "error")]
            if bad or after["collect_errors"]:
                report.fail("reads.fails-alone", home, "fails in a process of its own: "
                            + few(bad or after["collect_errors"], 3))
        # while the file is imported
        together = set().union(*map(read_by, homes.values())) if homes else set()
        lost = []
        for path in filter(counted, before["reads"].get(IMPORT, [])):
            if path in together:
                continue
            key = (f"{rel}::{IMPORT}", path)
            if key in replaced:
                used.add(key)
                if any(h.startswith("tests/books/") for h in homes):
                    report.read(f"{path} was read when {rel} was imported, and its half in "
                                f"tests/books/ does not read it: {replaced[key]['reason']}")
            else:
                lost.append(path)
        if lost:
            report.fail("reads.lost", f"{rel}::{IMPORT}", "no half opens " + few(lost))
        # each test
        for ident in sorted(i for i in old.tree.functions if i.partition("::")[0] == rel):
            target = sort.target(ident)
            if target is None:
                continue  # check 1's finding
            there = [(n, new.recorded(n.partition("::")[0])) for n in target.new
                     if n in new.tree.functions]
            files = set().union(*(read_by(r) for _, r in there)) if there else set()
            itself = {p for n, r in there for p in r["reads"].get(n, [])}
            lost, elsewhere = [], []
            for path in filter(counted, before["reads"].get(ident, [])):
                totals["book files and folders" if path.split("/")[0] in (*BOOKS, *AIO) else "other"] += 1
                if path in itself:
                    if target.kind == "twice" and (ident, path) in replaced:
                        used.add((ident, path))  # for the half with the replaced input
                    continue
                if (ident, path) in replaced:
                    used.add((ident, path))
                else:
                    (elsewhere if path in files else lost).append(path)
            if lost:
                report.fail("reads.lost", ident, f"{few(target.new)}: its file no longer opens "
                            + few(lost))
            if elsewhere:  # a sweep that became empty, beside another test that still reads
                report.fail("reads.test-lost", ident, f"{few(target.new)} itself no longer opens "
                            f"{few(elsewhere)} (something else in its file does)")
            compare_lexicon(ident, before, there, replaced, used, report)
            compare_asserts(ident, target, before, there, was_cases, now_cases, totals, report)
            compare_bindings(ident, before, there, differing, valued, used_values, report)
            if before["children"].get(ident):
                unseen.add(ident)
                fell = sum(before["children"][ident].values()) - sum(
                    sum(r["children"].get(n, {}).values()) for n, r in there)
                if fell > 0:
                    report.read(f"{ident} started {fell} processes more than {few(target.new)}")
    checked = {h for rel in only for h in sort.homes(rel)}
    for rel in new.tree.test_files():
        if not rel.startswith("tests/books/") or only and rel not in checked:
            continue
        after = new.recorded(rel)
        # Importing a helper from a shared test file runs that file, which reads its copy. What
        # counts then is what each test itself reads and gets.
        shared = {p for p in after["reads"].get(IMPORT, []) if p.startswith("tests/")
                  and p.endswith(".py") and not p.startswith("tests/books/")}
        for where, paths in after["reads"].items():
            for path in set(paths) & set(copies):
                if where == IMPORT and shared:
                    report.read(f"{rel} imports {few(shared)}, and {path} is read on the way")
                    continue
                report.fail("books.reads-copy", where if "::" in where else f"{rel}::{where}",
                            f"reads {path}, the copy for the shared tests")
        for where, origins in after["lexicon"].items():
            for origin in origins:
                if origin.startswith("tests/") and not (where == IMPORT and shared):
                    report.fail("lexicon.copied", where if "::" in where else f"{rel}::{where}",
                                f"got {origin}; a test of a real book needs {LEXICON}")
    if not only:
        unused(report, only, "replaced", [f"{t}: {p}" for t, p in set(replaced) - used])
        unused(report, only, "values", set(sort.values) - used_values - {
            v for s, v in sort.used if s == "values"} - {
            v for v in sort.values if v in old.tree.functions})
    report.fact(f"reads: {totals['asserts']} asserts before, {totals['asserts now']} now; "
                f"{totals['book files and folders']} opened book files and folders compared "
                f"(each test for itself)")
    if unseen:
        report.fact(f"reads: {len(unseen)} test functions start other processes; what those read "
                    "is not seen (the record names the programs)")


def compare_lexicon(ident, before, there, replaced, used, report: Report) -> None:
    if LEXICON not in before["lexicon"].get(ident, []):
        return
    got = {n: set(r["lexicon"].get(n, [])) for n, r in there}
    if any(LEXICON in origins for origins in got.values()):
        return
    if (ident, LEXICON) in replaced:
        entry = replaced[ident, LEXICON]
        used.add((ident, LEXICON))
        if not any(entry["new"] in origins for origins in got.values()):
            report.fail("lexicon.other", ident, f"is to get {entry['new']} and got "
                        + (few(set().union(*got.values())) or "none"))
        return
    report.fail("lexicon.copied", ident, f"got {LEXICON} before and now "
                + (few(set().union(*got.values())) or "none"))


def compare_asserts(ident, target, before, there, was_cases, now_cases, totals, report) -> None:
    now = {k: v for _, r in there for k, v in r["asserts"].items()}
    fell = []
    for case, ids in pairs(target, was_cases.get(ident, {}), now_cases).items():
        full = was_cases[ident][case]
        had = before["asserts"].get(full, 0)
        counts = [now.get(i, 0) for i in ids]
        have = (min(counts, default=0) if target.kind != "split" else sum(counts))
        totals["asserts"] += had
        totals["asserts now"] += have
        if have < had:
            fell.append(f"{full}: {had} -> {have}")
    if fell:
        report.fail("asserts.fell", ident, few(fell, 4))


def compare_bindings(ident, before, there, differing, valued, used_values, report) -> None:
    """The names that a test takes from its modules stand for the same things."""
    for new_id, record in there:
        for section, code in (("bindings", "bindings.changed"), ("fixtures", "fixture.changed")):
            had, has = before[section].get(ident, {}), record[section].get(new_id)
            if has is None:
                continue  # not collected: check 1
            if section == "fixtures" and ident.partition("::")[2] not in differing:
                for name in sorted(set(has) - set(had)):  # such as an autouse one in a new conftest.py
                    report.fail("fixture.added", ident, f"{new_id} gets a fixture {name} that it did not have")
            for name in sorted(had):
                if name not in has:
                    if section == "fixtures" and ident.partition("::")[2] not in differing:
                        report.fail(code, ident, f"{new_id} has no fixture {name}")
                elif had[name] != has[name] and name not in differing:
                    if name in valued:
                        used_values.add(valued[name])
                    else:
                        report.fail(code, ident, f"`{name}` is something else in {new_id}")


# --- check 4: outcomes -----------------------------------------------------------------------------


def check_outcomes(old: Store, new: Store, sort: Map, only: list[str], report: Report,
                   ways: list[str]) -> None:
    has_books = any(f.startswith("tests/books/") for f in new.tree.test_files())
    for way in ways:
        if way == "books" and not has_books:
            report.fact("outcomes: the new tree has no tests/books/")
            continue
        now = new.need(way, f"run {new.tree.root} --way {way}")
        was = old.need("full" if way == "books" else way, f"run {old.tree.root} --way {way}")
        # What the tree has, not what this way ran: else the half of a split test that it leaves out
        # would not be missed.
        now_cases = by_function(new.collected()["cases"])
        for rel in {**now["collect_errors"], **now["collect_skips"]}:
            report.fail("outcomes.file-not-collected", f"{way}: {rel}", "see its record")
        for ident, end in sorted(now["outcomes"].items()):
            if end in ("failed", "error"):
                report.fail("outcomes.failed", f"{way}: {ident}", now["reasons"][ident][-160:])
        skipped = Counter()
        checked = 0
        for ident, cases in by_function(was["cases"]).items():
            target = sort.target(ident)
            if target is None:
                continue
            for case, ids in pairs(target, cases, now_cases).items():
                if way == "books":
                    ids = [i for i in ids if i.startswith("tests/books/")]
                end = was["outcomes"].get(cases[case])
                for one in ids:
                    got = now["outcomes"].get(one)
                    checked += 1
                    if end == "passed" and got != "passed" and got not in ("failed", "error"):
                        report.fail("outcomes.not-run", f"{way}: {cases[case]}",
                                    f"passed; now {one} is {got or 'not run'}")
                    elif end == "skipped":
                        skipped[got or "not run"] += 1
        report.fact(f"outcomes, {way}: before {dict(Counter(was['outcomes'].values()))}, now "
                    f"{dict(Counter(now['outcomes'].values()))}, {checked} pairs of cases compared"
                    + (f"; skipped before, now: {dict(skipped)}" if skipped else ""))


# --- copies ----------------------------------------------------------------------------------------


def make_copy(tree: Tree, place: Path, leave_out: tuple[str, ...] = (), registry: str | None = None,
              groups: tuple[str, ...] = ("aio",)) -> Path:
    """A clone-like copy of the tree as it is now, with one commit and an environment of its own."""
    if place.exists():
        shutil.rmtree(place)
    for rel in tree.files:
        if rel.split("/", 1)[0] in leave_out:
            continue
        target = place / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tree.root / rel, target, follow_symlinks=False)
    if registry is not None:
        (place / "books.yaml").write_text(registry, encoding="utf-8")
    lock = tree.root / "runner/node_modules"
    if lock.is_dir():  # one shared test checks the Pyodide lock there
        shutil.copytree(lock, place / "runner/node_modules", symlinks=True)
    git(place, "init", "-q", "-b", "main")
    commit(place, "copy")
    env = {k: v for k, v in os.environ.items() if k not in ("UV_NO_SYNC", "VIRTUAL_ENV")}
    subprocess.run(["uv", "sync", "--offline", "--frozen", "-q",
                    *(word for group in groups for word in ("--group", group))],
                   cwd=place, env=env, check=True)
    return place


def commit(place: Path, text: str) -> None:
    git(place, "add", "-A")
    git(place, "-c", "user.name=sep-020", "-c", "user.email=sep-020@localhost", "-c",
        "commit.gpgsign=false", "commit", "-q", "--allow-empty", "--no-verify", "-m", text)


# --- check 5: without books ------------------------------------------------------------------------


def check_nobooks(old: Store, new: Store, sort: Map, only: list[str], report: Report) -> None:
    full = new.collected()
    shared = {k: v for k, v in by_function(full["cases"]).items()
              if not k.startswith("tests/books/")}
    listed = {e["test"]: e for e in sort.stays_real}
    for ident in listed:
        if ident not in shared:
            report.fail("map.unused", ident, "`stays_real`: is no shared test of the new tree")
    normal = new.load("full") or {"outcomes": {}}
    for name, registry in (("no-books", None), ("other-registry", OTHER_REGISTRY)):
        key = f"without-{name}"
        data = new.load(key)
        if data is None:
            place = make_copy(new.tree, new.out / "copies" / key, (*BOOKS, *AIO), registry,
                              groups=())  # a fresh environment: the dev group alone
            data = pytest_run(place, new.folder / f"{key}.json", "outcomes",
                              ["tests", "--ignore", "tests/books", GO_ON], out=new.out)
            data["state"] = new.tree.state
            (new.folder / f"{key}.json").write_text(json.dumps(data, indent=0, sort_keys=True))
            shutil.rmtree(place)
        for rel, text in {**data["collect_errors"], **data["collect_skips"]}.items():
            report.fail("nobooks.not-collected", f"{name}: {rel}", text.strip()[-200:])
        bad: dict[str, Counter] = defaultdict(Counter)
        for ident, cases in shared.items():
            for one in cases.values():
                if one not in data["cases"]:
                    bad[ident]["not collected"] += 1
                elif data["outcomes"].get(one) != "passed" and (
                        normal["outcomes"].get(one) != "skipped"):
                    if data["outcomes"].get(one) == "skipped" and NO_PACKAGE.search(
                            data["reasons"].get(one, "")):
                        report.read(f"{name}: {one} is skipped for want of a package of the aio "
                                    "group, not of a book")
                        continue
                    bad[ident][data["outcomes"].get(one, "not run")] += 1
        for ident, ends in sorted(bad.items()):
            if ident not in listed:
                report.fail("nobooks.unlisted", f"{name}: {ident}", f"{dict(ends)}, and the list "
                            "for sep-021 does not name it")
            elif name not in listed[ident]["from"]:
                report.fail("nobooks.list-wrong", f"{name}: {ident}", "`from` does not name this run")
        for ident, entry in listed.items():
            if name in entry["from"] and ident in shared and ident not in bad:
                report.fail("nobooks.list-wrong", f"{name}: {ident}",
                            "the list says that it fails here, and it passes")
        report.fact(f"nobooks, {name}: {dict(Counter(data['outcomes'].values()))} of "
                    f"{sum(map(len, shared.values()))} shared cases; {len(bad)} functions do not "
                    "pass")
    for ident, entry in listed.items():
        if entry["from"] == ["table"]:
            report.read(f"on the list from the table alone, passes in both runs: {ident}: "
                        f"{entry['needs']}")


# --- check 6: one book missing -----------------------------------------------------------------------


def check_missing(old: Store, new: Store, sort: Map, only: list[str], report: Report) -> None:
    files = [f for f in new.tree.test_files() if f.startswith("tests/books/")]
    if not files:
        report.fact("missing: the new tree has no tests/books/")
        return
    normal = new.need("books", f"run {new.tree.root} --way books")
    normal_cases = by_function(normal["cases"])
    records = {f: new.recorded(f) for f in files}
    place = None
    for book in BOOKS:
        key = f"missing-{book}"
        data = new.load(key)
        if data is None:
            place = place or make_copy(new.tree, new.out / "copies/missing")
            away = place.parent / "away"
            (place / book).rename(away)
            try:
                data = pytest_run(place, new.folder / f"{key}.json", "record", ["tests/books", GO_ON],
                                  out=new.out)
            finally:
                if (place / book).exists():  # something that a test left there
                    shutil.rmtree(place / book)
                away.rename(place / book)
            data["state"] = new.tree.state
            (new.folder / f"{key}.json").write_text(json.dumps(data, indent=0, sort_keys=True))
        prefix = book + "/"
        readers = {f for f, r in records.items()
                   if any(p.startswith(prefix) for paths in r["reads"].values() for p in paths)}
        reasons = dict(sort.passes_without.get(book) or {})
        broken = set(data["collect_errors"])
        for rel in data["collect_skips"]:
            report.fail("missing.skipped", f"{book}: {rel}", "the whole file is skipped")
        quiet = 0
        for rel in sorted(readers):
            ends = Counter(end for i, end in data["outcomes"].items() if i.startswith(rel + "::"))
            # Who opens the book there: with a reason for each, `missing.passes` has judged them. What
            # the import opens has no test that could give one.
            openers = {who for who, paths in records[rel]["reads"].items()
                       if any(p.startswith(prefix) for p in paths)}
            if openers <= set(sort.passes_without.get(book) or {}):
                continue
            if rel not in broken and not ends["failed"] + ends["error"]:
                report.fail("missing.silent", f"{book}: {rel}", f"reads the book and does not fail "
                            f"without it: {dict(ends)}")
        for ident, cases in sorted(normal_cases.items()):
            rel = ident.partition("::")[0]
            if rel in broken or rel in data["collect_skips"]:
                continue
            ends = Counter(data["outcomes"].get(i, "not collected") for i in cases.values()
                           if normal["outcomes"].get(i) == "passed")
            if ends["skipped"]:
                report.fail("missing.skipped", f"{book}: {ident}", f"{ends['skipped']} new skips")
            if rel not in readers or not ends["passed"] + ends["not collected"]:
                continue
            reads = any(p.startswith(prefix) for p in records[rel]["reads"].get(ident, []))
            if ident in reasons:
                reasons.pop(ident)
                report.read(f"without {book} {ident} still has {dict(ends)}: "
                            + sort.passes_without[book][ident])
            elif reads or ends["not collected"]:
                report.fail("missing.passes", f"{book}: {ident}", f"{dict(ends)} without the book"
                            + (", which it reads" if reads else "") + ", and no reason is given")
            else:
                quiet += 1
        unused(report, only, f"passes_without: {book}", reasons)
        report.fact(f"missing {book}: {len(readers)} of {len(files)} files read it; "
                    f"{len(broken)} files fail at import; {dict(Counter(data['outcomes'].values()))}; "
                    f"{quiet} functions of those files pass and never open the book themselves")
    if place:
        shutil.rmtree(place)


# --- the program ------------------------------------------------------------------------------------

CHECKS = {"cases": check_cases, "statements": check_statements, "reads": check_reads,
          "outcomes": check_outcomes, "nobooks": check_nobooks, "missing": check_missing}


def compare(check: str, old: Store, new: Store, sort: Map, only: list[str] = (), **more) -> Report:
    if check != "statements" and old.tree.environment != new.tree.environment:  # that runs nothing
        raise Stop(f"the environments differ, so nothing is compared: {old.tree.root} has "
                   f"{old.tree.environment}, {new.tree.root} has {new.tree.environment}; only in "
                   f"one: {few(set(old.tree.packages) ^ set(new.tree.packages))}")
    report = Report()
    CHECKS[check](old, new, sort, list(only), report, **more)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("record", "run"):
        sub = commands.add_parser(name)
        sub.add_argument("tree", type=Path)
        sub.add_argument("--name", help="folder under --out; default: the tree's own name")
    commands.choices["run"].add_argument("--way", choices=WAYS, action="append", required=True)
    for name in CHECKS:
        sub = commands.add_parser(name)
        sub.add_argument("old", type=Path)
        sub.add_argument("new", type=Path)
        sub.add_argument("--map", type=Path)
        sub.add_argument("--old-name")
        sub.add_argument("--new-name")
    commands.choices["outcomes"].add_argument("--way", choices=WAYS, action="append")
    for name, sub in commands.choices.items():
        sub.add_argument("--out", type=Path, required=True, help="a folder outside the repository")
        if name not in ("run",):
            sub.add_argument("--only", nargs="+", default=[], help="old test files")
    args = parser.parse_args()
    out = args.out.resolve()
    for tree in filter(None, (getattr(args, n, None) for n in ("tree", "old", "new"))):
        if out.is_relative_to(tree.resolve()):
            raise Stop("--out has to be outside the trees")
    out.mkdir(parents=True, exist_ok=True)
    if args.command in ("record", "run"):
        tree = Tree(args.tree)
        store = Store(out, tree, args.name)
        if args.command == "record":
            return record(tree, store, args.only)
        status = 0
        for way in args.way:
            data = run_way(tree, store, way)
            ends = Counter(data["outcomes"].values())
            status |= bool(ends["failed"] or ends["error"] or data["collect_errors"])
            print(f"{way}: {dict(ends)}, {data['seconds']} s", flush=True)
        return status
    old, new = Tree(args.old), Tree(args.new)
    sort = Map(args.map, old, new)
    more = {"ways": args.way or list(WAYS)} if args.command == "outcomes" else {}
    report = compare(args.command, Store(out, old, args.old_name), Store(out, new, args.new_name),
                     sort, args.only, **more)
    for text in report.facts:
        print(text)
    for text in report.reads:
        print(f"READ: {text}")
    for code, subject, text in report.fails:
        print(f"FAIL: {code}: {subject}: {text}")
    print(f"{args.command}: " + (f"{len(report.fails)} findings" if report.fails else "the same"))
    return 1 if report.fails else 0


if __name__ == "__main__":
    sys.exit(main())
