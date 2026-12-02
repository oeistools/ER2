# (c) ER2 2026
"""Linear algebra over Q (D12)."""

from ._input import to_pari, variable
from ._output import _domain_matrix, _rational_entries, from_pari
from ._start import PARI, PariError, register, sympy

register(globals())  # PARI and the GP functions, once PARI starts


# Linear algebra over Q (M5, D12).  Matrices are SymPy matrices with
# rational entries; ``dispatch`` sends the others to SymPy.  Errors are
# SymPy's own exceptions, so both backends fail in the same way.


def det(matrix):
    """Return the determinant of a square rational matrix."""
    return from_pari(PARI.matdet(to_pari(matrix)))


# PARI's error number for "impossible inverse" (e_INV): the only error
# that means a singular matrix.  Others (dimensions, types) must not be
# reported as one (review A-02, 2026-11-26).
_E_INV = 31


def _singular_or_other(error):
    """Return the exception to raise for a PARI error in a matrix solve."""
    from sympy.matrices.exceptions import NonInvertibleMatrixError

    if error.errnum() == _E_INV:
        return NonInvertibleMatrixError("Matrix det == 0; not invertible.")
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


def kernel(matrix):
    """Return a basis of ``{v : matrix * v = 0}`` as column matrices."""
    result = PARI.matker(to_pari(matrix))
    rows, cols = map(int, PARI.matsize(result))
    read = _rational_entries(result, rows * cols) if rows * cols else None
    if read is None:
        basis = from_pari(result)
        return [basis[:, j] for j in range(basis.cols)]
    # each column straight from the text: slicing a SymPy matrix into
    # columns costs as much as reading it
    domain, values = read
    return [
        _domain_matrix(values[j::cols], rows, 1, domain) for j in range(cols)
    ]


def charpoly(matrix, var):
    """Return the characteristic polynomial ``det(var*I - matrix)``."""
    return from_pari(PARI.charpoly(to_pari(matrix), variable(var.name)))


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
        return sympy.zeros(matrix.rows, 0)
    return from_pari(PARI.mathnf(to_pari(matrix)))


def smith_form(matrix):
    """Return the Smith normal form of an integer matrix.

    A diagonal matrix of the same shape, with ``d_1 | d_2 | ...`` on the
    diagonal, as SymPy's ``smith_normal_form``.  PARI's ``matsnf`` gives
    the elementary divisors in the opposite order.
    """
    divisors = [from_pari(d) for d in PARI.matsnf(to_pari(matrix))][::-1]
    result = sympy.zeros(matrix.rows, matrix.cols)
    for i in range(min(matrix.rows, matrix.cols)):
        result[i, i] = divisors[i]
    return result
