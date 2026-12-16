# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Linear algebra over Q (D12)."""

from ._input import to_pari, variable
from ._output import from_pari
from ._start import PARI, PariError, _gp, register

register(globals())  # PARI and the GP functions, once PARI starts


# Linear algebra over Q (M5, D12).  Results are ER2 matrices (D34 step
# 5); ``dispatch`` sends other entries to SymPy.  Errors are SymPy's own
# exceptions when it is installed, so both backends fail in the same way.


def det(matrix):
    """Return the determinant of a square rational matrix."""
    return from_pari(PARI.matdet(to_pari(matrix)))


# PARI's error number for "impossible inverse" (e_INV): the only error
# that means a singular matrix.  Others (dimensions, types) must not be
# reported as one (review A-02, 2026-11-26).
_E_INV = 31


def _singular_or_other(error):
    """Return the exception to raise for a PARI error in a matrix solve."""
    from er2.runtime import matrix

    if error.errnum() == _E_INV:
        return matrix._error(
            "NonInvertibleMatrixError", "Matrix det == 0; not invertible."
        )
    return ValueError(f"PARI: {error.errtext()}")


def inverse(matrix):
    """Return the inverse of a square rational matrix."""
    try:
        return from_pari(to_pari(matrix) ** -1)
    except PariError as error:
        raise _singular_or_other(error) from None


def rank(matrix):
    """Return the rank of a rational matrix."""
    return int(PARI.matrank(to_pari(matrix)))


# The kernel basis in reduced echelon form, in one GP call (PERF-003):
# with M the basis as rows and c its pivot columns (sorted), the rows
# of M[, c]^-1 * M are the echelon basis.  ``matindexrank`` does not
# promise the leftmost independent columns, so the result is checked:
# each row must be zero before its pivot.  [basis, 1] when it is the
# echelon basis, [matker(A), 0] otherwise (dispatch echelonizes it).
_GP_KERNEL = _gp(
    "_GP_KERNEL",
    "(A) -> my(K = matker(A), M, c, R);"
    " if(#K == 0, return([K, 1]));"
    " M = K~; c = vecsort(Vec(matindexrank(M)[2]));"
    " R = vecextract(M, c)^-1 * M;"
    " for(i = 1, #c, for(j = 1, c[i] - 1, if(R[i, j], return([K, 0]))));"
    " [R~, 1]",
)


class _EchelonBasis(list):
    """A kernel basis already in reduced echelon form (dispatch.kernel)."""

    echelon = True


def kernel(matrix):
    """Return a basis of ``{v : matrix * v = 0}`` as column matrices.

    Already in reduced echelon form (an ``_EchelonBasis``) unless PARI's
    pivot columns were not the leftmost ones.
    """
    result, echelon = _GP_KERNEL(to_pari(matrix))
    basis = from_pari(result)
    vectors = [basis[:, j] for j in range(basis.cols)]
    return _EchelonBasis(vectors) if echelon else vectors


# The reduced row echelon form over Q in one GP call, the way of
# _GP_KERNEL: B a basis of the row space, c its pivot columns, and
# B[, c]^-1 * B is the echelon form when c are the leftmost independent
# columns, which is checked.  [R, c, 1], or [R, c, 0] if not echelon.
_GP_RREF = _gp(
    "_GP_RREF",
    "(A) -> my(B = matimage(A~)~, c, R);"
    " if(#B == 0, return([B, [], 1]));"
    " c = vecsort(Vec(matindexrank(B)[2]));"
    " R = vecextract(B, c)^-1 * B;"
    " for(i = 1, #c, for(j = 1, c[i] - 1, if(R[i, j], return([R, c, 0]))));"
    " [R, c, 1]",
)


def rref(matrix):
    """Return ``(rows, pivots)`` of the echelon form over Q, or None.

    ``rows`` are the nonzero rows as an ER2 matrix, ``pivots`` the
    pivot columns from 0; None when PARI's pivot columns were not the
    leftmost ones (the caller does Gauss-Jordan itself).
    """
    result, pivots, echelon = _GP_RREF(to_pari(matrix))
    if not echelon:
        return None
    return from_pari(result), tuple(int(c) - 1 for c in pivots)


# The characteristic polynomial over Q from an integer matrix: with d the
# common denominator, charpoly(A)(x) = charpoly(d*A)(d*x) / d^n, and PARI's
# modular algorithm over Z is x20 faster than over Q at 20x20 (29 ms
# against 1.4 ms; SymPy 17 ms; benchmarks/routes.py).
_GP_CHARPOLY = _gp(
    "_GP_CHARPOLY",
    "(A, v) -> my(d = denominator(A));"
    " if(d == 1, charpoly(A, v), subst(charpoly(d * A, v), v, d * v) / d^#A)",
)


def charpoly(matrix, var):
    """Return the characteristic polynomial ``det(var*I - matrix)``."""
    return from_pari(_GP_CHARPOLY(to_pari(matrix), variable(var.name)))


def minpoly(obj, var):
    """Return the minimal polynomial of a rational matrix or a ``Mod``."""
    return from_pari(PARI.minpoly(to_pari(obj), variable(var.name)))


def solve_linear(matrix, rhs):
    """Return the solution ``v`` of ``matrix * v = rhs`` (square, regular)."""
    try:
        return from_pari(PARI.matsolve(to_pari(matrix), to_pari(rhs)))
    except PariError as error:
        raise _singular_or_other(error) from None


def hermite_form(matrix):
    """Return the Hermite normal form of an integer matrix.

    PARI's ``mathnf``: upper triangular, and its columns are a basis of
    the lattice spanned by the columns of ``matrix`` (SymPy's
    ``hermite_normal_form`` gives the same matrix).
    """
    if matrix.cols == 0:
        # PARI has no m x 0 matrix: it writes one as ``[;]``, a 0 x 0,
        # so the round trip would lose the row count.  SymPy's
        # ``hermite_normal_form`` keeps the shape and ER2 follows it,
        # as ``smith_form`` below does by rebuilding the result.
        from er2.runtime.matrix import zeros

        return zeros(matrix.rows, 0)
    return from_pari(PARI.mathnf(to_pari(matrix)))


def smith_form(matrix):
    """Return the Smith normal form of an integer matrix.

    A diagonal matrix of the same shape, with ``d_1 | d_2 | ...`` on the
    diagonal, as SymPy's ``smith_normal_form``.  PARI's ``matsnf`` gives
    the elementary divisors in the opposite order.
    """
    from er2.runtime.matrix import zeros

    divisors = [from_pari(d) for d in PARI.matsnf(to_pari(matrix))][::-1]
    result = zeros(matrix.rows, matrix.cols)
    for i in range(min(matrix.rows, matrix.cols)):
        result[i, i] = divisors[i]
    return result
