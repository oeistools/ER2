# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Predicates on matrices, linear systems and polynomials mod n."""

import sys

from er2 import _lazy
from er2.backends import pari_backend
from er2.runtime.finite_field import FiniteFieldElement
from er2.runtime.matrix import Matrix
from er2.runtime.modular import Mod

from ._predicates import matrix_domain

_FLINT_BACKEND = "er2.backends.flint_backend"


def _flint_backend():
    """Return ``er2.backends.flint_backend``, imported on first use (D37b).

    Looked up in ``sys.modules`` once imported: an ``import`` statement
    costs about 0.2 us on every call, and these predicates run on every
    call of ``phi``, ``det``…
    """
    module = sys.modules.get(_FLINT_BACKEND)
    if module is None:
        from er2.backends import flint_backend as module
    return module


# What ``_matrix_of`` asks of an ER2 matrix (D34 step 5), by the domains
# it asks of a SymPy one: ``Matrix._kind()`` is ZZ, QQ or RF.
_ER2_KINDS = {
    (): ("ZZ", "QQ", "RF"),
    ("is_ZZ", "is_QQ"): ("ZZ", "QQ"),
    ("is_ZZ",): ("ZZ",),
}


def _matrix_of(args, entry_test=None, domains=()):
    """Whether ``args[0]`` is a matrix whose entries pass the test.

    An ER2 ``Matrix`` answers from its kind; for a SymPy one,
    ``matrix.flat()`` rather than ``for e in matrix``: SymPy's
    ``__iter__`` costs about twice as much per entry.
    """
    if not args:
        return False
    matrix = args[0]
    if isinstance(matrix, Matrix):
        return entry_test is None or matrix._kind() in _ER2_KINDS[domains]
    if not _lazy.sympy_loaded():
        return False
    if not isinstance(matrix, sys.modules["sympy"].MatrixBase):
        return False
    if entry_test is None or matrix_domain(matrix, domains):
        return True
    return all(map(entry_test, matrix.flat()))


def matrix(args, kwargs):
    """Whether the first argument is a matrix."""
    return _matrix_of(args)


def rational_matrix(args, kwargs):
    """Whether the first argument is a matrix over Q (PARI's domain)."""
    return _matrix_of(args, lambda e: e.is_Rational, ("is_ZZ", "is_QQ"))


def square_rational_matrix(args, kwargs):
    """Whether the first argument is a square matrix over Q.

    Shape first: it is O(1), while the entry scan is O(n^2).
    """
    if not args:
        return False
    return getattr(args[0], "is_square", False) and rational_matrix(
        args, kwargs
    )


def _rational_function_entry(entry):
    """Whether a SymPy entry is a rational function over Q.

    Numbers and symbols, most entries of most matrices, answer at once:
    ``atoms`` and ``is_rational_function`` cost 25 us an entry.
    """
    if entry.is_Rational or entry.is_Symbol:
        return True
    return all(a.is_Symbol or a.is_Rational for a in entry.atoms()) and (
        entry.is_rational_function()
    )


_RATIONAL_DET_SIZE = 4  # measured crossover (rational_function_matrix)


def rational_function_matrix(args, kwargs):
    """Whether ``args[0]`` is a square matrix of rational functions over Q.

    Only with ``er2.config.rational_core`` (D26), and from 4x4: the
    time is in converting the SymPy entries (0.5 ms each), so SymPy wins
    at 3x3 (0.4 ms against 5 ms), PARI from 4x4 (9 ms against 0.5 s for
    polynomials in two variables; 22 ms against 9 s at 6x6).
    """
    from er2 import config

    matrix = args[0] if args else None
    return (
        config.rational_core
        and not kwargs
        and getattr(matrix, "is_square", False)
        and (isinstance(matrix, Matrix) or matrix.rows >= _RATIONAL_DET_SIZE)
        and _matrix_of(args, _rational_function_entry)
    )


def er2_matrix(args, kwargs):
    """Whether the first argument is an ER2 ``Matrix`` (D34 step 5).

    Its entries are in Q or Q(x, y, ...), where PARI does the linear
    algebra; the routes before this one take Z and Q.
    """
    return bool(args) and isinstance(args[0], Matrix) and not kwargs


def flint_integer_matrix(args, kwargs):
    """Whether ``args[0]`` is a square ER2 ``Matrix`` over Z, with FLINT.

    python-flint installed (D37b): FLINT's determinant is ×4 faster.
    """
    flint_backend = _flint_backend()

    return (
        bool(args)
        and not kwargs
        and isinstance(args[0], Matrix)
        and args[0].is_square
        and args[0]._kind() == "ZZ"
        and flint_backend.available()
    )


def flint_integer_any_matrix(args, kwargs):
    """Whether ``args[0]`` is an ER2 ``Matrix`` over Z, with FLINT (rank)."""
    flint_backend = _flint_backend()

    return (
        bool(args)
        and not kwargs
        and isinstance(args[0], Matrix)
        and args[0]._kind() == "ZZ"
        and flint_backend.available()
    )


def flint_rational_matrix(args, kwargs):
    """Whether ``args[0]`` is a non-empty ER2 ``Matrix`` over Q, with FLINT."""
    flint_backend = _flint_backend()

    return (
        bool(args)
        and not kwargs
        and isinstance(args[0], Matrix)
        and args[0].rows > 0
        and args[0].cols > 0
        and args[0]._kind() in ("ZZ", "QQ")
        and flint_backend.available()
    )


def flint_minpoly(args, kwargs):
    """Whether ``minpoly(A, x)`` has ``A`` square over Q and ``x`` ER2's."""
    return (
        len(args) == 2
        and flint_rational_matrix(args[:1], kwargs)
        and args[0].is_square
        and type(args[1]).__name__ == "Symbol"
        and type(args[1]).__module__ == "er2.runtime.rational"
    )


def flint_smith(args, kwargs):
    """Whether ``args[0]`` is a non-empty ER2 ``Matrix`` over Z, with FLINT."""
    return flint_rational_matrix(args, kwargs) and args[0]._kind() == "ZZ"


def flint_prime_test(args, kwargs):
    """Whether ``isprime`` has an ``int`` or ``range`` FLINT proves faster.

    FLINT's test is a proof at every size; it is faster than PARI's
    below 2^80 and from 2^360, and ties in between (PARI keeps it).
    """
    flint_backend = _flint_backend()

    if kwargs or len(args) != 1:
        return False
    n = args[0]
    if type(n) is int:
        low = high = n
    elif type(n) is range:
        if not n:
            return flint_backend.available()
        low, high = min(n[0], n[-1]), max(n[0], n[-1])
    else:
        return False
    inside = (0 <= low and high < flint_backend.PRIME_FAST_BELOW) or (
        low >= flint_backend.PRIME_FAST_FROM
    )
    return inside and flint_backend.available()


def flint_small_positive(args, kwargs):
    """Whether the call is ``f(n)`` (``sigma(n, k)``) with ``1 <= n < 2^64``.

    With FLINT installed: its factorization is certain below 2^64.
    """
    flint_backend = _flint_backend()

    if kwargs or not args or len(args) > 2:
        return False
    n = args[0]
    if type(n) is not int or not 1 <= n < flint_backend.WORD:
        return False
    if len(args) == 2 and not (type(args[1]) is int and 0 <= args[1] < 64):
        return False
    return flint_backend.available()


def flint_one_positive(args, kwargs):
    """Whether the call is ``f(n)``, one ``1 <= n < 2^64``, with FLINT."""
    return len(args) == 1 and flint_small_positive(args, kwargs)


# Below 10^6 FLINT and PARI are as fast through ER2 (phi near 10^3: 2.9
# against 3.3 us), and at equal speed PARI is preferred, the more mature
# project (the maintainer, 2026-12-06); from 10^6 FLINT is ×1.4 faster,
# ×2–6 above 10^9.
ARITHMETIC_FROM = 10**6


def flint_arithmetic(args, kwargs):
    """Whether ``phi(n)``, ``sigma(n[, k])``… has ``10^6 <= n < 2^64``."""
    return flint_small_positive(args, kwargs) and args[0] >= ARITHMETIC_FROM


def flint_linear_system(args, kwargs):
    """Whether ``solve(A, b)`` is a square system of ER2 matrices over Q."""
    return (
        len(args) == 2
        and not kwargs
        and flint_rational_matrix(args[:1], {})
        and args[0].is_square
        and flint_rational_matrix(args[1:], {})
        and args[1].rows == args[0].rows
    )


def flint_charpoly(args, kwargs):
    """Whether ``charpoly(A, x)`` has ``A`` square over Z and ``x`` ER2's."""
    return (
        len(args) == 2
        and flint_integer_matrix(args[:1], kwargs)
        and type(args[1]).__name__ == "Symbol"
        and type(args[1]).__module__ == "er2.runtime.rational"
    )


def square_er2_matrix(args, kwargs):
    """Whether the first argument is a square ER2 ``Matrix``."""
    return er2_matrix(args, kwargs) and args[0].is_square


def rational_function_system(args, kwargs):
    """Whether ``args`` is ``(A, b)`` over Q(x, y, ...), A square.

    Only with ``er2.config.rational_core`` (D26).  PARI wins from 2x2:
    10 ms against 220 ms for polynomials in two variables, 0.2 s against
    147 s at 4x4 (SymPy's fraction-free elimination grows the entries).
    """
    from er2 import config

    return (
        config.rational_core
        and linear_system(args, kwargs)
        and getattr(args[0], "is_square", False)
        and (isinstance(args[0], Matrix) or args[0].rows >= 2)
        and _matrix_of(args, _rational_function_entry)
        and _matrix_of(args[1:], _rational_function_entry)
    )


def _pari_rational(name):
    """Return ``pari_rational.<name>``, imported when first called."""

    def call(*args, **kwargs):
        from er2.backends import pari_rational

        return getattr(pari_rational, name)(*args, **kwargs)

    # named after the PARI function it runs, for the trace and the docs
    call.__name__ = call.__qualname__ = name
    call.__module__ = "er2.backends.pari_rational"
    return call


def integer_matrix(args, kwargs):
    """Whether the first argument is a matrix over Z."""
    return _matrix_of(args, lambda e: e.is_Integer, ("is_ZZ",))


def linear_system(args, kwargs):
    """Whether ``args`` is ``(A, b)``, two matrices: ``solve(A, b)``.

    ``b`` must be a ``Matrix``: with a list, ``solve`` keeps SymPy's
    meaning (``solve([x + y - 1, x - y], [x, y])``).
    """
    return len(args) == 2 and not kwargs and _matrix_of(args[1:])


def rational_linear_system(args, kwargs):
    """Whether ``args`` is a square regular-sized linear system over Q."""
    return (
        linear_system(args, kwargs)
        and square_rational_matrix(args, kwargs)
        and _matrix_of(args[1:], lambda e: e.is_Rational)
    )


def modular_polynomials(args, kwargs):
    """Whether ``args`` are polynomials over Z and ``kwargs`` is ``modulus=p``.

    That is the case PARI's ``factormod`` handles, ×40 faster than SymPy
    at degree 49.
    """
    modulus = kwargs.get("modulus")
    if list(kwargs) != ["modulus"] or not args:
        return False
    if isinstance(modulus, bool) or not isinstance(modulus, int):
        return False
    if modulus < 2 or not _lazy.sympy_loaded():
        return False
    return pari_backend.is_prime_number(modulus) and all(
        pari_backend.is_modular_polynomial(arg, modulus) for arg in args
    )


def rational_polynomials(args, kwargs):
    """Whether every argument but the last is a polynomial over Q.

    ``resultant`` and ``discriminant`` pass ``(f, g, x)`` and ``(f, x)``,
    with the variable resolved; PARI takes the polynomials in ``x``
    alone, and symbolic coefficients stay with SymPy.
    """
    if not _lazy.sympy_loaded():
        return False
    *polynomials, var = args
    return all(
        pari_backend.is_rational_polynomial(p, var) for p in polynomials
    )


def finite_field_element(args, kwargs):
    """Whether the first argument is an element of a finite field."""
    return bool(args) and isinstance(args[0], FiniteFieldElement)


def polynomial_mod(args, kwargs):
    """Whether the first argument is a ``Mod`` with a polynomial modulus."""
    return bool(args) and isinstance(args[0], Mod) and args[0].is_polynomial
