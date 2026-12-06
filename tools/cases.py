"""A unit's `cases.yaml`: the ten test cases of each exercise (design 015 D1-D3; plan cases-001).

The file sits beside the unit's `exercises.ipynb`:

```yaml
complete: true            # false only during a pilot
exercises:
  5: {given: [score], cases: [{score: 95}, {score: 85}, ...]}          # case 1 = the worked sample
  12: {cases: [{setup: "pts = [(1, 2), (0, 1)]", expr: "closest_point(pts, (0, 0)) is pts[1]"}]}
  30: {stdin: true, cases: [["Sam"], ...], observe: "count", files: {"scores.txt": "3\\n5\\n"}}
  9: {given: [n], cases: [...], unreachable: [{line: "else:", reason: "..."}]}
try-its: {}               # reserved for tryit-001
```

Each entry has exactly one form:

- **given-values** (`given: [names]`): each case maps exactly the declared names to values with
  a Python literal form;
- **expression** (neither `given` nor `stdin`): each case is `{expr}` or `{setup, expr}`;
- **stdin** (`stdin: true`): each case is a list of input lines (strings, one line each).

Every entry has exactly 10 distinct cases. `files:` (relative path to text) is allowed on every
form, `observe:` (an expression) on given-values and stdin entries, and `unreachable:` (each
`{line, reason}`) on every form.

This phase is the loader: `load_cases` returns the parsed entries and a list of shape findings
(`FAIL: <scope>: <detail>` lines, as the other checks print). The CI rules that run the reference
solution (`cases-check`) come in plan cases-001 Phase B.
"""

from __future__ import annotations

import ast
import importlib.util
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

CASES_FILE = "cases.yaml"
CASE_COUNT = 10
FORMS = ("given-values", "expression", "stdin")
TOP_KEYS = {"complete", "exercises", "try-its"}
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
class CaseFile:
    complete: bool | None
    exercises: dict[int, CaseEntry]
    try_its: dict[str, CaseEntry]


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


def _literal_value(value: object) -> bool:
    """True when `value` has a Python literal form that round-trips (what a given can hold)."""
    try:
        text = repr(value)
        return _case_norm.canonical(ast.literal_eval(text)) == _case_norm.canonical(value)
    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
        return False


def _case_identity(form: str, case: object) -> str | None:
    try:
        if form == "stdin":
            return _case_norm.canonical(tuple(case))  # type: ignore[arg-type]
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
    try_its = data.get("try-its", {})
    if not isinstance(try_its, dict):
        findings.append(_fail(scope, "`try-its` must be a mapping"))
    elif try_its:
        findings.append(_fail(scope, "`try-its` is reserved for tryit-001 and must be empty"))
    return CaseFile(complete=complete, exercises=exercises, try_its={}), findings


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
