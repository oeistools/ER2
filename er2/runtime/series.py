# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
r"""Truncated power series over Q, computed by PARI (D34 step 2b).

A ``PowerSeries`` is a series in one variable around 0 with rational
coefficients and an order term: ``1 + x + x^2/2 + O(x^3)``.  It holds
PARI's ``t_SER``, so its arithmetic is PARI's, and it prints and
typesets as SymPy prints ``sympy.series`` (without loading SymPy).
``series`` returns one when PARI computes the series (a rational or
elementary function, around 0), and so does every PARI operation that
returns a ``t_SER`` with rational coefficients (``series_reverse``,
``hadamard_product``...).

Arithmetic is eager: ``s*t`` and ``s^2`` are series at once, in
canonical form (LANGUAGE.md §6.2 R5), where SymPy keeps the product
unevaluated until ``expand``.  A series with anything else (another
variable, ``sin(y)``, a float) becomes SymPy's series, with the same
value.  SymPy's methods that this type does not define run on the SymPy
form with a one-time ``ER2PerformanceWarning``.

Like ``RationalFunction`` (D26c), this type keeps a PARI object alive;
inside a callback that PARI runs, ``from_pari`` gives SymPy's series
instead, as before.
"""

from __future__ import annotations

import warnings
from fractions import Fraction

from er2 import _lazy, config
from er2.config import ER2PerformanceWarning
from er2.printing import latex
from er2.runtime import rational

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any

__all__ = ["PowerSeries"]

_WARNED: set[str] = set()


def _warn_slow(name, stacklevel=3):
    """Warn once per method name that it runs on the SymPy form."""
    if name not in _WARNED:
        _WARNED.add(name)
        warnings.warn(
            f"PowerSeries.{name} runs on the SymPy form, which is "
            "slower; it may become native in a later version",
            ER2PerformanceWarning,
            stacklevel=stacklevel,
        )


def rational_coefficients(gen: Any) -> bool:
    """Whether a ``t_SER`` is in one variable, with rational coefficients."""
    PARI = rational._backend().PARI  # noqa: N806 (PARI's name)
    return len(PARI.variables(gen)) == 1 and all(
        str(c.type()) in ("t_INT", "t_FRAC") for c in PARI.Vec(gen)
    )


def make(gen: Any) -> PowerSeries:
    """Return a ``t_SER`` with rational coefficients as a PowerSeries."""
    value = PowerSeries.__new__(PowerSeries)
    value._gen, value._sympy = gen, None
    return value


def _variable(s):
    return rational._backend().PARI.variable(s._gen)


def _operand(s, other):
    """Return ``other`` as PARI for arithmetic with ``s``, or None."""
    if isinstance(other, PowerSeries):
        return other._gen if _variable(other) == _variable(s) else None
    if isinstance(other, rational.RationalFunction):
        PARI = rational._backend().PARI  # noqa: N806 (PARI's name)
        names = PARI.variables(other._pari())
        return other._pari() if list(names) == [_variable(s)] else None
    return rational._operand(other)  # int, Fraction


def _result(gen):
    """Return a PARI result as a PowerSeries or an ER2 number."""
    if str(gen.type()) == "t_SER" and rational_coefficients(gen):
        return make(gen)
    return rational._backend().from_pari(gen)


def _binary(name, operation):
    """Build an operator: PARI when ``other`` fits, else SymPy's series."""

    def method(self, other):
        g = _operand(self, other)
        if g is not None:
            try:
                return _result(operation(self._gen, g))
            except Exception as err:
                if any(t in str(err) for t in rational._DIVISION_ERRORS):
                    raise ZeroDivisionError(str(err)) from None
                raise
        if isinstance(other, (rational.RationalFunction, PowerSeries)):
            other = other._sympy_()
        elif not rational._leaves(other):
            return NotImplemented
        return operation(self._sympy_(), _lazy.sympy().sympify(other))

    method.__name__ = name
    method.__doc__ = f"``{name}`` in PARI; SymPy's series otherwise."
    return method


class PowerSeries:
    """A truncated power series over Q (see the module docstring)."""

    __slots__ = ("_gen", "_sympy")
    _gen: Any
    _sympy: Any

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Refuse direct creation: values come from ``series``."""
        raise TypeError("PowerSeries values come from series(f, x, 0, n)")

    # -- arithmetic ---------------------------------------------------

    __add__ = _binary("__add__", lambda a, b: a + b)
    __radd__ = _binary("__radd__", lambda a, b: b + a)
    __sub__ = _binary("__sub__", lambda a, b: a - b)
    __rsub__ = _binary("__rsub__", lambda a, b: b - a)
    __mul__ = _binary("__mul__", lambda a, b: a * b)
    __rmul__ = _binary("__rmul__", lambda a, b: b * a)
    __truediv__ = _binary("__truediv__", lambda a, b: a / b)
    __rtruediv__ = _binary("__rtruediv__", lambda a, b: b / a)

    def __neg__(self) -> PowerSeries:
        """Return ``-self``."""
        return make(-self._gen)

    def __pos__(self) -> PowerSeries:
        """Return ``self``."""
        return self

    def __pow__(self, exponent: Any) -> Any:
        """Integer powers in PARI; any other exponent gives SymPy."""
        if isinstance(exponent, int) and not isinstance(exponent, bool):
            try:
                return _result(self._gen ** int(exponent))
            except Exception as err:
                if any(t in str(err) for t in rational._DIVISION_ERRORS):
                    raise ZeroDivisionError(str(err)) from None
                raise
        if isinstance(exponent, Fraction) or rational._leaves(exponent):
            sympy = _lazy.sympy()
            return self._sympy_() ** sympy.sympify(exponent)
        return NotImplemented

    # -- comparison and hashing ---------------------------------------

    def __eq__(self, other: object) -> bool:
        """Equal series: same variable, terms and order term."""
        if isinstance(other, PowerSeries):
            PARI = rational._backend().PARI  # noqa: N806 (PARI's name)
            a, b = self._gen, other._gen
            return bool(
                _variable(self) == _variable(other)
                and PARI.serprec(a, PARI.variable(a))
                == PARI.serprec(b, PARI.variable(b))
                and PARI.truncate(a) == PARI.truncate(b)
            )
        if rational._leaves(other):
            return bool(self._sympy_() == other)
        return False

    def __hash__(self) -> int:
        """Hash as the SymPy form, which compares equal to it."""
        return hash(self._sympy_())

    def __bool__(self) -> bool:
        """Return True, as SymPy's series (``O(x)`` included)."""
        return True

    # -- the two forms --------------------------------------------------

    def _pari(self) -> Any:
        """Return the PARI ``t_SER``."""
        return self._gen

    def _sympy_(self) -> Any:
        """Return SymPy's series ``p + O(x^n)`` (built once)."""
        if self._sympy is None:
            from er2.backends.pari_backend import _output

            self._sympy = _output._sympy_series(self._gen)
        return self._sympy

    # -- SymPy's methods, native ----------------------------------------

    def _fallback(self, name, *args, **kwargs):
        """Call the SymPy method ``name`` on the SymPy form (slow path)."""
        _warn_slow(name, stacklevel=4)
        return getattr(self._sympy_(), name)(*args, **kwargs)

    def _is_variable(self, x):
        return isinstance(x, rational.Symbol) and x._pari() == _variable(self)

    def coeff(self, x: Any, n: Any = 1, right: bool = False) -> Any:
        """Return the coefficient of ``x^n``, as SymPy's ``coeff``."""
        if (
            right
            or not self._is_variable(x)
            or not isinstance(n, int)
            or isinstance(n, bool)
        ):
            return self._fallback("coeff", x, n, right=right)
        PARI = rational._backend().PARI  # noqa: N806 (PARI's name)
        var = _variable(self)
        if n >= int(PARI.serprec(self._gen, var)):
            return 0
        if n < int(PARI.valuation(self._gen, var)):
            return 0
        return rational._wrap(PARI.polcoef(self._gen, int(n), var))

    def removeO(self) -> Any:  # noqa: N802 (SymPy's name)
        """Return the series without its order term, as SymPy's."""
        PARI = rational._backend().PARI  # noqa: N806 (PARI's name)
        if PARI.valuation(self._gen, _variable(self)) < 0:
            return self._fallback("removeO")
        return rational._wrap(PARI.truncate(self._gen))

    def diff(self, *symbols: Any, **kwargs: Any) -> Any:
        """Differentiate in the series' variable: ``s.diff(x)``."""
        if (
            kwargs
            or not symbols
            or not all(self._is_variable(x) for x in symbols)
        ):
            return self._fallback("diff", *symbols, **kwargs)
        PARI = rational._backend().PARI  # noqa: N806 (PARI's name)
        g = self._gen
        for _ in symbols:
            g = PARI.deriv(g)
        return _result(g)

    def expand(self, *args: Any, **kwargs: Any) -> Any:
        """Return ``self``: it is always expanded (options go to SymPy)."""
        if args or kwargs:
            return self._fallback("expand", *args, **kwargs)
        return self

    def __getattr__(self, name: str) -> Any:
        """Fall back to the SymPy form for the methods not defined here."""
        if name.startswith("_"):
            raise AttributeError(name)
        _warn_slow(name)
        return getattr(self._sympy_(), name)

    # -- output ---------------------------------------------------------

    def _parts(self):
        """Return the terms (ascending) and the order term, as nodes."""
        from er2.backends import sympy_like as sl

        PARI = rational._backend().PARI  # noqa: N806 (PARI's name)
        g, var = self._gen, _variable(self)
        x = sl.Sym(str(var))
        precision = int(PARI.serprec(g, var))
        terms = []
        for k in range(int(PARI.valuation(g, var)), precision):
            c = PARI.polcoef(g, k, var)
            if c != 0:
                value = Fraction(int(c.numerator()), int(c.denominator()))
                terms.append(sl.mul(sl.Num(value), sl.Pow(x, k)))
        order = sl.Num(1) if precision == 0 else sl.mul(sl.Pow(x, precision))
        return terms, order

    def __repr__(self) -> str:
        """Return the series as ER2 prints SymPy's: ``1 + x + O(x^2)``."""
        from er2.backends import sympy_like as sl

        terms, order = self._parts()
        out = ""
        for term in terms:
            t = sl.text(term)
            if not out:
                out = t
            elif t.startswith("-"):
                out += " - " + t[1:]
            else:
                out += " + " + t
        o = f"O({sl.text(order)})"
        return o if not out else f"{out} + {o}"

    __str__ = __repr__

    def _latex(self, printer: Any) -> str:
        """Return the LaTeX SymPy writes (its printer protocol)."""
        if getattr(printer, "options", None) == {}:
            from er2.backends import sympy_like as sl

            try:
                terms, order = self._parts()
                out = ""
                for term in terms:
                    if not out:
                        out = sl._latex(term)
                    elif sl.could_extract_minus_sign(term):
                        out += " - " + sl._latex(-term)
                    else:
                        out += " + " + sl._latex(term)
                o = rf"O\left({sl._latex(order)}\right)"
                return o if not out else f"{out} + {o}"
            except sl.Unsupported:
                pass
        return printer._print(self._sympy_())

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto (``config.display_math``)."""
        return latex(self, display=config.display_math)._repr_latex_()

    # -- copying and pickling -------------------------------------------

    def __copy__(self) -> PowerSeries:
        """Return ``self``: values are immutable."""
        return self

    def __deepcopy__(self, memo: Any) -> PowerSeries:
        """Return ``self``: values are immutable."""
        return self

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle as the SymPy form, rebuilt in PARI when loaded."""
        return (_from_sympy, (self._sympy_(),))


def _from_sympy(expr: Any) -> Any:
    """Rebuild a pickled PowerSeries from its SymPy form."""
    backend = rational._backend()
    return backend.from_pari(backend.to_pari(expr))
