# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``factor`` of a rational function: PARI against SymPy (D34 step 2a)."""

import random

import pytest
import sympy

from er2 import prelude
from er2.backends import pari_rational
from er2.printing import er2_str, latex
from er2.runtime.rational import FactoredForm

NS = prelude.namespace()
exec('x, y, z = symbols("x y z")', NS)
X = (NS["x"], NS["y"], NS["z"])


def _poly(rng, variables):
    f = 0
    for _ in range(rng.randint(1, 3)):
        term = rng.randint(-4, 4) or 1
        for v in X[:variables]:
            term = term * v ** rng.randint(0, 2)
        f = f + term
    return f


def _cases(seed, count):
    rng = random.Random(seed)
    for _ in range(count):
        variables = rng.randint(1, 3)
        f = _poly(rng, variables) * _poly(rng, variables) ** rng.randint(1, 2)
        if rng.random() < 0.3:
            f = f / _poly(rng, variables)
        if rng.random() < 0.3:
            unit = rng.choice([2, 3, -1, -2]), rng.choice([1, 3, 5])
            f = f * sympy.Rational(*unit)
        if hasattr(f, "_pari"):
            yield f


@pytest.mark.parametrize("seed", range(4))
def test_factor_matches_the_sympy_route(seed):
    for f in _cases(seed, 60):
        new = pari_rational.factor(f)
        old = pari_rational._factor_sympy(f)
        assert str(new) == er2_str(old), f
        assert latex(new) == latex(old), f
        assert sympy.sympify(new) == old, f
        assert new == f, f


def test_factored_form_computes_as_its_value():
    x = NS["x"]
    form = pari_rational.factor(2 * x**2 - 2)
    assert type(form) is FactoredForm
    assert str(form) == "2*(x - 1)*(x + 1)"
    assert str(form + 2) == "2*x^2"
    assert form.subs(x, 3) == 16


def test_an_irreducible_value_stays_itself():
    x = NS["x"]
    f = x**2 + 1
    assert pari_rational.factor(f) is f
    assert str(pari_rational.factor(-2 * x - 3)) == "-2*x - 3"


@pytest.mark.parametrize("seed", range(3))
def test_factor_modulo_a_prime_matches_sympy(seed):
    """``factor(f, modulus=p)`` of an ER2 polynomial runs on PARI (D34)."""
    rng = random.Random(seed)
    x = NS["x"]
    for _ in range(80):
        p = rng.choice([2, 3, 5, 7, 11, 13])
        coefficients = [rng.randint(-20, 20) for _ in range(rng.randint(2, 7))]
        f = sum(c * x**i for i, c in enumerate(coefficients))
        if not hasattr(f, "_pari"):
            continue
        new = NS["factor"](f, modulus=p)
        old = sympy.factor(sympy.sympify(f), modulus=p)
        assert er2_str(new) == er2_str(old), (f, p)
        assert latex(new) == latex(old), (f, p)
        assert sympy.sympify(new) == old, (f, p)
