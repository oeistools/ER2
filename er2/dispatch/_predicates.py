# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Predicates on arguments: which backend accepts a call."""

import sys
from fractions import Fraction

from er2 import _lazy, _sympy_internals
from er2.backends import pari_backend


class _SympyBackend:
    """A SymPy backend function, imported on first use (``er2._lazy``)."""

    __slots__ = ("name",)

    def __init__(self, name):
        self.name = name

    def resolve(self):
        from er2.backends import sympy_backend

        return getattr(sympy_backend, self.name)


def symbolic(args, kwargs):
    """Whether an argument is a symbolic (non-numeric) SymPy object."""
    return any(_lazy.is_symbolic(arg) for arg in args)


def rational_univariate_digits(args, kwargs):
    """Whether ``nroots(f, n=...)`` has a polynomial over Q, no options."""
    n = kwargs.get("n", 15)
    return (
        len(args) == 1
        and set(kwargs) <= {"n"}
        and isinstance(n, int)
        and not isinstance(n, bool)
        and n >= 1
        and _lazy.sympy_loaded()
        and pari_backend.is_rational_univariate(args[0])
    )


def extension_univariate(args, kwargs):
    """Whether ``factor(f, extension=alpha)`` is over Q(alpha), f over Q.

    One algebraic, irrational ``alpha`` (or a list of one); several
    generators, or any other option, stay with SymPy.
    """
    if len(args) != 1 or set(kwargs) != {"extension"}:
        return False
    if not _lazy.sympy_loaded():
        return False
    sympy = sys.modules["sympy"]
    alpha = kwargs["extension"]
    if isinstance(alpha, (list, tuple)):
        if len(alpha) != 1:
            return False
        alpha = alpha[0]
    alpha = sympy.sympify(alpha)
    return (
        not alpha.free_symbols
        and not alpha.is_Rational
        and bool(alpha.is_algebraic)
        and pari_backend.is_rational_univariate(args[0])
    )


def elementary_series(args, kwargs):
    """Whether ``series(expr, x, 0, n)`` has an elementary SymPy ``expr``.

    One symbol, around 0, rightwards, and at least one function, all of
    them in ``pari_backend.ELEMENTARY`` (D35a): PARI builds that series
    in a hundredth of a millisecond, where SymPy takes tens.
    """
    if kwargs or len(args) != 5 or not _lazy.sympy_loaded():
        return False
    expr, x, x0, n, direction = args
    sympy = sys.modules["sympy"]
    if not isinstance(expr, sympy.Expr) or x0 != 0 or direction != "+":
        return False
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        return False
    symbols = expr.free_symbols
    if len(symbols) != 1 or (x is not None and symbols != {x}):
        return False
    functions = expr.atoms(sympy.Function)
    return bool(functions) and all(
        type(f).__name__ in pari_backend.ELEMENTARY for f in functions
    )


def exact_sequence(args, kwargs):
    """Whether ``args`` is ``(terms, x)``: exact numbers and an ER2 symbol.

    The case PARI builds as a series (D35c, ``generating_function``); a
    SymPy symbol or a symbolic term keeps SymPy's construction.
    """
    if len(args) != 2 or set(kwargs) - {"exponential"}:
        return False
    terms, x = args
    module = sys.modules.get("er2.runtime.rational")
    if module is None or not isinstance(x, module.Symbol):
        return False
    return all(
        type(t) is int
        or isinstance(t, Fraction)
        or getattr(t, "is_Rational", False) is True
        for t in terms
    )


def number(args, kwargs):
    """Whether the first argument is an exact number."""
    if not args:
        return False
    if isinstance(args[0], (int, Fraction)):
        return True
    return _lazy.sympy_loaded() and isinstance(
        args[0], sys.modules["sympy"].Rational
    )


def anything(args, kwargs):
    """Accept any arguments."""
    return True


def rational_univariate(args, kwargs):
    """Whether ``args`` is one univariate polynomial over Q, no options.

    PARI factors these 2-25x faster than SymPy (docs/BENCHMARKS.md);
    ``modulus=`` and ``extension=`` have their own routes.
    """
    return (
        len(args) == 1
        and not kwargs
        and _lazy.sympy_loaded()
        and pari_backend.is_rational_univariate(args[0])
    )


def matrix_domain(matrix, names):
    """Whether SymPy already knows the entries lie in one of ``names``.

    A SymPy ``Matrix`` keeps its entries in a ``DomainMatrix`` tagged
    with a domain, so ``is_ZZ`` or ``is_QQ`` answers "every entry is
    rational" in constant time instead of scanning n^2 entries — which
    is most of what dispatch costs on a matrix call (ARCHITECTURE §2.1).

    The converse does not hold: setting an entry of an ``EXRAW`` matrix
    back to an integer leaves the domain ``EXRAW``.  A domain that is
    not in ``names`` therefore proves nothing, and the caller scans.
    That is also why reading the private ``_rep`` is safe here: should
    SymPy rename it, this returns False and the scan still gives the
    right answer, only slower (``er2._sympy_internals``).
    """
    domain = _sympy_internals.matrix_domain(matrix)
    return domain is not None and any(getattr(domain, n) for n in names)


def series_product(args, kwargs):
    """Whether ``expand`` was given arithmetic on truncated series.

    Only ``Mul`` and ``Pow`` are worth intercepting: SymPy evaluates
    ``Add`` eagerly, so ``s + t`` is already a series by the time it
    arrives, while ``s * t`` is still an unevaluated product (M6, §2.1).
    The series must be univariate and around 0, which is what PARI's
    ``t_SER`` can represent.
    """
    if len(args) != 1 or kwargs or not _lazy.sympy_loaded():
        return False
    sympy = sys.modules["sympy"]
    expr = args[0]
    if not isinstance(expr, sympy.Expr) or not (expr.is_Mul or expr.is_Pow):
        return False
    orders = expr.atoms(sympy.Order)
    if not orders or len(expr.free_symbols) != 1:
        return False
    variables = {v for order in orders for v in order.variables}
    points = {p for order in orders for p in order.point}
    return len(variables) == 1 and points == {sympy.S.Zero}


def _is_power_series(value):
    """Whether ``value`` is an ER2 ``PowerSeries`` (D34 step 2b)."""
    module = sys.modules.get("er2.runtime.series")
    return module is not None and isinstance(value, module.PowerSeries)


def power_series(args, kwargs):
    """Whether the one argument is an ER2 ``PowerSeries``."""
    return len(args) == 1 and not kwargs and _is_power_series(args[0])


def truncated_series(args, kwargs):
    """Whether every argument is a univariate series around 0.

    These operations exist only in PARI (M6 task 1), so the predicate
    guards the conversion rather than choosing between backends.  An
    ER2 ``PowerSeries`` always is one.
    """
    if not args or kwargs:
        return False
    if all(_is_power_series(a) for a in args):
        return True
    if not _lazy.sympy_loaded():
        return False
    sympy = sys.modules["sympy"]
    for expr in args:
        if _is_power_series(expr):
            continue
        if not isinstance(expr, sympy.Expr):
            return False
        order = expr.getO()
        if order is None or len(order.variables) != 1:
            return False
        if any(point != 0 for point in order.point):
            return False
        if len(expr.free_symbols) != 1:
            return False
    return True


sympy_backend = _SympyBackend  # TABLE entries: sympy_backend("factor")


# Last: these modules import this one, and the names are
# used only when called.
