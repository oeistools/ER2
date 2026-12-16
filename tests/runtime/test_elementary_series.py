# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``series`` of elementary SymPy expressions at 0, on PARI (D35a).

On random expressions built from rational polynomials and the functions
PARI expands (``exp``, ``log``, the trigonometric and hyperbolic
functions and their inverses, rational powers), the result is a
``PowerSeries`` with SymPy's text, LaTeX and value; what PARI cannot
give exactly (``log(x)``, ``sqrt(2 + x)``) is SymPy's own answer.
"""

import random

import pytest
import sympy

from er2 import dispatch, printing
from er2.runtime.series import PowerSeries

x = sympy.Symbol("x")
series = dispatch.FUNCTIONS["series"]


@pytest.fixture(autouse=True)
def _er2_printing():
    """Print as ER2 (other tests may uninstall it: notebooks)."""
    printing.install()


def _small(rng):
    """Return a random polynomial with no constant term."""
    return (
        sum(
            sympy.Rational(rng.randint(-3, 3), rng.randint(1, 3)) * x**k
            for k in range(1, rng.randint(1, 3) + 1)
        )
        or x
    )


def _expression(rng, depth=0):
    u = _small(rng)
    choices = [
        lambda: sympy.exp(u),
        lambda: sympy.log(1 + u),
        lambda: sympy.sin(u),
        lambda: sympy.cos(u),
        lambda: sympy.atan(u),
        lambda: sympy.asin(u),
        lambda: sympy.sinh(u),
        lambda: sympy.tanh(u),
        lambda: sympy.atanh(u),
        lambda: sympy.sqrt(1 + u),
        lambda: (1 + u) ** sympy.Rational(1, 3),
    ]
    e = rng.choice(choices)()
    if depth < 1 and rng.random() < 0.6:
        other = _expression(rng, depth + 1)
        e = rng.choice([e + other, e * other, e - other])
    if rng.random() < 0.3:
        e = e / x  # a pole or a cancellation
    return e


@pytest.mark.parametrize("seed", range(60))
def test_matches_sympy_series(seed):
    rng = random.Random(seed)
    e = _expression(rng)
    n = rng.randint(1, 9)
    ours = series(e, x, 0, n)
    theirs = sympy.series(e, x, 0, n)
    assert ours == theirs, (e, n)
    assert str(ours) == str(theirs)
    assert printing.latex(ours) == printing.latex(theirs)


def test_pari_route_returns_a_power_series():
    assert isinstance(series(sympy.log(1 + x + x**2), x, 0, 6), PowerSeries)
    assert isinstance(series(sympy.sin(x) / x, x, 0, 6), PowerSeries)


@pytest.mark.parametrize(
    "e", [sympy.log(x), sympy.sqrt(2 + x), sympy.acos(x), sympy.exp(1 + x)]
)
def test_inexact_cases_are_sympy_answers(e):
    ours = series(e, x, 0, 4)
    assert not isinstance(ours, PowerSeries)
    assert ours == sympy.series(e, x, 0, 4)
