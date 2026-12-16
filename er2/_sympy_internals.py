# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""The private SymPy interfaces ER2 relies on, in one place.

ER2 reads two things SymPy does not publish, because they make it
faster or give SymPy's own printed form:

* ``Matrix._rep``, the ``DomainMatrix`` behind a ``Matrix``: its domain
  says in constant time that every entry is an integer or a rational,
  and its entries come out without building ``sympy.Integer`` objects
  (ARCHITECTURE §2.1).  Without it ER2 scans the entries, which gives
  the same answer, only slower.
* ``sympy.core.mul._keep_coeff``, which writes a factorization with its
  rational unit in front, ``-(x - 1)*(x + 1)``, as ``sympy.factor``
  does.  Without it the unit is kept in front by an unevaluated
  ``Mul``.

Should SymPy rename either, only this module changes.  ``Fraction``'s
internals (``_numerator``, ``_from_coprime_ints``) stay in
``er2.runtime.numbers``: they are the hot path of every rational
operation, where a call through this module would cost time.

SymPy is never imported here at module level (``er2._lazy``).
"""

from er2 import _lazy


def domain_matrix(matrix):
    """Return the ``DomainMatrix`` behind a SymPy ``Matrix``, or None.

    None also when SymPy no longer keeps it in ``_rep``: callers then
    take their general route.
    """
    return getattr(matrix, "_rep", None)


def matrix_domain(matrix):
    """Return the domain of a SymPy ``Matrix``, or None if unknown.

    The domain is ``ZZ``, ``QQ``, ``EXRAW``...
    """
    return getattr(domain_matrix(matrix), "domain", None)


def keep_coeff(coeff, factors):
    """Return ``coeff*factors`` with the coefficient kept in front.

    ``sympy.core.mul._keep_coeff`` when SymPy has it, else an
    unevaluated ``Mul``.
    """
    try:
        from sympy.core.mul import _keep_coeff
    except ImportError:  # pragma: no cover - a SymPy that renamed it
        if coeff == 1:
            return factors
        return _lazy.sympy().Mul(coeff, factors, evaluate=False)
    return _keep_coeff(coeff, factors)
