# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Conversion of Python, ER2 and SymPy values to PARI (to_pari)."""

import re
from fractions import Fraction

from er2 import _lazy, _sympy_internals
from er2.runtime.finite_field import FiniteFieldElement
from er2.runtime.matrix import Matrix
from er2.runtime.modular import Mod
from er2.runtime.qfb import Qfb
from er2.runtime.quadratic import QuadraticNumber
from er2.runtime.rational import RationalFunction
from er2.runtime.real import Real
from er2.runtime.series import PowerSeries

from ._start import _GP_INFINITY, PARI, _Gen, _gp, register, start, sympy

register(globals())  # PARI and the GP functions, once PARI starts


def to_pari(obj):
    """Convert an ER2, Python or SymPy object to a PARI object.

    Numbers, ``Mod``, ``Qfb``, lists, SymPy polynomials and rational
    functions (``t_POL``, ``t_RFRAC``), series with an ``O`` term
    (``t_SER``), matrices, and ``oo`` are supported.
    """
    if isinstance(obj, _Gen):
        return obj
    if isinstance(obj, RationalFunction):
        return obj._pari()  # the PARI object it already holds (D26)
    if isinstance(obj, PowerSeries):
        return obj._pari()  # its t_SER (D34 step 2b)
    if isinstance(obj, Matrix):
        return _er2_matrix_to_pari(obj)  # D34 step 5
    if isinstance(obj, QuadraticNumber):  # D36: a + b*sqrt(d)
        a, b = to_pari(obj._a), to_pari(obj._b)
        if obj._d == -1:
            return a + b * PARI("I")
        return a + b * PARI.quadgen(4 * obj._d)  # w with w^2 = d
    if isinstance(obj, Real):
        return _GP_REAL(to_pari(obj._fraction()), obj._prec)
    if isinstance(obj, (bool, int)):
        return PARI(int(obj))
    if isinstance(obj, Fraction):
        return PARI(obj.numerator) / obj.denominator
    if isinstance(obj, Mod):
        if obj.is_polynomial:
            return PARI.Mod(to_pari(obj.lift()), to_pari(obj.modulus))
        return PARI.Mod(int(obj.lift()), int(obj.modulus))
    if isinstance(obj, FiniteFieldElement):
        return ff_element(obj)
    if isinstance(obj, Qfb):
        return PARI.Qfb(int(obj.a), int(obj.b), int(obj.c))
    if isinstance(obj, float):
        return PARI(obj)
    if isinstance(obj, (list, tuple)):
        return PARI([to_pari(item) for item in obj])
    if isinstance(obj, str):
        return obj
    if not _lazy.sympy_loaded():
        raise TypeError(f"cannot convert {type(obj).__name__} to PARI")
    if isinstance(obj, sympy.MatrixBase):
        return _matrix_to_pari(obj)
    if isinstance(obj, sympy.Basic):
        return _sympy_to_pari(obj)
    raise TypeError(f"cannot convert {type(obj).__name__} to PARI")


def _int_matrix(rows, cols, entries):
    """Build a PARI integer matrix from GP text: ``[1,2;3,4]``.

    The one place where GP parses text made from values (D23): passing
    the entries one by one costs 88 us for a 10x10 matrix, the text 39 us.
    It is safe because every entry is checked to be exactly an ``int``,
    whose text is digits and a sign; anything else raises before GP sees
    it.  A single row is written ``Mat([...])``, since ``[...]`` alone is a
    vector in GP.
    """
    # the same check as ``all(type(v) is int ...)``, done in C
    if not set(map(type, entries)) <= {int}:
        raise TypeError("_int_matrix() takes Python ints only")
    if len(entries) != rows * cols or not rows or not cols:
        raise ValueError("_int_matrix() needs rows * cols entries")
    # str() of the rows writes the digits in C: "[[1, 2], [3, 4]]" becomes
    # "1, 2;3, 4" (a third of the time of joining entry by entry)
    grid = [entries[i * cols : (i + 1) * cols] for i in range(rows)]
    text = str(grid)[2:-2].replace("], [", ";")
    return PARI(f"Mat([{text}])" if rows == 1 else f"[{text}]")


def _rational_matrix(rows, cols, pairs):
    """Build a PARI matrix over Q from ``(numerator, denominator)`` ints.

    The same GP text as ``_int_matrix``, with ``n/d`` entries: one call
    instead of a PARI division per entry.  Safe for the same reason:
    both numbers are checked to be exactly ``int`` before GP sees them.
    """
    if not set(map(type, (v for pair in pairs for v in pair))) <= {int}:
        raise TypeError("_rational_matrix() takes Python ints only")
    if any(d <= 0 for _, d in pairs):
        raise ValueError("_rational_matrix() needs positive denominators")
    entries = [str(n) if d == 1 else f"{n}/{d}" for n, d in pairs]
    if len(entries) != rows * cols or not rows or not cols:
        raise ValueError("_rational_matrix() needs rows * cols entries")
    text = ";".join(
        ",".join(entries[i * cols : (i + 1) * cols]) for i in range(rows)
    )
    return PARI(f"Mat([{text}])" if rows == 1 else f"[{text}]")


def _er2_matrix_to_pari(obj):
    """Convert an ER2 ``Matrix``: GP text over Z or Q, else entry by entry."""
    rows, cols, flat = obj._r, obj._c, obj._flat
    if rows and cols:
        kind = obj._kind()
        if kind == "ZZ":
            return _int_matrix(rows, cols, [int(e) for e in flat])
        if kind == "QQ":
            pairs = [(int(e.numerator), int(e.denominator)) for e in flat]
            return _rational_matrix(rows, cols, pairs)
    return PARI.matrix(rows, cols, [to_pari(e) for e in flat])


def _matrix_to_pari(obj):
    """Convert a SymPy matrix.

    A matrix over Z or Q — the only kind dispatch sends to PARI — is
    read out of SymPy's ``DomainMatrix`` as plain integers or fractions,
    which costs about a tenth of what ``flat()`` costs, because it never
    builds the ``sympy.Integer`` objects in between.  Conversion is most
    of ER2's time on a matrix call (ARCHITECTURE §2.1), so this is where
    that time is.  Any other matrix takes the general route.
    """
    rep = _sympy_internals.domain_matrix(obj)
    domain = getattr(rep, "domain", None)
    if domain is not None and domain.is_ZZ:
        entries = [int(v) for v in rep.to_list_flat()]
        if obj.rows and obj.cols:
            return _int_matrix(obj.rows, obj.cols, entries)
    elif domain is not None and domain.is_QQ:
        entries = [
            (int(v.numerator), int(v.denominator)) for v in rep.to_list_flat()
        ]
        if obj.rows and obj.cols:
            return _rational_matrix(obj.rows, obj.cols, entries)
        entries = [PARI(n) / d for n, d in entries]
    else:
        entries = [to_pari(entry) for entry in obj.flat()]
    return PARI.matrix(obj.rows, obj.cols, entries)


# Fixed GP functions used by the conversions.  Only these constant texts
# are ever parsed by GP; user values are passed as arguments.
_GP_REAL = _gp("_GP_REAL", "(q, bits) -> localbitprec(bits); q * 1.")
_GP_SERIES = _gp("_GP_SERIES", "(p, v, n) -> p + O(v^n)")
_GP_FACTORIAL = _gp("_GP_FACTORIAL", "(n) -> n!")
# Members of a ``t_FFELT``: cypari2 has no attribute access for them.
_GP_FF_COEFFICIENTS = _gp("_GP_FF_COEFFICIENTS", "(x) -> Vecrev(x.pol)")
_GP_FF_FIELD = _gp(
    "_GP_FF_FIELD", "(x) -> [x.p, Vecrev(lift(x.mod)), variable(x.mod)]"
)
_IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
# Names created with ``varhigher`` because GP reserves them.
_CREATED: set[str] = set()

# How many Python callbacks PARI is running now (pari_closures).  A PARI
# object made inside one lives on PARI's temporary stack and must not be
# kept: ER2 rational values made there keep their SymPy form instead (D26).
_CALLBACK_DEPTH = [0]


def in_callback():
    """Whether PARI is running a Python callback right now."""
    return _CALLBACK_DEPTH[0] > 0


def variable(name):
    """Return the PARI variable called ``name``.

    GP's own variable (``'x``) is used for ordinary names.  GP reserves
    the names of its functions and constants (``sigma``, ``I``, ``Pi``),
    so those get a new variable with that name, created once and found
    again in ``variables()``.

    This never triggers a PARI error and never keeps a PARI object between
    calls: inside a Python callback (``pari.sum(f, ...)``) a PARI error
    would abort the outer PARI call, and a kept object would outlive
    PARI's temporary stack.
    """
    if _IDENTIFIER.fullmatch(name) and name not in _GP_NAMES:
        return PARI("'" + name)
    if name in _CREATED:
        for var in PARI.variables():
            if str(var) == name:
                return var
    _CREATED.add(name)
    return PARI.varhigher(name)


def _sympy_to_pari(expr):
    """Convert a SymPy number, polynomial, rational function or series."""
    if isinstance(expr, sympy.Rational):
        return PARI(int(expr.p)) / int(expr.q)
    if isinstance(expr, sympy.Float):
        exact = sympy.Rational(expr)
        return _GP_REAL(to_pari(exact), expr._prec)
    if expr is sympy.oo or expr is sympy.S.NegativeInfinity:
        start()
        return _GP_INFINITY[1 if expr is sympy.oo else -1]
    if expr is sympy.I:
        return PARI("I")
    order = expr.getO() if isinstance(expr, sympy.Expr) else None
    if order is not None:
        return _series_to_pari(expr, order)
    if not isinstance(expr, sympy.Expr):
        raise TypeError(f"cannot convert {type(expr).__name__} to PARI")
    if expr.is_number:
        re, im = expr.as_real_imag()
        if all(part.is_Rational or part.is_Float for part in (re, im)):
            if im == 0:
                return _sympy_to_pari(re)
            return _sympy_to_pari(re) + _sympy_to_pari(im) * PARI("I")
        # An inexact number (pi, sqrt(2), log(3)) becomes a real, as in GP.
        digits = int(PARI.get_real_precision()) + 5
        value = expr.evalf(digits)
        if value.is_number and value != expr:
            return _sympy_to_pari(value)
        raise TypeError(f"cannot convert the number {expr} to PARI")
    fast = _univariate_to_pari(expr)
    if fast is not None:
        return fast
    numerator, denominator = sympy.fraction(sympy.together(expr))
    result = _polynomial_to_pari(numerator)
    if denominator != 1:
        result = result / _polynomial_to_pari(denominator)
    return result


def _coefficient(c):
    """Return a SymPy Integer or Rational as an exact number, or None."""
    if c.is_Integer:
        return int(c)
    if c.is_Rational:
        return PARI(int(c.p)) / int(c.q)
    return None


def _term(term, symbol):
    """Return ``(degree, coefficient)`` of ``c*x^k``, or None."""
    if term == symbol:
        return 1, 1
    if term.is_Pow:
        base, exponent = term.args
        if base == symbol and exponent.is_Integer and int(exponent) > 0:
            return int(exponent), 1
        return None
    if term.is_Number:
        c = _coefficient(term)
        return None if c is None else (0, c)
    if term.is_Mul and len(term.args) == 2 and term.args[0].is_Number:
        c = _coefficient(term.args[0])
        rest = _term(term.args[1], symbol)
        if c is None or rest is None or rest[1] != 1:
            return None
        return rest[0], c
    return None


def _sparse_coefficients(expr, symbol):
    """Read ``sum c_k x^k`` (rational ``c_k``) straight from its terms.

    SymPy's ``Poly`` constructor is general and slow: for a degree-12
    polynomial it costs ten times PARI's ``factormod`` on it.  An
    expanded polynomial in one symbol is an ``Add`` of ``c*x^k`` terms,
    which can be read directly.  Anything else — a product, a power of
    a sum, a symbolic coefficient — returns None, and the caller builds
    the ``Poly`` as before.
    """
    terms = expr.args if expr.is_Add else (expr,)
    out = {}
    for term in terms:
        read = _term(term, symbol)
        if read is None:
            return None
        k, c = read
        out[k] = out.get(k, 0) + c
    return out or None


def _univariate_to_pari(expr):
    """Build a ``t_POL`` from a univariate polynomial over Q, or None.

    The general route below calls ``together`` to split a rational
    function into a numerator and a denominator, and that single call
    is about three quarters of what converting a degree-4 polynomial
    costs — for polynomials, to learn that the denominator is 1.  A
    polynomial over Z or Q instead goes straight to ``Pol``, which is
    one PARI call rather than one per term (ARCHITECTURE §2.1).

    Returns None for anything this cannot prove it handles — a rational
    function, several variables, irrational or symbolic coefficients —
    and that takes the general route unchanged.
    """
    symbols = expr.free_symbols
    if len(symbols) != 1:
        return None
    (symbol,) = symbols
    direct = _sparse_coefficients(expr, symbol)
    if direct is not None:
        degree = max(direct)
        coefficients = [direct.get(k, 0) for k in range(degree, -1, -1)]
        return PARI.Pol(coefficients, variable(symbol.name))
    try:
        poly = sympy.Poly(expr, symbol)
    except sympy.PolynomialError:
        return None
    # ``Poly(sin(x), x)`` succeeds with ``sin(x)`` as its generator.
    if poly.gens != (symbol,):
        return None
    domain = poly.domain
    if domain.is_ZZ:
        coefficients = [int(c) for c in poly.all_coeffs()]
    elif domain.is_QQ:
        coefficients = [PARI(int(c.p)) / int(c.q) for c in poly.all_coeffs()]
    else:
        return None
    return PARI.Pol(coefficients, variable(symbol.name))


def _polynomial_to_pari(expr):
    """Build a PARI polynomial from a SymPy polynomial expression."""
    symbols = sorted(expr.free_symbols, key=lambda s: s.name)
    if not symbols:
        return _sympy_to_pari(sympy.sympify(expr))
    try:
        poly = sympy.Poly(expr, *symbols)
    except sympy.PolynomialError:
        raise TypeError(f"{expr} is not a polynomial") from None
    variables = [variable(s.name) for s in symbols]
    result = PARI(0)
    for exponents, coefficient in poly.terms():
        term = _sympy_to_pari(sympy.sympify(coefficient))
        for var, exponent in zip(variables, exponents):
            term = term * var**exponent
        result = result + term
    return result


def _series_to_pari(expr, order):
    """Convert ``p + O(x^n)`` (around 0, one variable) to a PARI series."""
    variables = order.variables
    if len(variables) != 1 or any(point != 0 for point in order.point):
        raise TypeError("only series around 0 in one variable convert to PARI")
    (var,) = variables
    term = order.expr
    exponent = sympy.degree(term, var) if term != 1 else 0
    return _GP_SERIES(
        to_pari(expr.removeO()), variable(var.name), int(exponent)
    )


# Last: these modules import this one, and the names are
# used only when called.
from ._fields import ff_element  # noqa: E402
from ._table import _GP_NAMES  # noqa: E402
