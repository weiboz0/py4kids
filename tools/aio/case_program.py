"""The program cases' module is part of the code runner: runner/py/case_program.py (plan sep-003).

Importing this name gives that module itself. It answers to the plain name `case_program` too, by
which the program text that `case_runs` generates finds it.
"""

import importlib.util
import sys
from pathlib import Path

_PATH = Path(__file__).resolve().parents[2] / "runner" / "py" / "case_program.py"
_SPEC = importlib.util.spec_from_file_location(__name__, _PATH)
_MODULE = importlib.util.module_from_spec(_SPEC)
sys.modules[__name__] = sys.modules["case_program"] = _MODULE
_SPEC.loader.exec_module(_MODULE)
