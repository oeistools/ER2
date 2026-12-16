# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Equal values hash equal, before and after SymPy loads.

ER2 values compare equal to their SymPy forms, so they must hash as
them; and a hash must not change when SymPy is imported later, or a set
built before would lose its values.  Each case runs in a fresh
interpreter, where SymPy is not loaded yet.
"""

import subprocess
import sys

import pytest

CASES = [
    "quadratic.sqrt(2)",
    "quadratic.I",
    "1 + quadratic.sqrt(3) / 2",
    "real.from_fraction(Fraction(1, 3), 53)",
    "symbol('x') ** 2 + 1",
    "symbol('x')",
]

PROGRAM = """
import sys
from fractions import Fraction
from er2.runtime import quadratic, real
from er2.runtime.rational import symbol
value = {case}
first = hash(value)
members = {{value}}
import sympy
assert hash(value) == first, "the hash changed when SymPy loaded"
assert value in members
form = sympy.sympify(value)
assert value == form and hash(value) == hash(form)
"""


@pytest.mark.parametrize("case", CASES)
def test_hash_is_stable_and_matches_sympy(case):
    result = subprocess.run(
        [sys.executable, "-c", PROGRAM.format(case=case)],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
