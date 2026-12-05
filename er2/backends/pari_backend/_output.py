# (c) ER2 2026
"""Conversion of PARI results to ER2 and SymPy (from_pari)."""

import re

from er2.runtime.finite_field import FiniteFieldElement
from er2.runtime.modular import Mod
from er2.runtime.numbers import Rational
from er2.runtime.qfb import Qfb

from ._fields import _finite_field, ff_coefficients
from ._start import PARI, _Gen, register, sympy

register(globals())  # PARI and the GP functions, once PARI starts


def from_pari(obj):
    """Convert a PARI object to ER2 numbers, lists and SymPy objects.

    Raises ``TypeError`` for PARI types that ER2 does not support
    (``t_PADIC``, ``t_FFELT``, ``t_CLOSURE``, ...); ``pari.raw`` gives the
    unconverted result.
    """
    if not isinstance(obj, _Gen):
        return obj
    kind = obj.type()
    converter = _FROM_PARI.get(kind)
    if converter is None:
        raise TypeError(
            f"ER2 cannot convert the PARI type {kind} yet; "
            "use pari.raw to get the raw PARI object"
        )
    return converter(obj)


def _real(obj):
    """Convert a ``t_REAL`` exactly to an ER2 ``Real`` (D34 step 3)."""
    from er2.runtime import real

    bits = int(PARI.bitprecision(obj))
    if obj == 0:
        return real.make(0, 0, bits)
    shift = bits - 1 - int(PARI.exponent(obj))
    mantissa = int(PARI.truncate(obj * PARI(2) ** shift))
    return real.make(mantissa, -shift, bits)


def _sympy_real(obj):
    """Convert a ``t_REAL`` exactly to a SymPy ``Float``."""
    bits = int(PARI.bitprecision(obj))
    if obj == 0:
        return sympy.Float(0, precision=bits)
    shift = bits - 1 - int(PARI.exponent(obj))
    mantissa = int(PARI.truncate(obj * PARI(2) ** shift))
    return sympy.Float(
        sympy.Integer(mantissa) / sympy.Integer(2) ** shift, precision=bits
    )


def _sympify(value):
    """Return ``value`` as a SymPy object, for use as a coefficient."""
    try:
        return sympy.sympify(value, strict=True)
    except (sympy.SympifyError, TypeError):
        raise TypeError(
            f"ER2 cannot use {value!r} as a coefficient of a polynomial"
        ) from None


def _rational_leaves(obj):
    """Whether a PARI value is built from rationals only (no Mod, real...)."""
    kind = obj.type()
    if kind in ("t_INT", "t_FRAC"):
        return True
    if kind == "t_POL":
        return all(_rational_leaves(c) for c in PARI.Vec(obj))
    if kind == "t_RFRAC":
        return _rational_leaves(PARI.numerator(obj)) and _rational_leaves(
            PARI.denominator(obj)
        )
    return False


def _rational_function(obj):
    """Convert a ``t_POL`` or ``t_RFRAC`` (D34 step 4).

    Over Q it is an ER2 ``RationalFunction``, which prints as SymPy's
    expression without SymPy; other coefficients (``Mod``, reals), or a
    value made inside a callback PARI runs (D26c), give SymPy's.
    """
    from ._input import in_callback

    if not in_callback() and _rational_leaves(obj):
        from er2.runtime import rational

        return rational._wrap(obj)
    return sympy_form(obj)


def sympy_form(obj):
    """Return a ``t_POL`` or ``t_RFRAC`` as a SymPy expression."""
    if obj.type() == "t_RFRAC":
        return _polynomial(PARI.numerator(obj)) / _polynomial(
            PARI.denominator(obj)
        )
    return _polynomial(obj)


def _polynomial(obj):
    """Convert a ``t_POL`` to a SymPy expression."""
    var = sympy.Symbol(str(PARI.variable(obj)))
    coefficients = [_sympify(from_pari(c)) for c in PARI.Vecrev(obj)]
    return sympy.Add(*(c * var**k for k, c in enumerate(coefficients)))


def _series(obj):
    """Convert a ``t_SER`` to an ER2 ``PowerSeries`` (D34 step 2b).

    Only a series in one variable with rational coefficients, and not
    inside a callback that PARI runs (D26c); any other is SymPy's.
    """
    from er2.runtime import series

    from ._input import in_callback

    if not in_callback() and series.rational_coefficients(obj):
        return series.make(obj)
    return _sympy_series(obj)


def _sympy_series(obj):
    """Convert a ``t_SER`` to a SymPy series ``p + O(x^n)``.

    ``expand`` only when there is something to expand.  ``_polynomial``
    already returns an expanded ``Add`` when the coefficients are
    numbers, and ``expand`` on an expanded expression still costs about
    250 us — two thirds of this conversion (ARCHITECTURE §2.1).  Two
    cases do need it, and both are checked rather than assumed:
    coefficients that are polynomials in another variable, where PARI
    writes ``(y + 1)*x^2``; and a negative valuation, where ``truncate``
    gives a rational function, so ``1/x + 1`` arrives as ``(x + 1)/x``.
    """
    var = PARI.variable(obj)
    precision = int(PARI.serprec(obj, var))
    truncated = PARI.truncate(obj)
    body = _sympify(from_pari(truncated))
    if truncated.type() != "t_POL" or len(body.free_symbols) != 1:
        body = sympy.expand(body)
    symbol = sympy.Symbol(str(var))
    # O(1) keeps its variable, as SymPy's own series write it
    return body + sympy.Order(symbol**precision, (symbol, 0))


def _matrix(obj):
    """Convert a ``t_MAT`` to a SymPy matrix.

    The way back from PARI is the same story as ``_matrix_to_pari``
    (ARCHITECTURE §2.1): building the matrix through SymPy's public
    constructor sympifies every entry one at a time.  A matrix over Z
    or Q can instead be handed to SymPy as a ``DomainMatrix``, which is
    the representation ``Matrix`` keeps internally anyway, and that is
    about seven times faster.  Anything else takes the general route.
    """
    rows, cols = map(int, PARI.matsize(obj))
    if not rows or not cols:
        # an empty result (the kernel of an invertible matrix) needs no
        # entries converted: the general route below costs 60 us for it
        return sympy.zeros(rows, cols)
    read = _rational_entries(obj, rows * cols)
    if read is not None:
        domain, values = read
        return _domain_matrix(values, rows, cols, domain)
    entries = [obj[i, j] for i in range(rows) for j in range(cols)]
    kinds = {entry.type() for entry in entries}
    if entries and kinds <= {"t_INT"}:
        domain = sympy.ZZ
        values = [domain(int(entry)) for entry in entries]
    elif entries and kinds <= {"t_INT", "t_FRAC"}:
        domain = sympy.QQ
        values = [
            domain(int(PARI.numerator(e)), int(PARI.denominator(e)))
            for e in entries
        ]
    else:
        flat = [_sympify(from_pari(entry)) for entry in entries]
        return sympy.Matrix(rows, cols, flat)
    return _domain_matrix(values, rows, cols, domain)


def _domain_matrix(values, rows, cols, domain):
    """Return a SymPy Matrix from row-major ``values`` over ``domain``."""
    from sympy.polys.matrices import DomainMatrix

    grid = [values[i * cols : (i + 1) * cols] for i in range(rows)]
    return DomainMatrix(grid, (rows, cols), domain).to_Matrix()


_INTEGER = re.compile(r"-?\d+")
_FRACTION = re.compile(r"(-?\d+)/(\d+)")


def _rational_entries(obj, count):
    """Read a matrix over Z or Q from PARI's text: ``(domain, values)``.

    None for anything else.

    Asking PARI for each entry, its type and its value costs three calls
    per entry; the text of the whole matrix is one call and Python reads
    the numbers three times faster.  Only a matrix whose every entry is
    an integer (``-12``) or a fraction (``-7/9``) is read this way; any
    other text (``Mod(1, 3)``, ``x + 1``, ``1.5000``) gives None and the
    caller takes the entry-by-entry route.
    """
    text = str(obj)
    if text.startswith("Mat(") and text.endswith(")"):
        text = text[4:-1]  # a single row prints as Mat([...])
    if not (text.startswith("[") and text.endswith("]")):
        return None
    tokens = text[1:-1].replace(";", ",").split(",")
    if len(tokens) != count:
        return None
    try:
        # int() takes exactly a signed integer (spaces around allowed)
        # and refuses "1/2", "Mod(1", "x" and "1.5": all in C
        return sympy.ZZ, list(map(int, tokens))
    except ValueError:
        pass
    values = []
    for token in tokens:
        token = token.strip()
        if _INTEGER.fullmatch(token):
            values.append(sympy.QQ(int(token)))
            continue
        fraction = _FRACTION.fullmatch(token)
        if fraction is None:
            return None
        values.append(sympy.QQ(int(fraction[1]), int(fraction[2])))
    return sympy.QQ, values


_FROM_PARI = {
    "t_INT": lambda obj: int(int(obj)),
    "t_FRAC": lambda obj: Rational(
        int(PARI.numerator(obj)), int(PARI.denominator(obj))
    ),
    "t_REAL": _real,
    "t_COMPLEX": lambda obj: (
        _sympify(from_pari(PARI.real(obj)))
        + sympy.I * _sympify(from_pari(PARI.imag(obj)))
    ),
    "t_INTMOD": lambda obj: Mod(int(PARI.lift(obj)), int(obj.mod())),
    "t_POLMOD": lambda obj: Mod(
        from_pari(PARI.lift(obj)), from_pari(obj.mod())
    ),
    "t_POL": lambda obj: _rational_function(obj),
    "t_RFRAC": lambda obj: _rational_function(obj),
    "t_SER": _series,
    "t_QFB": lambda obj: Qfb(int(obj[0]), int(obj[1]), int(obj[2])),
    "t_FFELT": lambda obj: FiniteFieldElement(
        _finite_field(obj), ff_coefficients(obj)
    ),
    "t_INFINITY": lambda obj: sympy.oo if obj > 0 else -sympy.oo,
    "t_VEC": lambda obj: [from_pari(item) for item in obj],
    "t_COL": lambda obj: [from_pari(item) for item in obj],
    "t_VECSMALL": lambda obj: [int(int(item)) for item in obj],
    "t_MAT": _matrix,
    "t_STR": str,
}
