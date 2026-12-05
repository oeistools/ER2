# (c) ER2 2026
"""``I`` and ``sqrt`` as ER2 quadratic numbers (D36b, D36c), against SymPy.

``a + b*sqrt(d)`` with ``a``, ``b`` rational: the same text, LaTeX and
value as SymPy's, through arithmetic, powers, ``abs``, conjugates and
comparisons, on random input.
"""

import operator
import random
from fractions import Fraction

import pytest
import sympy

from er2 import printing
from er2.runtime import quadratic
from er2.runtime.numbers import Rational
from er2.runtime.quadratic import I, QuadraticNumber, sqrt

D_VALUES = [2, 3, 5, 6, 7, 10, -1, -2, -3, -5]


@pytest.fixture(autouse=True)
def _er2_printing():
    """Print as ER2 (other tests may uninstall it: notebooks)."""
    printing.install()


def _rational(rng):
    return Rational(rng.randint(-9, 9), rng.randint(1, 5))


def _pair(rng, d):
    a, b = _rational(rng), _rational(rng) or Rational(1, 2)
    ours = quadratic.make(a, b, d)
    radical = (
        sympy.I
        if d == -1
        else sympy.sqrt(d)
        if d > 0
        else (sympy.sqrt(-d) * sympy.I)
    )
    theirs = (
        sympy.Rational(a.numerator, a.denominator)
        + sympy.Rational(b.numerator, b.denominator) * radical
    )
    return ours, theirs


def _same(ours, theirs):
    theirs = sympy.expand(sympy.radsimp(sympy.expand(theirs)))
    assert ours == theirs, (ours, theirs)
    assert str(ours) == str(theirs)
    assert printing.latex(ours) == printing.latex(theirs)


@pytest.mark.parametrize("seed", range(80))
def test_arithmetic_matches_sympy(seed):
    rng = random.Random(seed)
    d = rng.choice(D_VALUES)
    p, sp = _pair(rng, d)
    q, sq = _pair(rng, d)
    k = _rational(rng)
    sk = sympy.Rational(k.numerator, k.denominator)
    _same(p, sp)
    for op in (operator.add, operator.sub, operator.mul, operator.truediv):
        _same(op(p, q), op(sp, sq))
        if k or op is not operator.truediv:
            _same(op(p, k), op(sp, sk))
        _same(op(k, p), op(sk, sp))
    n = rng.randint(-4, 6)
    _same(p**n, sp**n)
    _same(abs(p), abs(sp))
    _same(p.conjugate(), sympy.conjugate(sp))
    if d > 0:
        assert (p < q) == bool(sp < sq)
        assert (p >= k) == bool(sp >= sk)
        assert float(p) == pytest.approx(float(sp))


@pytest.mark.parametrize("seed", range(40))
def test_sqrt_of_rationals_matches_sympy(seed):
    rng = random.Random(1000 + seed)
    q = Rational(rng.randint(-200, 200), rng.randint(1, 50))
    ours = sqrt(q)
    theirs = sympy.sqrt(sympy.Rational(q.numerator, q.denominator))
    assert ours == theirs
    assert str(ours) == str(theirs)
    assert printing.latex(ours) == printing.latex(theirs)


def test_i_and_exactness():
    assert str(I) == "I" and I**2 == -1
    assert str((1 + I) ** 10) == "32*I"
    assert str((1 + sqrt(2)) ** 10) == "2378*sqrt(2) + 3363"
    assert sqrt(9) == 3 and isinstance(sqrt(8), QuadraticNumber)
    assert sqrt(Fraction(9, 4)) == Rational(3, 2)


def test_other_values_are_sympy_values():
    x = sympy.Symbol("x")
    assert sqrt(2) + sqrt(3) == sympy.sqrt(2) + sympy.sqrt(3)
    assert I * x == sympy.I * x
    assert sqrt(x) == sympy.sqrt(x)
    with pytest.raises(TypeError):
        I < 1  # noqa: B015 (SymPy: invalid comparison of non-real I)
