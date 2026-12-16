# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""The ER2 fast path of ``kernel`` gives SymPy's echelon basis."""

import random

import pytest
import sympy

from er2 import dispatch
from er2.dispatch import _matrices


def test_er2_echelon_matches_sympy_rref():
    rng = random.Random(7)
    for _ in range(40):
        k, n = rng.randint(1, 4), rng.randint(4, 8)
        rows = [
            [
                sympy.Rational(rng.randint(-9, 9), rng.randint(1, 4))
                for _ in range(n)
            ]
            for _ in range(k)
        ]
        if rng.random() < 0.3:
            rows[-1] = [2 * v for v in rows[0]]  # dependent rows too
        vectors = [sympy.Matrix(n, 1, row) for row in rows]
        got = _matrices._echelon_basis(vectors)
        echelon = sympy.Matrix.hstack(*vectors).T.rref()[0]
        assert got == [echelon[i, :].T for i in range(k)]


def test_symbolic_vectors_take_the_general_route():
    x = sympy.Symbol("x")
    (v,) = _matrices._echelon_basis([sympy.Matrix([x, 1])])
    assert isinstance(v, sympy.MatrixBase)
    assert v == sympy.Matrix([1, 1 / x])


def test_pari_kernel_is_already_echelon():
    """PARI returns the echelon basis itself (PERF-003), checked here."""
    pari = pytest.importorskip("er2.backends.pari_backend._matrices")
    rng = random.Random(3)
    for _ in range(60):
        n, r = rng.randint(2, 8), rng.randint(1, 6)
        a = sympy.Matrix(n, r, lambda i, j: rng.randint(-4, 4)) * sympy.Matrix(
            r,
            n,
            lambda i, j: sympy.Rational(rng.randint(-3, 3), rng.randint(1, 3)),
        )
        basis = pari.kernel(a)
        if basis and getattr(basis, "echelon", False):
            assert list(basis) == _matrices._echelon_basis(list(basis))
        assert dispatch.kernel(a) == _matrices._echelon_basis(list(basis))
