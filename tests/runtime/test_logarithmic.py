# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``LogarithmicFunction``: ``integrate`` with ``log``/``atan`` (D39).

On random rational functions whose antiderivative has ``log`` or
``atan`` terms, the value prints and writes LaTeX as SymPy does the
same expression, equals it, and differentiates back to the integrand
on PARI; sums and exact multiples stay in the type.
"""

import pickle
import random
from fractions import Fraction

import pytest
import sympy

from er2 import dispatch, printing
from er2.runtime.logarithmic import LogarithmicFunction
from er2.runtime.rational import symbol

x, y = symbol("x"), symbol("y")
X = sympy.Symbol("x")
integrate = dispatch.FUNCTIONS["integrate"]
diff = dispatch.FUNCTIONS["diff"]


@pytest.fixture(autouse=True)
def _er2_printing():
    printing.install()


def _case(rng):
    den = 1
    for _ in range(rng.randint(1, 3)):
        kind = rng.random()
        if kind < 0.35:
            factor = rng.randint(1, 4) * x - rng.randint(-4, 4)
        elif kind < 0.65:  # real roots (D41): b^2 > 4ac, often irrational
            a, b = rng.randint(1, 4), rng.randint(-5, 5)
            factor = a * x**2 + b * x - rng.randint(1, 6)
        else:  # complex roots: b^2 < 4ac
            a, b = rng.randint(1, 4), rng.randint(-5, 5)
            factor = a * x**2 + b * x + (b * b // (4 * a) + rng.randint(1, 6))
        den = den * factor ** rng.randint(1, 3)
    num = sum(rng.randint(-5, 5) * x**k for k in range(rng.randint(0, 5)))
    return (num + Fraction(rng.randint(1, 5), rng.randint(1, 3))) / den


def _antiderivatives(count, seed):
    rng = random.Random(seed)
    found = []
    while len(found) < count:
        f = _case(rng)
        big_f = integrate(f, x)
        if isinstance(big_f, LogarithmicFunction):
            found.append((f, big_f))
    return found


@pytest.mark.parametrize("seed", range(6))
def test_text_latex_and_value_are_sympys(seed):
    for f, big_f in _antiderivatives(25, seed):
        expr = sympy.sympify(big_f)
        assert str(big_f) == printing.er2_str(expr), f
        assert printing.latex(big_f) == sympy.latex(expr), f
        assert big_f == expr
        assert sympy.simplify(sympy.diff(expr, X) - sympy.sympify(f)) == 0


@pytest.mark.parametrize("seed", range(3))
def test_the_derivative_is_the_integrand(seed):
    for f, big_f in _antiderivatives(25, 100 + seed):
        assert big_f.diff(x) == f
        assert diff(big_f, x) == f
        assert big_f.diff(x, 2) == f.diff(x)
        assert big_f.diff(y) == 0


def test_same_text_as_sympys_integrate():
    for f in (
        1 / (x**2 - 2),  # D41: real irrational roots
        (x + 1) / (x**2 - 2),
        1 / (2 * x**2 + 2 * x - 1),
        (3 * x + 1) / (2 * x**2 + 2 * x - 1) ** 2,
        1 / (3 - x**2),
        1 / (x**3 - 1),
        1 / (x**2 - 1),
        (x + 3) / ((x - 1) ** 2 * (x**2 + 2 * x + 3)),
        1 / (4 * x**2 + 4 * x + 5),
        1 / x + 1 / (x + 1) ** 2,
    ):
        assert str(integrate(f, x)) == printing.er2_str(
            sympy.integrate(sympy.sympify(f), X)
        )


def test_arithmetic_stays_in_the_type():
    big_f, big_g = integrate(1 / (x**2 - 1), x), integrate(1 / (x**2 + 1), x)
    assert str(big_f + big_g) == "log(x - 1)/2 - log(x + 1)/2 + atan(x)"
    assert str(2 * big_f) == "log(x - 1) - log(x + 1)"
    assert str(big_f / 2 - 1) == "log(x - 1)/4 - log(x + 1)/4 - 1"
    assert str(big_f + 1 / x) == "log(x - 1)/2 - log(x + 1)/2 + 1/x"
    assert big_f - big_f == 0 and 0 * big_f == 0
    assert isinstance(big_f + big_g, LogarithmicFunction)
    assert (big_f + big_g) - big_g == big_f
    assert big_f * x == sympy.sympify(big_f) * X  # leaves the type: SymPy
    with pytest.raises(ZeroDivisionError):
        big_f / 0


def test_equality_hash_and_pickle():
    big_f = integrate(1 / (x**3 - 1), x)
    assert big_f == integrate(1 / (x**3 - 1), x)
    assert big_f != integrate(1 / (x**3 + 1), x)
    assert big_f != 1 and big_f != x
    assert hash(big_f) == hash(sympy.sympify(big_f))
    assert pickle.loads(pickle.dumps(big_f)) == big_f
    assert str(pickle.loads(pickle.dumps(big_f))) == str(big_f)


@pytest.mark.filterwarnings("ignore::er2.config.ER2PerformanceWarning")
def test_anything_else_is_sympys():
    big_f = integrate(1 / (x**2 + 1), x)
    assert big_f.subs(X, 1) == sympy.pi / 4
    assert abs(float(big_f.subs(X, 1)) - 0.7853981633974483) < 1e-15
    assert sympy.limit(sympy.sympify(big_f), X, sympy.oo) == sympy.pi / 2
