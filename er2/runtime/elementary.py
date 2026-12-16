# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
r"""Trigonometric and exponential expressions computed by PARI (D27, D28).

With ``z = e^(ix)`` and ``w = e^x``::

    sin x = (z - 1/z)/(2i)     cos x = (z + 1/z)/2
    exp x = w                  sinh x = (w - 1/w)/2     cosh x = (w + 1/w)/2

so a rational expression in ``sin``, ``cos``, ``tan``, ``exp``, ``sinh``,
``cosh``, ``tanh`` (and ``cot``, ``sec``, ``csc``, ``coth``, ``sech``,
``csch``) of arguments *linear* in the symbols, with rational
coefficients, is a rational function in the symbols, the ``z`` and the
``w`` over Q(i).  An ``ElementaryFunction`` holds that PARI object: the
value is always in canonical form, so an identity is decided when it is
built (``sin(x)^2 + cos(x)^2`` and ``cosh(x)^2 - sinh(x)^2`` are ``1``).
``x``, ``e^x`` and ``e^(ix)`` are algebraically independent, so one value
holds them all (``x^2 e^(-x) sin(3x)``).

Each symbol ``x`` gets the PARI variables ``e^(i*x)`` and ``e^(x)`` when
used inside a function; a value records, per variable, the denominator
``d`` it stands for (``e^(i x/d)``, ``e^(x/d)``): ``sin(x/2)`` has
``d = 2``, and values with different ``d`` are aligned to the lcm.

The printed form is linearized (D27c, D28c): a sum of
``c * exp(k x) * cos(m x)`` and ``c * exp(k x) * sin(m x)`` with
rational-function coefficients, numerator and denominator separately for
a quotient (``sin(x)^2`` is ``1/2 - cos(2*x)/2``, ``cosh(x)`` is
``exp(x)/2 + exp(-x)/2``).  "Same answer" is equality of value with SymPy
(D27d, D28d).  Anything outside the fragment (``sin(x^2)``,
``exp(x + 1)``, ``log``, a float) gives a SymPy expression, as before.
Used only with ``er2.config.elementary_core`` on.
"""

from __future__ import annotations

import math
import warnings
from fractions import Fraction

from er2 import _lazy, config
from er2.config import ER2PerformanceWarning
from er2.printing import latex
from er2.runtime import rational

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any

__all__ = [
    "ElementaryFunction",
    "cos",
    "cosh",
    "cot",
    "coth",
    "csc",
    "csch",
    "exp",
    "from_sympy",
    "sec",
    "sech",
    "sin",
    "sinh",
    "tan",
    "tanh",
]

_TRIG = "e^(i*"  # PARI name of e^(i*x): "e^(i*x)"
_EXP = "e^("  # PARI name of e^x: "e^(x)"
_TRIG_HEADS = ("sin", "cos", "tan", "cot", "sec", "csc")
_EXP_HEADS = ("exp", "sinh", "cosh", "tanh", "coth", "sech", "csch")
_WARNED: set[str] = set()
# while rebuilding a value from its SymPy form inside a PARI callback,
# the intermediate values keep their PARI objects for that one use
_KEEP = [False]


def _warn_slow(name, stacklevel=4):
    """Warn once per method name that it runs on the SymPy form."""
    if name not in _WARNED:
        _WARNED.add(name)
        warnings.warn(
            f"ElementaryFunction.{name} runs on the SymPy form, which is "
            "slower; it may become native in a later version",
            ER2PerformanceWarning,
            stacklevel=stacklevel,
        )


def _backend():
    """Return the started PARI backend (shared with ``rational``)."""
    return rational._backend()


def _key(trig, name):
    """Return the variable name: ``e^(i*x)`` (trig) or ``e^(x)``."""
    return f"{_TRIG if trig else _EXP}{name})"


def _split(key):
    """Return ``(trig, symbol name)`` of a variable name."""
    if key.startswith(_TRIG):
        return True, key[len(_TRIG) : -1]
    return False, key[len(_EXP) : -1]


def _var(key):
    """Return the PARI variable called ``key``."""
    return _backend().variable(key)


def _keys(gen):
    """Return ``{variable name: PARI variable}`` of the e^ variables."""
    found = {}
    for v in _backend().PARI.variables(gen):
        text = str(v)
        if text.startswith(_EXP):
            found[text] = v
    return found


def _make(gen, scales):
    """Return a PARI result as an ElementaryFunction, or rational."""
    gen = _backend().PARI.simplify(gen)
    present = _keys(gen)
    if not present:
        return rational._wrap(gen)  # no function left: rational
    value = ElementaryFunction.__new__(ElementaryFunction)
    value._scales = {k: scales[k] for k in present}
    value._gen, value._sympy, value._nodes = None, None, None
    if _backend().in_callback() and not _KEEP[0]:
        value._sympy = _to_sympy(gen, value._scales)  # D26c: not kept
    else:
        value._gen = gen
    return value


def _parts(value):
    """Return ``(gen, scales)`` of an operand, or None if it leaves."""
    if isinstance(value, ElementaryFunction):
        return value._pari(), value._scales
    g = rational._operand(value)
    return None if g is None else (g, {})


def _rescale(gen, key, old, new):
    """Rewrite ``gen`` from ``e^(x/old)`` to ``e^(x/new)`` (old | new)."""
    if old == new:
        return gen
    v = _var(key)
    return _backend().PARI.subst(gen, v, v ** (new // old))


def _align(a, b):
    """Bring two ``(gen, scales)`` to common denominators."""
    (ga, sa), (gb, sb) = a, b
    scales = dict(sa)
    for key, d in sb.items():
        scales[key] = math.lcm(scales.get(key, d), d)
    for key, d in scales.items():
        if key in sa:
            ga = _rescale(ga, key, sa[key], d)
        if key in sb:
            gb = _rescale(gb, key, sb[key], d)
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


class ElementaryFunction:
    """A rational expression in sin, cos, exp... of linear arguments."""

    __slots__ = ("_gen", "_scales", "_sympy", "_nodes")
    _gen: Any
    _sympy: Any

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Refuse direct creation: values come from sin, cos, exp..."""
        raise TypeError(
            "ElementaryFunction values are built with sin, cos, exp..."
        )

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

    def __pos__(self) -> ElementaryFunction:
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
        if isinstance(other, ElementaryFunction):
            ga, gb, _ = _align(
                (self._pari(), self._scales), (other._pari(), other._scales)
            )
            return bool(ga == gb)
        if _parts(other) is not None:
            return False  # a rational value or a number has no function
        if _leaves(other):
            return self._sympy_() == other
        return NotImplemented

    def __hash__(self) -> int:
        """Hash as the SymPy form (the linearized form is canonical)."""
        return hash(self._sympy_())

    def __bool__(self) -> bool:
        """Return True: zero is the number 0, never this type."""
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
        for key, d in rebuilt._scales.items():  # back to this value's
            gen = _rescale(gen, key, d, self._scales[key])
        if not _backend().in_callback():
            self._gen = gen
        return gen

    def _sympy_(self) -> Any:
        """Return the SymPy form, linearized (D27c, D28c); built once."""
        if self._sympy is None:
            self._sympy = _to_sympy(self._gen, self._scales)
        return self._sympy

    # -- SymPy's methods, native (D27 step 2) ---------------------------

    def _native(self, name, *args, **kwargs):
        """Run ``pari_elementary.<name>``; SymPy's method if it declines."""
        from er2.backends import pari_elementary

        if not kwargs:
            result = getattr(pari_elementary, name)(self, *args)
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

    def _printed(self):
        """Return the linearized form as nodes, without SymPy (D32)."""
        if self._gen is None:
            return None
        if self._nodes is None:
            self._nodes = printed_form(self._gen, self._scales) or False
        return self._nodes or None

    def __repr__(self) -> str:
        """Return mathematical notation, as ER2 prints SymPy expressions.

        Written from the PARI object without loading SymPy (D32), or
        through the SymPy form if that cannot be done.
        """
        nodes = self._printed()
        if nodes is not None:
            from er2.backends import sympy_like

            return sympy_like.text(nodes)
        from er2.printing import er2_str

        return er2_str(self._sympy_())

    __str__ = __repr__

    def _latex(self, printer: Any) -> str:
        """Return the LaTeX, as SymPy writes it (its printer protocol).

        With ER2's own ``latex()`` and no options, written without SymPy
        (D32); otherwise SymPy's printer writes the SymPy form.
        """
        nodes = self._printed()
        if nodes is not None and getattr(printer, "options", None) == {}:
            from er2.backends import sympy_like

            tex = sympy_like.latex(nodes)
            if tex is not None:
                return tex
        return printer._print(self._sympy_())

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto (``config.display_math``)."""
        return latex(self, display=config.display_math)._repr_latex_()

    def __copy__(self) -> ElementaryFunction:
        """Return ``self``: values are immutable."""
        return self

    def __deepcopy__(self, memo: Any) -> ElementaryFunction:
        """Return ``self``: values are immutable."""
        return self

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle as the SymPy form, rebuilt in PARI when loaded."""
        return (from_sympy, (self._sympy_(),))


# -- building: sin, cos, exp, sinh... ---------------------------------


def _linear(arg):
    """Return ``{name: coefficient}`` if ``arg`` is linear, else None.

    Linear means ``c_1 x_1 + ... + c_n x_n`` with rational ``c_j``: no
    constant term (D27e, D28e), no products or powers of symbols.
    """
    if not isinstance(arg, rational.RationalFunction):
        return None
    PARI = _backend().PARI  # noqa: N806 (PARI's name)
    g = arg._pari() + 0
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


def _exponential(coefficients, trig):
    """Return ``e^(i*arg)`` (trig) or ``e^arg`` as ``(gen, scales)``."""
    gen, scales = _backend().PARI(1), {}
    for name, c in coefficients.items():
        key = _key(trig, name)
        scales[key] = c.denominator
        gen = gen * _var(key) ** c.numerator
    return gen, scales


def _head(name, arg):
    """Return ``name(arg)``: an ElementaryFunction in the fragment."""
    coefficients = _linear(arg) if config.elementary_core else None
    if coefficients is None:
        sympy = _lazy.sympy()  # only here: sin(x) itself needs no SymPy
        if isinstance(arg, (rational.RationalFunction, ElementaryFunction)):
            arg = arg._sympy_()
        return getattr(sympy, name)(arg)
    trig = name in _TRIG_HEADS
    e, scales = _exponential(coefficients, trig)
    if trig:
        i = _backend().PARI("I")
        odd, even = (e - 1 / e) / (2 * i), (e + 1 / e) / 2
    else:
        odd, even = (e - 1 / e) / 2, (e + 1 / e) / 2
    gen = {
        "sin": odd,
        "cos": even,
        "tan": odd / even,
        "cot": even / odd,
        "sec": 1 / even,
        "csc": 1 / odd,
        "exp": e,
        "sinh": odd,
        "cosh": even,
        "tanh": odd / even,
        "coth": even / odd,
        "sech": 1 / even,
        "csch": 1 / odd,
    }[name]
    return _make(gen, scales)


def _function(name, doc):
    """Build the public function ``name`` (a thin call of ``_head``)."""

    def function(arg: Any) -> Any:
        return _head(name, arg)

    function.__name__ = function.__qualname__ = name
    function.__doc__ = doc
    return function


sin = _function("sin", "Return ``sin(arg)``; linear argument: PARI (D27).")
cos = _function("cos", "Return ``cos(arg)``; linear argument: PARI (D27).")
tan = _function("tan", "Return ``tan(arg)``; linear argument: PARI (D27).")
cot = _function("cot", "Return ``cot(arg) = cos/sin`` (D27).")
sec = _function("sec", "Return ``sec(arg) = 1/cos`` (D27).")
csc = _function("csc", "Return ``csc(arg) = 1/sin`` (D27).")
exp = _function("exp", "Return ``exp(arg)``; linear argument: PARI (D28).")
sinh = _function("sinh", "Return ``sinh(arg)``; linear argument: PARI.")
cosh = _function("cosh", "Return ``cosh(arg)``; linear argument: PARI.")
tanh = _function("tanh", "Return ``tanh(arg)``; linear argument: PARI.")
coth = _function("coth", "Return ``coth(arg) = cosh/sinh`` (D28).")
sech = _function("sech", "Return ``sech(arg) = 1/cosh`` (D28).")
csch = _function("csch", "Return ``csch(arg) = 1/sinh`` (D28).")


def from_sympy(expr: Any) -> Any:
    """Rebuild a value of the fragment from a SymPy expression.

    Symbols, rational numbers, ``+``, ``*``, integer powers and the
    functions of this module of linear arguments; anything else raises
    TypeError.  Used by pickling and by values made in a PARI callback.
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
    if isinstance(expr, sympy.Function) or isinstance(expr, sympy.exp):
        name = type(expr).__name__
        if name in _TRIG_HEADS + _EXP_HEADS:
            arg = from_sympy(expr.args[0])
            if _linear(arg) is not None:
                saved, config.elementary_core = config.elementary_core, True
                try:
                    return _head(name, arg)
                finally:
                    config.elementary_core = saved
    raise TypeError(f"not in the elementary fragment: {expr}")


# -- printing: the linearized form (D27c, D28c) -----------------------


def _terms(poly, variables):
    """Return ``{exponents: coefficient}`` of a polynomial in ``variables``."""
    if not variables:
        return {(): poly}
    PARI = _backend().PARI  # noqa: N806 (PARI's name)
    v, rest = variables[0], variables[1:]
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


class _SympyBuilder:
    """Builds the linearized form as SymPy objects."""

    def __init__(self):
        sympy = _lazy.sympy()
        self.Rational, self.Symbol = sympy.Rational, sympy.Symbol  # noqa: N815
        self.Add = sympy.Add  # noqa: N815
        self.exp, self.cos, self.sin = sympy.exp, sympy.cos, sympy.sin
        self.coefficient = _coefficient


class _NodeBuilder:
    """Builds it as ``er2.backends.sympy_like`` nodes (D32): no SymPy."""

    def __init__(self):
        from er2.backends import sympy_like

        def rational(p, q):
            return sympy_like.Num(Fraction(p, q))

        def add(*a):
            return sympy_like.add(*map(sympy_like.as_node, a))

        self.Rational = rational  # noqa: N815
        self.Symbol = sympy_like.Sym  # noqa: N815
        self.Add = add  # noqa: N815
        self.exp = lambda a: sympy_like.function("exp", a)
        self.cos = lambda a: sympy_like.function("cos", a)
        self.sin = lambda a: sympy_like.function("sin", a)
        self.coefficient = _node_coefficient


def _node_coefficient(c):
    """Return a real coefficient (a polynomial in the symbols) as a node."""
    from er2.backends import pari_printing, sympy_like

    terms = pari_printing._lex_terms(_backend().PARI.simplify(c))
    if terms is None:
        raise sympy_like.Unsupported("not a polynomial coefficient")
    return sympy_like.add(
        sympy_like.Num(0),
        *(
            sympy_like.mul(
                sympy_like.Num(coeff),
                *(sympy_like.Pow(sympy_like.Sym(n), k) if k != 1
                  else sympy_like.Sym(n) for n, k in monomial),
            )
            for coeff, monomial in terms
        ),
    )  # fmt: skip


def printed_form(gen, scales):
    """Return the linearized form as ``sympy_like`` nodes, or ``None``."""
    from er2.backends import sympy_like

    try:
        return _linearized(gen, scales, _NodeBuilder())
    except sympy_like.Unsupported:
        return None


def _to_sympy(gen, scales):
    """Return ``gen`` linearized, as a SymPy expression (D27c, D28c)."""
    return _linearized(gen, scales, _SympyBuilder())


def _linearized(gen, scales, lib):
    """Return ``gen`` linearized: ``c exp(k.x) cos(m.x)`` and ``sin``.

    The exponents of the ``z`` (trigonometric) variables are centred so
    that the denominator is real up to a constant factor, which is then
    divided out; those of the ``w`` (exponential) variables are shifted
    so that the denominator's lowest power is ``e^0``.  Each pair
    ``z^m, z^-m`` with the same ``w`` part becomes ``cos`` and ``sin``.
    """
    PARI = _backend().PARI  # noqa: N806 (PARI's name)
    from er2.backends import pari_rational

    i = PARI("I")
    keys = sorted(_keys(gen), key=lambda k: (not _split(k)[0], k))
    ntrig = sum(1 for k in keys if _split(k)[0])
    variables = [_var(k) for k in keys]
    numerator, denominator = pari_rational.numerator_denominator(gen + 0)
    num = _terms(numerator, variables)
    den = _terms(denominator, variables)
    shift = tuple(
        Fraction(min(k[j] for k in den) + max(k[j] for k in den), 2)
        if j < ntrig
        else Fraction(min(k[j] for k in den))
        for j in range(len(keys))
    )

    def shifted(terms):
        return {
            tuple(Fraction(k[j]) - shift[j] for j in range(len(k))): c
            for k, c in terms.items()
        }

    num, den = shifted(num), shifted(den)

    def mirror(k):
        return tuple(-e if j < ntrig else e for j, e in enumerate(k))

    top = max(den)
    u = PARI.simplify(den[top] / PARI.conj(den[mirror(top)]))
    factor = i if u == -1 else 1 + u
    num = {k: c / factor for k, c in num.items()}
    den = {k: c / factor for k, c in den.items()}
    num_lin, den_lin = _linearize(num, ntrig), _linearize(den, ntrig)
    lead = den_lin[max(den_lin)]
    scalar = _scalar_lead(lead[0] if lead[0] != 0 else lead[1])
    symbols = [lib.Symbol(_split(k)[1]) for k in keys]

    def angle(exponents, part):
        return lib.Add(
            *[
                lib.Rational(e.numerator, e.denominator * scales[k]) * s
                for (j, e), k, s in zip(
                    enumerate(exponents), keys, symbols, strict=True
                )
                if (j < ntrig) == part
            ]
        )

    def build(lin):
        out = []
        for k, (a, b) in lin.items():
            a, b = lib.coefficient(a / scalar), lib.coefficient(b / scalar)
            growth = lib.exp(angle(k, False))
            turn = angle(k, True)
            if turn == 0:
                out.append(a * growth)
            else:
                # one term per head (D28c): exp(x)*sin(x) + exp(x)*cos(x)
                out.append(a * growth * lib.cos(turn))
                out.append(b * growth * lib.sin(turn))
        return lib.Add(*out)

    bottom = build(den_lin)
    return build(num_lin) if bottom == 1 else build(num_lin) / bottom


def _linearize(terms, ntrig):
    """Return ``{k: (a, b)}``: ``c_m z^m + c_-m z^-m = a cos + b sin``.

    Only the first ``ntrig`` exponents (the ``z`` variables) pair up;
    the ``w`` exponents are part of the key as they are.
    """
    i = _backend().PARI("I")
    out = {}
    for k in terms:
        z = k[:ntrig]
        first = next((e for e in z if e != 0), 0)
        rep = k if first >= 0 else (*(-e for e in z), *k[ntrig:])
        if rep in out:
            continue
        mirror = (*(-e for e in rep[:ntrig]), *rep[ntrig:])
        plus, minus = terms.get(rep, 0), terms.get(mirror, 0)
        if not any(rep[:ntrig]):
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
