# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
r"""Quadratic numbers ``a + b*sqrt(d)`` over Q: ``I`` and ``sqrt`` (D36).

``I`` is ``sqrt(-1)``, and ``sqrt(q)`` of a rational ``q`` that is not a
square is ``b*sqrt(d)`` with ``d`` squarefree: ``sqrt(8)`` is
``2*sqrt(2)``, ``sqrt(-2)`` is ``sqrt(2)*I``.  Sums, products, quotients
and integer powers with rationals and with numbers of the same ``d``
stay exact quadratic numbers, computed on plain Python fractions; they
print, typeset and compare as SymPy's ``a + b*sqrt(d)`` (the term order
of ``Expr.as_ordered_terms``).  Anything else (``sqrt(2) + sqrt(3)``,
``I*pi``, ``x + I``, a float) gives SymPy's value, as before; without
SymPy, it raises the error naming the extra.

``sqrt`` of anything but a rational number is SymPy's ``sqrt``.
"""

from __future__ import annotations

import warnings
from fractions import Fraction

from er2 import _lazy, config
from er2.config import ER2PerformanceWarning
from er2.printing import latex

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any

__all__ = ["I", "QuadraticNumber", "sqrt"]

_WARNED: set[str] = set()


def _normal(value: Fraction) -> Any:
    from er2.runtime.numbers import normalize

    return normalize(value)


def _squarefree(n: int) -> tuple[int, int]:
    """Return ``(s, d)`` with ``n = s^2 * d`` and ``d`` squarefree."""
    if abs(n) < 2**40:
        sign, n = (-1 if n < 0 else 1), abs(n)
        s, d, p = 1, 1, 2
        while p * p <= n:
            while n % (p * p) == 0:
                n //= p * p
                s *= p
            if n % p == 0:
                n //= p
                d *= p
            p += 1 if p == 2 else 2
        return s, sign * d * n
    from er2.backends import pari_backend

    pari_backend.start()
    d = int(pari_backend.PARI.core(n))
    return int(pari_backend.PARI.sqrtint(n // d)), d


def make(a: Any, b: Any, d: int) -> Any:
    """Return ``a + b*sqrt(d)`` (``d`` squarefree), or ``a`` if ``b`` is 0."""
    a, b = Fraction(a), Fraction(b)
    if b == 0:
        return _normal(a)
    value = object.__new__(QuadraticNumber)
    value._a, value._b, value._d = a, b, int(d)
    return value


def sqrt(value: Any) -> Any:
    """Return the square root, exact (SymPy's ``sqrt`` for non-rationals).

    ``sqrt(8)`` is ``2*sqrt(2)``, ``sqrt(1/2)`` is ``sqrt(2)/2``,
    ``sqrt(-4)`` is ``2*I``: an ER2 quadratic number or a rational, as
    SymPy writes it.
    """
    if isinstance(value, bool):
        value = int(value)
    if isinstance(value, (int, Fraction)) or (
        _lazy.is_sympy(value) and value.is_Rational
    ):
        q = (
            Fraction(int(value.p), int(value.q))
            if _lazy.is_sympy(value)
            else Fraction(value)
        )
        if q == 0:
            return 0
        s, d = _squarefree(q.numerator * q.denominator)
        return (
            make(0, Fraction(s, q.denominator), d)
            if d != 1
            else _normal(Fraction(s, q.denominator))
        )
    try:
        sympy = _lazy.sympy()
    except ModuleNotFoundError:
        raise _lazy.missing("`sqrt` of a non-rational value") from None
    if hasattr(value, "_sympy_"):
        value = value._sympy_()
    return sympy.sqrt(sympy.sympify(value))


def _operand(self, other):
    """Return ``(a, b)`` of ``other`` in ``self``'s field, or None."""
    if isinstance(other, QuadraticNumber):
        return (other._a, other._b) if other._d == self._d else None
    if isinstance(other, bool):
        return None
    if isinstance(other, (int, Fraction)):
        return Fraction(other), Fraction(0)
    return None


def _sympy_op(self, other, operation):
    """Compute on SymPy forms (another field, symbols, floats)."""
    try:
        sympy = _lazy.sympy()
    except ModuleNotFoundError:
        raise _lazy.missing(
            "Mixing an ER2 quadratic number with other values"
        ) from None
    if hasattr(other, "_sympy_"):
        other = other._sympy_()
    return operation(self._sympy_(), sympy.sympify(other))


def _leaves(other):
    """Whether arithmetic with ``other`` goes to SymPy."""
    return isinstance(other, (QuadraticNumber, float, complex)) or (
        _lazy.is_sympy(other)
        or type(other).__name__
        in (
            "RationalFunction",
            "Symbol",
            "Real",
            "PowerSeries",
            "FactoredForm",
        )
        or type(other).__name__ in ("PartialFractions", "ElementaryFunction")
    )


class QuadraticNumber:
    """``a + b*sqrt(d)``, ``a`` and ``b`` rational, ``d`` squarefree.

    ``I`` is ``QuadraticNumber`` with ``d = -1``.  See the module
    docstring.
    """

    __slots__ = ("_a", "_b", "_d")
    _a: Fraction
    _b: Fraction
    _d: int

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Refuse direct creation: values come from ``I`` and ``sqrt``."""
        raise TypeError("quadratic numbers come from sqrt(q) and I")

    # -- arithmetic -----------------------------------------------------

    def __add__(self, other: Any) -> Any:
        """``self + other``, exact in the same field."""
        o = _operand(self, other)
        if o is not None:
            return make(self._a + o[0], self._b + o[1], self._d)
        if _leaves(other):
            return _sympy_op(self, other, lambda a, b: a + b)
        return NotImplemented

    def __radd__(self, other: Any) -> Any:
        """``other + self``."""
        o = _operand(self, other)
        if o is not None:
            return make(o[0] + self._a, o[1] + self._b, self._d)
        if _leaves(other):
            return _sympy_op(self, other, lambda a, b: b + a)
        return NotImplemented

    def __neg__(self) -> QuadraticNumber:
        """``-self``."""
        return make(-self._a, -self._b, self._d)

    def __pos__(self) -> QuadraticNumber:
        """``self``."""
        return self

    def __sub__(self, other: Any) -> Any:
        """``self - other``."""
        o = _operand(self, other)
        if o is not None:
            return make(self._a - o[0], self._b - o[1], self._d)
        if _leaves(other):
            return _sympy_op(self, other, lambda a, b: a - b)
        return NotImplemented

    def __rsub__(self, other: Any) -> Any:
        """``other - self``."""
        o = _operand(self, other)
        if o is not None:
            return make(o[0] - self._a, o[1] - self._b, self._d)
        if _leaves(other):
            return _sympy_op(self, other, lambda a, b: b - a)
        return NotImplemented

    def _times(self, c, e):
        a, b, d = self._a, self._b, self._d
        return make(a * c + b * e * d, a * e + b * c, d)

    def __mul__(self, other: Any) -> Any:
        """``self * other``, in the field: ``(a + b r)(c + e r)``."""
        o = _operand(self, other)
        if o is not None:
            return self._times(*o)
        if _leaves(other):
            return _sympy_op(self, other, lambda a, b: a * b)
        return NotImplemented

    def __rmul__(self, other: Any) -> Any:
        """``other * self``."""
        o = _operand(self, other)
        if o is not None:
            return self._times(*o)
        if _leaves(other):
            return _sympy_op(self, other, lambda a, b: b * a)
        return NotImplemented

    def _inverse(self):
        norm = self._a * self._a - self._b * self._b * self._d
        return make(self._a / norm, -self._b / norm, self._d)

    def __truediv__(self, other: Any) -> Any:
        """``self / other``, exact (division by 0 raises)."""
        o = _operand(self, other)
        if o is not None:
            if o == (0, 0):
                raise ZeroDivisionError("division by zero")
            if o[1] == 0:
                return make(self._a / o[0], self._b / o[0], self._d)
            divisor = make(o[0], o[1], self._d)
            return self * divisor._inverse()
        if _leaves(other):
            return _sympy_op(self, other, lambda a, b: a / b)
        return NotImplemented

    def __rtruediv__(self, other: Any) -> Any:
        """``other / self``."""
        o = _operand(self, other)
        if o is not None:
            return self._inverse()._times(*o)
        if _leaves(other):
            return _sympy_op(self, other, lambda a, b: b / a)
        return NotImplemented

    def __pow__(self, exponent: Any) -> Any:
        """Integer powers exact (by squaring); others are SymPy's."""
        if isinstance(exponent, int) and not isinstance(exponent, bool):
            base = self if exponent >= 0 else self._inverse()
            n, result = abs(exponent), 1
            while n:
                if n & 1:
                    result = result * base
                n >>= 1
                if n:
                    base = base * base
            return result
        if isinstance(exponent, Fraction) or _leaves(exponent):
            return _sympy_op(self, exponent, lambda a, b: a**b)
        return NotImplemented

    def __rpow__(self, base: Any) -> Any:
        """Return ``base ** self``, SymPy's (``2**sqrt(2)``)."""
        return _sympy_op(self, base, lambda a, b: b**a)

    # -- values -----------------------------------------------------------

    def conjugate(self) -> Any:
        """Return the complex conjugate (``self`` when real)."""
        return make(self._a, -self._b, self._d) if self._d < 0 else self

    def __abs__(self) -> Any:
        """Return the absolute value: exact, a quadratic number or rational."""
        if self._d > 0:
            return -self if self < 0 else self
        return sqrt(self._a * self._a - self._b * self._b * self._d)

    def _sign(self) -> int:
        """Return the sign of a real ``a + b*sqrt(d)``, exactly."""
        a, b, d = self._a, self._b, self._d
        sa, sb = (a > 0) - (a < 0), (b > 0) - (b < 0)
        if sa == sb or sa == 0:
            return sb
        return sa if a * a > b * b * d else -sa

    def _compare(self, other, op):
        if self._d < 0 or (
            isinstance(other, QuadraticNumber) and other._d < 0
        ):
            raise TypeError("Invalid comparison of non-real numbers")
        try:
            difference = self - other
        except TypeError:
            return NotImplemented
        if isinstance(difference, QuadraticNumber):
            return op(difference._sign(), 0)
        if isinstance(difference, (int, Fraction)):
            return op(difference, 0)
        return op(float(self), float(other))

    def __lt__(self, other: Any) -> Any:
        """``self < other`` (real numbers only, as SymPy)."""
        return self._compare(other, lambda s, z: s < z)

    def __le__(self, other: Any) -> Any:
        """``self <= other``."""
        return self._compare(other, lambda s, z: s <= z)

    def __gt__(self, other: Any) -> Any:
        """``self > other``."""
        return self._compare(other, lambda s, z: s > z)

    def __ge__(self, other: Any) -> Any:
        """``self >= other``."""
        return self._compare(other, lambda s, z: s >= z)

    def __eq__(self, other: object) -> bool:
        """Equal values; a SymPy value compares by its SymPy form."""
        if isinstance(other, QuadraticNumber):
            return (self._a, self._b, self._d) == (
                other._a,
                other._b,
                other._d,
            )
        if _lazy.is_sympy(other):
            return bool(self._sympy_() == other)
        return False

    def __hash__(self) -> int:
        """Hash as the SymPy form, which compares equal to it.

        With SymPy installed this imports it, as ``RationalFunction``
        does: a hash that changed when SymPy loaded would lose the value
        from a set built before.  Without SymPy no equal SymPy value can
        exist, and the data is hashed.
        """
        try:
            _lazy.sympy()
        except ModuleNotFoundError:
            return hash((QuadraticNumber, self._a, self._b, self._d))
        return hash(self._sympy_())

    def __bool__(self) -> bool:
        """Return True: ``b`` is never 0."""
        return True

    def __float__(self) -> float:
        """Return the nearest float (real numbers only)."""
        if self._d < 0:
            raise TypeError("Cannot convert complex to float")
        return float(self._a) + float(self._b) * float(self._d) ** 0.5

    def __complex__(self) -> complex:
        """Return the nearest Python complex number."""
        r = abs(self._d) ** 0.5
        if self._d < 0:
            return complex(float(self._a), float(self._b) * r)
        return complex(float(self._a) + float(self._b) * r)

    # -- the SymPy form and SymPy's methods ------------------------------

    def _radical(self):
        sympy = _lazy.sympy()
        if self._d == -1:
            return sympy.I
        if self._d > 0:
            return sympy.sqrt(self._d)
        return sympy.sqrt(-self._d) * sympy.I

    def _sympy_(self) -> Any:
        """Return SymPy's ``a + b*sqrt(d)``."""
        sympy = _lazy.sympy()

        def q(v):
            return sympy.Rational(v.numerator, v.denominator)

        return q(self._a) + q(self._b) * self._radical()

    def __getattr__(self, name: str) -> Any:
        """Fall back to the SymPy form for SymPy's other methods."""
        if name.startswith("_"):
            raise AttributeError(name)
        form = self._sympy_()
        if not hasattr(form, name):  # a probe (is_square): no warning
            raise AttributeError(name)
        if name not in _WARNED:
            _WARNED.add(name)
            warnings.warn(
                f"QuadraticNumber.{name} runs on the SymPy form, which is "
                "slower; it may become native in a later version",
                ER2PerformanceWarning,
                stacklevel=2,
            )
        return getattr(form, name)

    # -- output ---------------------------------------------------------

    def _rational_first(self) -> bool:
        """Whether SymPy writes the rational term first (as_ordered_terms)."""
        a, b, d = self._a, self._b, self._d
        if d < 0 or (a > 0 and b < 0):
            return True
        return make(a, -b, d)._sign() < 0  # a < b*sqrt(d): ascending

    def _radical_text(self, latex_form=False):
        d = self._d
        if d == -1:
            return "i" if latex_form else "I"
        root = f"\\sqrt{{{abs(d)}}}" if latex_form else f"sqrt({abs(d)})"
        if d > 0:
            return root
        return f"{root} i" if latex_form else f"{root}*I"

    def _term_text(self):
        b, r = self._b, self._radical_text()
        p, q = abs(b.numerator), b.denominator
        text = (r if p == 1 else f"{p}*{r}") + ("" if q == 1 else f"/{q}")
        return ("-" if b < 0 else "") + text

    def _term_latex(self):
        b, r = self._b, self._radical_text(latex_form=True)
        p, q = abs(b.numerator), b.denominator
        top = r if p == 1 else f"{p} {r}"
        text = top if q == 1 else f"\\frac{{{top}}}{{{q}}}"
        return ("- " if b < 0 else "") + text

    @staticmethod
    def _join(first, second, sep_minus, sep_plus):
        if second.startswith("-"):
            return first + sep_minus + second.lstrip("- ")
        return first + sep_plus + second

    def __repr__(self) -> str:
        """Return the number as SymPy prints it: ``1 + sqrt(2)``, ``I/2``."""
        term = self._term_text()
        if self._a == 0:
            return term
        a = str(self._a)
        if self._rational_first():
            return self._join(a, term, " - ", " + ")
        return self._join(term, a, " - ", " + ")

    __str__ = __repr__

    def _latex(self, printer: Any = None) -> str:
        """Return the LaTeX SymPy writes (its printer protocol)."""
        if printer is not None and getattr(printer, "options", None) != {}:
            return printer._print(self._sympy_())
        term = self._term_latex()
        if self._a == 0:
            return term
        a = latex(self._a)
        if self._rational_first():
            return self._join(a, term, " - ", " + ")
        return self._join(term, a, " - ", " + ")

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto (``config.display_math``)."""
        return latex(self, display=config.display_math)._repr_latex_()

    # -- copying and pickling -------------------------------------------

    def __copy__(self) -> QuadraticNumber:
        """Return ``self``: values are immutable."""
        return self

    def __deepcopy__(self, memo: Any) -> QuadraticNumber:
        """Return ``self``: values are immutable."""
        return self

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle as the three numbers."""
        return (make, (self._a, self._b, self._d))


I = make(0, 1, -1)  # noqa: E741 (SymPy's name)


# -- SymPy's order, without SymPy ----------------------------------------
# ``default_sort_key`` of the forms a QuadraticNumber prints as, built the
# way SymPy builds it (class key, arguments, exponent, coefficient), so
# that ``solve`` lists its roots in SymPy's order with or without SymPy.
# tests/runtime/test_quadratic.py compares it with SymPy's on random values.

_NUMBER = (1, 0, "Number")
_UNIT = (2, 0, "ImaginaryUnit")


def _number_key(c):
    return (_NUMBER, (0, ()), (), c)


_ONE = _number_key(Fraction(1))
_HALF = _number_key(Fraction(1, 2))


def _term_key(b, d):
    """Return the key of ``b*sqrt(d)`` (d squarefree, not 1)."""
    if d == -1:
        return (_UNIT, (1, ("I",)), _ONE, b)
    root = (_NUMBER, (1, (str(abs(d)),)), _HALF)
    if d > 0:
        return (*root, b)
    factors = ((*root, Fraction(1)), (_UNIT, (1, ("I",)), _ONE, Fraction(1)))
    return ((3, 0, "Mul"), (2, factors), _ONE, b)


def sort_key(value: Any) -> Any:
    """Return SymPy's ``default_sort_key`` of a rational or quadratic number.

    Tuples that compare as SymPy's keys do, for an ``int``, a
    ``Fraction`` or a ``QuadraticNumber``.
    """
    if not isinstance(value, QuadraticNumber):
        return _number_key(Fraction(value))
    a, b, d = value._a, value._b, value._d
    term = _term_key(b, d)
    if a == 0:
        return term
    rational = _number_key(a)
    terms = (rational, term) if value._rational_first() else (term, rational)
    return ((3, 1, "Add"), (2, terms), _ONE, Fraction(1))
