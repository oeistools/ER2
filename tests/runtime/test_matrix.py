# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""The ER2 ``Matrix`` (D34 step 5) against SymPy's, on random input.

Same text (``str``, ``repr``, LaTeX), same values and same errors as
SymPy's mutable ``Matrix`` with the same entries.
"""

import copy
import pickle
import random
from fractions import Fraction

import pytest
import sympy

from er2 import dispatch, printing
from er2.printing import latex
from er2.runtime.matrix import Matrix
from er2.runtime.numbers import Rational
from er2.runtime.rational import RationalFunction, symbol

x = symbol("x")


def _entry(rng, functions=False):
    k = rng.random()
    if functions and k < 0.25:
        return rng.choice([x + rng.randint(-2, 2), 1 / (x - 3), x**2])
    if k < 0.55:
        return rng.randint(-9, 9)
    return Rational(rng.randint(-9, 9), rng.randint(1, 5))


def _pair(rng, rows, cols, functions=False):
    """Return the same random matrix as ER2's and as SymPy's."""
    flat = [_entry(rng, functions) for _ in range(rows * cols)]
    m = Matrix(rows, cols, flat)
    return m, sympy.Matrix(m.rows, m.cols, [sympy.sympify(e) for e in flat])


@pytest.fixture(autouse=True)
def _er2_printing():
    """SymPy's str as ER2 prints it (x^2, not x**2), before every test."""
    printing.install()


def _text(obj):
    """Return ``str``: what ``print`` shows in an ER2 program."""
    return str(obj)


def _same(a, b):
    """Check the same matrix, list or number in ER2 and SymPy."""
    if isinstance(a, list):
        assert len(a) == len(b)
        for u, v in zip(a, b, strict=True):
            _same(u, v)
        return
    if isinstance(a, Matrix):
        assert isinstance(b, sympy.MatrixBase), (a, b)
        assert a.shape == b.shape
        assert a == b and b == a
        assert _text(a) == _text(b)
        return
    assert a == b, (a, b)


@pytest.mark.parametrize("seed", range(30))
def test_text_and_values_match_sympy(seed):
    rng = random.Random(seed)
    r, c = rng.randint(1, 4), rng.randint(1, 4)
    m, s = _pair(rng, r, c)
    assert str(m) == _text(s)
    assert repr(m) == repr(s)
    assert latex(m) == latex(s)
    assert m.tolist() == s.tolist()
    assert list(m) == list(s) and len(m) == len(s)
    assert m.shape == s.shape
    _same(m.T, s.T)
    _same(-m, -s)
    _same(m.rref()[0], s.rref()[0])
    assert m.rref()[1] == s.rref()[1]
    _same(m.nullspace(), s.nullspace())
    assert m.rank() == s.rank()
    for i in range(-r, r):
        _same(m.row(i), s.row(i))
        for j in range(-c, c):
            assert m[i, j] == s[i, j]
    _same(m[:, 1:], s[:, 1:])
    _same(m[::2, :], s[::2, :])
    assert m[-1] == s[-1] and m[1:3] == s[1:3]
    k = _entry(rng)
    _same(k * m, k * s)
    _same(m * k, s * k)
    if k:
        _same(m / k, s / k)
    n, t = _pair(rng, r, c)
    _same(m + n, s + t)
    _same(m - n, s - t)
    p, u = _pair(rng, c, rng.randint(1, 3))
    _same(m * p, s * u)
    _same(m @ p, s @ u)


@pytest.mark.parametrize("seed", range(30))
def test_square_algebra_matches_sympy(seed):
    rng = random.Random(100 + seed)
    n = rng.randint(1, 4)
    m, s = _pair(rng, n, n)
    if seed % 4 == 0:
        for j in range(n):  # a singular one now and then
            m[0, j] = 2 * m[n - 1, j]
            s[0, j] = 2 * s[n - 1, j]
    assert m.det() == s.det()
    assert m.trace() == s.trace()
    _same(m**0, s**0)
    _same(m**3, s**3)
    if s.det() != 0:
        _same(m.inv(), s.inv())
        _same(m**-2, s**-2)
    else:
        with pytest.raises(type(_error(s.inv))) as ours:
            m.inv()
        assert str(ours.value) == str(_error(s.inv))


def _error(call, *args):
    try:
        call(*args)
    except Exception as error:
        return error
    raise AssertionError("no error")


def test_errors_match_sympy():
    a, sa = Matrix([[1, 2], [3, 4]]), sympy.Matrix([[1, 2], [3, 4]])
    b, sb = Matrix([[1, 2, 3]]), sympy.Matrix([[1, 2, 3]])
    cases = [
        (lambda p, q: p + q, (a, b), (sa, sb)),
        (lambda p, q: p - q, (a, b), (sa, sb)),
        (lambda p, q: p * q, (a, b), (sa, sb)),
        (lambda p: p.det(), (b,), (sb,)),
        (lambda p: p.inv(), (b,), (sb,)),
        (lambda p: p**2, (b,), (sb,)),
        (lambda p: p[2, 0], (a,), (sa,)),
        (lambda p: p[9], (a,), (sa,)),
    ]
    for call, ours, theirs in cases:
        mine, sympys = _error(call, *ours), _error(call, *theirs)
        assert type(mine) is type(sympys), (mine, sympys)
        assert str(mine) == str(sympys)
    singular = _error(Matrix([[1, 2], [2, 4]]).inv)
    expected = _error(sympy.Matrix([[1, 2], [2, 4]]).inv)
    assert type(singular) is type(expected)
    assert str(singular) == str(expected)


def test_constructor_forms():
    assert str(Matrix([1, 2])) == str(sympy.Matrix([1, 2]))
    assert Matrix(2, 2, [1, 2, 3, 4]) == sympy.Matrix(2, 2, [1, 2, 3, 4])
    f = Matrix(2, 3, lambda i, j: i + j)
    assert f == sympy.Matrix(2, 3, lambda i, j: i + j)
    for empty in (Matrix(), Matrix([]), Matrix(0, 3, [])):
        assert isinstance(empty, Matrix)
    assert str(Matrix(0, 3, [])) == str(sympy.Matrix(0, 3, []))
    assert repr(Matrix([[1, 2]])) == repr(sympy.Matrix([[1, 2]]))
    big = Matrix(1, 11, list(range(11)))
    assert latex(big) == latex(sympy.Matrix(1, 11, list(range(11))))
    # entries outside Q and Q(x, ...) give SymPy's matrix
    assert isinstance(Matrix([[sympy.sqrt(2)]]), sympy.MatrixBase)
    assert isinstance(Matrix([[0.5]]), sympy.MatrixBase)


def test_rational_function_entries_compute_in_pari():
    rng = random.Random(5)
    for _ in range(10):
        n = rng.randint(2, 3)
        m, s = _pair(rng, n, n, functions=True)
        assert sympy.simplify(sympy.sympify(m.det()) - s.det()) == 0
        if s.det() != 0:
            inv = m.inv()
            assert isinstance(inv, Matrix)
            assert sympy.simplify(
                sympy.Matrix(inv.tolist()) - s.inv()
            ).is_zero_matrix
            b = Matrix([1] * n)
            v = dispatch.solve(m, b)
            assert isinstance(v, Matrix)
            assert m * v == b
    c = Matrix([[x, 1], [1, x]])
    assert isinstance(c.det(), RationalFunction)
    assert str(c.inv()) == (
        "Matrix([[x/(x^2 - 1), -1/(x^2 - 1)], [-1/(x^2 - 1), x/(x^2 - 1)]])"
    )


def test_dispatch_returns_er2_matrices():
    a = Matrix([[2, 1], [1, 3]])
    for result in (
        dispatch.inverse(a),
        dispatch.hermite_form(a),
        dispatch.smith_form(a),
        dispatch.echelon_form(a),
        *dispatch.kernel(Matrix([[1, 2], [2, 4]])),
    ):
        assert isinstance(result, Matrix)
    assert dispatch.kernel(a) == []
    assert dispatch.hermite_form(Matrix(2, 0, [])).shape == (2, 0)


def test_mutation_copy_pickle_and_mixing():
    a = Matrix([[1, 2], [3, 4]])
    b = a.copy()
    b[0, 0] = Fraction(1, 2)
    assert a[0, 0] == 1 and b[0, 0] == Rational(1, 2)
    assert copy.deepcopy(a) == a and pickle.loads(pickle.dumps(a)) == a
    with pytest.raises(TypeError):
        hash(a)
    s = sympy.Matrix([[1, 0], [0, 1]])
    for mixed in (s * a, a * s, s + a, a - s, s @ a):
        assert isinstance(mixed, sympy.MatrixBase)
    assert Matrix.hstack(a, a) == sympy.Matrix.hstack(s * a, s * a)
    assert Matrix.vstack(a, a).shape == (4, 2)
    assert a.subs(x, 1) == a
    assert Matrix([[x]]).subs(x, 2) == Matrix([[2]])
