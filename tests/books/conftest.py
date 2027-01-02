"""The tests of the real books (plan sep-020).

This is the one place that says where the shared test helpers are: the tests here import them from
that folder by their plain names.
"""

import sys
from pathlib import Path

SHARED_TESTS = Path(__file__).resolve().parents[1]
if str(SHARED_TESTS) not in sys.path:
    sys.path.insert(0, str(SHARED_TESTS))
