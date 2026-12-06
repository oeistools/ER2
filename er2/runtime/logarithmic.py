# (c) ER2 2026
r"""Antiderivatives of rational functions with ``log`` and ``atan`` (D39).

``integrate(1/(x^3 - 1), x)`` is computed by PARI (D36a), but its value
has ``log`` and ``atan`` terms, which only SymPy could hold, so the
result needed SymPy.  A ``LogarithmicFunction`` holds it as plain data::

    R(x) + sum c_i log(g_i(x)) + sum k_j 2/sqrt(D_j) atan(L_j(x)/sqrt(D_j))

with ``R`` a rational function (or a number), ``c_i`` and ``k_j``
rationals, ``g_i`` polynomials over Q, ``L_j = p x + q`` and ``D_j > 0``
rationals: each ``atan`` term differentiates to ``k_j/g_j`` with
``g_j = (L_j^2 + D_j)/(2p)``.

It prints and writes LaTeX as SymPy does the same expression, through
``sympy_like`` (``log(x - 1)/3 - sqrt(3)*atan(2*sqrt(3)*x/3 +
sqrt(3)/3)/3``), and adds, subtracts and scales by exact numbers and
rational functions, and differentiates back to a rational function, on
PARI.  Anything else (``subs``, ``evalf``, a product with ``x``) is
SymPy's, on its SymPy form, and needs SymPy, as before D39.
"""

from __future__ import annotations

from fractions import Fraction

from er2 import _lazy, config
from er2.printing import latex
from er2.runtime import rational

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any


def _exact(value):
    """Return ``value`` if it stays in the type when added, else None."""
    if isinstance(value, rational.RationalFunction):
        return value
    if isinstance(value, (int, Fraction)) and not isinstance(value, bool):
        return value
    return None


def _number(value):
    """Return ``value`` if it is an exact number, else None."""
    if isinstance(value, (int, Fraction)) and not isinstance(value, bool):
        return Fraction(value)
    return None


def _goes_to_sympy(value):
    """Whether an operation with ``value`` is SymPy's."""
    return rational._leaves(value) or hasattr(type(value), "_sympy_")


def _square_part(value):
    """Return ``(s, r)`` with ``sqrt(value) = s*sqrt(r)``, r squarefree."""
    n = value.numerator * value.denominator  # sqrt(n/d) = sqrt(n*d)/d
    s, r, f = 1, 1, 2
    while f * f <= n:
        while n % (f * f) == 0:
            n //= f * f
            s *= f
        if n % f == 0:
            n //= f
            r *= f
        f += 1
    return Fraction(s, value.denominator), r * n


def make(
    part: Any,
    var: str,
    logs: Any,
    atans: Any,
) -> Any:
    """Return ``part + logs + atans``, or ``part`` when they cancel.

    ``logs`` holds ``(c, g)``, ``g`` a tuple of Fraction coefficients
    (constant first); ``atans`` holds ``(k, p, q, D)``.  Like terms are
    merged and zero ones dropped.
    """
    merged_logs: dict[tuple, Fraction] = {}
    for c, g in logs:
        merged_logs[g] = merged_logs.get(g, Fraction(0)) + c
    merged_atans: dict[tuple, Fraction] = {}
    for k, p, q, d in atans:
        merged_atans[(p, q, d)] = merged_atans.get((p, q, d), Fraction(0)) + k
    log_terms = tuple((c, g) for g, c in merged_logs.items() if c)
    atan_terms = tuple((k, *key) for key, k in merged_atans.items() if k)
    if not log_terms and not atan_terms:
        return part
    value = object.__new__(LogarithmicFunction)
    value._part, value._var = part, var
    value._logs, value._atans = log_terms, atan_terms
    value._sympy = None
    return value


def _rebuild(part, var, logs, atans):
    return make(part, var, logs, atans)


def _binary(name, operation):
    """Build ``+``/``-``: exact terms here, anything else in SymPy."""

    def method(self, other):
        if isinstance(other, LogarithmicFunction) and other._var == self._var:
            return operation(self, other)
        if _exact(other) is not None:
            return operation(self, other)
        if isinstance(other, LogarithmicFunction) or _goes_to_sympy(other):
            sympy = _lazy.sympy()
            a, b = self._sympy_(), sympy.sympify(other)
            return (
                a + b
                if name == "__add__"
                else (a - b if name == "__sub__" else b - a)
            )
        return NotImplemented

    method.__name__ = name
    method.__doc__ = f"``{name}`` here; in SymPy if it leaves the type."
    return method


def _add(a, b):
    if isinstance(b, LogarithmicFunction):
        return make(
            a._part + b._part, a._var, a._logs + b._logs, a._atans + b._atans
        )
    return make(a._part + b, a._var, a._logs, a._atans)


class LogarithmicFunction:
    """A rational function plus ``log`` and ``atan`` terms (D39).

    What ``integrate`` returns for a rational function whose
    antiderivative is not rational: ``integrate(1/(x^2 - 1), x)`` is
    ``log(x - 1)/2 - log(x + 1)/2``, with or without SymPy.
    """

    __slots__ = ("_atans", "_logs", "_part", "_sympy", "_var")
    _part: Any
    _var: str
    _logs: tuple[tuple[Fraction, tuple[Fraction, ...]], ...]
    _atans: tuple[tuple[Fraction, Fraction, Fraction, Fraction], ...]
    _sympy: Any

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Refuse direct creation: values come from ``integrate``."""
        raise TypeError("LogarithmicFunction values come from integrate()")

    # -- arithmetic -----------------------------------------------------

    __add__ = _binary("__add__", _add)
    __radd__ = _binary("__add__", _add)
    __sub__ = _binary("__sub__", lambda a, b: _add(a, -b))
    __rsub__ = _binary("__rsub__", lambda a, b: _add(-a, b))

    def __neg__(self) -> Any:
        """Return ``-self``."""
        return self._scaled(Fraction(-1))

    def __pos__(self) -> LogarithmicFunction:
        """Return ``self``."""
        return self

    def _scaled(self, c):
        return make(
            self._part * c,
            self._var,
            tuple((c * a, g) for a, g in self._logs),
            tuple((c * k, p, q, d) for k, p, q, d in self._atans),
        )

    def __mul__(self, other: Any) -> Any:
        """Scale by an exact number here; any other product in SymPy."""
        c = _number(other)
        if c is not None:
            return self._scaled(c) if c else 0
        if _exact(other) is not None or _goes_to_sympy(other):
            return self._sympy_() * _lazy.sympy().sympify(other)
        return NotImplemented

    __rmul__ = __mul__

    def __truediv__(self, other: Any) -> Any:
        """Divide by an exact number here; by anything else in SymPy."""
        c = _number(other)
        if c is not None:
            if not c:
                raise ZeroDivisionError("division by zero")
            return self._scaled(1 / c)
        if _exact(other) is not None or _goes_to_sympy(other):
            return self._sympy_() / _lazy.sympy().sympify(other)
        return NotImplemented

    def __rtruediv__(self, other: Any) -> Any:
        """Return ``other/self``, a SymPy expression."""
        return _lazy.sympy().sympify(other) / self._sympy_()

    def __pow__(self, exponent: Any) -> Any:
        """Return a power, a SymPy expression."""
        return self._sympy_() ** _lazy.sympy().sympify(exponent)

    def __rpow__(self, base: Any) -> Any:
        """Return ``base^self``, a SymPy expression."""
        return _lazy.sympy().sympify(base) ** self._sympy_()

    def __eq__(self, other: object) -> bool:
        """Compare the terms; with a SymPy expression, as SymPy does."""
        if isinstance(other, LogarithmicFunction):
            return (
                self._var == other._var
                and self._part == other._part
                and set(self._logs) == set(other._logs)
                and set(self._atans) == set(other._atans)
            )
        if _exact(other) is not None:
            return False  # a value with log or atan terms is not rational
        if _lazy.sympy_loaded() and isinstance(other, _lazy.sympy().Basic):
            return bool(self._sympy_() == other)
        return NotImplemented

    def __hash__(self) -> int:
        """Hash as the SymPy form when SymPy is installed (as ``==``)."""
        try:
            return hash(self._sympy_())
        except ModuleNotFoundError:
            return hash(
                (self._var, frozenset(self._logs), frozenset(self._atans))
            )

    def __bool__(self) -> bool:
        """Return True: zero is the number 0, never this type."""
        return True

    def __float__(self) -> float:
        """Return the value as a float (SymPy's, for a constant)."""
        return float(self._sympy_())

    # -- calculus -------------------------------------------------------

    def _derivative(self):
        """Return the derivative in the variable, on PARI."""
        x = rational.symbol(self._var)
        X = x._pari()  # noqa: N806 (PARI's variable)
        PARI = rational._backend().PARI  # noqa: N806 (PARI's name)
        gen = PARI(0)
        for c, g in self._logs:
            poly = sum(
                (PARI(a.numerator) / a.denominator * X**i)
                for i, a in enumerate(g)
            )
            gen += (
                PARI(c.numerator) / c.denominator * PARI.deriv(poly, X) / poly
            )
        for k, p, q, d in self._atans:
            # k 2/sqrt(D) atan(L/sqrt(D))' = 2 p k/(L^2 + D)
            line = PARI(p.numerator) / p.denominator * X + (
                PARI(q.numerator) / q.denominator
            )
            gen += (
                2
                * PARI(p.numerator)
                * k.numerator
                / (p.denominator * k.denominator)
                / (line**2 + PARI(d.numerator) / d.denominator)
            )
        result = rational._wrap(gen)
        if isinstance(self._part, rational.RationalFunction):
            result = self._part.diff(x) + result
        return result

    def diff(self, *symbols: Any, **kwargs: Any) -> Any:
        """Differentiate: ``F.diff(x)``, ``F.diff(x, 2)``, ``F.diff(x, y)``.

        The derivative in the variable is a rational function, computed
        on PARI; in another symbol, 0.  Options are SymPy's.
        """
        if (
            kwargs
            or not symbols
            or not isinstance(symbols[0], rational.Symbol)
        ):
            return self._fallback("diff", *symbols, **kwargs)
        first, rest = symbols[0], list(symbols[1:])
        if rest and type(rest[0]) is int:
            n = rest.pop(0)
            if n < 1:
                return self._fallback("diff", *symbols, **kwargs)
            if n > 1:
                rest = [first, n - 1, *rest]
        if str(first) != self._var:
            return 0
        result = self._derivative()
        if not rest:
            return result
        if isinstance(result, rational.RationalFunction):
            return result.diff(*rest)
        return 0

    def _fallback(self, name, *args, **kwargs):
        """Call the SymPy method ``name`` on the SymPy form (slow path)."""
        rational._warn_slow(name, stacklevel=4)
        return getattr(self._sympy_(), name)(*args, **kwargs)

    def __getattr__(self, name: str) -> Any:
        """Fall back to the SymPy form for the methods not defined here."""
        if name.startswith("_"):
            raise AttributeError(name)
        rational._warn_slow(name)
        return getattr(self._sympy_(), name)

    # -- forms ----------------------------------------------------------

    def _sympy_(self) -> Any:
        """Return the SymPy expression (built once)."""
        if self._sympy is None:
            sympy = _lazy.sympy()
            x = sympy.Symbol(self._var)

            def number(value):
                return sympy.Rational(value.numerator, value.denominator)

            total = sympy.sympify(self._part)
            for c, g in self._logs:
                poly = sympy.Add(*(number(a) * x**i for i, a in enumerate(g)))
                total += number(c) * sympy.log(poly)
            for k, p, q, d in self._atans:
                root = sympy.sqrt(number(d))
                total += (
                    number(k)
                    * 2
                    / root
                    * sympy.atan(
                        sympy.expand((number(p) * x + number(q)) / root)
                    )
                )
            self._sympy = total
        return self._sympy

    def _node(self):
        """Return the expression as a ``sympy_like`` node, without SymPy."""
        from er2.backends import pari_printing
        from er2.backends import sympy_like as sl

        x = sl.Sym(self._var)
        if isinstance(self._part, rational.RationalFunction):
            part = pari_printing.node(self._part._pari())
            if part is None:
                raise sl.Unsupported("the rational part")
        else:
            part = sl.Num(Fraction(self._part))
        items = [part]
        for c, g in self._logs:
            poly = sl.add(
                *(
                    sl.mul(sl.Num(a), x if i == 1 else sl.Pow(x, i))
                    if i
                    else sl.Num(a)
                    for i, a in enumerate(g)
                )
            )
            items.append(sl.mul(sl.Num(c), sl.function("log", poly)))
        for k, p, q, d in self._atans:
            s, r = _square_part(d)
            root = sl.Num(s) if r == 1 else sl.mul(sl.Num(s), sl.Root(r))
            inverse = sl.invert(root)
            argument = sl.add(
                sl.mul(sl.Num(p), x, inverse), sl.mul(sl.Num(q), inverse)
            )
            items.append(
                sl.mul(sl.Num(2 * k), inverse, sl.function("atan", argument))
            )
        return sl.add(*items)

    def __repr__(self) -> str:
        """Return the expression, as ER2 prints SymPy's, without SymPy."""
        from er2.backends import sympy_like

        try:
            return sympy_like.text(self._node())
        except sympy_like.Unsupported:
            from er2.printing import er2_str

            return er2_str(self._sympy_())

    __str__ = __repr__

    def _latex(self, printer: Any) -> str:
        """Return the LaTeX, as SymPy writes the expression."""
        if getattr(printer, "options", None) == {}:
            from er2.backends import sympy_like

            try:
                tex = sympy_like.latex(self._node())
            except sympy_like.Unsupported:
                tex = None
            if tex is not None:
                return tex
        return printer._print(self._sympy_())

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto (``config.display_math``)."""
        return latex(self, display=config.display_math)._repr_latex_()

    # -- copying and pickling -------------------------------------------

    def __copy__(self) -> LogarithmicFunction:
        """Return ``self``: the value is immutable."""
        return self

    def __deepcopy__(self, memo: Any) -> LogarithmicFunction:
        """Return ``self``: the value is immutable."""
        return self

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle the terms."""
        return (_rebuild, (self._part, self._var, self._logs, self._atans))
