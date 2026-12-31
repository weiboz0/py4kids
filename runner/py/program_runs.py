"""Program checks in the runner's worker (plan aio-006 Phase A2; design 019 D3, D11).

``run`` answers a ``cases`` check that carries ``program``. What a program case means, how its values
are written and what a student is told are in ``case_program`` (``tools/aio/case_program.py``), the
same file that the exporter runs. This module is its ``Hooks`` in the worker: streams, folders, the
state of the process, and the handing over of each outcome.

- Nothing runs when an input was changed, code is too deep to read or a ban is broken: the reply carries
  ``problems``. A program that puts an input's printed value back is found out after its run: the check
  ends there, with the same reply.
- Each program run starts as a ``cases`` case does: the process restored, a fresh namespace, a fresh
  folder with the request's files, the working folder and ``AIO_BOOK_ROOT``. An item's argument sets
  share the run on the printed data, so between them the process goes back to what it was when that
  run ended.
- Each part goes to ``emit`` as ``{index, outcome}`` when it is known, and each set as ``{index, out}``
  with all its ``outcomes``. ``stdout`` and ``stderr`` are the program's own; what a part prints is
  dropped. The presence checks come last, in the reply.
- A ``KeyboardInterrupt`` (the budget or the Stop button) ends the check: the unfinished set has no
  ``out``, and the parts already handed over stand.

``harness`` imports this module in a worker with packages, or when it is first needed: a Python book's
worker never does.
"""

from __future__ import annotations

import contextlib
import dataclasses
import json
import os
import sys

import case_norm
import case_program
import process_state

# The envelope's limits (runner/src/envelope.ts LIMITS).
TEXT_CAP = 22_000
DETAIL_CAP = 2000
NAME_CAP = 1000
PROBLEM_CAP = 100
FILES = {case_program.EDITOR_FILE, case_program.GIVEN_FILE}


class _Hooks(case_program.Hooks):
    def __init__(self, harness, request: dict, tools) -> None:
        self.harness, self.request, self.tools = harness, request, tools
        self.folder = contextlib.ExitStack()
        self.runs = 0
        self.cwd = harness.root
        self.after: process_state.ProcessState | None = None
        self.begin()

    def begin(self) -> None:
        """A new set: its own output."""
        self.out, self.err = self.tools.Capture(), self.tools.Capture()

    def module(self):
        """The namespace of a new run, in a clean process and a folder of its own."""
        self.close()
        self.harness.restore()
        self.after = None
        self.runs += 1
        module, root, _new = self.harness._session(f"{self.request['session']}-{self.runs}", fresh=True)
        self.harness._write_files(root, self.request["files"])
        self.cwd = self.folder.enter_context(self.harness._folder(root, self.request))
        module.__dict__["__file__"] = os.path.join(self.cwd, "main.py")
        return module

    def close(self) -> None:
        self.folder.close()

    def settle(self) -> None:
        """Before an argument set: the process as the shared run left it."""
        if self.after is None:
            self.after = process_state.ProcessState(self.harness.modules)
        else:
            self.after.restore(self.harness.root)

    def guard(self, stage: str, module, action):
        """Call ``action`` as ``__main__`` with the run's streams and folder; exceptions pass through."""
        shown = stage == "run"
        out, err = (self.out, self.err) if shown else (self.tools.Capture(), self.tools.Capture())
        saved = (sys.stdin, sys.stdout, sys.stderr, sys.modules.get("__main__"), os.getcwd())
        try:
            sys.stdin, sys.stdout, sys.stderr = case_norm.stdin_stream(""), out, err
            sys.modules["__main__"] = module
            os.chdir(self.cwd)
            if self.cwd not in sys.path:
                sys.path.insert(0, self.cwd)
            return action()
        except KeyboardInterrupt:
            raise
        except BaseException as exc:
            clean = isinstance(exc, SystemExit) and exc.code in (None, 0)
            if shown and not clean:
                err.write(self.tools.traceback(exc, FILES))
                if self.request.get("packages") is not None:
                    err.write(self.tools.not_provided(exc))
            raise
        finally:
            sys.stdin, sys.stdout, sys.stderr = saved[:3]
            if saved[3] is not None:
                sys.modules["__main__"] = saved[3]
            with contextlib.suppress(OSError):
                os.chdir(saved[4])
            if "matplotlib.pyplot" in sys.modules:
                sys.modules["matplotlib.pyplot"].close("all")


def _outcome(outcome, wide) -> dict:
    """An outcome's fields; ``wide`` is ``wide_ints`` where it is loaded."""
    fields = dataclasses.asdict(outcome)
    if wide is not None and wide.refused(fields["detail"]):
        fields["detail"] = f"{fields['detail']}. {wide.HINT}"
    return {**fields, "text": fields["text"][:TEXT_CAP], "detail": fields["detail"][:DETAIL_CAP]}


def _problem(problem) -> dict:
    fields = dataclasses.asdict(problem)
    return {**fields, "name": fields["name"][:NAME_CAP], "message": fields["message"][:DETAIL_CAP]}


def run(harness, request: dict, emit, tools) -> dict:
    """A program check's reply. ``tools`` are the harness's own ``Capture``, ``traceback`` and
    ``not_provided``, and ``wide_ints`` where it is loaded."""
    reply = {"stdout": "", "stderr": "", "status": "ok", "results": [], "session_new": True,
             "truncated": False, "segments": []}
    program = request["program"]
    hooks = _Hooks(harness, request, tools)
    try:
        cases = [case_program.Case.read(case) for case in request["cases"]]
        session = case_program.Session(case_program.Submission(
            program["given"], request["code"], tuple(
                case_program.Placeholder(item["target"], item["source"])
                for item in program.get("placeholders", []))), hooks)
        if problems := session.problems(cases, program.get("forbid", [])):
            return {**reply, "problems": [_problem(problem) for problem in problems[:PROBLEM_CAP]]}
        for index, case in enumerate(cases):
            hooks.begin()
            started = session.start(case)
            if not case.replace:
                hooks.settle()
            outcomes = []
            for outcome in session.grade(started, case):
                outcomes.append(_outcome(outcome, tools.wide))
                emit(json.dumps({"index": index, "outcome": outcomes[-1]}))
            emit(json.dumps({"index": index, "out": {
                **reply, "stdout": hooks.out.getvalue(), "stderr": hooks.err.getvalue(),
                "status": "ok" if started.error is None else "error",
                "truncated": hooks.out.truncated or hooks.err.truncated, "outcomes": outcomes}}))
        hooks.begin()
        return {**reply, "presence": [
            _outcome(outcome, tools.wide) for outcome in session.presence(program.get("presence", []))]}
    except case_program.InputError as error:  # the program put an input's printed value back
        return {**reply, "problems": [_problem(problem) for problem in error.problems[:PROBLEM_CAP]]}
    except case_program.CaseError as error:  # an authored case that cannot be used: never graded
        return {**reply, "status": "error", "stderr": f"{error}\n"}
    except KeyboardInterrupt:
        return {**reply, "status": "interrupted", "stdout": hooks.out.getvalue(),
                "stderr": hooks.err.getvalue() + "KeyboardInterrupt\n",
                "truncated": hooks.out.truncated or hooks.err.truncated}
    finally:
        hooks.close()
