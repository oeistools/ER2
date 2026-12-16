# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""ER2's ``Real`` against SymPy's ``Float`` (D34 step 3)."""

import math
import pickle
import random
from fractions import Fraction

import pytest
import sympy

from er2.backends.pari_backend import pari
from er2.printing import er2_str, latex
from er2.runtime import real
from er2.runtime.real import Real

PRECISIONS = (2, 4, 5, 10, 24, 53, 64, 100, 128, 200)


def _value(rng):
    """Return a random rational, from tiny to huge."""
    num = rng.randint(-(10 ** rng.randint(0, 40)), 10 ** rng.randint(0, 40))
    den = rng.randint(1, 10 ** rng.randint(0, 30))
    scale = Fraction(2) ** rng.randint(-300, 300)
    return Fraction(num, den) * (scale if rng.random() < 0.3 else 1)


def _pair(rng):
    """Return an ER2 Real and the SymPy Float with the same value."""
    value, prec = _value(rng), rng.choice(PRECISIONS)
    r = real.from_fraction(value, prec)
    f = sympy.Float(
        sympy.Rational(value.numerator, value.denominator), precision=prec
    )
    return r, f


def _same(mine, theirs):
    if theirs.is_Integer:  # an exact 0 (or 1 = r^0) is SymPy's integer
        assert type(mine) is int and mine == theirs, (mine, theirs)
        return
    assert type(mine) is Real, (mine, theirs)
    assert sympy.sympify(mine) == theirs, (mine, theirs)
    assert mine._prec == theirs._prec, (mine, theirs)


@pytest.mark.parametrize("seed", range(4))
def test_prints_and_converts_as_sympy(seed):
    rng = random.Random(seed)
    for _ in range(300):
        r, f = _pair(rng)
        _same(r, f)
        assert str(r) == er2_str(f), f
        assert latex(r) == latex(f), f
        assert float(r) == float(f), f
        assert int(r) == int(f), f
        assert hash(r) == hash(f), f
        assert bool(r) == bool(f), f
        assert f"{r:.5}" == f"{f:.5}", f
        if r:
            _same(-r, -f)
        _same(abs(r), abs(f))
        assert pickle.loads(pickle.dumps(r)) == r


@pytest.mark.parametrize("seed", range(4))
def test_arithmetic_rounds_as_sympy(seed):
    rng = random.Random(100 + seed)
    for _ in range(300):
        r, f = _pair(rng)
        s, g = _pair(rng)
        q = _value(rng)
        sq = sympy.Rational(q.numerator, q.denominator)
        n = rng.randint(-(10**6), 10**6)
        for mine, theirs in (
            (r + s, f + g),
            (r - s, f - g),
            (r * s, f * g),
            (r + q, f + sq),
            (q + r, sq + f),
            (r - q, f - sq),
            (q - r, sq - f),
            (r * q, f * sq),
            (q * r, sq * f),
            (r + n, f + n),
            (n - r, n - f),
            (n * r, n * f),
        ):
            _same(mine, theirs)
        if s:
            _same(r / s, f / g)
            _same(q / s, sq / g)
            _same(n / s, n / g)
        if q:
            _same(r / q, f / sq)
        x = rng.uniform(-1e6, 1e6)
        _same(r + x, f + x)
        _same(x * r, x * f)
        for op in ("__lt__", "__le__", "__gt__", "__ge__"):
            assert getattr(r, op)(s) == bool(getattr(f, op)(g))
            assert getattr(r, op)(q) == bool(getattr(f, op)(sq))
        assert (r == s) == (f == g)
        assert (r == x) == (f == x)


@pytest.mark.parametrize("seed", range(3))
def test_integer_powers_as_mpmath(seed):
    rng = random.Random(200 + seed)
    for _ in range(150):
        r, f = _pair(rng)
        for k in (0, 1, 2, 3, 7, -1, -2, -5, 40, 150, -60):
            if not r and k <= 0:
                continue
            if abs(math.log2(abs(float(r)) or 1)) * abs(k) > 10**4:
                continue
            _same(r**k, f**k)


def test_pari_reals_are_reals():
    z = pari.zeta(2)
    assert type(z) is Real
    assert str(z) == "1.6449340668482264364724151666460251892"
    assert pari.zeta(2) == z
    assert pari.sqrt(z * 6) > 3
