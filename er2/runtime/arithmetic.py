# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Arithmetic functions defined by the user, on PARI's factorization (D30).

``@multiplicative`` turns a function of a prime power ``f(p, e)`` into
the multiplicative function ``n -> prod f(p, e)`` over ``p^e || n``,
computed from PARI's factorization::

    @multiplicative
    def psi2(p, e):          # Dedekind's psi_2, A065958
        return p^(2*e - 2) * (p^2 + 1)

``dirichlet_convolution(f, g)`` is ``n -> sum f(d) g(n/d)`` over the
divisors of ``n``, and ``moebius_transform(f)`` is the convolution with
``mu``.  Values are ER2 numbers.
"""

from __future__ import annotations

import functools
from fractions import Fraction

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Any

__all__ = ["dirichlet_convolution", "moebius_transform", "multiplicative"]


def _backend():
    """Return the started PARI backend (imported lazily)."""
    from er2.backends import pari_backend

    pari_backend.start()
    return pari_backend


def _positive(n, name):
    """Return ``n`` as a Python int, or raise unless it is positive."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"{name}() needs a positive integer, not {n!r}")
    return int(n)


def _normal(value):
    """Return an exact result as an ER2 number (``int`` or ``Rational``)."""
    from er2.runtime.numbers import normalize

    if isinstance(value, (int, Fraction)) and not isinstance(value, bool):
        return normalize(Fraction(value))
    return value


def multiplicative(f: Callable[[int, int], Any]) -> Callable[[int], Any]:
    """Make the multiplicative function with values ``f(p, e)`` at ``p^e``.

    The result ``g`` has ``g(1) = 1`` and ``g(n) = prod f(p, e)`` over the
    factorization of ``n`` (PARI's ``factor``); ``g.prime_power`` is ``f``.
    """

    @functools.wraps(f)
    def g(n: int) -> Any:
        n = _positive(n, getattr(f, "__name__", "multiplicative"))
        backend = _backend()
        result: Any = 1
        matrix = backend.PARI.factor(n)
        for i in range(int(backend.PARI.matsize(matrix)[0])):
            result = result * f(int(matrix[i, 0]), int(matrix[i, 1]))
        return _normal(result)

    g.prime_power = f  # type: ignore[attr-defined]
    return g


def _divisors(n):
    """Return the divisors of ``n`` as Python ints (PARI's ``divisors``)."""
    return [int(d) for d in _backend().PARI.divisors(n)]


def dirichlet_convolution(
    f: Callable[[int], Any], g: Callable[[int], Any]
) -> Callable[[int], Any]:
    """Return ``f * g``: ``n -> sum f(d) g(n/d)`` over ``d | n``."""

    def h(n: int) -> Any:
        n = _positive(n, "dirichlet_convolution")
        return _normal(sum(f(d) * g(n // d) for d in _divisors(n)))

    h.__name__ = h.__qualname__ = (
        f"{getattr(f, '__name__', 'f')} * {getattr(g, '__name__', 'g')}"
    )
    h.__doc__ = "The Dirichlet convolution of two arithmetic functions."
    return h


def moebius_transform(f: Callable[[int], Any]) -> Callable[[int], Any]:
    """Return ``n -> sum mu(n/d) f(d)`` over the divisors of ``n``.

    It inverts the summatory transform: if ``F(n) = sum f(d)`` over
    ``d | n``, then ``moebius_transform(F)`` is ``f``.
    """

    def mu(n):
        return int(_backend().PARI.moebius(n))

    mu.__name__ = "mu"
    return dirichlet_convolution(f, mu)
