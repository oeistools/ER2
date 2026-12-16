# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""ER2's ``oo`` (D38): SymPy's answers, and limits without SymPy."""

import copy
import itertools
import pickle
from fractions import Fraction

import pytest
import sympy

from er2 import printing
from er2.runtime.infinity import Infinity, oo
from er2.runtime.numbers import Rational
from er2.runtime.rational import symbol

FINITE = [0, 1, -1, 7, -3, Rational(1, 2), Rational(-5, 3), 10**30]


@pytest.fixture(autouse=True)
def _er2_printing():
    printing.install()


def _same(ours, theirs):
    assert ours == theirs, (ours, theirs)
    assert str(ours) == str(theirs)


@pytest.mark.parametrize("sign", [1, -1])
def test_arithmetic_is_sympys(sign):
    a = Infinity(sign)
    s = sympy.oo if sign > 0 else -sympy.oo
    for c in FINITE:
        t = sympy.sympify(c)
        _same(a + c, s + t)
        _same(c + a, t + s)
        _same(a - c, s - t)
        _same(c - a, t - s)
        _same(c / a, t / s)
        if c != 0:
            _same(a * c, s * t)
            _same(c * a, t * s)
            _same(a / c, s / t)
    for n in range(-3, 5):
        _same(a**n, s**n)
    for b, u in ((oo, sympy.oo), (-oo, -sympy.oo)):
        _same(a * b, s * u)
        if b == a:
            _same(a + b, s + u)
    _same(-a, -s)
    _same(abs(a), abs(s))


def test_indeterminate_forms_are_sympys():
    assert str(oo - oo) == "nan"
    assert str(0 * oo) == "nan"
    assert str(oo / oo) == "nan"
    assert (2**oo) == sympy.oo
    assert oo + symbol("x") == sympy.oo + sympy.Symbol("x")


def test_comparisons():
    for c in [*FINITE, 1.5, -(10**100)]:
        assert -oo < c < oo and oo > c > -oo
        assert -oo <= c <= oo
    assert -oo < oo and oo >= oo and not oo < oo
    assert oo == sympy.oo and -oo == -sympy.oo and oo != -oo
    assert oo == float("inf") and float(-oo) == float("-inf")
    assert oo != 10**100


def test_values_hash_print_and_copy():
    assert Infinity(1) is oo and -(-oo) is oo
    assert {oo: 1}[sympy.oo] == 1 and hash(-oo) == hash(-sympy.oo)
    assert repr(oo) == "oo" and str(-oo) == "-oo"
    assert printing.latex(oo) == printing.latex(sympy.oo)
    assert printing.latex(-oo) == printing.latex(-sympy.oo)
    assert str(printing.latex(-oo)) == str(printing.latex(-sympy.oo))
    assert sympy.sympify(-oo) is -sympy.oo
    assert copy.deepcopy(oo) is oo and pickle.loads(pickle.dumps(-oo)) is -oo
    with pytest.raises(ValueError):
        Infinity(0)


def test_limits_at_and_to_infinity():
    from er2.dispatch import FUNCTIONS as F

    x = symbol("x")
    cases = {
        (1 / x, x, oo): 0,
        ((2 * x**2 + 1) / (x**2 - 3), x, oo): 2,
        (x**3 / (x + 1), x, -oo): oo,
        (1 / x**2, x, 0): oo,
        (-1 / x**2, x, 0): -oo,
        (1 / x, x, 0, "-"): -oo,
    }
    for args, want in cases.items():
        ours = F["limit"](*args)
        sympy_args = [sympy.sympify(a) if a not in ("-",) else a for a in args]
        assert ours == want == sympy.limit(*sympy_args)
        assert type(ours) is type(want)


def test_sympys_infinite_results_become_ers():
    from er2.backends import sympy_backend

    assert sympy_backend.from_sympy(sympy.oo) is oo
    assert sympy_backend.from_sympy([-sympy.oo]) == [-oo]


@pytest.mark.parametrize("c", [Fraction(3, 4), 5])
def test_order_in_a_list(c):
    assert sorted([oo, c, -oo]) == [-oo, c, oo]
    assert list(itertools.accumulate([c, oo])) == [c, oo]
