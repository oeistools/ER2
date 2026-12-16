# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``generating_function`` built in PARI (D35c), against SymPy's.

The same text, LaTeX and value as the SymPy construction, on random
sequences, ordinary and exponential; and a ``PowerSeries``.
"""

import random
from fractions import Fraction

import pytest
import sympy

from er2 import dispatch, printing
from er2.backends import sympy_backend
from er2.runtime.numbers import Rational
from er2.runtime.rational import symbol
from er2.runtime.series import PowerSeries

x = symbol("x")
X = sympy.Symbol("x")
generating_function = dispatch.FUNCTIONS["generating_function"]


@pytest.fixture(autouse=True)
def _er2_printing():
    """Print as ER2 (other tests may uninstall it: notebooks)."""
    printing.install()


def _term(rng):
    if rng.random() < 0.2:
        return 0
    if rng.random() < 0.7:
        return rng.randint(-50, 50)
    return Rational(rng.randint(-9, 9), rng.randint(1, 7))


@pytest.mark.parametrize("seed", range(40))
def test_matches_sympy_construction(seed):
    rng = random.Random(seed)
    terms = [_term(rng) for _ in range(rng.randint(1, 12))]
    exponential = seed % 3 == 0
    ours = generating_function(terms, x, exponential=exponential)
    theirs = sympy_backend.generating_function(
        [
            sympy.Rational(Fraction(t).numerator, Fraction(t).denominator)
            for t in terms
        ],
        X,
        exponential,
    )
    assert isinstance(ours, PowerSeries)
    assert str(ours) == str(theirs)
    assert printing.latex(ours) == printing.latex(theirs)
    assert ours == theirs


def test_default_variable_and_truncation():
    s = generating_function([0, 1, 1, 2, 3, 5, 8], n=5)
    assert isinstance(s, PowerSeries)
    assert str(s) == "x + x^2 + 2*x^3 + 3*x^4 + O(x^5)"


def test_zero_sequence_and_symbolic_terms():
    assert str(generating_function([0, 0, 0], x)) == "O(x^3)"
    a = sympy.Symbol("a")
    s = generating_function([1, a], x)
    assert not isinstance(s, PowerSeries)
    assert sympy.simplify(s.removeO() - (1 + a * X)) == 0
