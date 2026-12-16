# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Public functions of number theory."""

from ._route import _call


def factorial(n):
    """Return ``n!`` exactly; ``factorial(x)`` stays symbolic."""
    return _call("factorial", n)


def dedekind_psi(n, k=1):
    """Dedekind psi ``psi_k(n) = n^k * prod(1 + 1/p^k)`` over ``p | n``.

    ``k = 1`` is Dedekind's psi; ``psi_k = J_2k / J_k`` generalizes it.
    ER2 has no ``psi``: PARI's and SciPy's ``psi`` is the digamma
    function, available as ``pari.digamma`` (D5).
    """
    return _call("dedekind_psi", n, k)


def piltz_tau(n, k):
    """Piltz ``tau_k(n)``: ordered ``k``-factorizations; any integer ``k``.

    ``tau_k(p^e) = binomial(e + k - 1, e)``; ``tau_2`` is ``numdiv``,
    ``tau_-1`` is ``mu`` ("frozen" Piltz functions for ``k <= 0``).
    """
    return _call("piltz_tau", n, k)


def liouville(n):
    """Liouville's ``lambda(n) = (-1)^Omega(n)``."""
    return _call("liouville", n)


def carmichael(n):
    """Carmichael's ``lambda(n)``: the exponent of ``(Z/nZ)^*``."""
    return _call("carmichael", n)


def unitary_sigma(n, k=1):
    """Sum of the ``k``-th powers of the unitary divisors of ``n``."""
    return _call("unitary_sigma", n, k)


def jordan_totient(n, k):
    """Jordan's totient ``J_k(n)``: ``n^k * prod(1 - 1/p^k)`` over ``p | n``.

    ``jordan_totient(n, 1)`` is Euler's totient ``phi(n)`` (PARI
    ``eulerphi``).  GP has no built-in; this is
    ``sumdiv(n, d, d^k * moebius(n/d))``.
    """
    return _call("jordan_totient", n, k)


def radical(n):
    """Return ``rad(n)``, the product of the distinct primes of ``n``.

    GP has no built-in; this is ``factorback(factorint(n)[, 1])``.
    """
    return _call("radical", n)
