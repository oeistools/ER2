# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Public functions of power series."""

from er2 import config

from ._route import _call, _variable


def generating_function(sequence, x=None, n=None, exponential=False):
    """Return the truncated generating function of a sequence.

    ``sequence`` is anything iterable — a list, or an ``OEISSequence``
    from ``er2.oeis``, whose terms are taken in order from its offset::

        generating_function(oeis.sequence("A000045"), x, 10)

    gives ``x + x^2 + 2*x^3 + ... + O(x^10)``.  ``n`` truncates the
    sequence; without it every available term is used.  With
    ``exponential=True`` the result is the exponential generating
    function, ``sum a_k x^k / k!``.
    """
    if x is None and config.rational_core:
        # ER2's own x: the series is built in PARI, without SymPy (D35c)
        from er2.runtime.rational import symbol

        x = symbol("x")
    terms = list(sequence)
    if n is not None:
        terms = terms[:n]
    if not terms:
        raise ValueError("a generating function needs at least one term")
    return _call(
        "generating_function", terms, _variable(x), exponential=exponential
    )


def series_reverse(s):
    """Return the compositional inverse of the power series ``s``.

    The series ``t`` with ``s(t(x)) = x``.  ``s`` must have no constant
    term and a non-zero linear one.  SymPy has no equivalent, so this
    is PARI's ``serreverse`` (M6).
    """
    return _call("series_reverse", s)


def hadamard_product(s, t):
    """Return the coefficientwise product of two power series.

    The series whose ``x^n`` coefficient is the product of those of
    ``s`` and ``t`` (PARI's ``serconvol``).
    """
    return _call("hadamard_product", s, t)


def series_laplace(s):
    """Turn an exponential generating function into an ordinary one.

    ``sum a_n x^n / n!`` becomes ``sum a_n x^n`` (PARI's ``serlaplace``),
    which is how an EGF is read as an OGF.
    """
    return _call("series_laplace", s)
