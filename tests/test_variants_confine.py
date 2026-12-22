"""A generator runs confined (design 018 D10; plan sav-001 Part 1.6)."""

from pathlib import Path

import pytest
from variants_helpers import FLIP, SAMPLE, build, family, only

from tools.variants import confine

ROOT = Path(__file__).resolve().parents[1]


def test_an_ordinary_generator_may_use_the_standard_library_and_a_sibling(tmp_path):
    package = tmp_path / "variants"
    package.mkdir()
    (package / "base.py").write_text("def digits(value):\n    return '10'[int(value)]\n")
    top = ("from fractions import Fraction\nimport itertools\nimport re\n"
           "from .base import digits\nimport base\nassert base.digits('0') == '1'\n")
    made, problems = build(tmp_path, family(SAMPLE, "''.join(map(digits, values['x']))", top=top))
    assert problems == []
    assert len(made.variants) == 9


@pytest.mark.parametrize(("top", "sample", "refused"), [
    # A path put together at run time, which no scan of literals can see.
    ("import os", "{'x': open(os.sep.join(['', *REPO, 'books.yaml'])).read()}", "open on "),
    ("import os", "{'x': str(os.listdir(os.sep.join(['', *REPO])))}", "os.listdir on "),
    ("import os", "{'x': str(list(os.scandir(os.sep.join(['', *REPO]))))}", "os.scandir on "),
    ("import glob, os", "{'x': str(glob.glob(os.sep.join(['', *REPO, '*'])))}", "glob.glob on "),
    ("import subprocess", "{'x': subprocess.run(['true']).args[0]}", "subprocess.Popen"),
    ("import os", "{'x': str(os.system('true'))}", "os.system"),
    ("import os", "{'x': str(os.fork())}", "os.fork"),
    ("import os", "{'x': str(os.forkpty())}", "os.forkpty"),
    ("import os", "{'x': str(os.posix_spawn('/bin/true', ['true'], {}))}", "os.posix_spawn"),
    ("import os", "{'x': str(os.execv('/bin/true', ['true']))}", "os.exec"),
    ("import ctypes", "{'x': str(ctypes.CDLL('libc.so.6'))}", "ctypes.dlopen"),
])
def test_each_refused_event_fails(tmp_path, top, sample, refused):
    repo = f"{top}\nREPO = {list(ROOT.parts[1:])!r}\n"
    made, problems = build(tmp_path, family(sample, FLIP, top=repo))
    assert made is None
    # `glob.glob` also lists the directory; each event is a finding of its own.
    assert problems[0].startswith(f"the generator is confined and may not use {refused}")


def test_a_caught_refusal_still_fails(tmp_path):
    top = ("def peek():\n    try:\n        return open('/etc/hostname').read()\n"
           "    except Exception:\n        return ''\n")
    code = family(f"{{**{SAMPLE}, **({{}} if peek() else {{}})}}", FLIP, top=top)
    assert only(build(tmp_path, code)[1]) == (
        "the generator is confined and may not use open on /etc/hostname")


def test_a_verifier_cannot_be_imported(tmp_path):
    """The repository is not on the child's path, and putting it there is refused."""
    for name in ("tools.variants.draw", "nbformat"):
        problem = only(build(tmp_path, family(SAMPLE, FLIP, top=f"import {name}"))[1])
        assert problem.startswith("the generator failed: ModuleNotFoundError")
    verify = ROOT / "acsl/units/unit-05-bit-string-flicking/assets/verify"
    top = f"import sys\nsys.path.insert(0, {str(verify)!r})\nimport bsf_eval\n"
    problems = build(tmp_path, family(SAMPLE, FLIP, top=top))[1]
    assert problems[0].startswith("the generator is confined and may not use os.listdir on "
                                  f"{verify}")


def test_a_generator_that_hangs_or_crashes_fails(tmp_path, monkeypatch):
    crash = family(SAMPLE, FLIP, top="import os\nos._exit(3)")
    assert only(build(tmp_path, crash)[1]).startswith("the generator process failed (exit 3)")
    monkeypatch.setattr(confine.run_family, "__defaults__", (0.5,))
    hang = family(SAMPLE, FLIP, top="while True:\n    pass")
    assert only(build(tmp_path, hang)[1]) == "the generator ran over 0.5 s"


def test_the_request_never_carries_an_answer(tmp_path, monkeypatch):
    from tools.variants import build as build_module

    requests = []

    def spy(package, request):
        requests.append(request)
        return confine.run_family(package, request)

    monkeypatch.setattr(build_module, "run_family", spy)
    _, problems = build(tmp_path, canonical="0101")  # an authored answer the generator disagrees with
    assert "not the authored answer" in only(problems)
    assert requests and all(
        set(request) == {"module", "family", "params", "invariants", "example", "statement_md",
                         "seeds"} and "0101" not in repr({**request, "seeds": []})
        for request in requests)
