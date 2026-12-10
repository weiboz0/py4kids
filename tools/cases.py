"""A unit's `cases.yaml`: the ten test cases of each exercise (design 015 D1-D3; plan cases-001).

The file sits beside the unit's `exercises.ipynb`:

```yaml
complete: true            # false only during a pilot
exercises:
  5: {given: [score], cases: [{score: 95}, {score: 85}, ...]}          # case 1 = the worked sample
  12: {cases: [{setup: "pts = [(1, 2), (0, 1)]", expr: "closest_point(pts, (0, 0)) is pts[1]"}]}
  30: {stdin: true, cases: [["Sam"], ...], observe: "count", files: {"scores.txt": "3\\n5\\n"}}
  9: {given: [n], cases: [...], unreachable: [{line: "else:", reason: "..."}]}
try-its:                  # the lesson's Try-its, by Try-it id (plan tryit-001)
  u03l020: {concept: if-statement, given: [temp], cases: [{temp: 30}, ...]}
  u01l012: {concept: print, check: expected-output}
try-its-complete: true    # optional: every introduced concept has its Try-it (the book flag
                          # try_its_complete overrides false)
```

Each entry has exactly one form:

- **given-values** (`given: [names]`): each case maps exactly the declared names to values with
  a Python literal form;
- **expression** (neither `given` nor `stdin`): each case is `{expr}` or `{setup, expr}`;
- **stdin** (`stdin: true`): each case is a list of input lines (strings, one line each).

Every entry has exactly 10 distinct cases. `files:` (relative path to text) is allowed on every
form, `observe:` (an expression) on given-values and stdin entries, and `unreachable:` (each
`{line, reason}`) on every form.

`load_cases` returns the parsed entries and a list of shape findings (`FAIL: <scope>: <detail>`
lines, as the other checks print). A given value may be written `"py: <literal>"` for a value YAML
cannot spell, such as a tuple (`decode_given`).

`cases_findings` is `cases-check` (plan cases-001 Phase B.3), for books with the `test_cases`
flag; it also runs the Try-it enumerator and rules of `tools.tryits` on every unit. In a unit whose `cases.yaml` has `complete: true`, every case-able exercise (any check but
`predict` and `self-check`) has an entry; with `complete: false` only the listed entries are
checked. A `predict` item takes no entry; any other item may take one (a `self-check` item that
reads `input()` or draws with turtle becomes case-checked by its stdin or `observe:` entry, which
the site then uses in place of the self-check). Each entry is run on the reference solution (`tools.export.answers.case_runs`) and must
pass the eight rules of design 015 D3:

1. exactly 10 distinct cases (the loader);
2. the transformed solution runs clean, and the same on two runs, on all 10;
3. every declared given is read in the task region;
4. the 10 observations are not all identical;
5. coverage: the 10 runs together execute every executable line (`co_lines`, traced with
   `sys.settrace`) of the measured region (the task region of a given-values or stdin entry; the
   function and method bodies of an expression entry), less the `unreachable:` lines;
6. the declared givens are the first assignments of the solution's leading run, in the starter's
   order, and case 1 is the starter's worked sample;
7. the reference task region passes the redefinition detector (`redefines`);
8. an expression entry's `setup` rebinds every global its `expr` reads (other than the solution's
   own functions, classes and imports).

A stdin entry is allowed only on an exercise whose concepts include `input` (D3).

**Try-its** (design 015 D4; plan tryit-001 Phase A.3). `try-its:` maps each Try-it id (its
`try-it` lesson cell's id) to `concept:` (one concept id) plus either a case form (any of the
three forms above, with the same keys) or, for D4's single-check concepts only, `check:` with no
cases: `expected-output` for `print` and `string-literal`, `self-check` for `run-program`,
`comment` and `naming` (the schema's names). `try-its-complete: true` asks that every introduced
concept of the unit has its Try-it (the staged completeness rule). In a book with the registry
flag `try_its_complete` (plan tryit-004 Phase 0) the rule holds for every unit, `false` and a
unit with no `cases.yaml` included. The Try-it rules of cases-check
(the one-to-one match, D3's rules, the starter rules) are in `tools.tryits`.
"""

from __future__ import annotations

import ast
import importlib.util
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

CASES_FILE = "cases.yaml"
CASE_COUNT = 10
FORMS = ("given-values", "expression", "stdin")
TOP_KEYS = {"complete", "exercises", "try-its", "try-its-complete"}
# D4's single-check Try-its (the complete list): concept -> its check kind.
SINGLE_CHECK_TRYITS = {
    "print": "expected-output", "string-literal": "expected-output",
    "run-program": "self-check", "comment": "self-check", "naming": "self-check",
}
TRYIT_CHECKS = ("expected-output", "self-check")
TRYIT_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")  # an nbformat cell id
ENTRY_KEYS = {
    "given-values": {"given", "cases", "observe", "files", "unreachable"},
    "expression": {"cases", "files", "unreachable"},
    "stdin": {"stdin", "cases", "observe", "files", "unreachable"},
}
EXPRESSION_CASE_KEYS = {"setup", "expr"}
UNREACHABLE_KEYS = {"line", "reason"}

_CASE_NORM_PATH = Path(__file__).resolve().parents[1] / "runner" / "py" / "case_norm.py"


def load_case_norm():
    """`runner/py/case_norm.py`, loaded under a unique module name (it can never shadow this
    module, and the runner's copy is the one module both runtimes use)."""
    spec = importlib.util.spec_from_file_location("py4kids_case_norm", _CASE_NORM_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_case_norm = load_case_norm()


@dataclass
class CaseEntry:
    """One exercise's (or, later, Try-it's) parsed entry."""

    key: str
    form: str
    cases: list[Any]
    given: list[str] = field(default_factory=list)
    observe: str | None = None
    files: dict[str, str] = field(default_factory=dict)
    unreachable: list[dict[str, str]] = field(default_factory=list)


@dataclass
class TryItEntry:
    """One Try-it's `cases.yaml` entry: its declared `concept`, and either `check: "cases"` with
    its case `entry`, or a single check (`expected-output` or `self-check`) with no entry."""

    id: str
    key: str
    concept: str
    check: str
    entry: CaseEntry | None = None


@dataclass
class CaseFile:
    complete: bool | None
    exercises: dict[int, CaseEntry]
    try_its: dict[str, TryItEntry]
    try_its_complete: bool = False


def _fail(scope: str, detail: str) -> str:
    return f"FAIL: {scope}: {detail}"


def _form(entry: dict) -> str | None:
    has_given, has_stdin = "given" in entry, "stdin" in entry
    if has_given and has_stdin:
        return None
    if has_given:
        return "given-values"
    if has_stdin:
        return "stdin"
    return "expression"


def _parses(text: object, mode: str) -> bool:
    if not isinstance(text, str) or not text.strip():
        return False
    try:
        ast.parse(text, mode=mode)
    except SyntaxError:
        return False
    return True


def _safe_path(path: object) -> bool:
    """The runner's file rule (`harness._safe_join`): relative, no empty or dot segment."""
    if not isinstance(path, str) or not path or path.startswith("/") or "\\" in path:
        return False
    return all(part and not part.startswith(".") for part in path.split("/"))


PY_LITERAL = "py:"


def decode_given(value: object) -> object:
    """A given value as `cases.yaml` writes it. YAML has no tuple, so a string starting with
    `py:` is the Python literal after it (`"py: (1, 2)"` is the tuple `(1, 2)`); every other
    value is itself. Raises `ValueError` when the text after `py:` is not a literal."""
    if isinstance(value, str) and value.startswith(PY_LITERAL):
        try:
            return ast.literal_eval(value[len(PY_LITERAL):].strip())
        except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError) as error:
            raise ValueError(f"{value!r} is not a Python literal") from error
    return value


def _literal_value(value: object) -> bool:
    """True when `value` has a Python literal form that round-trips (what a given can hold)."""
    try:
        value = decode_given(value)
        text = repr(value)
        return _case_norm.canonical(ast.literal_eval(text)) == _case_norm.canonical(value)
    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
        return False


def _case_identity(form: str, case: object) -> str | None:
    try:
        if form == "stdin":
            return _case_norm.canonical(tuple(case))  # type: ignore[arg-type]
        if form == "given-values" and isinstance(case, dict):
            return _case_norm.canonical({k: decode_given(v) for k, v in case.items()})
        return _case_norm.canonical(case)
    except (ValueError, TypeError):
        return None


def _check_cases(scope: str, form: str, given: list[str], cases: object) -> list[str]:
    findings: list[str] = []
    if not isinstance(cases, list):
        return [_fail(scope, "`cases` must be a list")]
    if len(cases) != CASE_COUNT:
        findings.append(_fail(scope, f"has {len(cases)} cases, needs exactly {CASE_COUNT}"))
    for n, case in enumerate(cases, start=1):
        where = f"{scope} case {n}"
        if form == "given-values":
            if not isinstance(case, dict):
                findings.append(_fail(where, "a given-values case maps each given to a value"))
                continue
            keys = set(case)
            if keys != set(given):
                findings.append(_fail(where, f"gives {sorted(map(str, keys))}, "
                                             f"the entry declares {sorted(given)}"))
            for name, value in case.items():
                if not _literal_value(value):
                    findings.append(_fail(where, f"{name!r} has no Python literal form: "
                                                 f"{value!r}"))
        elif form == "expression":
            if not isinstance(case, dict) or "expr" not in case:
                findings.append(_fail(where, "an expression case is {expr} or {setup, expr}"))
                continue
            extra = set(case) - EXPRESSION_CASE_KEYS
            if extra:
                findings.append(_fail(where, f"unknown keys {sorted(map(str, extra))}"))
            if not _parses(case["expr"], "eval"):
                findings.append(_fail(where, "`expr` is not one Python expression"))
            if "setup" in case and not _parses(case["setup"], "exec"):
                findings.append(_fail(where, "`setup` is not Python code"))
        else:
            if not isinstance(case, list) or not all(
                    isinstance(line, str) and "\n" not in line and "\r" not in line
                    for line in case):
                findings.append(_fail(where, "a stdin case is a list of one-line strings"))
    identities = [_case_identity(form, case) for case in cases]
    seen: dict[str, int] = {}
    for n, identity in enumerate(identities, start=1):
        if identity is None:
            continue
        if identity in seen:
            findings.append(_fail(scope, f"case {n} repeats case {seen[identity]}"))
        else:
            seen[identity] = n
    return findings


def _check_entry(scope: str, raw: object) -> tuple[CaseEntry | None, list[str]]:
    if not isinstance(raw, dict):
        return None, [_fail(scope, "an entry must be a mapping")]
    form = _form(raw)
    if form is None:
        return None, [_fail(scope, "an entry has one form: `given` and `stdin` together")]
    findings: list[str] = []
    extra = set(raw) - ENTRY_KEYS[form]
    if extra:
        findings.append(_fail(scope, f"keys not allowed in the {form} form: "
                                     f"{sorted(map(str, extra))}"))
    if "cases" not in raw:
        findings.append(_fail(scope, "missing `cases`"))
    given: list[str] = []
    if form == "given-values":
        names = raw["given"]
        if (not isinstance(names, list) or not names
                or not all(isinstance(n, str) and n.isidentifier() for n in names)):
            findings.append(_fail(scope, "`given` must be a non-empty list of names"))
        elif len(set(names)) != len(names):
            findings.append(_fail(scope, "`given` repeats a name"))
        else:
            given = list(names)
    if form == "stdin" and raw["stdin"] is not True:
        findings.append(_fail(scope, "`stdin` must be `true`"))
    observe = raw.get("observe")
    if "observe" in raw and not _parses(observe, "eval"):
        findings.append(_fail(scope, "`observe` is not one Python expression"))
    files = raw.get("files", {})
    if not isinstance(files, dict):
        findings.append(_fail(scope, "`files` maps a relative path to its text"))
        files = {}
    for path, text in files.items():
        if not _safe_path(path) or not isinstance(text, str):
            findings.append(_fail(scope, f"`files`: {path!r} must be a safe relative path to text"))
    unreachable = raw.get("unreachable", [])
    if not isinstance(unreachable, list):
        findings.append(_fail(scope, "`unreachable` is a list of {line, reason}"))
        unreachable = []
    for item in unreachable:
        if (not isinstance(item, dict) or set(item) != UNREACHABLE_KEYS
                or not all(isinstance(item[k], str) and item[k].strip() for k in UNREACHABLE_KEYS)):
            findings.append(_fail(scope, "each `unreachable` item is {line, reason}, both text"))
    if "cases" in raw and (form != "given-values" or given):  # bad `given` is reported above
        findings += _check_cases(scope, form, given, raw["cases"])
    cases = raw.get("cases") if isinstance(raw.get("cases"), list) else []
    entry = CaseEntry(key=scope, form=form, cases=list(cases), given=given,
                      observe=observe if isinstance(observe, str) else None,
                      files={k: v for k, v in files.items() if isinstance(v, str)},
                      unreachable=[u for u in unreachable if isinstance(u, dict)])
    return entry, findings


def parse_cases(data: object, scope: str) -> tuple[CaseFile | None, list[str]]:
    """The parsed `cases.yaml` content `data` (already YAML-loaded), and its shape findings."""
    if not isinstance(data, dict):
        return None, [_fail(scope, "cases.yaml must be a mapping")]
    findings: list[str] = []
    extra = set(data) - TOP_KEYS
    if extra:
        findings.append(_fail(scope, f"unknown top-level keys {sorted(map(str, extra))}"))
    complete = data.get("complete")
    if not isinstance(complete, bool):
        findings.append(_fail(scope, "`complete` must be true or false"))
        complete = None
    exercises: dict[int, CaseEntry] = {}
    raw_exercises = data.get("exercises")
    if not isinstance(raw_exercises, dict):
        findings.append(_fail(scope, "`exercises` must map exercise numbers to entries"))
        raw_exercises = {}
    for number, raw in raw_exercises.items():
        if isinstance(number, bool) or not isinstance(number, int) or number < 1:
            findings.append(_fail(scope, f"exercise key {number!r} is not an exercise number"))
            continue
        entry, entry_findings = _check_entry(f"{scope} exercise {number}", raw)
        findings += entry_findings
        if entry is not None:
            exercises[number] = entry
    try_its: dict[str, TryItEntry] = {}
    raw_try_its = data.get("try-its", {})
    if raw_try_its is None:
        raw_try_its = {}
    if not isinstance(raw_try_its, dict):
        findings.append(_fail(scope, "`try-its` must be a mapping"))
        raw_try_its = {}
    for tryit_id, raw in raw_try_its.items():
        if not isinstance(tryit_id, str) or not TRYIT_ID.fullmatch(tryit_id):
            findings.append(_fail(scope, f"Try-it key {tryit_id!r} is not a cell id"))
            continue
        entry, entry_findings = _check_tryit(f"{scope} try-it {tryit_id}", tryit_id, raw)
        findings += entry_findings
        if entry is not None:
            try_its[tryit_id] = entry
    try_its_complete = data.get("try-its-complete", False)
    if not isinstance(try_its_complete, bool):
        findings.append(_fail(scope, "`try-its-complete` must be true or false"))
        try_its_complete = False
    return CaseFile(complete=complete, exercises=exercises, try_its=try_its,
                    try_its_complete=try_its_complete), findings


def _check_tryit(scope: str, tryit_id: str, raw: object) -> tuple[TryItEntry | None, list[str]]:
    """One `try-its:` entry: `concept:` plus a case form, or `check:` for a single-check concept."""
    if not isinstance(raw, dict):
        return None, [_fail(scope, "a Try-it entry must be a mapping")]
    concept = raw.get("concept")
    if not isinstance(concept, str) or not concept.strip():
        return None, [_fail(scope, "a Try-it entry needs `concept:`, one concept id")]
    if "check" in raw:
        check = raw["check"]
        findings = []
        extra = set(raw) - {"concept", "check"}
        if extra:
            findings.append(_fail(scope, f"a single-check Try-it takes no other keys: "
                                         f"{sorted(map(str, extra))}"))
        if check not in TRYIT_CHECKS:
            return None, [*findings, _fail(scope, f"`check` is one of {', '.join(TRYIT_CHECKS)}, "
                                                  f"not {check!r}")]
        if concept not in SINGLE_CHECK_TRYITS:
            return None, [*findings, _fail(scope, f"only D4's single-check concepts "
                                                  f"({', '.join(SINGLE_CHECK_TRYITS)}) take "
                                                  f"`check:`; {concept} needs a case form")]
        if SINGLE_CHECK_TRYITS[concept] != check:
            findings.append(_fail(scope, f"a {concept} Try-it is checked by "
                                         f"{SINGLE_CHECK_TRYITS[concept]}, not {check}"))
        return TryItEntry(tryit_id, scope, concept, check), findings
    body = {k: v for k, v in raw.items() if k != "concept"}
    entry, findings = _check_entry(scope, body)
    if entry is None:
        return None, findings
    return TryItEntry(tryit_id, scope, concept, "cases", entry), findings


def load_cases(path: Path) -> tuple[CaseFile | None, list[str]]:
    """Load and shape-check one unit's `cases.yaml`: (the parsed file, its findings).

    A missing file is `(None, [])`: the unit has no cases yet and behaves as before.
    """
    path = Path(path)
    scope = str(path)
    if not path.is_file():
        return None, []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        return None, [_fail(scope, f"not valid YAML: {error}")]
    return parse_cases(data, scope)


def unit_cases(unit_dir: Path) -> tuple[CaseFile | None, list[str]]:
    """`load_cases` on the unit's `cases.yaml`."""
    return load_cases(Path(unit_dir) / CASES_FILE)


# --- cases-check (plan cases-001 Phase B.3) --------------------------------------------------------

FLAG = "test_cases"
TRYITS_COMPLETE_FLAG = "try_its_complete"
CASE_FILENAME = "<case>"
SINGLE_CHECK_KINDS = ("predict", "self-check")


def _executable_lines(program: str) -> tuple[set[int], set[int]]:
    """(every executable line of `program`, the lines of its function and method bodies), from
    the compiled code objects' line tables (`co_lines`): `else:`, comments and blank lines are
    never executable."""
    import types

    code = compile(program, CASE_FILENAME, "exec")
    every: set[int] = set()
    bodies: set[int] = set()

    def visit(co: types.CodeType, top: bool) -> None:
        lines = {line for _start, _end, line in co.co_lines() if line}
        every.update(lines)
        if not top and co.co_name != "<genexpr>" and not _is_class_body(co):
            bodies.update(lines - {co.co_firstlineno})
        for const in co.co_consts:
            if isinstance(const, types.CodeType):
                visit(const, False)

    visit(code, True)
    return every, bodies


def _is_class_body(co) -> bool:
    return "__qualname__" in co.co_names and "__module__" in co.co_names


def _given_span(solution: str, names: list[str]) -> int:
    """The last line of the solution's leading given statements (0 without givens)."""
    if not names:
        return 0
    tree = ast.parse(solution)
    return max(stmt.end_lineno or stmt.lineno for stmt in tree.body[:len(names)])


def _loads(source: str, first_line: int) -> set[str]:
    """Names loaded anywhere in the top-level statements of `source` that start after line
    `first_line` (the task region)."""
    tree = ast.parse(source)
    return {node.id for stmt in tree.body if stmt.lineno > first_line
            for node in ast.walk(stmt) if isinstance(node, ast.Name)
            and isinstance(node.ctx, ast.Load)}


def _task_region(solution: str, end: int) -> str:
    """The solution with its given lines blanked (line numbers kept)."""
    lines = solution.split("\n")
    return "\n".join([""] * end + lines[end:])


def _definitions(solution: str) -> set[str]:
    tree = ast.parse(solution)
    names: set[str] = set()
    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(stmt.name)
        elif isinstance(stmt, (ast.Import, ast.ImportFrom)):
            names |= {(alias.asname or alias.name).split(".")[0] for alias in stmt.names}
    return names


def entry_rule_findings(item, entry: CaseEntry, runs=None) -> list[str]:
    """Rules 2-8 for one exercise's entry (rule 1 is the loader's), on the reference solution."""
    from tools.export import answers

    scope = entry.key
    norm = _case_norm
    try:
        solution = answers.case_solution(item)
    except ValueError as error:
        return [str(error)]
    try:
        ast.parse(solution)
    except SyntaxError as error:
        return [_fail(scope, f"the reference solution does not parse: {error.msg}")]
    findings: list[str] = []
    end = 0
    if entry.form == "given-values":
        # Rule 6: the declared givens lead the solution, in the starter's order; case 1 is the
        # starter's worked sample.
        try:
            starter_values = norm.given_values(item.starter, entry.given)
            norm.replace_given(solution, entry.given,
                               {name: starter_values[name] for name in entry.given})
            end = _given_span(solution, entry.given)
        except norm.CaseError as error:
            return [_fail(scope, f"rule 6: {error}")]
        if entry.cases and isinstance(entry.cases[0], dict):
            first = {k: decode_given(v) for k, v in entry.cases[0].items()}
            if norm.canonical(first) != norm.canonical(starter_values):
                findings.append(_fail(scope, "rule 6: case 1 is not the starter's worked sample "
                                             f"({norm.canonical(starter_values)})"))
        # Rule 3: every given is read in the task region.
        unread = [n for n in entry.given
                  if n not in _loads(norm.strip_top_level_asserts(solution), end)]
        if unread:
            findings.append(_fail(scope, f"rule 3: the task never reads the given(s) "
                                         f"{', '.join(unread)}"))
        # Rule 7: the reference task region does not redefine its givens.
        redefined = norm.redefines(_task_region(norm.strip_top_level_asserts(solution), end),
                                   entry.given)
        if redefined:
            findings.append(_fail(scope, f"rule 7: the reference solution sets "
                                         f"{', '.join(redefined)} itself before reading it"))
    if entry.form == "stdin" and "input" not in item.concepts:
        findings.append(_fail(scope, "a stdin entry needs an exercise whose concepts include "
                                     "`input`"))
    if entry.form == "expression":
        # Rule 8: setup rebinds every global expr reads (the solution's own definitions aside).
        own = _definitions(solution)
        unbound: dict[str, list[int]] = {}
        for n, case in enumerate(entry.cases, start=1):
            if not isinstance(case, dict) or "expr" not in case:
                continue
            try:
                read = set(norm.globals_read(case["expr"])) - own
                bound = set(norm.globals_bound(case.get("setup") or ""))
            except norm.CaseError as error:
                findings.append(_fail(scope, f"case {n}: {error}"))
                continue
            for name in sorted(read - bound):
                unbound.setdefault(name, []).append(n)
        for name, numbers in unbound.items():
            findings.append(_fail(scope, f"rule 8: the setup of case(s) "
                                         f"{', '.join(map(str, numbers))} does not rebind "
                                         f"`{name}`, which the expr reads"))
    try:
        runs = runs if runs is not None else answers.case_runs(item, entry)
    except ValueError as error:
        return [*findings, str(error)]
    # Rule 2: every case runs clean (and stable).
    for run in runs:
        if run.status != "ok":
            findings.append(_fail(scope, f"rule 2: case {run.n}: the reference solution gives "
                                         f"{run.status}: {run.detail}"))
    if any(run.status != "ok" for run in runs):
        return findings
    # Rule 4: the 10 results are not all identical.
    fmt = answers.case_format({})  # identity of results ignores the item's case folding
    observations = {answers.case_observation(run, fmt) for run in runs}
    if len(runs) > 1 and len(observations) == 1:
        findings.append(_fail(scope, "rule 4: all the cases give the same result"))
    # Rule 5: coverage of the measured region.
    program = runs[0].program
    every, bodies = _executable_lines(program)
    region = bodies if entry.form == "expression" else {line for line in every if line > end}
    source_lines = program.split("\n")
    excused: set[int] = set()
    for excuse in entry.unreachable:
        text = excuse.get("line", "").strip()
        matched = {i for i, line in enumerate(solution.split("\n"), start=1)
                   if line.strip() == text}
        if not matched:
            findings.append(_fail(scope, f"rule 5: unreachable line {text!r} is not in the "
                                         "solution"))
        excused |= matched
    ran = set().union(*(run.lines for run in runs))
    missed = sorted(region - ran - excused)
    if missed:
        shown = "; ".join(f"line {line}: {source_lines[line - 1].strip()}" for line in missed[:5])
        findings.append(_fail(scope, f"rule 5: the cases never run {len(missed)} line(s) of the "
                                     f"solution ({shown})"))
    return findings


def _unit_findings(root: Path, book: str, unit_dir: Path) -> list[str]:
    from tools.export.classify import item_kind
    from tools.export.items import entry_items
    from tools.tryits import tryit_findings, unit_tryits

    parsed, findings = unit_cases(unit_dir)
    tryits, match = unit_tryits(root, book, unit_dir)
    findings += match
    findings += tryit_findings(root, book, unit_dir, tryits, parsed)
    if parsed is None:
        return findings
    items = {item.number: item for item in entry_items(root, book, unit_dir, "unit")
             if item.mode == "exercise"}
    kinds = {number: item_kind(root, book, item)[0] for number, item in items.items()}
    scope = f"{unit_dir.name}/{CASES_FILE}"
    for number in sorted(parsed.exercises):
        if number not in items:
            findings.append(_fail(scope, f"exercise {number} is not an exercise of the unit"))
        elif kinds[number] == "predict":
            findings.append(_fail(scope, f"exercise {number} is a predict item and takes no "
                                         "cases"))
    if parsed.complete:
        for number in sorted(items):
            if kinds[number] not in SINGLE_CHECK_KINDS and number not in parsed.exercises:
                findings.append(_fail(scope, f"complete: true but exercise {number} "
                                             f"({kinds[number]}) has no cases"))
    for number in sorted(parsed.exercises):
        if number in items and kinds[number] != "predict":
            findings += entry_rule_findings(items[number], parsed.exercises[number])
    return findings


def cases_findings(root: Path, book: str, unit: str | None = None) -> list[str]:
    """`cases-check`: every unit `cases.yaml` of a `test_cases` book, its completeness and the
    eight case rules. A `cases.yaml` in a book without the flag fails."""
    from tools.books import book_flag
    from tools.notebooks import unit_dirs

    units, findings = unit_dirs(root, book, unit)
    if findings:
        return findings
    from tools.tryits import has_tryits

    flagged = book_flag(root, book, FLAG)
    # Book-wide Try-it completeness (plan tryit-004 Phase 0.3): every unit is visited, straight
    # to `_unit_findings` (whose loader reports a malformed cases.yaml), never through the
    # `has_tryits` probe.
    complete = flagged and book_flag(root, book, TRYITS_COMPLETE_FLAG)
    for unit_dir in units:
        if complete:
            findings += _unit_findings(Path(root), book, unit_dir)
            continue
        has_cases, tryits = (unit_dir / CASES_FILE).is_file(), has_tryits(unit_dir)
        if not has_cases and not tryits:
            continue
        if not flagged:
            what = "cases.yaml" if has_cases else "Try-its"
            findings.append(_fail(unit_dir.name, f"{what} need{'s' if has_cases else ''} the "
                                                 f"{FLAG!r} book flag"))
            continue
        findings += _unit_findings(Path(root), book, unit_dir)
    return findings
