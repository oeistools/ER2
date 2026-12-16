# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``integrate`` of ER2 rational functions on PARI (D36a).

On random rational functions over Q whose denominator factors have
degree at most 2, the antiderivative differentiates back to the
integrand and differs from SymPy's by a constant (as D27f); without
``log`` or ``atan`` terms it is an ER2 rational function.
"""

import random

import pytest
import sympy

from er2 import dispatch, printing
from er2.runtime.rational import RationalFunction, symbol

x = symbol("x")
X = sympy.Symbol("x")
integrate = dispatch.FUNCTIONS["integrate"]


@pytest.fixture(autouse=True)
def _er2_printing():
    """Print as ER2 (other tests may uninstall it: notebooks)."""
    printing.install()


def _case(rng):
    den = 1
    for _ in range(rng.randint(1, 3)):
        if rng.random() < 0.5:
            factor = rng.randint(1, 3) * x - rng.randint(-4, 4)
        else:  # complex roots: b^2 < 4ac
            a, b = rng.randint(1, 3), rng.randint(-3, 3)
            factor = a * x**2 + b * x + (b * b // (4 * a) + rng.randint(1, 4))
        den = den * factor ** rng.randint(1, 3)
    num = sum(rng.randint(-5, 5) * x**k for k in range(rng.randint(0, 5)))
    return (num + 1) / den


@pytest.mark.parametrize("seed", range(60))
def test_antiderivative_matches_sympy_up_to_a_constant(seed):
    f = _case(random.Random(seed))
    ours = sympy.sympify(integrate(f, x))
    assert sympy.simplify(sympy.diff(ours, X) - sympy.sympify(f)) == 0
    theirs = sympy.integrate(sympy.sympify(f), X)
    # a constant: its derivative vanishes (logs of 3*x + 4 and x + 4/3
    # differ by log(3), which simplify does not always see)
    assert sympy.simplify(sympy.diff(ours - theirs, X)) == 0


@pytest.mark.parametrize(
    ("f", "text"),
    [
        (1 / (x**3 - 1), None),
        ((x**4 + 1) / (x**2 + 1), "x^3/3 - x + 2*atan(x)"),
        (1 / (x**2 + 1) ** 3, None),
        ((x + 3) / ((x - 1) ** 2 * (x**2 + 2 * x + 3)), None),
    ],
)
def test_same_text_as_sympy(f, text):
    printing.install()  # another test may have uninstalled it
    ours = integrate(f, x)
    assert str(ours) == str(sympy.integrate(sympy.sympify(f), X))
    if text:
        assert str(ours) == text


def test_rational_antiderivatives_need_no_sympy_types():
    for f in (1 / x**2, x**2 + 1, (2 * x + 1) / (x**2 + x + 1) ** 2):
        assert isinstance(integrate(f, x), RationalFunction)


def test_simplify_is_sympys_when_sympy_is_installed():
    """D40 changes nothing with SymPy: its form, not the lowest terms."""
    import warnings

    from er2 import config

    f = (3 * x + 5) / (2 * x**2 + 2)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", config.ER2PerformanceWarning)
        assert str(f.simplify()) == "(3*x + 5)/(2*(x^2 + 1))"
        assert str(dispatch.simplify(f)) == "(3*x + 5)/(2*(x^2 + 1))"
