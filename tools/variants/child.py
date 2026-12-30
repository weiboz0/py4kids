"""The confined child of `tools.variants.confine` (design 018 D10). Never imported.

It runs in a temporary directory that holds only this file, `draw.py`, the book's generator modules
(`variants/`) and `request.json`, on an interpreter whose path is the standard library, and writes
`reply.json`. An audit hook checks every path a generator opens, lists or imports against that
directory and the standard library, and refuses to start a process or load a C library. A refusal is
recorded in the reply too, so a generator that catches the exception still fails.

The hook catches **accidental reuse** of a verifier by a cooperative author; it is not a security
sandbox (the threat model the author accepted on 2026-12-22).
"""

import importlib
import json
import os
import sys

PATH_EVENTS = {"open": 0, "os.listdir": 0, "os.scandir": 0, "glob.glob": 0, "import": 1}
REFUSED_EVENTS = {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn",
                  "os.fork", "os.forkpty", "ctypes.dlopen"}


class ConfinementError(PermissionError):
    pass


def confine(allowed: list[str], violations: list[str]) -> None:
    """Install the audit hook: `allowed` are the only trees a path may resolve into."""
    roots = [os.path.realpath(path) for path in allowed]

    def refuse(what: str):
        violations.append(what)
        raise ConfinementError(f"a generator may not use {what}")

    def hook(event, args):
        if event in REFUSED_EVENTS:
            refuse(event)
        if event not in PATH_EVENTS:
            return
        path = args[PATH_EVENTS[event]]
        if path is None and event != "import":
            path = "."  # os.listdir() and os.scandir() of the current directory
        if path is None or isinstance(path, int):  # a built-in import; an open descriptor
            return
        real = os.path.realpath(os.fsdecode(path))
        if not any(real == root or real.startswith(root + os.sep) for root in roots):
            refuse(f"{event} on {real}")

    sys.addaudithook(hook)


def guarded(call, *args) -> dict:
    """`{"result": …}`, or `{"error": …}` when the call raises or its result is not JSON."""
    try:
        result = call(*args)
        json.dumps(result)
    except Exception as error:  # noqa: BLE001 - the parent reports it as a finding
        return {"error": f"{type(error).__name__}: {error}"}
    return {"result": result}


def evaluate(family, values, params: dict, invariants: list[str]) -> dict:
    """The invariants that fail on `values`, then (when all hold) the answer and, from a family with
    `key`, the text that two orders of one question share."""
    failed = [name for name in invariants if not family.INVARIANTS[name](values, params)]
    found = {"values": values, "failed": failed,
             "answer": None if failed else family.answer(values, params)}
    if not failed and hasattr(family, "key"):
        found["key"] = family.key(values, params)
    return found


def respond(request: dict, sampler) -> dict:
    family = getattr(importlib.import_module(f"variants.{request['module']}"), request["family"])
    params, invariants = request["params"], request["invariants"]
    unknown = [name for name in invariants if name not in family.INVARIANTS]
    if unknown:
        return {"error": f"the family has no invariant {', '.join(unknown)}"}

    def judge(values) -> dict:
        return evaluate(family, values, params, invariants)

    reply = {"draws": [guarded(lambda seed=seed: judge(family.sample(sampler(seed), params)))
                       for seed in request["seeds"]]}
    if "example" in request:
        reply["check_params"] = guarded(family.check_params, request["example"], params,
                                        request["statement_md"])
        reply["example"] = guarded(judge, request["example"])
        reply["boundaries"] = guarded(lambda: [judge(v) for v in family.boundaries(params)])
    return reply


def main() -> None:
    work = os.getcwd()
    with open("request.json", encoding="utf-8") as handle:
        request = json.load(handle)
    library = list(sys.path)
    # `variants/` too, so a module may import a sibling as `import base` or `from .base import …`.
    sys.path[:0] = [work, os.path.join(work, "variants")]
    from draw import Draw  # before the hook: importing `random` opens /dev/urandom

    violations: list[str] = []
    confine([work, *library], violations)
    outcome = guarded(respond, request, Draw)
    reply = outcome.get("result", outcome)
    reply["violations"] = violations
    with open("reply.json", "w", encoding="utf-8") as handle:
        json.dump(reply, handle)


if __name__ == "__main__":
    main()
