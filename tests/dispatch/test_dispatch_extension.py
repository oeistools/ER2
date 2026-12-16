# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``factor(f, extension=alpha)`` over Q(alpha) with PARI's ``nffactor``.

The same answer as ``sympy.factor(f, extension=alpha)``, written the
same way (LANGUAGE.md §7 R2): random polynomials over Q built from
factors over Q(alpha) and their conjugates.
"""

import random

import pytest
import sympy

from er2 import dispatch
from er2.backends import pari_backend

X = sympy.Symbol("x")
ALPHAS = [
    sympy.sqrt(2),
    sympy.sqrt(-3),
    sympy.I,
    sympy.cbrt(3),
    sympy.sqrt(2) + sympy.sqrt(3),
]


def random_polynomial(rnd, alpha):
    """Return a polynomial over Q that factors further over Q(alpha)."""
    f = rnd.choice([1, 2, -3])
    for _ in range(rnd.randint(1, 3)):
        a, b = rnd.randint(-3, 3), rnd.randint(1, 3)
        f *= sympy.expand(sympy.minimal_polynomial(a + b * alpha, X))
    if rnd.random() < 0.5:
        f *= X ** rnd.randint(1, 3) + rnd.randint(-5, 5)
    return sympy.expand(f)


@pytest.mark.parametrize("seed", range(25))
def test_same_form_as_sympy(seed):
    rnd = random.Random(seed)
    alpha = rnd.choice(ALPHAS)
    f = random_polynomial(rnd, alpha)
    assert (
        dispatch.implementation("factor", (f,), {"extension": alpha})
        is pari_backend.factor_extension
    )
    assert dispatch.factor(f, extension=alpha) == sympy.factor(
        f, extension=alpha
    ), (f, alpha)


def test_cases():
    assert str(dispatch.factor(X**2 - 2, extension=[sympy.sqrt(2)])) == (
        "(x - sqrt(2))*(x + sqrt(2))"
    )
    # SymPy's: several generators, a rational "extension", other options
    two = [sympy.sqrt(2), sympy.sqrt(3)]
    for kwargs in ({"extension": two}, {"extension": 1}, {"gaussian": True}):
        assert (
            dispatch.implementation("factor", (X**2 - 2,), kwargs)
            is not pari_backend.factor_extension
        )
    assert dispatch.factor(X**4 - 10 * X**2 + 1, extension=two) == (
        sympy.factor(X**4 - 10 * X**2 + 1, extension=two)
    )


# -- nroots: PARI's polroots, correctly rounded (ARCHITECTURE §3.4) --------


@pytest.mark.parametrize("seed", range(30))
def test_nroots_same_values_and_order_as_sympy(seed):
    rnd = random.Random(seed)
    degree = rnd.randint(1, 12)
    f = sum(rnd.randint(-9, 9) * X**k for k in range(degree)) + X**degree
    f *= rnd.choice([1, 3, sympy.Rational(1, 2)])
    for n in (5, 15, 40):
        assert (
            dispatch.implementation("nroots", (f,), {"n": n})
            is pari_backend.nroots
        )
        assert dispatch.nroots(f, n=n) == sympy.nroots(f, n=n), (f, n)


def test_nroots_cases():
    assert dispatch.nroots(X**2 + 1) == sympy.nroots(X**2 + 1)
    assert dispatch.nroots(X * (X - 2)) == sympy.nroots(X * (X - 2))
    # repeated roots: SymPy does not converge (NoConvergence), PARI answers
    two = sympy.Float(2, 5)
    assert dispatch.nroots(X**3 * (X - 2), n=5) == [0, 0, 0, two]
    assert dispatch.nroots(X - 3) == sympy.nroots(X - 3)
    with pytest.raises(sympy.PolynomialError):  # as SymPy: not a polynomial
        dispatch.nroots(sympy.Integer(7))
    # SymPy's: symbolic coefficients, other options
    y = sympy.Symbol("y")
    assert (
        dispatch.implementation(
            "nroots", (X**2 - 2,), {"n": 15, "maxsteps": 100, "cleanup": True}
        )
        is not pari_backend.nroots
    )
    assert dispatch.nroots(X**2 - 2, maxsteps=100) == sympy.nroots(
        X**2 - 2, maxsteps=100
    )
    assert (
        dispatch.implementation("nroots", (X**2 - y,), {"n": 15})
        is not pari_backend.nroots
    )
