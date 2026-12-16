# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Public functions of linear algebra."""

from er2 import _lazy
from er2.runtime import matrix as er2_matrix

from ._predicates_matrix import matrix, square_rational_matrix
from ._route import _call, _variable


def det(matrix):
    """Return the determinant of a square matrix.

    Rational matrices use PARI; symbolic ones use SymPy.
    """
    return _call("det", matrix)


def inverse(matrix):
    """Return the inverse of a square matrix.

    Raises ``NonInvertibleMatrixError`` (a ``ValueError``) if it is
    singular.
    """
    return _call("inverse", matrix)


def rank(matrix):
    """Return the rank of a matrix."""
    return _call("rank", matrix)


def kernel(matrix):
    """Return a basis of the right kernel ``{v : matrix * v = 0}``.

    The basis vectors are column matrices, in reduced echelon form (as
    Sage's echelonized basis): the same basis whichever backend computes
    it.  An invertible matrix has the empty list as its kernel basis.
    """
    return _echelon_basis(_call("kernel", matrix))


def _echelon_basis(vectors):
    """Return a kernel basis in reduced echelon form (also er2._check)."""
    if not vectors:
        return []
    if getattr(vectors, "echelon", False):  # PARI did it (PERF-003)
        return list(vectors)
    er2 = [er2_matrix.from_sympy_matrix(v) for v in vectors]
    if all(isinstance(v, er2_matrix.Matrix) for v in er2):
        # Gauss-Jordan on ER2 entries (Q or Q(x, ...)): for a kernel
        # basis (one or a few vectors) half the time of SymPy's rref
        n = len(er2[0])
        rows = er2_matrix.make(len(er2), n, [e for v in er2 for e in v])
        echelon = rows.rref()[0]
        return [echelon[i, :].T for i in range(len(er2))]
    sympy = _lazy.sympy()
    echelon = sympy.Matrix.hstack(*vectors).T.rref()[0]
    return [echelon[i, :].T for i in range(len(vectors))]


def charpoly(matrix, x=None):
    """Return the characteristic polynomial ``det(x*I - matrix)`` in ``x``.

    ``x`` is the symbol ``x`` unless given.
    """
    return _call("charpoly", matrix, _variable(x))


def minpoly(obj, x=None):
    """Return the minimal polynomial of ``obj`` in ``x``.

    ``obj`` is a square matrix over Q, an algebraic number such as
    ``sqrt(2) + 1``, or a ``Mod`` with a polynomial modulus.  ``x`` is
    the symbol ``x`` unless given.
    """
    if matrix((obj,), {}) and not square_rational_matrix((obj,), {}):
        raise TypeError("minpoly() needs a square matrix over Q")
    return _call("minpoly", obj, _variable(x))


def echelon_form(matrix):
    """Return the reduced row echelon form of a matrix."""
    return _call("echelon_form", matrix)


def hermite_form(matrix):
    """Return the Hermite normal form of an integer matrix (PARI ``mathnf``).

    It is upper triangular, and its columns are a basis of the lattice
    spanned by the columns of ``matrix``.
    """
    return _call("hermite_form", matrix)


def smith_form(matrix):
    """Return the Smith normal form of an integer matrix.

    A diagonal matrix of the same shape with ``d_1 | d_2 | ...`` on the
    diagonal (PARI ``matsnf``).
    """
    return _call("smith_form", matrix)
