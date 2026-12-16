# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
r"""ER2's infinity, ``oo`` and ``-oo`` (D38).

A point for ``limit(f, x, oo)`` and the value of an infinite limit, with
no SymPy: it prints ``oo`` and ``-oo``, typesets ``\infty``, compares
with numbers, and computes what has one answer: ``oo + 1``, ``-2*oo``,
``oo/3``, ``1/oo``, ``oo^2``.  The indeterminate forms (``oo - oo``,
``0*oo``), symbols, floats in arithmetic and anything else give SymPy's
value, as SymPy's ``oo`` would; without SymPy, they raise the error
naming the extra.  It equals SymPy's ``oo`` and converts to it
(``sympy.sympify``).
"""

from __future__ import annotations

from fractions import Fraction

from er2 import _lazy, config

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any

__all__ = ["Infinity", "oo"]


def _finite(value: Any) -> bool:
    """Whether ``value`` is an exact finite number (int or Fraction)."""
    return not isinstance(value, bool) and isinstance(value, (int, Fraction))


def _real(value: Any) -> bool:
    """Whether ``value`` compares with infinity as a real number."""
    return _finite(value) or (
        isinstance(value, float) or type(value).__name__ == "Real"
    )


class Infinity:
    """``oo`` (sign 1) or ``-oo`` (sign -1).  See the module docstring."""

    __slots__ = ("_sign",)
    _sign: int

    def __new__(cls, sign: int = 1) -> Infinity:
        """Return ``oo`` or ``-oo``: two values, made once."""
        existing = _VALUES.get(sign)
        if existing is not None:
            return existing
        if sign not in (1, -1):
            raise ValueError("the sign of infinity is 1 or -1")
        value = super().__new__(cls)
        value._sign = sign
        _VALUES[sign] = value
        return value

    # -- arithmetic ---------------------------------------------------

    def _sympy_op(self, other, operation):
        """Compute on SymPy forms: what has no single exact answer here."""
        try:
            sympy = _lazy.sympy()
        except ModuleNotFoundError:
            raise _lazy.missing(
                "This operation with `oo` (an indeterminate form, or a "
                "value that is not an exact number)"
            ) from None
        if hasattr(other, "_sympy_"):
            other = other._sympy_()
        return operation(self._sympy_(), sympy.sympify(other))

    def __neg__(self) -> Infinity:
        """Return the opposite infinity."""
        return Infinity(-self._sign)

    def __pos__(self) -> Infinity:
        """Return ``self``."""
        return self

    def __abs__(self) -> Infinity:
        """Return ``oo``."""
        return Infinity(1)

    def __add__(self, other: Any) -> Any:
        """``oo + c`` and ``oo + oo`` are ``oo``; ``oo - oo`` is nan."""
        if _finite(other):
            return self
        if isinstance(other, Infinity) and other._sign == self._sign:
            return self
        return self._sympy_op(other, lambda a, b: a + b)

    def __radd__(self, other: Any) -> Any:
        """``c + oo`` is ``oo``."""
        if _finite(other):
            return self
        return self._sympy_op(other, lambda a, b: b + a)

    def __sub__(self, other: Any) -> Any:
        """``oo - c`` is ``oo``."""
        if _finite(other) or isinstance(other, Infinity):
            return self + (-other)
        return self._sympy_op(other, lambda a, b: a - b)

    def __rsub__(self, other: Any) -> Any:
        """``c - oo`` is ``-oo``."""
        if _finite(other):
            return -self
        return self._sympy_op(other, lambda a, b: b - a)

    def __mul__(self, other: Any) -> Any:
        """``oo*c`` is ``oo`` or ``-oo`` by the sign of ``c``; ``0*oo`` nan."""
        if _finite(other) and other != 0:
            return Infinity(self._sign * (1 if other > 0 else -1))
        if isinstance(other, Infinity):
            return Infinity(self._sign * other._sign)
        return self._sympy_op(other, lambda a, b: a * b)

    def __rmul__(self, other: Any) -> Any:
        """``c*oo``, as ``oo*c``."""
        if _finite(other) and other != 0:
            return self * other
        return self._sympy_op(other, lambda a, b: b * a)

    def __truediv__(self, other: Any) -> Any:
        """``oo/c`` is ``oo`` or ``-oo`` by the sign of ``c``."""
        if _finite(other) and other != 0:
            return self * other
        return self._sympy_op(other, lambda a, b: a / b)

    def __rtruediv__(self, other: Any) -> Any:
        """``c/oo`` is 0."""
        if _finite(other):
            return 0
        return self._sympy_op(other, lambda a, b: b / a)

    def __pow__(self, exponent: Any) -> Any:
        """``oo^n`` for an integer ``n``: infinity, 1 or 0."""
        if type(exponent) is int:
            if exponent == 0:
                return 1
            if exponent < 0:
                return 0
            return Infinity(self._sign**exponent)
        return self._sympy_op(exponent, lambda a, b: a**b)

    def __rpow__(self, base: Any) -> Any:
        """``c^oo``: SymPy's value."""
        return self._sympy_op(base, lambda a, b: b**a)

    # -- comparison ---------------------------------------------------

    def _compare(self, other: Any, operation: Any) -> Any:
        if isinstance(other, Infinity):
            return operation(self._sign, other._sign)
        if _real(other):
            # a finite real number is between -oo and oo
            return operation(self._sign, 0)
        return self._sympy_op(other, operation)

    def __lt__(self, other: Any) -> Any:
        """Compare with a real number or the other infinity."""
        return self._compare(other, lambda a, b: a < b)

    def __le__(self, other: Any) -> Any:
        """Compare with a real number or the other infinity."""
        return self._compare(other, lambda a, b: a <= b)

    def __gt__(self, other: Any) -> Any:
        """Compare with a real number or the other infinity."""
        return self._compare(other, lambda a, b: a > b)

    def __ge__(self, other: Any) -> Any:
        """Compare with a real number or the other infinity."""
        return self._compare(other, lambda a, b: a >= b)

    def __eq__(self, other: object) -> bool:
        """Equal to itself, to SymPy's same infinity and to float's."""
        if isinstance(other, Infinity):
            return other._sign == self._sign
        if isinstance(other, float):
            return other == float(self)
        if _lazy.is_sympy(other):
            return bool(self._sympy_() == other)
        return False

    def __hash__(self) -> int:
        """Hash as SymPy's ``oo``, which compares equal to it.

        With SymPy installed this imports it, as ``QuadraticNumber``
        does, so that the hash does not change when SymPy loads.
        """
        try:
            _lazy.sympy()
        except ModuleNotFoundError:
            return hash((Infinity, self._sign))
        return hash(self._sympy_())

    def __bool__(self) -> bool:
        """Return True."""
        return True

    def __float__(self) -> float:
        """Return ``inf`` or ``-inf``."""
        return self._sign * float("inf")

    # -- the SymPy form, and output -------------------------------------

    def _sympy_(self) -> Any:
        """Return SymPy's ``oo`` or ``-oo``."""
        sympy = _lazy.sympy()
        return sympy.oo if self._sign > 0 else -sympy.oo

    def __repr__(self) -> str:
        """Return ``oo`` or ``-oo``, as SymPy prints them."""
        return "oo" if self._sign > 0 else "-oo"

    __str__ = __repr__

    def _latex(self, printer: Any = None) -> str:
        r"""Return ``\infty`` or ``-\infty`` (SymPy's printer protocol)."""
        return r"\infty" if self._sign > 0 else r"-\infty"

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto (``config.display_math``)."""
        from er2.printing import latex

        return latex(self, display=config.display_math)._repr_latex_()

    # -- copying and pickling -------------------------------------------

    def __copy__(self) -> Infinity:
        """Return ``self``: there are two values."""
        return self

    def __deepcopy__(self, memo: Any) -> Infinity:
        """Return ``self``: there are two values."""
        return self

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle as the sign."""
        return (Infinity, (self._sign,))


_VALUES: dict[int, Infinity] = {}
oo = Infinity(1)
