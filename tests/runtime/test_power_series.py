# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""ER2's ``PowerSeries`` against SymPy's series (D34 step 2b)."""

import pickle
import random

import pytest
import sympy

from er2 import prelude
from er2.printing import er2_str, latex
from er2.runtime.series import PowerSeries

NS = prelude.namespace()
exec('x, y = symbols("x y")', NS)
X = NS["x"]
SX = sympy.Symbol("x")


def _rational(rng):
    """Return a random rational function of x, maybe with a pole at 0."""
    f = 0
    for k in range(rng.randint(1, 4)):
        f = f + rng.randint(-3, 3) * X ** rng.randint(0, 3)
    g = 1 + rng.randint(-2, 2) * X + rng.randint(-1, 1) * X**2
    if rng.random() < 0.2:
        g = g * X
    return f / g if f != 0 else 1 / g


def _cases(seed, count):
    rng = random.Random(seed)
    for _ in range(count):
        f = _rational(rng)
        if rng.random() < 0.4:
            f = f * NS["exp"](rng.choice([1, -1, 2]) * X)
        if rng.random() < 0.2:
            f = f + NS["sin"](X)
        n = rng.randint(1, 8)
        s = NS["series"](f, X, 0, n)
        if isinstance(s, PowerSeries):
            yield s, sympy.series(sympy.sympify(f), SX, 0, n)


@pytest.mark.parametrize("seed", range(3))
def test_series_prints_and_computes_as_sympy(seed):
    for s, t in _cases(seed, 40):
        assert sympy.sympify(s) == t, t
        assert str(s) == er2_str(t), t
        assert latex(s) == latex(t), t
        for k in range(-3, 10):
            assert s.coeff(X, k) == t.coeff(SX, k), (t, k)
        assert sympy.sympify(s.diff(X)) == t.diff(SX), t
        if t.removeO().as_numer_denom()[1] == 1:
            assert sympy.sympify(s.removeO()) == t.removeO(), t


@pytest.mark.parametrize("seed", range(3))
def test_arithmetic_matches_sympy_expanded(seed):
    cases = list(_cases(seed + 10, 40))
    for (s, t), (u, v) in zip(cases, cases[1:]):
        assert sympy.sympify(s + u) == t + v
        assert sympy.sympify(s - u) == t - v
        assert sympy.sympify(s * u) == sympy.expand(t * v)
        assert sympy.sympify(s**2) == sympy.expand(t**2)
        assert sympy.sympify(s + 3 * X**2) == t + 3 * SX**2
        assert str(s + u) == er2_str(t + v)


def test_the_example_values():
    s = NS["series"](NS["exp"](X), X, 0, 4)
    assert type(s) is PowerSeries
    assert str(s) == "1 + x + x^2/2 + x^3/6 + O(x^4)"
    assert str(s * NS["series"](NS["exp"](-X), X, 0, 4)) == "1 + O(x^4)"
    assert NS["expand"](s) is s
    assert s == NS["series"](NS["exp"](X), X, 0, 4)
    assert s != NS["series"](NS["exp"](X), X, 0, 5)
    assert pickle.loads(pickle.dumps(s)) == s


def test_another_symbol_gives_sympy():
    s = NS["series"](NS["exp"](X), X, 0, 3)
    mixed = s + NS["y"]
    assert not isinstance(mixed, PowerSeries)
    assert mixed == sympy.sympify(s) + sympy.Symbol("y")
