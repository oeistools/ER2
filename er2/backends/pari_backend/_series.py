# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Power series operations SymPy does not have (M6)."""

from ._input import _GP_SERIES, to_pari
from ._output import from_pari
from ._start import PARI, PariError, register

register(globals())  # PARI and the GP functions, once PARI starts


# Power series operations SymPy does not have (M6 task 1).  Each is here
# because SymPy offers no equivalent, not merely a slower one: §1.4 rules
# out a second way to write what Python can already write, which is why
# there is no ``coefficient`` — ``s.coeff(x, n)`` is SymPy's and works.


def series_reverse(s):
    """Return the compositional inverse of a power series."""
    return from_pari(PARI.serreverse(to_pari(s)))


def hadamard_product(s, t):
    """Return the coefficientwise product of two power series."""
    return from_pari(PARI.serconvol(to_pari(s), to_pari(t)))


def series_laplace(s):
    """Turn an exponential generating function into an ordinary one."""
    return from_pari(PARI.serlaplace(to_pari(s)))


# Dirichlet series and Euler products (M6 tasks 3 and 4).


def euler_product_series(factor, terms):
    """Return the coefficients of a Dirichlet Euler product.

    PARI's ``direuler``: ``factor(p, x)`` gives the local factor at the
    prime ``p`` as a rational function of ``x``, which stands for
    ``p^{-s}``.  Returns plain coefficients, so no PARI object outlives
    this call (M4).
    """
    from er2.backends import pari_closures

    direuler = pari_closures.function("direuler", "Dirichlet Euler product")
    return list(direuler(factor, 2, terms))


def euler_product(factor, start, stop):
    """Return a numeric Euler product over the primes in a range.

    PARI's ``prodeuler``: a floating-point approximation of the product
    of ``factor(p)`` over the primes between ``start`` and ``stop``.
    """
    from er2.backends import pari_closures

    prodeuler = pari_closures.function("prodeuler", "Euler product")
    return prodeuler(factor, start, stop)


# Series of elementary SymPy expressions at 0 (D35a): SymPy takes 30-370
# ms, PARI's series arithmetic 0.01-0.08 ms, with the same coefficients
# (docs/SYMPY_TO_PARI_PROPOSAL.md).  SymPy's function name -> PARI's.
ELEMENTARY = {
    "exp": "exp",
    "log": "log",
    "sin": "sin",
    "cos": "cos",
    "tan": "tan",
    "asin": "asin",
    "acos": "acos",
    "atan": "atan",
    "sinh": "sinh",
    "cosh": "cosh",
    "tanh": "tanh",
    "asinh": "asinh",
    "atanh": "atanh",
}

# Extra terms kept while building, for what division and poles cancel
_GUARD = 12


class _UnsupportedError(Exception):
    """A node the PARI series cannot represent exactly."""


def _build(expr, x, var, precision):
    """Return ``expr`` as a PARI series in ``var`` (an inner node)."""
    sympy = _sympy()
    if expr == x:
        return _GP_SERIES(var, var, precision)
    if expr.is_Rational:
        return PARI(int(expr.p)) / int(expr.q)
    if expr.is_Add:
        total = PARI(0)
        for term in expr.args:
            total = total + _build(term, x, var, precision)
        return total
    if expr.is_Mul:
        total = PARI(1)
        for factor in expr.args:
            total = total * _build(factor, x, var, precision)
        return total
    if expr.is_Pow and expr.exp.is_Rational:
        base = _build(expr.base, x, var, precision)
        if expr.exp.is_Integer:
            return base ** int(expr.exp)
        return base ** (PARI(int(expr.exp.p)) / int(expr.exp.q))
    if isinstance(expr, sympy.Function) and len(expr.args) == 1:
        name = ELEMENTARY.get(type(expr).__name__)
        if name is not None:
            return getattr(PARI, name)(_build(expr.args[0], x, var, precision))
    raise _UnsupportedError(type(expr).__name__)


def _sympy():
    from er2 import _lazy

    return _lazy.sympy()


def elementary_series(expr, x, n):
    """Return the series of a SymPy expression at 0, or None (D35a).

    ``expr`` is built from rational numbers, ``x`` and the functions of
    ``ELEMENTARY``; the result is an ER2 ``PowerSeries`` with the terms
    below ``x^n``, as ``sympy.series(expr, x, 0, n)``.  None when PARI
    cannot give it exactly (``log(x)``, ``sqrt(2 + x)``: a coefficient
    that is not rational), so that SymPy answers instead.
    """
    from er2.runtime import series

    from ._input import variable

    var = variable(x.name)
    try:
        g = _build(expr, x, var, int(n) + _GUARD)
    except (_UnsupportedError, PariError):
        return None
    if str(g.type()) != "t_SER":
        return None
    if int(PARI.serprec(g, var)) < int(n):
        return None  # cancellation ate the terms: let SymPy answer
    s = _GP_SERIES(PARI.truncate(g), var, int(n))
    if str(s.type()) != "t_SER" or not series.rational_coefficients(s):
        return None
    return series.make(s)
