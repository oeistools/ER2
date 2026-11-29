r"""Trigonometric expressions computed by PARI through Euler's formula (D27).

With ``z = e^(ix)``, ``sin x = (z - 1/z)/(2i)`` and ``cos x = (z + 1/z)/2``,
so a rational expression in ``sin``, ``cos`` and ``tan`` of arguments
*linear* in the symbols, with rational coefficients, is a rational
function in ``z`` (and the symbols) over Q(i).  A ``TrigFunction`` holds
that PARI object: arithmetic is PARI's, and the value is always in
canonical form, so an identity is decided when it is built
(``sin(x)^2 + cos(x)^2`` is the number ``1``).

Each symbol ``x`` inside a ``sin``/``cos`` has its PARI variable
``e^(i*x)``.  A value also records, per symbol, the denominator ``d`` of
its variable (``z_x = e^(i x/d)``): ``sin(x/2)`` has ``d = 2``, and two
values with different ``d`` are brought to their lcm before combining.

The printed form (D27c) is linearized: ``sum a_k cos(k x) + b_k sin(k x)``
with rational-function coefficients, numerator and denominator
separately for a quotient (``sin(x)^2`` prints ``1/2 - cos(2*x)/2``).
"Same answer" (D27d) is equality of value with SymPy.  Anything outside
the fragment (``sin(x^2)``, ``sin(x + 1)``, ``exp``, a float) gives a
SymPy expression, as before.  This module is used only with
``er2.config.trig_core`` on.
"""

from __future__ import annotations

import math
import warnings
from fractions import Fraction

from er2 import _lazy
from er2.config import ER2PerformanceWarning
from er2.printing import latex
from er2.runtime import rational

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any

__all__ = [
    "TrigFunction",
    "cos",
    "cot",
    "csc",
    "from_sympy",
    "sec",
    "sin",
    "tan",
]

_PREFIX = "e^(i*"  # PARI name of e^(i*x): "e^(i*x)"
_WARNED: set[str] = set()
# while rebuilding a value from its SymPy form inside a PARI callback,
# the intermediate values keep their PARI objects for that one use
_KEEP = [False]


def _warn_slow(name, stacklevel=4):
    """Warn once per method name that it runs on the SymPy form."""
    if name not in _WARNED:
        _WARNED.add(name)
        warnings.warn(
            f"TrigFunction.{name} runs on the SymPy form, which is "
            "slower; it may become native in a later version",
            ER2PerformanceWarning,
            stacklevel=stacklevel,
        )


def _backend():
    """Return the started PARI backend (shared with ``rational``)."""
    return rational._backend()


def _z(name):
    """Return the PARI variable ``e^(i*name)``."""
    return _backend().variable(f"{_PREFIX}{name})")


def _z_names(gen):
    """Return ``{symbol name: PARI variable}`` of the z variables."""
    found = {}
    for v in _backend().PARI.variables(gen):
        text = str(v)
        if text.startswith(_PREFIX):
            found[text[len(_PREFIX) : -1]] = v
    return found


def _make(gen, scales):
    """Return a PARI result as a TrigFunction, RationalFunction or number."""
    gen = _backend().PARI.simplify(gen)
    present = _z_names(gen)
    if not present:
        return rational._wrap(gen)  # no sin/cos left: rational
    value = TrigFunction.__new__(TrigFunction)
    value._scales = {n: scales[n] for n in present}
    value._gen, value._sympy = None, None
    if _backend().in_callback() and not _KEEP[0]:
        value._sympy = _to_sympy(gen, value._scales)  # D26c: not kept
    else:
        value._gen = gen
    return value


def _parts(value):
    """Return ``(gen, scales)`` of an operand, or None if it leaves."""
    if isinstance(value, TrigFunction):
        return value._pari(), value._scales
    g = rational._operand(value)
    return None if g is None else (g, {})


def _align(a, b):
    """Bring two ``(gen, scales)`` to common denominators."""
    (ga, sa), (gb, sb) = a, b
    PARI = _backend().PARI  # noqa: N806 (PARI's name)
    scales = dict(sa)
    for name, d in sb.items():
        scales[name] = math.lcm(scales.get(name, d), d)
    for name, d in scales.items():
        z = _z(name)
        if name in sa and sa[name] != d:
            ga = PARI.subst(ga, z, z ** (d // sa[name]))
        if name in sb and sb[name] != d:
            gb = PARI.subst(gb, z, z ** (d // sb[name]))
    return ga, gb, scales


def _leaves(other):
    """Whether ``other`` turns the value into a SymPy expression."""
    return rational._leaves(other)


def _binary(name, operation):
    """Build an arithmetic operator: PARI, or SymPy if it leaves the type."""

    def method(self, other):
        parts = _parts(other)
        if parts is not None:
            ga, gb, scales = _align((self._pari(), self._scales), parts)
            try:
                return _make(operation(ga, gb), scales)
            except Exception as err:
                if any(t in str(err) for t in rational._DIVISION_ERRORS):
                    raise ZeroDivisionError(str(err)) from None
                raise
        if _leaves(other):
            return operation(self._sympy_(), _lazy.sympy().sympify(other))
        return NotImplemented

    method.__name__ = name
    method.__doc__ = f"``{name}`` in PARI; in SymPy if it leaves the type."
    return method


class TrigFunction:
    """A rational expression in sin, cos, tan of linear arguments (D27)."""

    __slots__ = ("_gen", "_scales", "_sympy")

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Refuse direct creation: values come from sin, cos and tan."""
        raise TypeError("TrigFunction values are built with sin, cos, tan")

    __add__ = _binary("__add__", lambda a, b: a + b)
    __radd__ = _binary("__radd__", lambda a, b: b + a)
    __sub__ = _binary("__sub__", lambda a, b: a - b)
    __rsub__ = _binary("__rsub__", lambda a, b: b - a)
    __mul__ = _binary("__mul__", lambda a, b: a * b)
    __rmul__ = _binary("__rmul__", lambda a, b: b * a)
    __truediv__ = _binary("__truediv__", lambda a, b: a / b)
    __rtruediv__ = _binary("__rtruediv__", lambda a, b: b / a)

    def __neg__(self) -> Any:
        """Return ``-self``."""
        return _make(-self._pari(), self._scales)

    def __pos__(self) -> TrigFunction:
        """Return ``self``."""
        return self

    def __pow__(self, exponent: Any) -> Any:
        """Integer powers in PARI; any other exponent gives SymPy."""
        if isinstance(exponent, int) and not isinstance(exponent, bool):
            return _make(self._pari() ** int(exponent), self._scales)
        if isinstance(exponent, Fraction) or _leaves(exponent):
            sympy = _lazy.sympy()
            return self._sympy_() ** sympy.sympify(exponent)
        return NotImplemented

    def __rpow__(self, base: Any) -> Any:
        """Return ``base^self``, a SymPy expression."""
        return _lazy.sympy().sympify(base) ** self._sympy_()

    def __eq__(self, other: object) -> bool:
        """Compare as functions: the canonical forms are equal."""
        if isinstance(other, TrigFunction):
            ga, gb, _ = _align(
                (self._pari(), self._scales), (other._pari(), other._scales)
            )
            return bool(ga == gb)
        if _parts(other) is not None:
            return False  # a rational value or a number has no sin/cos
        if _leaves(other):
            return self._sympy_() == other
        return NotImplemented

    def __hash__(self) -> int:
        """Hash as the SymPy form (the linearized form is canonical)."""
        return hash(self._sympy_())

    def __bool__(self) -> bool:
        """Return True: zero is the number 0, never a TrigFunction."""
        return True

    def _pari(self) -> Any:
        """Return the PARI object (rebuilt if made inside a callback)."""
        if self._gen is not None:
            return self._gen
        saved, _KEEP[0] = _KEEP[0], True
        try:
            rebuilt = from_sympy(self._sympy)
        finally:
            _KEEP[0] = saved
        gen = rebuilt._gen
        for name, d in rebuilt._scales.items():  # back to this value's
            if d != self._scales[name]:
                z = _z(name)
                step = self._scales[name] // d
                gen = _backend().PARI.subst(gen, z, z**step)
        if not _backend().in_callback():
            self._gen = gen
        return gen

    def _sympy_(self) -> Any:
        """Return the SymPy form, linearized (D27c); built once."""
        if self._sympy is None:
            self._sympy = _to_sympy(self._gen, self._scales)
        return self._sympy

    # -- SymPy's methods, native (D27 step 2) ---------------------------

    def _native(self, name, *args, **kwargs):
        """Run ``pari_trig.<name>``; SymPy's method if it declines."""
        from er2.backends import pari_trig

        if not kwargs:
            result = getattr(pari_trig, name)(self, *args)
            if result is not NotImplemented:
                return result
        _warn_slow(name)
        return getattr(self._sympy_(), name)(*args, **kwargs)

    def diff(self, *symbols: Any, **kwargs: Any) -> Any:
        """Differentiate: ``f.diff(x)``, ``f.diff(x, 2)``, ``f.diff(x, y)``."""
        return self._native("diff", *symbols, **kwargs)

    def integrate(self, *args: Any, **kwargs: Any) -> Any:
        """Antiderivative in ``x`` (D27f: no constant added)."""
        return self._native("integrate", *args, **kwargs)

    def subs(self, *args: Any, **kwargs: Any) -> Any:
        """Substitute symbols by 0 or linear combinations of symbols."""
        return self._native("subs", *args, **kwargs)

    def expand(self, *args: Any, **kwargs: Any) -> Any:
        """Return ``self``: it is in its normal form (options: SymPy)."""
        return self._native("unchanged", *args, **kwargs)

    def simplify(self, *args: Any, **kwargs: Any) -> Any:
        """Return ``self``: it is in its normal form (D27c)."""
        return self._native("unchanged", *args, **kwargs)

    def trigsimp(self, *args: Any, **kwargs: Any) -> Any:
        """Return ``self``: it is in its normal form (D27c)."""
        return self._native("unchanged", *args, **kwargs)

    @property
    def free_symbols(self) -> set[Any]:
        """The SymPy symbols of the value."""
        return self._sympy_().free_symbols

    def __getattr__(self, name: str) -> Any:
        """Fall back to the SymPy form for the methods not defined here."""
        if name.startswith("_"):
            raise AttributeError(name)
        _warn_slow(name, stacklevel=3)
        return getattr(self._sympy_(), name)

    def __repr__(self) -> str:
        """Return mathematical notation, as ER2 prints SymPy expressions."""
        from er2.printing import er2_str

        return er2_str(self._sympy_())

    __str__ = __repr__

    def _latex(self, printer: Any) -> str:
        """Return the LaTeX of the SymPy form (SymPy's printer protocol)."""
        return printer._print(self._sympy_())

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto."""
        return latex(self)._repr_latex_()

    def __copy__(self) -> TrigFunction:
        """Return ``self``: values are immutable."""
        return self

    def __deepcopy__(self, memo: Any) -> TrigFunction:
        """Return ``self``: values are immutable."""
        return self

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle as the SymPy form, rebuilt in PARI when loaded."""
        return (from_sympy, (self._sympy_(),))


# -- building: sin, cos, tan ------------------------------------------


def _linear(arg):
    """Return ``{name: coefficient}`` if ``arg`` is linear, else None.

    Linear means ``c_1 x_1 + ... + c_n x_n`` with rational ``c_j``: no
    constant term (D27e), no products or powers of symbols.
    """
    if not isinstance(arg, rational.RationalFunction):
        return None
    PARI = _backend().PARI  # noqa: N806 (PARI's name)
    g = arg._pari()
    if str(g.type()) != "t_POL":
        return None
    coefficients, rest = {}, g
    for v in PARI.variables(g):
        c = PARI.simplify(PARI.polcoef(g, 1, v))
        if str(c.type()) not in ("t_INT", "t_FRAC"):
            return None
        coefficients[str(v)] = Fraction(
            int(c.numerator()), int(c.denominator())
        )
        rest = rest - c * v
    if PARI.simplify(rest) != 0:
        return None
    return coefficients


def _exponential(coefficients):
    """Return ``e^(i*arg)`` as ``(gen, scales)`` for a linear argument."""
    gen, scales = _backend().PARI(1), {}
    for name, c in coefficients.items():
        scales[name] = c.denominator
        gen = gen * _z(name) ** c.numerator
    return gen, scales


def _head(name, arg):
    """Return ``name(arg)``: a TrigFunction in the fragment, else SymPy."""
    from er2 import config

    sympy = _lazy.sympy()
    coefficients = _linear(arg) if config.trig_core else None
    if coefficients is None:
        if isinstance(arg, (rational.RationalFunction, TrigFunction)):
            arg = arg._sympy_()
        return getattr(sympy, name)(arg)
    e, scales = _exponential(coefficients)
    i = _backend().PARI("I")
    sine, cosine = (e - 1 / e) / (2 * i), (e + 1 / e) / 2
    gen = {
        "sin": lambda: sine,
        "cos": lambda: cosine,
        "tan": lambda: sine / cosine,
        "cot": lambda: cosine / sine,
        "sec": lambda: 1 / cosine,
        "csc": lambda: 1 / sine,
    }[name]()
    return _make(gen, scales)


def sin(arg: Any) -> Any:
    """Return ``sin(arg)``: a TrigFunction for a linear argument (D27)."""
    return _head("sin", arg)


def cos(arg: Any) -> Any:
    """Return ``cos(arg)``: a TrigFunction for a linear argument (D27)."""
    return _head("cos", arg)


def tan(arg: Any) -> Any:
    """Return ``tan(arg)``: a TrigFunction for a linear argument (D27)."""
    return _head("tan", arg)


def cot(arg: Any) -> Any:
    """Return ``cot(arg) = cos/sin``: a TrigFunction when linear (D27)."""
    return _head("cot", arg)


def sec(arg: Any) -> Any:
    """Return ``sec(arg) = 1/cos``: a TrigFunction when linear (D27)."""
    return _head("sec", arg)


def csc(arg: Any) -> Any:
    """Return ``csc(arg) = 1/sin``: a TrigFunction when linear (D27)."""
    return _head("csc", arg)


def from_sympy(expr: Any) -> Any:
    """Rebuild a value of the fragment from a SymPy expression.

    Symbols, rational numbers, ``+``, ``*``, integer powers and
    ``sin``/``cos``/``tan``/``cot``/``sec``/``csc`` of linear arguments;
    anything else raises TypeError.  Used by pickling and by values made
    inside a PARI callback.
    """
    sympy = _lazy.sympy()
    if isinstance(expr, sympy.Symbol):
        return rational.symbol(expr.name)
    if isinstance(expr, sympy.Integer):
        return int(expr)
    if isinstance(expr, sympy.Rational):
        return Fraction(int(expr.p), int(expr.q))
    if isinstance(expr, sympy.Add):
        result = 0
        for term in expr.args:
            result = result + from_sympy(term)
        return result
    if isinstance(expr, sympy.Mul):
        result = 1
        for factor in expr.args:
            result = result * from_sympy(factor)
        return result
    if isinstance(expr, sympy.Pow) and expr.exp.is_Integer:
        return from_sympy(expr.base) ** int(expr.exp)
    if isinstance(expr, sympy.Function):
        name = type(expr).__name__
        if name in ("sin", "cos", "tan", "cot", "sec", "csc"):
            arg = from_sympy(expr.args[0])
            if _linear(arg) is not None:
                from er2 import config

                saved, config.trig_core = config.trig_core, True
                try:
                    return _head(name, arg)
                finally:
                    config.trig_core = saved
    raise TypeError(f"not in the trigonometric fragment: {expr}")


# -- printing: the linearized form (D27c) -----------------------------


def _terms(poly, zvars):
    """Return ``{exponents: coefficient}`` of a polynomial in ``zvars``."""
    if not zvars:
        return {(): poly}
    PARI = _backend().PARI  # noqa: N806 (PARI's name)
    v, rest = zvars[0], zvars[1:]
    out = {}
    if poly == 0:
        return out
    for k in range(int(PARI.poldegree(poly, v)) + 1):
        c = PARI.polcoef(poly, k, v)
        if c != 0:
            for e, cc in _terms(c, rest).items():
                out[(k, *e)] = cc
    return out


def _scalar_lead(g):
    """Return the leading rational coefficient of ``g`` (lex by name)."""
    PARI = _backend().PARI  # noqa: N806 (PARI's name)
    for var in sorted(PARI.variables(g), key=str):
        g = PARI.pollead(g, var)
    return PARI.simplify(g)


def _to_sympy(gen, scales):
    """Return ``gen`` as ``sum a_k cos(k.x) + b_k sin(k.x)`` (per part)."""
    sympy = _lazy.sympy()
    PARI = _backend().PARI  # noqa: N806 (PARI's name)
    from er2.backends import pari_rational

    i = PARI("I")
    names = sorted(_z_names(gen))
    zvars = [_z(n) for n in names]
    numerator, denominator = pari_rational.numerator_denominator(gen)
    num, den = _terms(numerator, zvars), _terms(denominator, zvars)
    # centre the denominator: D * z^-s is real up to a constant factor
    centre = tuple(
        Fraction(min(k[j] for k in den) + max(k[j] for k in den), 2)
        for j in range(len(names))
    )

    def shift(terms):
        return {
            tuple(Fraction(k[j]) - centre[j] for j in range(len(k))): c
            for k, c in terms.items()
        }

    num, den = shift(num), shift(den)
    top = max(den)
    mirror = tuple(-e for e in top)
    u = PARI.simplify(den[top] / PARI.conj(den[mirror]))
    factor = i if u == -1 else 1 + u
    num = {k: c / factor for k, c in num.items()}
    den = {k: c / factor for k, c in den.items()}
    num_lin, den_lin = _linearize(num), _linearize(den)
    lead = den_lin[max(den_lin)]
    scalar = _scalar_lead(lead[0] if lead[0] != 0 else lead[1])
    symbols = [sympy.Symbol(n) for n in names]

    def build(lin):
        out = []
        for k, (a, b) in lin.items():
            a, b = _coefficient(a / scalar), _coefficient(b / scalar)
            if not any(k):
                out.append(a)
                continue
            angle = sympy.Add(
                *[
                    sympy.Rational(e.numerator, e.denominator * scales[n]) * s
                    for e, n, s in zip(k, names, symbols, strict=True)
                ]
            )
            out.append(a * sympy.cos(angle) + b * sympy.sin(angle))
        return sympy.Add(*out)

    top_den = build(den_lin)
    return build(num_lin) if top_den == 1 else build(num_lin) / top_den


def _linearize(terms):
    """Return ``{k: (a, b)}``: ``c_k z^k + c_-k z^-k = a cos + b sin``."""
    i = _backend().PARI("I")
    out = {}
    for k in terms:
        first = next((e for e in k if e != 0), 0)
        rep = k if first >= 0 else tuple(-e for e in k)
        if rep in out:
            continue
        plus = terms.get(rep, 0)
        minus = terms.get(tuple(-e for e in rep), 0)
        if not any(rep):
            out[rep] = (plus, 0)
        else:
            out[rep] = (plus + minus, i * (plus - minus))
    return out


def _coefficient(c):
    """Return a real coefficient (a polynomial in the symbols) as SymPy."""
    sympy = _lazy.sympy()
    value = rational._wrap(c)
    if isinstance(value, rational.RationalFunction):
        return value._sympy_()
    return sympy.sympify(value)
