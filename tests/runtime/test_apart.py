# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``apart`` of ER2 rational functions on PARI (D35d), against SymPy's.

On random rational functions over Q (repeated and irreducible factors,
non-monic ones, a polynomial part) the result has SymPy's text, LaTeX,
SymPy form and value, and computes as the function itself.
"""

import random

import pytest
import sympy

from er2 import dispatch, printing
from er2.runtime.rational import PartialFractions, RationalFunction, symbol

x, y = symbol("x"), symbol("y")
X = sympy.Symbol("x")
apart = dispatch.FUNCTIONS["apart"]


@pytest.fixture(autouse=True)
def _er2_printing():
    """Print as ER2 (other tests may uninstall it: notebooks)."""
    printing.install()


def _polynomial(rng, degree):
    f = 0
    for k in range(degree + 1):
        f = f + rng.randint(-4, 4) * x**k
    return f + rng.randint(1, 3) * x ** (degree + 1)


def _case(rng):
    den = 1
    for _ in range(rng.randint(1, 3)):
        den = den * _polynomial(rng, rng.randint(0, 2)) ** rng.randint(1, 3)
    return _polynomial(rng, rng.randint(0, 6)) / den


@pytest.mark.parametrize("seed", range(80))
def test_matches_sympy_apart(seed):
    f = _case(random.Random(seed))
    ours = apart(f, x)
    theirs = sympy.apart(sympy.sympify(f), X)
    assert str(ours) == str(theirs), f
    assert printing.latex(ours) == printing.latex(theirs)
    assert sympy.sympify(ours) == theirs
    assert ours == f


def test_value_and_arithmetic():
    f = 1 / ((x - 1) * (2 * x + 1))
    p = apart(f, x)
    assert isinstance(p, PartialFractions)
    assert str(p) == "-2/(3*(2*x + 1)) + 1/(3*(x - 1))"
    assert p == f
    s = p + 1
    assert isinstance(s, RationalFunction) and not isinstance(
        s, PartialFractions
    )
    assert s == f + 1


def test_polynomials_and_other_symbols():
    assert apart(x**2 + 1, x) == x**2 + 1
    g = apart(1 / ((x - y) * (x + 1)), x)
    assert not isinstance(g, PartialFractions)
    assert (
        sympy.simplify(
            sympy.sympify(g) - 1 / ((X - sympy.Symbol("y")) * (X + 1))
        )
        == 0
    )
