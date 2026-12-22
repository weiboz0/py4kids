"""Run a generator family confined (design 018 D10): the parent's side of `child.py`.

The child's directory holds only the sampler, the generator modules and the request. The request
carries the item's `params`, `example`, `statement_md` and the seeds, and never an answer. The
repository is not on the child's path: `-S` leaves out site-packages (and with it the editable
install), `-P` the script's own directory.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from tools.export.probe import sandbox_env

HERE = Path(__file__).parent
TIMEOUT_S = 20


def run_family(package: Path, request: dict, timeout_s: float = TIMEOUT_S) -> tuple[dict, list[str]]:
    """The child's reply to `request` for a family of the generator `package`, and the problems (a
    refused event, an error, a crash or a timeout). The reply is only for use without problems."""
    with tempfile.TemporaryDirectory(prefix="py4kids-variants-") as made:
        work = Path(made).resolve()
        (work / "variants").mkdir()
        for module in sorted(package.glob("*.py")):
            shutil.copyfile(module, work / "variants" / module.name)
        for name in ("draw.py", "child.py"):
            shutil.copyfile(HERE / name, work / name)
        (work / "request.json").write_text(json.dumps(request), encoding="utf-8")
        try:
            done = subprocess.run([sys.executable, "-S", "-P", "-B", "child.py"], cwd=work,
                                  env=sandbox_env(), stdin=subprocess.DEVNULL,
                                  capture_output=True, text=True, timeout=timeout_s, check=False)
        except subprocess.TimeoutExpired:
            return {}, [f"the generator ran over {timeout_s:g} s"]
        answer = work / "reply.json"
        if done.returncode != 0 or not answer.is_file():
            last = (done.stderr.strip().splitlines() or ["no error output"])[-1]
            return {}, [f"the generator process failed (exit {done.returncode}): {last}"]
        reply = json.loads(answer.read_text(encoding="utf-8"))
    problems = [f"the generator is confined and may not use {what}"
                for what in dict.fromkeys(reply["violations"])]
    if "error" in reply:
        problems.append(f"the generator failed: {reply['error']}")
    return reply, problems
