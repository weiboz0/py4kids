"""The Python side of the runner's worker (design 012 D7, plan 104 "Architecture").

The worker loads this module into Pyodide once per worker and calls ``handle(request_json)`` for
every ``run``; it returns the result fields as JSON. It runs under plain CPython too, which is how
``tests/test_runner_harness.py`` checks it. Per request it:

- sets up stdin as CPython holds a piped file (``case_norm.stdin_stream``: a UTF-8 text stream
  with a binary ``.buffer``; ``input()`` reads from it; at end of input ``input()``
  raises ``EOFError`` and ``sys.stdin.read*`` returns ``''``, as in CPython);
- uses one working directory per ``session`` (lesson cells keep the files they write; a check
  gets a fresh one) and writes the mounted ``files`` there;
- installs the ``fake_turtle`` port as ``turtle`` for every run whose source imports turtle;
- captures stdout and stderr (capped), and runs the code as ``__main__`` in the session's module
  (lesson sessions keep it between runs, like a notebook kernel);
- grades a ``fixture`` check with ``outputs_match`` (ported verbatim from ``tools/judge.py``,
  with its "no output" and failed-run rules), an ``asserts`` check one assert at a time (never
  returning assert source), and a ``turtle`` check with the three-part rule;
- runs a ``case`` check (plan cases-001, design 015 D2-D3) through the shared ``case_norm``
  module: the case's files, ``fake_turtle.reset()`` and its prelude (seed, Given block or
  stdin binding, ``turtle_segments`` binding), the redefinition detector (``redefines``, and
  nothing runs), the student's code, an expression case's ``setup`` and ``expr`` with their
  stdout captured apart, and the raw observation (stdout, ``observed``, ``canonical``). The site
  normalises, frames and hashes it; nothing here knows the expected result. A run that carries a
  ``case`` with any other check (the Given panel's Run) gets the prelude only.
- binds a stdin case's input (plan acsl-cases-001) as CPython would see a piped file:
  ``sys.stdin`` is one stream holding ``case_norm.stdin_text`` of the case's lines (passed to
  ``_execute`` as its ``stdin``), and ``input()`` and ``open(0)`` read that same stream
  (``case_norm.stdin_binding``), so ``input()``, ``sys.stdin.readline()``, ``sys.stdin.read()``
  and ``open(0).read()`` mix freely. ``input()`` writes no prompt (D3).

A run that carries ``packages`` (envelope 4, plan aio-005) may use more:

- ``cwd``: the files are mounted at book-root-relative paths and the code runs in that folder;
  ``AIO_BOOK_ROOT`` names the root, which gets the ``syllabus.md`` and ``curriculum/`` markers the
  books' own root search looks for;
- ``echo``: a trailing expression is shown as its ``repr``, as in a notebook;
- matplotlib figures left open are returned as PNG (``images``) and closed; ``figures: false``
  closes them unrendered. ``plt.show()`` does nothing;
- a missing scientific package gets one line saying that this exercise does not provide it;
- ``run_cases`` runs a ``cases`` check: each case as a ``case`` check would, one after another in
  this process, with ``process_state.ProcessState`` restored between them, each outcome handed to the
  worker's callback as it finishes.

A ``cases`` check that carries ``program`` (envelope 5, plan aio-006) is a program item's: its cases are
input sets, graded part by part by ``program_runs`` and ``case_program``. A worker with packages imports
these when it is prepared, any other when the first such check comes.

Process-state isolation is otherwise the runner page's job (a fresh worker per check and per
fixture case), not this module's.
"""

from __future__ import annotations

import ast
import base64
import builtins
import contextlib
import importlib
import importlib.util
import io
import json
import linecache
import math
import os
import re
import shutil
import sys
import traceback
import types

import case_norm
import fake_turtle
import process_state

OUTPUT_CAP = 1_000_000
DETAIL_CAP = 300
SEGMENT_CAP = 10000
FIGURE_CAP = 6
FIGURE_SIDE = 1600
FIGURE_BYTES = 4_000_000
# The import names of the scientific packages (runner/packages.json `provides`), and the package
# each belongs to.
PROVIDED_BY = {
    "matplotlib": "matplotlib",
    "mpl_toolkits": "matplotlib",
    "numpy": "numpy",
    "pandas": "pandas",
    "pylab": "matplotlib",
    "scipy": "scipy",
    "sklearn": "scikit-learn",
}


# --- ported verbatim from tools/judge.py (the parity test compares the source) ---------------


def _output_lines(text: str) -> list[str]:
    lines = [line.rstrip() for line in text.splitlines()]
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def outputs_match(actual: str, expected: str, *, line_exact: bool) -> bool:
    """Judge comparison. Token mode (usaco-bronze's contract) compares whitespace-split tokens.

    Line-exact mode (``acsl`` books, design 009 D4) compares line by line after stripping trailing
    whitespace on each line and ignoring trailing empty lines; everything else must match, so a
    required single line ``15 10 4`` does not accept ``15\n10\n4``.
    """
    if line_exact:
        return _output_lines(actual) == _output_lines(expected)
    return actual.split() == expected.split()


# --- end of the verbatim port --------------------------------------------------------------


class _Capture(io.StringIO):
    """A text stream that keeps at most ``cap`` characters and remembers that it dropped some."""

    def __init__(self, cap: int | None = None):
        super().__init__()
        self.cap = OUTPUT_CAP if cap is None else cap
        self.kept = 0
        self.truncated = False

    def write(self, s):
        if not isinstance(s, str):
            raise TypeError(f"write() argument must be str, not {type(s).__name__}")
        room = self.cap - self.kept
        if len(s) > room:
            self.truncated = True
            part = s[: max(room, 0)]
        else:
            part = s
        self.kept += len(part)
        super().write(part)
        return len(s)


def _short(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= DETAIL_CAP else text[: DETAIL_CAP - 1] + "…"


def _safe_join(root: str, relative: str) -> str:
    """``root/relative`` for a relative path with no dot segment (the envelope's rule), else error."""
    parts = relative.split("/")
    if not relative or any(p == "" or p.startswith(".") for p in parts):
        raise ValueError(f"unsafe file path: {relative!r}")
    return os.path.join(root, *parts)


def _student_traceback(exc: BaseException, filenames: set[str]) -> str:
    """CPython's report of an uncaught exception, without the harness's own frames."""
    if "wide_ints" in _LIBRARY:
        _LIBRARY["wide_ints"].without_frames(exc)
    tb = exc.__traceback__
    while tb is not None and tb.tb_frame.f_code.co_filename not in filenames:
        tb = tb.tb_next
    return "".join(traceback.format_exception(type(exc), exc, tb))


def _not_provided(exc: BaseException) -> str:
    """The line a missing scientific package adds to its traceback, or nothing."""
    if not isinstance(exc, ModuleNotFoundError):
        return ""
    found = re.search(r"No module named '([\w.]+)'", str(exc))
    top = (exc.name or (found[1] if found else "")).partition(".")[0]
    if top not in PROVIDED_BY or top in sys.modules:
        return ""
    return f"This exercise does not provide {PROVIDED_BY[top]}.\n"


def _advice(exc: BaseException) -> str:
    """What an error in a book with packages gets after its traceback, or nothing."""
    wide = _LIBRARY["wide_ints"].hint(exc) if "wide_ints" in _LIBRARY else ""
    return _not_provided(exc) + wide


def _split_echo(code: str, filename: str):
    """``code`` compiled as ``(its statements, its trailing expression)``; the expression is None
    when the last statement is not one, or ends with ``;`` (a notebook shows nothing then)."""
    tree = ast.parse(code, filename)
    last = tree.body[-1] if tree.body else None
    if not isinstance(last, ast.Expr):
        return compile(code, filename, "exec"), None
    lines = code.encode("utf-8").splitlines(keepends=True)
    rest = lines[last.end_lineno - 1][last.end_col_offset :].strip()
    if rest.startswith(b";"):
        return compile(code, filename, "exec"), None
    tree.body.pop()
    return compile(tree, filename, "exec"), compile(ast.Expression(last.value), filename, "eval")


class Harness:
    def __init__(self, root: str, modules: list[str] | None = None):
        self.root = root
        self.sessions: dict[str, types.ModuleType] = {}
        self.cells = 0
        # The process as the worker booted it with its packages (None: without any).
        self.state = None if modules is None else process_state.ProcessState(modules)
        # The modules it booted with (program_runs takes the process's state again after a run).
        self.modules = modules or []
        # The current run's `packages` (None: a run that knows nothing of them).
        self.packages: list[str] | None = None

    def _session(self, session: str, fresh: bool) -> tuple[types.ModuleType, str, bool]:
        cwd = os.path.join(self.root, session)
        new = fresh or session not in self.sessions
        if new:
            module = types.ModuleType("__main__")
            module.__dict__["__builtins__"] = builtins
            self.sessions[session] = module
        os.makedirs(cwd, exist_ok=True)
        return self.sessions[session], cwd, new

    @staticmethod
    def _write_files(cwd: str, files: list[dict]) -> None:
        for file in files:
            path = _safe_join(cwd, file["path"])
            os.makedirs(os.path.dirname(path), exist_ok=True)
            if file["encoding"] == "base64":
                with open(path, "wb") as handle:
                    handle.write(base64.b64decode(file["data"]))
            else:
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write(file["data"])

    def restore(self) -> None:
        """Undo what earlier runs left in this process, their folders and namespaces included."""
        if self.state is None:
            self.state = process_state.ProcessState([])
        self.state.restore(self.root)
        self.sessions.clear()
        shutil.rmtree(self.root, ignore_errors=True)

    @staticmethod
    @contextlib.contextmanager
    def _folder(root: str, request: dict):
        """The folder a run works in: its session's, or the ``cwd`` in it, with the book's layout."""
        cwd = request.get("cwd")
        if cwd is None:
            yield root
            return
        folder = _safe_join(root, cwd)
        os.makedirs(folder, exist_ok=True)
        os.makedirs(os.path.join(root, "curriculum"), exist_ok=True)
        with open(os.path.join(root, "syllabus.md"), "a", encoding="utf-8"):
            pass
        saved = os.environ.get("AIO_BOOK_ROOT")
        os.environ["AIO_BOOK_ROOT"] = root
        try:
            yield folder
        finally:
            if saved is None:
                os.environ.pop("AIO_BOOK_ROOT", None)
            else:
                os.environ["AIO_BOOK_ROOT"] = saved

    def run(self, request: dict, case_done=None) -> dict:
        check = request["check"]
        self.packages = request.get("packages")
        if check is not None and check["kind"] == "cases" and request.get("program") is not None:
            tools = types.SimpleNamespace(Capture=_Capture, traceback=_student_traceback, not_provided=_advice, wide=_LIBRARY.get("wide_ints"))
            programs = _library("program_runs", "case_program")
            self.restore()  # before the check, and not only before its runs: the grader is restored too
            return programs.run(self, request, case_done, tools)
        if check is not None and check["kind"] == "cases":
            return self.run_cases(request, case_done)
        if request.get("isolate"):
            self.restore()
        if check is not None and check["kind"] == "case":
            return self._run_case(request, request.get("case") or {})
        module, root, session_new = self._session(request["session"], fresh=check is not None)
        self._write_files(root, request["files"])
        if request.get("case"):
            self._write_files(root, request["case"].get("files", []))
        with self._folder(root, request) as cwd:
            return self._run_code(request, module, cwd, session_new)

    def _run_code(self, request: dict, module, cwd: str, session_new: bool) -> dict:
        """A run that is not a test case: a lesson block, a practice Run, a graded check."""
        code: str = request["code"]
        check = request["check"]
        case = request.get("case")

        # The turtle port: installed for every run whose source imports turtle; a fresh drawing
        # for every run while it is installed.
        if fake_turtle.imports_turtle(code):
            sys.modules["turtle"] = fake_turtle
        turtle_active = sys.modules.get("turtle") is fake_turtle
        if turtle_active:
            fake_turtle.reset()

        self.cells += 1
        filename = "main.py" if check is not None else f"<cell {self.cells}>"
        out, err = _Capture(), _Capture()
        # The Given panel's Run: the case's prelude (its Given block) first, in its own file, so
        # the student's line numbers match the editor.
        status = self._prelude(module, case, cwd, out, err) if case else "ok"
        if status == "ok":
            # A stdin case's Run (the sample's lines) reads them from sys.stdin as a Check does.
            stdin = request["stdin"]
            if case and "stdin_lines" in case:
                stdin = case_norm.stdin_text(case["stdin_lines"])
            status = self._execute(module, code, filename, stdin, cwd, out, err, echo=bool(request.get("echo")))

        results: list[dict] = []
        if check is not None:
            if check["kind"] == "fixture":
                results.append(self._grade_case(status, out.getvalue(), err.getvalue(), check))
            elif check["kind"] == "asserts":
                try:
                    results.extend(self._grade_asserts(module, check["asserts"], cwd))
                except KeyboardInterrupt:
                    # An assert that hangs (a call into a looping function) uses up the budget.
                    status = "interrupted"
            if check["turtle"]:
                if status != "ok":
                    results.append(
                        {"name": "turtle: runs to the end", "pass": False, "detail": "did not complete"}
                    )
                results.extend(fake_turtle.turtle_rule(fake_turtle.state(), code))

        status, images = self._figures(module, status, request.get("figures") is not False, cwd, err)
        reply = {
            "stdout": out.getvalue(),
            "stderr": err.getvalue(),
            "status": status,
            "results": results,
            "session_new": session_new,
            "truncated": out.truncated or err.truncated,
            "segments": self._segments(turtle_active),
        }
        if images:
            reply["images"] = images
        return reply

    # --- figures (plan aio-005) -----------------------------------------------------------------

    def _figures(self, module, status: str, render: bool, cwd: str, err) -> tuple[str, list[dict]]:
        """Close every open matplotlib figure, first rendering them (unless ``render`` is false or
        the run was interrupted); ``(status, images)``. An error or interrupt while rendering is
        the run's."""
        pyplot = sys.modules.get("matplotlib.pyplot")
        if pyplot is None or not pyplot.get_fignums():
            return status, []
        images: list[dict] = []
        try:
            if render and status != "interrupted":
                numbers = pyplot.get_fignums()
                done, _ = self._guarded(
                    module, lambda: _render(pyplot, numbers, images), set(), "", cwd, _Capture(), err
                )
                if done == "interrupted":
                    return "interrupted", []
                if done == "error":
                    status = "error"
                elif len(numbers) > len(images):
                    rest = len(numbers) - len(images)
                    plots = "1 plot is" if rest == 1 else f"{rest} plots are"
                    err.write(f"{plots} not shown (a run shows at most {FIGURE_CAP} plots, {FIGURE_BYTES // 1_000_000} MB in all).\n")
        finally:
            pyplot.close("all")
        return status, images

    @staticmethod
    def _segments(turtle_active: bool) -> list[dict]:
        if not (turtle_active or sys.modules.get("turtle") is fake_turtle):
            return []
        return [
            {"x1": x1, "y1": y1, "x2": x2, "y2": y2, "color": str(c)[:100], "width": float(w)}
            for x1, y1, x2, y2, c, w in fake_turtle.segments()[:SEGMENT_CAP]
            if _finite(x1, y1, x2, y2) and isinstance(w, (int, float))
        ]

    # --- test cases (plan cases-001) ------------------------------------------------------------

    def _prelude(self, module, case: dict, cwd: str, out, err) -> str:
        """A case's prelude in ``module``: the seed, then the Given block or the stdin binding
        (``input`` and ``open(0)`` reading ``sys.stdin``, which the caller fills with the case's
        lines), then the ``turtle_segments`` binding. The Given block runs as its own file
        (``<given>``), so the student's line numbers are the editor's."""
        source = case_norm.case_prelude(case["n"]) if "n" in case else ""
        block = case.get("given_block") or ""
        if block:
            source += block if block.endswith("\n") else block + "\n"
        if "stdin_lines" in case:
            try:
                case_norm.stdin_text(case["stdin_lines"])  # one line of text per entry
            except case_norm.CaseError as error:
                err.write(f"{error}\n")
                return "error"
            module.__dict__.update(case_norm.stdin_binding())
        if "n" in case and "numpy" in sys.modules:
            sys.modules["numpy"].random.seed(case_norm.case_seed(case["n"]))
        module.__dict__.update(case_norm.turtle_binding(fake_turtle))
        if not source:
            return "ok"
        return self._execute(module, source, "<given>", "", cwd, out, err)

    def run_cases(self, request: dict, case_done) -> dict:
        """A ``cases`` check (design 019 D11): each case in a fresh namespace and folder, the
        process restored between them. Each finished case goes to ``case_done`` at once, as JSON; an
        interrupted one ends the batch and is not reported (its output is the reply's)."""
        reply = {
            "stdout": "",
            "stderr": "",
            "status": "ok",
            "results": [],
            "session_new": True,
            "truncated": False,
            "segments": [],
        }
        for index, case in enumerate(request["cases"]):
            self.restore()
            out = self._run_case({**request, "session": f"{request['session']}-{index}"}, case)
            if out["status"] == "interrupted":
                return {**reply, **{key: out[key] for key in ("stdout", "stderr", "status", "truncated")}}
            case_done(json.dumps({"index": index, "out": out}))
        return reply

    def _run_case(self, request: dict, case: dict) -> dict:
        """One test case in a fresh session (design 015 D3): returns the raw observation."""
        module, root, session_new = self._session(request["session"], fresh=True)
        self._write_files(root, request["files"])
        self._write_files(root, case.get("files", []))
        with self._folder(root, request) as cwd:
            try:
                return self._observe_case(request, case, module, cwd, session_new)
            finally:
                # A case observes text and values; its figures are never shown.
                if "matplotlib.pyplot" in sys.modules:
                    sys.modules["matplotlib.pyplot"].close("all")

    def _observe_case(self, request: dict, case: dict, module, cwd: str, session_new: bool) -> dict:
        code: str = request["code"]
        reply = {
            "stdout": "",
            "stderr": "",
            "status": "ok",
            "results": [],
            "session_new": session_new,
            "truncated": False,
            "segments": [],
        }
        # D2: a student's code that sets a given before reading it would see its own value in
        # every case; it is reported, and nothing runs.
        names = case.get("given_names") or []
        if names:
            redefined = case_norm.redefines(code, names)
            if redefined:
                return {**reply, "redefines": redefined}

        # The recording turtle is module-level: a fresh drawing for every case.
        if fake_turtle.imports_turtle(code) or fake_turtle.imports_turtle(case.get("setup") or ""):
            sys.modules["turtle"] = fake_turtle
        turtle_active = sys.modules.get("turtle") is fake_turtle
        fake_turtle.reset()

        self.cells += 1
        out, err = _Capture(), _Capture()
        status = self._prelude(module, case, cwd, out, err)
        if status == "ok":
            stdin = case_norm.stdin_text(case["stdin_lines"]) if "stdin_lines" in case else ""
            status = self._execute(module, code, "main.py", stdin, cwd, out, err)

        observation = None
        stdout = out.getvalue()
        student_stdout = None
        if status == "ok" and "expr" in case:
            # An expression case: only what setup and expr print is observed; the student's own
            # top-level output is shown, never hashed.
            student_stdout = stdout
            observed_out = _Capture()
            status, canonical = self._evaluate(
                module, case.get("setup") or "", case["expr"], cwd, observed_out, err
            )
            stdout = student_stdout + observed_out.getvalue()
            if status == "ok":
                observation = {"stdout": observed_out.getvalue(), "observed": True, "canonical": canonical}
            truncated = observed_out.truncated
        elif status == "ok" and case.get("observe") is not None:
            # given-values or stdin with observe: the program's stdout, and the observed value.
            status, canonical = self._evaluate(module, "", case["observe"], cwd, out, err, label="<observe>")
            stdout = out.getvalue()
            if status == "ok":
                observation = {"stdout": stdout, "observed": True, "canonical": canonical}
            truncated = False
        else:
            if status == "ok":
                observation = {"stdout": stdout, "observed": False}
            truncated = False

        reply.update(
            stdout=stdout,
            stderr=err.getvalue(),
            status=status,
            truncated=out.truncated or err.truncated or truncated,
            segments=self._segments(turtle_active),
        )
        if observation is not None:
            reply["observation"] = observation
        if student_stdout is not None:
            reply["student_stdout"] = student_stdout
        return reply

    def _evaluate(self, module, setup: str, expr: str, cwd: str, out, err, label: str = "<expr>"):
        """Run ``setup``, then evaluate ``expr`` in ``module``; ``(status, canonical text)``.

        The canonical text is ``case_norm.canonical`` of the value, computed here so a value
        without a value-based repr fails this case with its message.
        """
        names = {"<setup>", label, "main.py", "<given>"}
        _register("<setup>", setup)
        _register(label, expr)

        def action():
            if setup:
                exec(compile(setup, "<setup>", "exec"), module.__dict__)  # noqa: S102 - authored setup
            value = eval(compile(expr, label, "eval"), module.__dict__)
            return case_norm.canonical(value)

        return self._guarded(module, action, names, "", cwd, out, err, exit_ok=False)

    def _execute(self, module, code, filename, stdin, cwd, out, err, echo=False) -> str:
        """Run ``code`` as ``__main__``; the status is ``ok``, ``error`` or ``interrupted``."""
        _register(filename, code)
        module.__dict__["__file__"] = os.path.join(cwd, "main.py")

        def action():
            compiled, shown = _split_echo(code, filename) if echo else (compile(code, filename, "exec"), None)
            exec(compiled, module.__dict__)  # noqa: S102 - running student code is the point
            if shown is not None:
                value = eval(shown, module.__dict__)
                if value is not None:
                    out.write(f"{value!r}\n")

        # The student's frames: their own file, and a case's Given block before it.
        return self._guarded(module, action, {filename, "main.py", "<given>"}, stdin, cwd, out, err)[0]

    def _guarded(self, module, action, filenames, stdin, cwd, out, err, exit_ok=True):
        """Call ``action`` as ``__main__`` with the run's streams and directory; returns
        ``(status, its value)``, the status ``ok``, ``error`` or ``interrupted``."""
        saved = (sys.stdin, sys.stdout, sys.stderr, sys.modules.get("__main__"), os.getcwd())
        status = "ok"
        value = None
        try:
            sys.stdin, sys.stdout, sys.stderr = case_norm.stdin_stream(stdin), out, err
            sys.modules["__main__"] = module
            os.chdir(cwd)
            if cwd not in sys.path:
                sys.path.insert(0, cwd)
            try:
                value = action()
            except SystemExit as stop:
                # As CPython: None or 0 is success; an int is the exit status; anything else is
                # printed to stderr with status 1. An expression that exits returned nothing.
                if exit_ok and (stop.code is None or stop.code == 0):
                    status = "ok"
                else:
                    status = "error"
                    if not exit_ok:
                        err.write("SystemExit: the program stopped before giving a value\n")
                    elif not isinstance(stop.code, int):
                        err.write(f"{stop.code}\n")
            except KeyboardInterrupt:
                status = "interrupted"
                err.write("KeyboardInterrupt\n")
            except BaseException as exc:  # noqa: BLE001 - every student error is reported
                status = "error"
                err.write(_student_traceback(exc, filenames))
                if self.packages is not None:
                    err.write(_advice(exc))
        except KeyboardInterrupt:
            status = "interrupted"
        finally:
            for stream in (out, err):
                # Flushing a capture never fails; restore the real streams.
                stream.flush()
            sys.stdin, sys.stdout, sys.stderr = saved[0], saved[1], saved[2]
            if saved[3] is not None:
                sys.modules["__main__"] = saved[3]
            try:
                os.chdir(saved[4])
            except OSError:
                pass
        return status, value

    @staticmethod
    def _grade_case(status: str, stdout: str, stderr: str, check: dict) -> dict:
        """One fixture case, by ``tools/judge.py``'s ``_run_case`` rules."""
        if status == "interrupted":
            return {"name": "case", "pass": False, "detail": "time limit"}
        if status != "ok":
            last = stderr.strip().splitlines()[-1] if stderr.strip() else "error"
            return {"name": "case", "pass": False, "detail": _short(f"failed: {last}")}
        if stdout.strip() == "":
            return {"name": "case", "pass": False, "detail": "no output"}
        if not outputs_match(stdout, check["expected"], line_exact=check["match"] == "line"):
            return {"name": "case", "pass": False, "detail": "wrong output"}
        return {"name": "case", "pass": True, "detail": ""}

    def _grade_asserts(self, module, asserts: list[str], cwd: str) -> list[dict]:
        """Each shipped assert alone in the student's namespace; never echoes assert source."""
        verdicts = []
        for number, source in enumerate(asserts, start=1):
            name = f"assert {number}"
            filename = f"<{name}>"
            saved = (sys.stdin, sys.stdout, sys.stderr, os.getcwd())
            try:
                sys.stdin, sys.stdout, sys.stderr = io.StringIO(""), _Capture(), _Capture()
                os.chdir(cwd)
                try:
                    exec(compile(source, filename, "exec"), module.__dict__)  # noqa: S102 - shipped asserts
                    verdicts.append({"name": name, "pass": True, "detail": ""})
                except AssertionError:
                    verdicts.append({"name": name, "pass": False, "detail": "assertion failed"})
                except KeyboardInterrupt:
                    raise
                except BaseException as exc:  # noqa: BLE001 - one assert's error never stops the rest
                    message = str(exc)
                    detail = type(exc).__name__ + (f": {message}" if message else "")
                    verdicts.append({"name": name, "pass": False, "detail": _short(detail)})
            finally:
                sys.stdin, sys.stdout, sys.stderr = saved[0], saved[1], saved[2]
                try:
                    os.chdir(saved[3])
                except OSError:
                    pass
        return verdicts


def _png_size(png: bytes) -> tuple[int, int]:
    return int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")


def _render(pyplot, numbers: list[int], images: list[dict]) -> None:
    """Append figures ``numbers`` to ``images``, in order, until a cap is met. Each is cropped to
    its content, as a notebook shows it."""
    size = 0
    for number in numbers[:FIGURE_CAP]:
        figure = pyplot.figure(number)
        dpi = figure.dpi
        side = max(figure.get_size_inches()) * dpi
        while True:
            if side > FIGURE_SIDE:
                dpi *= 0.99 * FIGURE_SIDE / side
            buffer = io.BytesIO()
            figure.savefig(buffer, format="png", dpi=dpi, bbox_inches="tight")
            png = buffer.getvalue()
            width, height = _png_size(png)
            side = max(width, height)
            if side <= FIGURE_SIDE:
                break
        size += len(png)
        if size > FIGURE_BYTES:
            return
        images.append({"png": base64.b64encode(png).decode("ascii"), "width": width, "height": height})


def _register(filename: str, source: str) -> None:
    """Make ``source`` the text tracebacks show for ``filename``."""
    linecache.cache[filename] = (len(source), None, source.splitlines(keepends=True), filename)


def _finite(*values) -> bool:
    return all(isinstance(v, (int, float)) and math.isfinite(v) for v in values)


def _library(name: str, *needs: str):
    """The module ``name`` that lies beside this one, after the ones that it imports, loaded once. The
    worker takes this folder off ``sys.path``; in the repository ``case_program`` is in tools/aio."""
    for each in (*needs, name):
        if each not in _LIBRARY:
            here = os.path.dirname(os.path.abspath(__file__))
            folders = (here, os.path.join(here, "..", "..", "tools", "aio"))
            path = next(path for folder in folders if os.path.isfile(path := os.path.join(folder, f"{each}.py")))
            spec = importlib.util.spec_from_file_location(each, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[each] = module
            spec.loader.exec_module(module)
            _LIBRARY[each] = module
        sys.modules[each] = _LIBRARY[each]
    return _LIBRARY[name]


_LIBRARY: dict[str, types.ModuleType] = {}
_HARNESS: Harness | None = None
_ROOT = "/home/pyodide/sessions"


def prepare(modules_json: str, imported=None, root: str = _ROOT) -> None:
    """In a worker booted with packages, before it is sealed: import their modules and record the
    process, so a run's own ``import`` costs nothing and ``restore`` can come back to it.
    ``imported`` is called after each module."""
    global _HARNESS
    modules = json.loads(modules_json)
    os.environ["MPLBACKEND"] = "Agg"
    for name in modules:
        importlib.import_module(name)
        if imported is not None:
            imported()
    if "matplotlib.pyplot" in sys.modules:
        from matplotlib import figure, pyplot

        pyplot.switch_backend("agg")
        # The harness shows the open figures itself, after the run.
        pyplot.show = lambda *args, **kwargs: None
        figure.Figure.show = lambda self, *args, **kwargs: None
    if "numpy" in sys.modules:
        _library("wide_ints").install()  # before the clean process is recorded, as NumPy's own
    _library("program_runs", "case_program")  # the books that use packages have program checks
    _HARNESS = Harness(root, modules)


def handle(request_json: str, root: str = _ROOT, case_done=None) -> str:
    """The worker's entry point: one ``run`` request (the envelope fields) in, result fields out."""
    global _HARNESS
    if _HARNESS is None or _HARNESS.root != root:
        _HARNESS = Harness(root)
    return json.dumps(_HARNESS.run(json.loads(request_json), case_done))


def handle_cases(request_json: str, case_done) -> str:
    """``handle`` for a ``cases`` check: each finished case goes to ``case_done`` as JSON."""
    return handle(request_json, case_done=case_done)
