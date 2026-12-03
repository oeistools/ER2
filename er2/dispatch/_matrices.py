# (c) ER2 2026
"""Public functions of linear algebra."""

from fractions import Fraction

from er2 import _lazy, _sympy_internals
from er2.backends import pari_backend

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
    rational = _rational_echelon(vectors)
    if rational is not None:
        return rational
    sympy = _lazy.sympy()
    echelon = sympy.Matrix.hstack(*vectors).T.rref()[0]
    return [echelon[i, :].T for i in range(len(vectors))]


def _rational_echelon(vectors):
    """Return ``vectors`` in reduced echelon form, if all are rational.

    None if any vector is not over Z or Q.  Gauss-Jordan on
    ``Fraction`` rows takes half the time of SymPy's ``rref`` for a
    kernel basis (one or a few vectors), and gives the same basis.
    """
    sympy = _lazy.sympy()
    rows = []
    for v in vectors:
        rep = _sympy_internals.domain_matrix(v)
        domain = getattr(rep, "domain", None)
        if domain is None or not (domain.is_ZZ or domain.is_QQ):
            return None
        rows.append(
            [
                Fraction(int(x.numerator), int(x.denominator))
                for x in rep.to_list_flat()
            ]
        )
    done = 0
    for col in range(len(rows[0])):
        pivot = next((i for i in range(done, len(rows)) if rows[i][col]), None)
        if pivot is None:
            continue
        rows[done], rows[pivot] = rows[pivot], rows[done]
        head = rows[done][col]
        rows[done] = [x / head for x in rows[done]]
        for i, row in enumerate(rows):
            if i != done and row[col]:
                f = row[col]
                rows[i] = [a - f * b for a, b in zip(row, rows[done])]
        done += 1
        if done == len(rows):
            break
    qq = sympy.QQ
    return [
        pari_backend._domain_matrix(
            [qq(x.numerator, x.denominator) for x in row], len(row), 1, qq
        )
        for row in rows
    ]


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
