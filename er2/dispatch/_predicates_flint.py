# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Predicates of the FLINT routes (D37b).

Each one asks that python-flint be installed and that the argument be in
the range where FLINT is faster than PARI.
"""

import sys

from er2.runtime.matrix import Matrix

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
