# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Polynomials over F_p, resultants and discriminants."""

import math
from fractions import Fraction

from er2 import _sympy_internals

from ._input import _sparse_coefficients, to_pari, variable
from ._numbers import _factor_rows
from ._polynomials import _univariate_poly
from ._start import PARI, register, sympy

register(globals())  # PARI and the GP functions, once PARI starts


# Polynomials over a prime field F_p (M5).  PARI's ``factormod`` is much
# faster than SymPy (×40 at degree 49), and the result is rebuilt in
# SymPy's form: monic factors with coefficients in ``(-p/2, p/2]`` and the
# leading coefficient in front, exactly what ``factor(f, modulus=p)``
# gives in SymPy.  Polynomials over GF(p^k) need a polynomial type of
# their own (not in 0.5); ``pari.factormod`` factors them.


def _symmetric(value, p):
    """Return the representative of ``value`` mod ``p`` nearest to 0."""
    value = int(value) % p
    return value - p if 2 * value > p else value


def _mod_polynomial(obj, p, var):
    """Return a PARI polynomial over F_p as a SymPy expression."""
    coefficients = [_symmetric(c, p) for c in PARI.Vecrev(PARI.lift(obj))]
    return _from_coefficients(coefficients, var)


def _from_coefficients(coefficients, var):
    """Return ``sum(c * var^i)``, lowest degree first, as SymPy builds it.

    Each term is built as its own ``Mul`` and ``Pow`` instead of with
    ``c * var**i``: the same expression, three times faster (PERF-005).
    """
    terms = []
    for i, c in enumerate(coefficients):
        if not c:
            continue
        if i == 0:
            terms.append(sympy.Integer(c))
            continue
        power = var if i == 1 else sympy.Pow(var, sympy.Integer(i))
        terms.append(power if c == 1 else sympy.Mul(sympy.Integer(c), power))
    return sympy.Add(*terms)


def _polynomial_variable(expr):
    """Return the single symbol of a univariate polynomial expression."""
    (var,) = sympy.sympify(expr).free_symbols
    return var


def is_rational_polynomial(expr, var):
    """Whether ``expr`` is a polynomial in ``var`` over Q, in ``var`` alone.

    Unlike ``is_rational_univariate``, a constant passes: the resultant
    of a polynomial and a number is defined.
    """
    if isinstance(expr, (int, Fraction)):
        return True
    if not isinstance(expr, sympy.Expr) or not expr.free_symbols <= {var}:
        return False
    if not expr.is_polynomial(var):
        return False
    return sympy.Poly(expr, var).domain in (sympy.ZZ, sympy.QQ)


def resultant(f, g, var):
    """Return the resultant of ``f`` and ``g`` in ``var`` (PARI).

    PARI's ``polresultant`` follows the standard definition, which is
    the one ER2 uses (ARCHITECTURE §3.4).
    """
    return from_pari(
        PARI.polresultant(to_pari(f), to_pari(g), variable(var.name))
    )


def discriminant(f, var):
    """Return the discriminant of ``f`` in ``var`` (PARI ``poldisc``)."""
    return from_pari(PARI.poldisc(to_pari(f), variable(var.name)))


def is_prime_number(n):
    """Whether ``n`` is a prime number (PARI ``isprime``, a proof)."""
    return bool(PARI.isprime(int(n)))


# The dispatch predicate reads the coefficients and ``factor_polynomial_mod``
# needs them again a moment later, in the same call.  The predicate leaves
# it here and the function takes it if it gets the very same expression
# (``is``), emptying the slot, so nothing is reused across calls.
_HANDOFF: list[object] = []


def _take_coefficients(expr):
    """Return ``(coefficients, var)`` as the predicate read them, or now."""
    if _HANDOFF and _HANDOFF[0] is expr:
        read = _HANDOFF[1]
        _HANDOFF.clear()
        return read
    _HANDOFF.clear()
    return _coefficients_and_variable(expr)


def is_modular_polynomial(expr, modulus):
    """Whether ``expr`` is a univariate polynomial over Z, nonzero mod p.

    A polynomial that vanishes modulo ``p`` stays with SymPy, which leaves
    it as it is (``factor(5*x^2, modulus=5)`` is ``5*x^2``).
    """
    read = _coefficients_and_variable(expr)
    if read is None:
        return False
    if not any(c % int(modulus) for c in read[0]):
        return False
    _HANDOFF[:] = [expr, read]
    return True


def _integer_coefficients(expr):
    """Return the coefficients over Z, highest first, or None.

    Read straight from the terms when the expression is a sum of
    ``c*x^k`` (``_sparse_coefficients``), else through SymPy's ``Poly``.
    """
    read = _coefficients_and_variable(expr)
    return None if read is None else read[0]


def _coefficients_and_variable(expr):
    """Return ``(coefficients, var)`` for ``_integer_coefficients``, or None.

    ``free_symbols`` of a sum is computed anew on every access (40 us at
    degree 12), so it is read once here and the symbol kept.
    """
    symbols = expr.free_symbols if isinstance(expr, sympy.Expr) else ()
    if len(symbols) == 1:
        (symbol,) = symbols
        direct = _sparse_coefficients(expr, symbol)
        if direct is not None:
            if not all(type(c) is int for c in direct.values()):
                return None  # rational coefficients: not over Z
            degree = max(direct)
            return [direct.get(k, 0) for k in range(degree, -1, -1)], symbol
    poly = _univariate_poly(expr)
    if poly is None or poly.domain != sympy.ZZ:
        return None
    return [int(c) for c in poly.all_coeffs()], poly.gen


def factor_polynomial_mod(expr, modulus):
    """Factor a univariate polynomial over ``F_p`` (PARI ``factormod``)."""
    _keep_coeff = _sympy_internals.keep_coeff

    p = int(modulus)
    # SymPy takes the integer content out first and does not reduce it
    # modulo p: ``factor(9*x - 9, modulus=5)`` is ``9*(x - 1)``.
    coefficients, var = _take_coefficients(expr)
    content = math.gcd(*coefficients)  # positive, as Poly.primitive gives
    primitive = [c // content for c in coefficients]
    poly = PARI.Pol(primitive, variable(var.name))
    unit = content * _symmetric(
        PARI.lift(PARI.pollead(poly * PARI.Mod(1, p))), p
    )
    factors = [
        (_mod_polynomial(f, p, var), e)
        for f, e in _factor_rows(PARI.factormod(poly, p))
    ]
    product = sympy.Mul(*(f**e for f, e in factors))
    return _keep_coeff(sympy.Integer(unit), product)


def gcd_mod(a, b, modulus):
    """Return the monic gcd of two polynomials over ``F_p``."""
    p = int(modulus)
    var = _polynomial_variable(a if a != 0 else b)
    one = PARI.Mod(1, p)
    result = PARI.gcd(to_pari(a) * one, to_pari(b) * one)
    if result == 0:
        return sympy.S.Zero
    return _mod_polynomial(result / PARI.pollead(result), p, var)


def isirreducible(expr, modulus=None):
    """Whether a polynomial is irreducible over Q, or over ``F_p``.

    As in PARI, a constant is not irreducible; SymPy says it is.
    """
    poly = to_pari(expr)
    if modulus is not None:
        poly = poly * PARI.Mod(1, int(modulus))
    return bool(PARI.polisirreducible(poly))


# Last: these modules import this one, and the names are
# used only when called.
from ._output import from_pari  # noqa: E402
