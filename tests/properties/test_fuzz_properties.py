# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Random tests of ER2's values: identities that must hold, on every engine.

Each property is checked on random input (hypothesis) with FLINT and
without it: both engines must give the same answer (LANGUAGE.md §7 R2),
and the answer must satisfy an identity that does not depend on how it
was computed (a factorization multiplies back, ``det(A*B)`` is
``det(A)*det(B)``, a matrix cancels its characteristic polynomial...).
The integers include the edges where the engine changes: 10^6, 2^64,
2^80 and 2^360 (``isprime``).

``ER2_FUZZ=1`` runs 1000 examples a property instead of 40 (``make fuzz``).
"""

import contextlib
import os
from fractions import Fraction
from math import prod

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from er2 import dispatch
from er2.backends import flint_backend
from er2.runtime import quadratic
from er2.runtime.matrix import Matrix
from er2.runtime.numbers import Rational
from er2.runtime.rational import RationalFunction, symbol

F = dispatch.FUNCTIONS
x = symbol("x")
EXAMPLES = 1000 if os.environ.get("ER2_FUZZ") else 40
fuzz = settings(
    max_examples=EXAMPLES,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
)


@contextlib.contextmanager
def _without_flint():
    """Run as if python-flint were not installed (PARI only)."""
    saved = list(flint_backend._AVAILABLE)
    flint_backend._AVAILABLE[:] = [False]
    try:
        yield
    finally:
        flint_backend._AVAILABLE[:] = saved


def both(compute):
    """Return ``compute()``, checked equal with and without FLINT."""
    first = compute()
    with _without_flint():
        second = compute()
    if isinstance(first, list):
        assert len(first) == len(second)
        for a, b in zip(first, second, strict=True):
            assert a == b and str(a) == str(b)
    else:
        assert first == second, (first, second)
        assert str(first) == str(second)
    return first


# -- integers, with the edges where the engine changes ----------------------

integers = st.one_of(
    st.integers(1, 10**4),
    st.integers(10**6 - 20, 10**6 + 20),
    st.integers(2**64 - 50, 2**64 + 50),
    st.integers(1, 2**64),
    st.integers(2**64, 2**72),
    st.integers(2**80 - 50, 2**80 + 50),
)


@fuzz
@given(integers)
def test_number_theory_identities(n):
    factors = both(lambda: [tuple(t) for t in F["factor"](n)])
    assert prod(p**e for p, e in factors) == n
    assert [p for p, _ in factors] == sorted({p for p, _ in factors})
    assert all(both(lambda p=p: F["isprime"](p)) for p, _ in factors)
    assert both(lambda: F["phi"](n)) == prod(
        p ** (e - 1) * (p - 1) for p, e in factors
    )
    assert both(lambda: F["sigma"](n)) == prod(
        (p ** (e + 1) - 1) // (p - 1) for p, e in factors
    )
    assert both(lambda: F["numdiv"](n)) == prod(e + 1 for _, e in factors)
    squarefree = all(e == 1 for _, e in factors)
    assert both(lambda: F["issquarefree"](n)) is squarefree
    assert both(lambda: F["mu"](n)) == (
        (-1) ** len(factors) if squarefree else 0
    )
    assert both(lambda: F["omega"](n)) == len(factors)
    assert both(lambda: F["bigomega"](n)) == sum(e for _, e in factors)
    prime = n > 1 and factors == [(n, 1)]
    assert both(lambda: F["isprime"](n)) is prime


@fuzz
@given(st.integers(1, 2**64 - 200), st.integers(0, 60))
def test_a_range_is_the_loop(start, length):
    numbers = range(start, start + length)
    for name in ("isprime", "phi", "mu"):
        assert both(lambda name=name: F[name](numbers)) == [
            F[name](n) for n in numbers
        ]


# -- polynomials --------------------------------------------------------

coefficients = st.one_of(
    st.integers(-9, 9),
    st.builds(Rational, st.integers(-9, 9), st.integers(1, 5)),
)
polynomials = st.lists(coefficients, min_size=1, max_size=6).map(
    lambda cs: sum(c * x**k for k, c in enumerate(cs)) + x ** len(cs)
)


def _is_polynomial(f):
    return not isinstance(f, RationalFunction) or (
        f._pari().type() in ("t_POL", "t_INT", "t_FRAC")
    )


@fuzz
@given(polynomials, polynomials)
def test_polynomial_identities(f, g):
    assert both(lambda: F["factor"](f * g)) == f * g
    d = both(lambda: F["gcd"](f * g, g))
    assert _is_polynomial((f * g) / d) and _is_polynomial(g / d)
    assert both(lambda: F["apart"](f / g, x)) == f / g
    r = both(lambda: F["resultant"](f, g, x))
    common = F["gcd"](f, g)
    assert (r == 0) is (isinstance(common, RationalFunction))
    p = 7
    integer = f * 30  # integer coefficients for factor mod p
    factored = both(lambda: F["factor"](integer, modulus=p))
    assert str(factored)  # prints, on both engines


@fuzz
@given(polynomials, st.integers(1, 3))
def test_integrate_differentiates_back(f, k):
    g = 1 / ((x - 1) ** k * (x**2 + x + 1))
    h = f * g
    antiderivative = F["integrate"](h, x)
    import sympy

    derivative = sympy.diff(sympy.sympify(antiderivative), sympy.Symbol("x"))
    assert sympy.simplify(derivative - sympy.sympify(h)) == 0


# -- matrices -----------------------------------------------------------


def _matrices(rational=False):
    entry = coefficients if rational else st.integers(-9, 9)
    return st.integers(1, 5).flatmap(
        lambda n: st.lists(entry, min_size=n * n, max_size=n * n).map(
            lambda flat, n=n: Matrix(n, n, flat)
        )
    )


def _evaluate(polynomial, a):
    """Return ``polynomial(a)`` for a square matrix ``a`` (Horner)."""
    from er2.runtime.matrix import eye

    vector = list(reversed(polynomial._pari().Vec()))
    result = Matrix(a.rows, a.cols, [0] * len(a))
    for c in reversed(vector):
        result = result * a + eye(a.rows) * Fraction(
            int(c.numerator()), int(c.denominator())
        )
    return result


@fuzz
@given(_matrices(), _matrices())
def test_matrix_identities_over_z(a, b):
    if a.rows != b.rows:
        b = Matrix(a.rows, a.cols, [1] * len(a))
    da, db = both(lambda: F["det"](a)), both(lambda: F["det"](b))
    assert both(lambda: F["det"](a * b)) == da * db
    rank = both(lambda: F["rank"](a))
    basis = both(lambda: F["kernel"](a))
    assert rank + len(basis) == a.cols
    for v in basis:
        assert a * v == Matrix(a.rows, 1, [0] * a.rows)
    zero = Matrix(a.rows, a.cols, [0] * len(a))
    assert _evaluate(both(lambda: F["charpoly"](a)), a) == zero
    assert _evaluate(both(lambda: F["minpoly"](a)), a) == zero
    smith = both(lambda: F["smith_form"](a))
    if da != 0:
        diagonal = [smith[i, i] for i in range(a.rows)]
        assert prod(diagonal) == abs(da)
        assert all(
            diagonal[i + 1] % diagonal[i] == 0 for i in range(a.rows - 1)
        )


@fuzz
@given(_matrices(rational=True))
def test_matrix_identities_over_q(a):
    form, pivots = both(lambda: a.rref())
    assert form.rref() == (form, pivots)  # idempotent
    if both(lambda: F["det"](a)) != 0:
        from er2.runtime.matrix import eye

        inverse = both(lambda: F["inverse"](a))
        assert a * inverse == eye(a.rows)
        b = Matrix(a.rows, 1, list(range(1, a.rows + 1)))
        v = both(lambda: F["solve"](a, b))
        assert a * v == b


# -- quadratic numbers -------------------------------------------------------

rationals = st.builds(Fraction, st.integers(-20, 20), st.integers(1, 9))
radicands = st.sampled_from([2, 3, 5, 6, 7, 10, -1, -2, -3, -7])


@fuzz
@given(rationals, rationals, rationals, rationals, radicands)
def test_quadratic_number_identities(a, b, c, e, d):
    if b == 0:
        b = Fraction(1)
    p = quadratic.make(a, b, d)
    q = quadratic.make(c, e, d)
    assert p * (1 / p) == 1
    assert (p + q) - q == p
    assert (p * q) / q == p if q != 0 else True
    if d < 0:
        assert abs(p) ** 2 == p * p.conjugate()
    import sympy

    assert (
        sympy.simplify(
            sympy.sympify(p * q) - sympy.sympify(p) * sympy.sympify(q)
        )
        == 0
    )


@pytest.mark.parametrize(
    "n", [1, 2, 10**6 - 1, 10**6, 2**64 - 1, 2**64, 2**64 + 1]
)
def test_engine_edges(n):
    """The values where the engine changes give the same answers."""
    for name in ("phi", "sigma", "isprime", "mu"):
        both(lambda name=name: F[name](n))
    both(lambda: [tuple(t) for t in F["factor"](n)])


@fuzz
@given(st.integers(2**360 - 2**20, 2**360 + 2**20))
def test_isprime_at_the_edge_of_ecpp(n):
    """FLINT's proof from 2^360, PARI's below: the same answer."""
    assert both(lambda: F["isprime"](n)) is bool(
        flint_backend._pari().isprime(n)
    )
