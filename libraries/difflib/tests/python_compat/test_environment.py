"""Sanity check for the interpreter running the pytest process.

The exact-oracle check lives in ``test_differential.py``; this test only guards
against a Python family mismatch in the environment that executes pytest.
"""

from __future__ import annotations

import sys


def test_reference_interpreter_family() -> None:
    # The oracle itself is pinned and verified as CPython 3.12.3 in
    # test_reference_is_exact_cpython_3123. The pytest process may run under a
    # cached 3.12.x interpreter, so this check only asserts the 3.12 family.
    assert sys.version_info[:2] == (3, 12)
