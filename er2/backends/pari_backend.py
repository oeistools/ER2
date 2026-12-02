# (c) ER2 2026
"""The PARI backend: number theory through cypari2 (ARCHITECTURE.md §3.7).

There is a single ``cypari2.Pari()`` instance.  Arguments are converted
with ``to_pari`` and results with ``from_pari``, so users never receive a
raw ``cypari2.gen`` unless they ask for one through ``pari.raw``.

The functions come from ``er2/data/pari_functions.csv`` (§3.5, D10):
``PRELUDE`` holds the ``prelude`` rows, which become top-level names, and
``pari`` gives every ``prelude`` and ``namespace`` row as ``pari.<name>``.
"""

import csv
import functools
import glob
import math
import os
import re
import warnings
from fractions import Fraction

from er2 import _lazy, _sympy_internals
from er2.runtime.factorization import Factorization
from er2.runtime.finite_field import FiniteField, FiniteFieldElement
from er2.runtime.modular import Mod
from er2.runtime.numbers import Rational
from er2.runtime.qfb import Qfb
from er2.runtime.rational import RationalFunction

__all__ = [
    "PARI",
    "PariError",
    "PRELUDE",
    "charpoly",
    "dedekind_psi",
    "det",
    "discriminant",
    "expand_series",
    "euler_product",
    "euler_product_series",
    "factor",
    "factor_polynomial",
    "factor_extension",
    "factor_polynomial_mod",
    "nroots",
    "ff_charpoly",
    "ff_coefficients",
    "ff_element",
    "ff_lift",
    "ff_minpoly",
    "ff_modulus",
    "ff_polynomial",
    "from_pari",
    "gcd_mod",
    "hadamard_product",
    "hermite_form",
    "isirreducible",
    "inverse",
    "is_modular_polynomial",
    "is_prime_number",
    "is_rational_polynomial",
    "is_rational_univariate",
    "jordan_totient",
    "carmichael",
    "liouville",
    "piltz_tau",
    "unitary_sigma",
    "kernel",
    "minpoly",
    "number_field",
    "number_field_class_group",
    "pari",
    "prime_ideals",
    "prime_power",
    "radical",
    "rank",
    "resultant",
    "set_precision",
    "series_laplace",
    "series_reverse",
    "set_stack",
    "smith_form",
    "solve_linear",
    "to_pari",
    "variable",
]

# os.path, not pathlib: pathlib costs 2.7 ms of startup (PERFORMANCE_ROADMAP)
TABLE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.realpath(__file__))),
    "data",
    "pari_functions.csv",
)


class _SympyOnDemand:
    """``sympy.X`` imports SymPy on first use (``er2._lazy``).

    Number theory never needs SymPy; only conversions of SymPy objects and
    of PARI polynomials, series and reals do.
    """

    def __getattr__(self, name):
        return getattr(_lazy.sympy(), name)


sympy = _SympyOnDemand()


class _NotStartedError(Exception):
    """Stands for ``cypari2.PariError`` until PARI starts."""


class _Pending:
    """A PARI object not made yet; PARI starts on its first use.

    PARI is loaded only when a program uses it (D24, user 2026-11-26):
    importing cypari2 and starting PARI is about a third of ER2's start,
    and a program that only computes with ``int`` or SymPy never needs
    it.  ``PARI`` and the fixed GP functions below are ``_Pending``
    until then; ``start()`` replaces them, in this module, by the real
    objects, so once PARI runs nothing goes through this class.
    """

    __slots__ = ("_name",)

    def __init__(self, name):
        self._name = name

    def _real(self):
        start()
        return _STARTED[self._name]

    def __call__(self, *args, **kwargs):
        return self._real()(*args, **kwargs)

    def __getattr__(self, name):
        return getattr(self._real(), name)

    def __repr__(self):
        return f"<PARI {self._name}, not started yet>"


_STARTED: dict[str, object] = {}  # name -> real object, once PARI runs
_GP_TEXT: dict[
    str, str
] = {}  # module name -> its fixed GP text, compiled at start
PARI = _Pending("PARI")
PariError = _NotStartedError
# No object is a PARI object before PARI starts: ``isinstance(x, _Gen)``
# stays cheap and False until then.
_Gen = type("_NoGen", (), {})


def pari_started():
    """Whether PARI has been started (by a computation that needed it)."""
    return bool(_STARTED)


def start():
    """Import cypari2 and start PARI, if not done yet."""
    global PariError, _Gen
    if _STARTED:
        return
    import cypari2

    # PARI precomputes a table of small primes when it starts: up to
    # 500000 by default, which is 20 of the 24 ms the start takes.  Up to
    # 65536 it takes 4 ms, and nothing gets slower: factoring numbers
    # whose primes lie between the two limits is in fact faster (250 us
    # against 680 us), and no result changes (2026-11-26, measured;
    # ARCHITECTURE §2.1).
    real = cypari2.Pari(maxprime=65536)
    _STARTED["PARI"] = real
    module = globals()
    if isinstance(module["PARI"], _Pending):  # unless a test replaced it
        module["PARI"] = real
    PariError = cypari2.PariError
    _Gen = cypari2.gen.Gen
    for name, text in _GP_TEXT.items():
        _STARTED[name] = real(text)
        if isinstance(module[name], _Pending):
            module[name] = _STARTED[name]
    _GP_INFINITY.update({1: real("+oo"), -1: real("-oo")})
    set_stack(max_size=DEFAULT_STACK_MAX)
    set_precision(DEFAULT_PRECISION)
    load_user_gp()


# The user's own GP functions (D30): every ``*.gp`` in ``~/.config/er2/gp``
# (``$XDG_CONFIG_HOME/er2/gp``) and in the directories of ``ER2_GP_PATH``
# (separated by ``os.pathsep``) is read when PARI starts, so programs that
# never use PARI pay nothing.  Their functions are ``pari.<name>``, with
# ER2's conversions; they are not stable API (STABILITY.md N1).
USER_FUNCTIONS: dict[str, object] = {}  # name -> the .gp file that defines it
_GP_DEFINITION = re.compile(r"^\s*([A-Za-z]\w*)\s*\([^()]*\)\s*=(?!=)", re.M)


def user_gp_directories():
    """Return the directories ER2 reads GP functions from, in order."""
    config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )
    directories = [os.path.join(config, "er2", "gp")]
    extra = os.environ.get("ER2_GP_PATH", "")
    directories += [d for d in extra.split(os.pathsep) if d]
    return directories


def load_user_gp():
    """Read the user's ``.gp`` files with PARI's ``read`` (D30).

    Files are read in name order, directory by directory.  A file that
    PARI cannot read gives a warning naming it, and the others are still
    read.  Returns ``USER_FUNCTIONS``.
    """
    for directory in user_gp_directories():
        for path in sorted(glob.glob(os.path.join(directory, "*.gp"))):
            try:
                PARI.read(path)
            except PariError as error:
                warnings.warn(
                    f"ER2 could not read the GP file {path}: {error}",
                    RuntimeWarning,
                    stacklevel=2,
                )
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                for name in _GP_DEFINITION.findall(f.read()):
                    USER_FUNCTIONS[name] = path
    return USER_FUNCTIONS


def _user_function(name):
    """Return ER2's function for the user's GP function ``name``."""

    def function(*args):
        start()
        closure = PARI(name)  # an identifier defined by the user's file
        return from_pari(closure(*[to_pari(a) for a in args]))

    function.__name__ = function.__qualname__ = name
    function.__doc__ = (
        f"The user's GP function {name}, from {USER_FUNCTIONS[name]} (D30)."
    )
    return function


def _gp(name, text):
    """Return the fixed GP function ``text``, compiled when PARI starts."""
    _GP_TEXT[name] = text
    return _Pending(name)


# PARI's default maximum stack is only ~8 MB.  The maximum is reserved
# address space; the stack grows into it only when a computation needs it.
DEFAULT_STACK_MAX = 2**30


def set_stack(size=None, max_size=None):
    """Set the PARI stack size and its maximum, in bytes.

    This clears the PARI stack, so call it before a computation, not
    during one.  ``None`` keeps the current value.
    """
    size = PARI.stacksize() if size is None else size
    max_size = PARI.stacksizemax() if max_size is None else max_size
    PARI.allocatemem(size, max(size, max_size), silent=True)


def set_precision(digits):
    """Set the precision of real results, in decimal digits."""
    PARI.set_real_precision(digits)


# cypari2 lowers PARI's real precision to 15 digits (a Python float); ER2
# uses GP's default, 38 digits.  cypari2 methods do not read this default,
# so ``_function`` passes it to every method that takes ``precision``.
DEFAULT_PRECISION = 38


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
    text = ";".join(
        ",".join(map(str, entries[i * cols : (i + 1) * cols]))
        for i in range(rows)
    )
    return PARI(f"Mat([{text}])" if rows == 1 else f"[{text}]")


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
            PARI(int(v.numerator)) / int(v.denominator)
            for v in rep.to_list_flat()
        ]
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
_GP_INFINITY: dict[int, object] = {}  # filled when PARI starts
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
        if base == symbol and exponent.is_Integer and exponent > 0:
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


def _polynomial(obj):
    """Convert a ``t_POL`` to a SymPy expression."""
    var = sympy.Symbol(str(PARI.variable(obj)))
    coefficients = [_sympify(from_pari(c)) for c in PARI.Vecrev(obj)]
    return sympy.Add(*(c * var**k for k, c in enumerate(coefficients)))


def _series(obj):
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
    return body + sympy.O(sympy.Symbol(str(var)) ** precision)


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
    "t_POL": _polynomial,
    "t_RFRAC": lambda obj: (
        _polynomial(PARI.numerator(obj)) / _polynomial(PARI.denominator(obj))
    ),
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


def _factor_rows(matrix):
    """Yield the ``(factor, exponent)`` rows of a PARI factorization."""
    for i in range(int(PARI.matsize(matrix)[0])):
        yield matrix[i, 0], int(matrix[i, 1])


def _positive_integer(n, function):
    """Return ``n`` in PARI, or raise if it is not a positive integer."""
    n = to_pari(n)
    if n.type() != "t_INT" or n <= 0:
        raise ValueError(f"{function}() needs a positive integer")
    return n


def _call(pari_name, *args, **kwargs):
    function = getattr(PARI, pari_name)
    args = [to_pari(arg) for arg in args]
    kwargs = {key: to_pari(value) for key, value in kwargs.items()}
    return from_pari(function(*args, **kwargs))


def factor(n, limit=None):
    """Factor an integer or a rational number with PARI.

    ``limit=B`` gives a partial factorization: only primes up to ``B``
    are found by trial division, and factors that may be composite are
    listed in ``unfactored`` (D7).  A full factorization can take very
    long for large numbers; Ctrl-C interrupts it.
    """
    n = to_pari(n)
    if limit is None:
        matrix = PARI.factor(n)
    else:
        matrix = PARI.factor(n, to_pari(limit))
    pairs = [(int(p), e) for p, e in _factor_rows(matrix)]
    unit = 1
    if pairs and pairs[0][0] == -1:
        unit = -1
        pairs.pop(0)
    unfactored = ()
    if limit is not None:
        unfactored = [p for p, _ in pairs if not PARI.ispseudoprime(p)]
    return Factorization(pairs, unit=unit, unfactored=unfactored)


def factor_extension(expr, extension):
    """Factor a univariate polynomial over Q(alpha) with PARI's ``nffactor``.

    ``extension`` is one algebraic number ``alpha`` (``sqrt(2)``, ``I``,
    ``cbrt(3)``, ``sqrt(2) + sqrt(3)``) or a list of one.  The answer is
    written as ``sympy.factor(f, extension=alpha)`` writes it: monic
    factors with coefficients in ``alpha``, the leading coefficient in
    front.  SymPy gives the minimal polynomial of ``alpha``; PARI
    factors, 15 times faster than SymPy at degree 11 to 27.
    """
    _keep_coeff = _sympy_internals.keep_coeff

    alpha = extension[0] if isinstance(extension, (list, tuple)) else extension
    alpha = sympy.sympify(alpha)
    poly = _univariate_poly(expr)
    x, xv = poly.gen, variable(poly.gen.name)
    dummy = sympy.Dummy("alpha")
    minimal = sympy.Poly(sympy.minimal_polynomial(alpha, dummy), dummy)
    t = PARI.varlower("er2_alpha")  # below x: nffactor's requirement
    field = sum(
        (
            to_pari(c) * t**k
            for k, c in enumerate(reversed(minimal.all_coeffs()))
        ),
        PARI(0),
    )
    powers = [alpha**j for j in range(minimal.degree())]
    factors = []
    for g, e in _factor_rows(PARI.nffactor(field, to_pari(expr))):
        g = PARI.lift(g)
        terms = []
        for k in range(int(PARI.poldegree(g, xv)) + 1):
            c = PARI.polcoef(g, k, xv)
            value = sympy.Add(
                *[
                    _sympy_rational(PARI.polcoef(c, j, t)) * powers[j]
                    for j in range(len(powers))
                ]
            )
            terms.append(sympy.expand(value) * x**k)
        factors.append(sympy.Add(*terms) ** e)
    return _keep_coeff(sympy.sympify(poly.LC()), sympy.Mul(*factors))


def nroots(expr, n=15):
    """Return the numerical roots of a polynomial over Q, as ``nroots``.

    PARI's ``polroots`` computes them with about 40 extra decimal digits
    (``precision=`` in bits; the global ``realprecision`` is not
    touched), and each part is rounded to nearest with ``n`` digits: the
    correctly rounded value, which is also what SymPy gives (ARCHITECTURE
    §3.4).  Real roots first, in increasing order, then the complex ones
    by real and imaginary part, as SymPy orders them.
    """
    if _univariate_poly(expr).degree() < 1:
        return []
    bits = int((n + 40) * 3.33) + 64
    scale = 10 ** (n + 30)
    reals, complexes = [], []
    for r in PARI.polroots(to_pari(expr), precision=bits):
        re = sympy.Rational(int(PARI.round(PARI.real(r) * scale)), scale)
        im = sympy.Rational(int(PARI.round(PARI.imag(r) * scale)), scale)
        if im == 0:
            reals.append(re)
        else:
            complexes.append((re, im))
    reals.sort()
    complexes.sort()
    # a root at 0 is SymPy's exact 0, not 0.0
    return [sympy.Float(re, n) if re else sympy.S.Zero for re in reals] + [
        sympy.Float(re, n) + sympy.Float(im, n) * sympy.I
        for re, im in complexes
    ]


def _sympy_rational(c):
    """Return a PARI rational as a SymPy ``Rational``."""
    return sympy.Rational(int(c.numerator()), int(c.denominator()))


def is_rational_univariate(expr):
    """Whether ``expr`` is a univariate polynomial over Q.

    That is the case where PARI factors much faster than SymPy.

    ``Poly`` answers both questions at once, so this does not also call
    ``is_polynomial``, which walked the expression a second time: a
    generator other than ``var`` (``Poly(sin(x), x)``) means the same
    as ``is_polynomial`` returning False.  A dispatch predicate runs
    before any work is done, so its own cost is pure overhead (§2.1).
    """
    poly = _univariate_poly(expr)
    return poly is not None and poly.domain in (sympy.ZZ, sympy.QQ)


def _univariate_poly(expr):
    """Return ``expr`` as a univariate SymPy ``Poly``, or None.

    The one place that builds it, so a caller can keep the ``Poly``
    instead of building it again (each build of a degree-12 polynomial
    costs more than PARI's whole ``factormod``).
    """
    if not isinstance(expr, sympy.Expr):
        return None
    symbols = expr.free_symbols
    if len(symbols) != 1:
        return None
    (var,) = symbols
    try:
        poly = sympy.Poly(expr, var)
    except sympy.PolynomialError:
        return None
    return poly if poly.gens == (var,) else None


def expand_series(expr):
    """Expand arithmetic on truncated power series with PARI.

    SymPy leaves ``s * t`` unevaluated, so a user writes ``expand(s * t)``
    — and SymPy's ``expand`` on series is very slow: 11 ms for two
    six-term series, 612 ms at eighty terms, against 3.9 ms and 51 ms
    here (ARCHITECTURE §2.1).  PARI's ``t_SER`` arithmetic is eager and
    truncates the way SymPy does, including when the two operands have
    different precisions.

    The tree is walked rather than converted in one call because
    ``to_pari`` cannot convert an unevaluated ``Mul``.
    """
    try:
        return from_pari(_series_tree(expr))
    except (TypeError, PariError):
        # The predicate cannot prove that every leaf converts, so this
        # is a safety net rather than a path: the answer a user gets
        # must never depend on which backend ran (CLAUDE.md).
        from er2.backends import sympy_backend

        return sympy_backend.expand(expr)


def _series_tree(node):
    """Evaluate a SymPy ``Add``/``Mul``/``Pow`` tree with PARI operands."""
    if node.is_Add:
        total = PARI(0)
        for term in node.args:
            total = total + _series_tree(term)
        return total
    if node.is_Mul:
        product = PARI(1)
        for factor in node.args:
            product = product * _series_tree(factor)
        return product
    if node.is_Pow and node.args[1].is_Integer:
        return _series_tree(node.args[0]) ** int(node.args[1])
    return to_pari(node)


def factor_polynomial(expr):
    """Factor a univariate polynomial over Q with PARI, as SymPy would.

    The result has SymPy's form, ``-(x - 1)*(x + 1)``: PARI's primitive
    factors with the rational unit kept in front.
    """
    _keep_coeff = _sympy_internals.keep_coeff

    poly = to_pari(expr)
    matrix = PARI.factor(poly)
    factors = [(from_pari(f), e) for f, e in _factor_rows(matrix)]
    unit = from_pari(poly / PARI.factorback(matrix))
    product = sympy.Mul(*(f**e for f, e in factors))
    return _keep_coeff(sympy.sympify(unit), product)


def factorial(n):
    """Return ``n!`` exactly (GP's ``n!``; PARI's ``factorial`` is real)."""
    if isinstance(n, bool) or int(n) != n or n < 0:
        raise ValueError("factorial() needs a nonnegative integer")
    return from_pari(_GP_FACTORIAL(int(n)))


def _order(k, function):
    """Return ``k`` as a nonnegative PARI integer, or raise."""
    k = to_pari(k)
    if k.type() != "t_INT" or k < 0:
        raise ValueError(f"{function}() needs a nonnegative integer k")
    return k


def _prime_powers(n):
    """Yield ``(p, e)`` for ``p^e || n`` (PARI's factorization)."""
    matrix = PARI.factor(n)
    for i in range(int(PARI.matsize(matrix)[0])):
        yield matrix[i, 0], matrix[i, 1]


def dedekind_psi(n, k=1):
    """Dedekind psi ``psi_k(n) = n^k * prod(1 + 1/p^k)`` over ``p | n``.

    ``k = 1`` is Dedekind's psi (A001615); ``psi_k = J_2k / J_k``, the
    generalized psi (A065958, A065959, A065960 for k = 2, 3, 4).  ``psi``
    is not used as a name, because PARI's ``psi`` is the digamma
    function (``pari.digamma``), as is SciPy's (D5).
    """
    n, k = _positive_integer(n, "dedekind_psi"), _order(k, "dedekind_psi")
    result = PARI(1)
    for p, e in _prime_powers(n):
        result = result * p ** ((e - 1) * k) * (p**k + 1)
    return from_pari(result)


def piltz_tau(n, k):
    """Piltz divisor function ``tau_k(n)``, for any integer ``k``.

    For ``k >= 1``, the number of ordered factorizations of ``n`` into
    ``k`` factors (``tau_2`` is ``numdiv``; A007425, A007426 for k = 3,
    4).  It is multiplicative, with ``tau_k(p^e) = binomial(e + k - 1, e)``,
    which also defines it for ``k <= 0``: ``tau_0`` is the indicator of
    1 and ``tau_-1`` is ``mu`` ("frozen" Piltz functions, A007427,
    A007428 for k = -2, -3), and ``tau_a * tau_b = tau_(a + b)``
    (Dirichlet convolution).
    """
    n, k = _positive_integer(n, "piltz_tau"), to_pari(k)
    if k.type() != "t_INT":
        raise ValueError("piltz_tau() needs an integer k")
    result = PARI(1)
    for _, e in _prime_powers(n):
        result = result * PARI.binomial(e + k - 1, e)
    return from_pari(result)


def liouville(n):
    """Liouville's ``lambda(n) = (-1)^Omega(n)`` (A008836)."""
    n = _positive_integer(n, "liouville")
    return -1 if int(PARI.bigomega(n)) % 2 else 1


def carmichael(n):
    """Carmichael's ``lambda(n)``, the exponent of ``(Z/nZ)^*`` (A002322).

    The lcm of the cyclic factors of PARI's ``znstar(n)``.
    """
    n = _positive_integer(n, "carmichael")
    return from_pari(PARI.lcm(PARI.znstar(n)[1]) if n > 2 else PARI(1))


def unitary_sigma(n, k=1):
    """Unitary divisor sum ``sigma*_k(n) = prod(1 + p^(e k))`` (A034448).

    The sum of the ``k``-th powers of the unitary divisors ``d`` of ``n``
    (``gcd(d, n/d) = 1``); ``k = 0`` counts them, ``2^omega(n)``.
    """
    n, k = _positive_integer(n, "unitary_sigma"), _order(k, "unitary_sigma")
    result = PARI(1)
    for p, e in _prime_powers(n):
        result = result * (1 + p ** (e * k))
    return from_pari(result)


def jordan_totient(n, k):
    """Jordan's totient ``J_k(n) = n^k * prod(1 - 1/p^k)`` over ``p | n``.

    ``J_k(n)`` counts the ``k``-tuples in ``[1, n]`` whose gcd with ``n``
    is 1.  ``J_1`` is Euler's totient ``phi`` (PARI ``eulerphi``), and
    ``J_2(n) / phi(n)`` is ``dedekind_psi(n)``.
    """
    n, k = _positive_integer(n, "jordan_totient"), _order(k, "jordan_totient")
    result = n**k
    for p in PARI.factor(n)[0]:
        power = p**k
        result = result / power * (power - 1)
    return from_pari(result)


def radical(n):
    """Return ``rad(n)``, the product of the distinct primes of ``n``.

    GP: ``factorback(factorint(n)[, 1])``.
    """
    n = _positive_integer(n, "radical")
    return from_pari(PARI.factorback(PARI.factor(n)[0]))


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
    coefficients = [_symmetric(c, p) for c in PARI.Vecrev(PARI.lift(obj))] or [
        0
    ]
    return sympy.Add(
        *(c * var**i for i, c in enumerate(coefficients)), evaluate=True
    )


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
    """Return the coefficients the predicate read, or read them now."""
    if _HANDOFF and _HANDOFF[0] is expr:
        coefficients = _HANDOFF[1]
        _HANDOFF.clear()
        return coefficients
    _HANDOFF.clear()
    return _integer_coefficients(expr)


def is_modular_polynomial(expr, modulus):
    """Whether ``expr`` is a univariate polynomial over Z, nonzero mod p.

    A polynomial that vanishes modulo ``p`` stays with SymPy, which leaves
    it as it is (``factor(5*x^2, modulus=5)`` is ``5*x^2``).
    """
    coefficients = _integer_coefficients(expr)
    if coefficients is None:
        return False
    if not any(c % int(modulus) for c in coefficients):
        return False
    _HANDOFF[:] = [expr, coefficients]
    return True


def _integer_coefficients(expr):
    """Return the coefficients over Z, highest first, or None.

    Read straight from the terms when the expression is a sum of
    ``c*x^k`` (``_sparse_coefficients``), else through SymPy's ``Poly``.
    """
    if isinstance(expr, sympy.Expr) and len(expr.free_symbols) == 1:
        (symbol,) = expr.free_symbols
        direct = _sparse_coefficients(expr, symbol)
        if direct is not None:
            if not all(type(c) is int for c in direct.values()):
                return None  # rational coefficients: not over Z
            degree = max(direct)
            return [direct.get(k, 0) for k in range(degree, -1, -1)]
    poly = _univariate_poly(expr)
    if poly is None or poly.domain != sympy.ZZ:
        return None
    return [int(c) for c in poly.all_coeffs()]


def factor_polynomial_mod(expr, modulus):
    """Factor a univariate polynomial over ``F_p`` (PARI ``factormod``)."""
    _keep_coeff = _sympy_internals.keep_coeff

    p = int(modulus)
    var = _polynomial_variable(expr)
    # SymPy takes the integer content out first and does not reduce it
    # modulo p: ``factor(9*x - 9, modulus=5)`` is ``9*(x - 1)``.
    coefficients = _take_coefficients(expr)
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


# Finite fields (M5, D13).  An ER2 element carries its coefficients, so
# every operation rebuilds the PARI generator: no PARI object outlives the
# call that made it (M4).


def prime_power(q):
    """Return ``(p, k)`` with ``q = p^k``, or raise ``ValueError``."""
    if isinstance(q, bool) or not isinstance(q, int) or q < 2:
        raise ValueError(f"{q} is not a prime power")
    k = int(PARI.isprimepower(q))
    if k == 0:
        raise ValueError(f"{q} is not a prime power")
    return int(PARI.sqrtnint(q, k)), int(k)


def ff_modulus(p, k, name):
    """Return the coefficients of PARI's ``ffinit(p, k)``, constant first.

    The defining polynomial is PARI's choice (D13): ER2 needs no table of
    Conway polynomials, so field elements may print differently from
    SageMath's.
    """
    modulus = PARI.lift(PARI.ffinit(int(p), int(k), variable(name)))
    return [int(c) for c in PARI.Vecrev(modulus)]


def _ff_generator(field):
    """Return the PARI generator (``t_FFELT``) of an ER2 finite field."""
    coefficients = [int(c) for c in field.modulus_coefficients()]
    variables = variable(field.name)
    modulus = PARI.Polrev(coefficients, variables) * PARI.Mod(
        1, int(field.characteristic)
    )
    return PARI.ffgen(modulus)


def ff_element(element):
    """Return an ER2 finite field element as a PARI ``t_FFELT``."""
    generator = _ff_generator(element.parent)
    result = generator * 0
    for coefficient in reversed(element.coefficients()):
        result = result * generator + int(coefficient)
    return result


def ff_coefficients(obj):
    """Return the coefficients of a PARI ``t_FFELT``, constant first."""
    return [int(c) for c in _GP_FF_COEFFICIENTS(obj)]


def _finite_field(obj):
    """Return the ER2 field of a PARI ``t_FFELT``."""
    p, modulus, name = _GP_FF_FIELD(obj)
    coefficients = [int(c) for c in modulus]
    return FiniteField(int(p), len(coefficients) - 1, str(name), coefficients)


def ff_polynomial(name, element, var):
    """Return ``minpoly`` or ``charpoly`` of a field element over ``F_p``.

    The coefficients are lifted to integers in ``[0, p)``, so the result
    is an ordinary SymPy polynomial.
    """
    from er2 import _lazy

    var = _lazy.sympy().Symbol("x") if var is None else var
    function = getattr(PARI, name)
    return from_pari(
        PARI.lift(function(ff_element(element), variable(var.name)))
    )


def ff_minpoly(element, var):
    """Return the minimal polynomial of a finite field element."""
    return ff_polynomial("minpoly", element, var)


def ff_charpoly(element, var):
    """Return the characteristic polynomial of a finite field element."""
    return ff_polynomial("charpoly", element, var)


def ff_lift(name, element):
    """Return ``trace`` or ``norm`` of a field element, as an integer."""
    function = getattr(PARI, name)
    return int(PARI.lift(function(ff_element(element))))


# Linear algebra over Q (M5, D12).  Matrices are SymPy matrices with
# rational entries; ``dispatch`` sends the others to SymPy.  Errors are
# SymPy's own exceptions, so both backends fail in the same way.


def det(matrix):
    """Return the determinant of a square rational matrix."""
    return from_pari(PARI.matdet(to_pari(matrix)))


# PARI's error number for "impossible inverse" (e_INV): the only error
# that means a singular matrix.  Others (dimensions, types) must not be
# reported as one (review A-02, 2026-11-26).
_E_INV = 31


def _singular_or_other(error):
    """Return the exception to raise for a PARI error in a matrix solve."""
    from sympy.matrices.exceptions import NonInvertibleMatrixError

    if error.errnum() == _E_INV:
        return NonInvertibleMatrixError("Matrix det == 0; not invertible.")
    return ValueError(f"PARI: {error.errtext()}")


def inverse(matrix):
    """Return the inverse of a square rational matrix."""
    try:
        return from_pari(to_pari(matrix) ** -1)
    except PariError as error:
        raise _singular_or_other(error) from None


def rank(matrix):
    """Return the rank of a rational matrix."""
    return int(PARI.matrank(to_pari(matrix)))


def kernel(matrix):
    """Return a basis of ``{v : matrix * v = 0}`` as column matrices."""
    result = PARI.matker(to_pari(matrix))
    rows, cols = map(int, PARI.matsize(result))
    read = _rational_entries(result, rows * cols) if rows * cols else None
    if read is None:
        basis = from_pari(result)
        return [basis[:, j] for j in range(basis.cols)]
    # each column straight from the text: slicing a SymPy matrix into
    # columns costs as much as reading it
    domain, values = read
    return [
        _domain_matrix(values[j::cols], rows, 1, domain) for j in range(cols)
    ]


def charpoly(matrix, var):
    """Return the characteristic polynomial ``det(var*I - matrix)``."""
    return from_pari(PARI.charpoly(to_pari(matrix), variable(var.name)))


def minpoly(obj, var):
    """Return the minimal polynomial of a rational matrix or a ``Mod``."""
    return from_pari(PARI.minpoly(to_pari(obj), variable(var.name)))


def solve_linear(matrix, rhs):
    """Return the solution ``v`` of ``matrix * v = rhs`` (square, regular)."""
    try:
        return from_pari(PARI.matsolve(to_pari(matrix), to_pari(rhs)))
    except PariError as error:
        raise _singular_or_other(error) from None


def hermite_form(matrix):
    """Return the Hermite normal form of an integer matrix.

    PARI's ``mathnf``: upper triangular, and its columns are a basis of
    the lattice spanned by the columns of ``matrix`` (SymPy's
    ``hermite_normal_form`` gives the same matrix).
    """
    if matrix.cols == 0:
        # PARI has no m x 0 matrix: it writes one as ``[;]``, a 0 x 0,
        # so the round trip would lose the row count.  SymPy's
        # ``hermite_normal_form`` keeps the shape and ER2 follows it,
        # as ``smith_form`` below does by rebuilding the result.
        return sympy.zeros(matrix.rows, 0)
    return from_pari(PARI.mathnf(to_pari(matrix)))


def smith_form(matrix):
    """Return the Smith normal form of an integer matrix.

    A diagonal matrix of the same shape, with ``d_1 | d_2 | ...`` on the
    diagonal, as SymPy's ``smith_normal_form``.  PARI's ``matsnf`` gives
    the elementary divisors in the opposite order.
    """
    divisors = [from_pari(d) for d in PARI.matsnf(to_pari(matrix))][::-1]
    result = sympy.zeros(matrix.rows, matrix.cols)
    for i in range(min(matrix.rows, matrix.cols)):
        result[i, i] = divisors[i]
    return result


# Number fields (M5, D14).  Every PARI structure is read out inside the
# call that built it and returned as plain Python data, so no ``nf`` or
# ``bnf`` outlives it (M4) and ``pari.set_stack`` can never invalidate a
# cached field.  ``nfinit`` is cheap; ``bnfinit`` is the expensive one and
# the caller caches what it returns.

_GP_NF = _gp("_GP_NF", "(n) -> [poldegree(n.pol), n.disc]")
_GP_NF_ZK = _gp("_GP_NF_ZK", "(n) -> n.zk")
_GP_BNF = _gp("_GP_BNF", "(b) -> [b.no, b.cyc, b.fu, b.tu[1]]")
_GP_PRID = _gp("_GP_PRID", "(P) -> [P.p, P.e, P.f, P.gen[2]]")


def number_field(polynomial):
    """Return ``(degree, discriminant, integral_basis)`` of ``Q[x]/(f)``.

    The basis elements come back as ``Mod`` objects (``t_POLMOD``).
    ``polynomial`` must be monic over Z: PARI silently presents a
    non-monic one by a different polynomial, which would no longer match
    the field's own elements.
    """
    nf = PARI.nfinit(to_pari(polynomial))
    degree, discriminant = _GP_NF(nf)
    modulus = to_pari(polynomial)
    basis = [from_pari(PARI.Mod(b, modulus)) for b in _GP_NF_ZK(nf)]
    return from_pari(degree), from_pari(discriminant), basis


def number_field_class_group(polynomial, certify=False):
    """Return ``(class_number, invariants, units, torsion_order)``.

    ``bnfinit`` can take minutes on a large field; Ctrl-C interrupts it
    (D7).  Its results assume the GRH unless ``certify`` is true, which
    runs ``bnfcertify`` on the same structure.
    """
    bnf = PARI.bnfinit(to_pari(polynomial), 1)
    if certify and not PARI.bnfcertify(bnf):
        raise ValueError("bnfcertify() could not certify this field")
    number, invariants, units, torsion = _GP_BNF(bnf)
    return (
        from_pari(number),
        [from_pari(c) for c in invariants],
        [from_pari(u) for u in units],
        from_pari(torsion),
    )


def prime_ideals(polynomial, p):
    """Return ``(p, e, f, alpha)`` for each prime ideal above ``p``.

    ``alpha`` is the second generator of PARI's two-element form, as a
    ``Mod``: the ideal is ``(p, alpha)``.
    """
    nf = PARI.nfinit(to_pari(polynomial))
    out = []
    for prime in PARI.idealprimedec(nf, int(p)):
        rational, e, f, generator = _GP_PRID(prime)
        alpha = from_pari(PARI.nfbasistoalg(nf, generator))
        out.append((from_pari(rational), from_pari(e), from_pari(f), alpha))
    return out


# Prelude predicates that return a Python bool.  ``ispower`` and
# ``isprimepower`` return an exponent, as in PARI (0 when false).
_BOOLEAN = {"isprime", "ispseudoprime", "issquare", "issquarefree"}


def _function(row):
    """Return the ER2 function for a row of the PARI table."""
    pari_name, er2_name = row["pari_name"], row["er2_name"]
    call = functools.partial(_call, pari_name)
    convert = bool if er2_name in _BOOLEAN else _same
    takes = []  # whether it takes ``precision``: known once PARI runs

    def function(*args, **kwargs):
        if not takes:
            method = getattr(PARI, pari_name)
            takes.append("precision" in _parameters(method))
        if takes[0] and "precision" not in kwargs:
            kwargs["precision"] = PARI.get_real_precision_bits()
        try:
            return convert(call(*args, **kwargs))
        except TypeError as error:
            # cypari2 names the PARI function: "eulerphi() takes ..."
            text = str(error)
            if er2_name == pari_name or not text.startswith(pari_name):
                raise
            raise TypeError(er2_name + text[len(pari_name) :]) from None

    function.__name__ = function.__qualname__ = er2_name
    function.__doc__ = (
        f"{_summary(row)}\n\nPARI function ``{pari_name}``."
        if _summary(row)
        else f"PARI function ``{pari_name}``."
    )
    return function


def _same(value):
    return value


def _parameters(method):
    # cypari2 methods are Cython functions with a ``__code__``: reading
    # its argument names spares importing ``inspect`` at startup (2 ms)
    code = getattr(method, "__code__", None)
    if code is not None:
        return code.co_varnames[: code.co_argcount + code.co_kwonlyargcount]
    import inspect

    try:
        return inspect.signature(method).parameters
    except (TypeError, ValueError):
        return {}


def _read_table():
    """Read the PARI table's first four columns; the text ones on demand.

    ``pari_name``, ``section``, ``er2_name`` and ``status`` never hold
    a comma or a quote, so a plain split reads them; ``note`` and
    ``summary`` (quoted, with commas) stay as the rest of the line and
    are parsed by ``_summary`` only for the rows that need it. Startup
    reads 1168 rows, of which a few dozen need their summary.
    """
    with open(TABLE_PATH, encoding="utf-8") as fh:
        text = fh.read()
    lines = text.splitlines()
    rows = []
    for line in lines[1:]:
        pari_name, section, er2_name, status, rest = line.split(",", 4)
        rows.append(
            {
                "pari_name": pari_name,
                "section": section,
                "er2_name": er2_name,
                "status": status,
                "_rest": rest,
            }
        )
    return rows


def _summary(row):
    """Return the ``summary`` column of a row of ``_read_table``."""
    if "summary" not in row:
        note, summary = next(csv.reader([row["_rest"]]))
        row["note"], row["summary"] = note, summary
    return row["summary"]


_TABLE = _read_table()
# Every GP function and constant: GP reserves these names (``variable``).
_GP_NAMES = frozenset(row["pari_name"] for row in _TABLE)
_ALL_ROWS = [
    row
    for row in _TABLE
    if row["status"] in ("prelude", "namespace", "wrapper")
]
# The rows that cypari2 methods implement directly.
_ROWS = [row for row in _ALL_ROWS if row["status"] != "wrapper"]

# Top-level ER2 functions (the ``prelude`` rows); ``factor`` has its own.
PRELUDE = {
    row["er2_name"]: _function(row)
    for row in _ROWS
    if row["status"] == "prelude"
}
PRELUDE["factor"] = factor


class PariNamespace:
    """PARI functions by their ER2 names: ``pari.eulerphi`` is ``phi``.

    Every function converts its arguments and results (ER2 numbers in and
    out).  Functions that take a GP expression in GP take a Python
    function instead: ``pari.sum(lambda n: 1/n^2, 1, 10)``.  ``pari.raw``
    is the cypari2 instance itself, for the rare cases that need raw PARI
    objects.
    """

    def __init__(self, rows):
        """Index the ``prelude``, ``namespace`` and ``wrapper`` rows."""
        self._rows = {row["er2_name"]: row for row in rows}
        self.set_stack = set_stack
        self.set_precision = set_precision

    @property
    def raw(self):
        """The cypari2 instance (PARI starts if it has not yet)."""
        start()
        return PARI

    def __getattr__(self, name):
        """Return the ER2 function for ``name`` (created on first use)."""
        row = self.__dict__.get("_rows", {}).get(name)
        if row is None:
            if name.startswith("_"):
                raise AttributeError(name)
            start()  # reads the user's GP files (D30)
            if name in USER_FUNCTIONS:
                function = _user_function(name)
                setattr(self, name, function)
                return function
            raise AttributeError(f"PARI has no ER2 function {name!r}")
        if row["status"] == "wrapper":
            from er2.backends import pari_closures

            function = pari_closures.function(name, _summary(row))
        else:
            function = PRELUDE.get(name) or _function(row)
        setattr(self, name, function)
        return function

    def __dir__(self):
        """List the available functions."""
        return sorted(
            {*self._rows, *USER_FUNCTIONS, "raw", "set_precision", "set_stack"}
        )

    def __repr__(self):
        """Return a short description."""
        return f"<PARI functions ({len(self._rows)}), use dir(pari)>"


pari = PariNamespace(_ALL_ROWS)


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
