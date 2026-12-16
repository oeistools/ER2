# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Exact numbers: ``Rational``, ``exact_div`` and ``Integer`` (D6, D22).

Integers in ER2 are plain ``int``; the compiler turns ``/`` and ``**``
into ``exact_div`` and ``exact_pow``, which return a ``Rational`` (a
``fractions.Fraction`` subclass) where Python would give a ``float``.
``Integer`` is the earlier ``int`` subclass with exact ``/``, kept for
code that builds one.

The annotations are for type checkers only (``py.typed``): with
``from __future__ import annotations`` they are never evaluated, and
``typing`` is not imported at run time (it costs startup).
"""

from __future__ import annotations

import math
from fractions import Fraction

from er2.printing import latex

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Any

    # an operator built by the factories below: its result depends on
    # the operand (an exact number, a float, a SymPy expression, ...)
    _Operator = Callable[..., Any]


def normalize(value: Any) -> Any:
    """Return ``value`` as an ER2 number when it is an exact integer/ratio.

    A ``Fraction`` becomes an ``int`` when
    its denominator is 1 and ``Rational`` otherwise.  Anything else
    (``bool``, ``float``, SymPy objects, ...) is returned unchanged.
    """
    if type(value) is int:
        return value
    if isinstance(value, Fraction):
        if value.denominator == 1:
            return value.numerator
        if type(value) is not Rational:
            # already in lowest terms with a positive denominator: skip
            # the gcd and checks of the constructor (the hot path of
            # rational arithmetic; Python >= 3.12)
            return Rational._from_coprime_ints(  # type: ignore[attr-defined]
                value.numerator, value.denominator
            )
    return value


def _exact(op: Callable[..., Any]) -> _Operator:
    """Wrap an ``int`` or ``Fraction`` operator so results stay ER2 numbers."""

    def method(self, *args):
        return normalize(op(self, *args))

    method.__name__ = op.__name__
    method.__doc__ = f"Exact version of ``{op.__name__}``."
    return method


def _exact_pair(op: Callable[..., Any]) -> _Operator:
    """Wrap ``divmod`` so that both parts of the result are ER2 numbers."""

    def method(self, other):
        result = op(self, other)
        if result is NotImplemented:
            return result
        return tuple(map(normalize, result))

    method.__name__ = op.__name__
    method.__doc__ = f"Exact version of ``{op.__name__}``."
    return method


# ``Integer`` operators are the hot path of numeric loops (D2 risk, M4):
# they call the ``int`` slot directly and wrap the result, with no generic
# ``normalize`` step.


def _int_binary(op: Callable[..., Any]) -> _Operator:
    """Wrap a binary ``int`` operator so that it returns an ``Integer``."""

    def method(self, other):
        result = op(self, other)
        if result is NotImplemented:
            return result
        return Integer(result)

    method.__name__ = op.__name__
    method.__doc__ = f"Return ``{op.__name__}`` as an ``Integer``."
    return method


def _int_unary(op: Callable[..., Any]) -> _Operator:
    """Wrap a unary ``int`` operator so that it returns an ``Integer``."""

    def method(self, *args):
        return Integer(op(self, *args))

    method.__name__ = op.__name__
    method.__doc__ = f"Return ``{op.__name__}`` as an ``Integer``."
    return method


class Integer(int):
    """Exact integer; ``/`` and negative powers give a ``Rational``."""

    __slots__ = ()

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto."""
        return latex(self)._repr_latex_()

    def __truediv__(self, other: Any) -> Any:
        """Return ``self / other``, exactly when ``other`` is an integer."""
        if isinstance(other, int):
            if other == 0:
                raise ZeroDivisionError("division by zero")
            return normalize(Fraction(int(self), int(other)))
        if isinstance(other, Fraction):
            return normalize(Fraction(int(self)) / other)
        return int.__truediv__(self, other)

    def __rtruediv__(self, other: Any) -> Any:
        """Return ``other / self``, exactly when ``other`` is an integer."""
        if isinstance(other, int):
            if self == 0:
                raise ZeroDivisionError("division by zero")
            return normalize(Fraction(int(other), int(self)))
        return int.__rtruediv__(self, other)

    def __pow__(self, other: Any, modulo: Any = None) -> Any:
        """Return ``self ** other``; a negative exponent gives a Rational."""
        if modulo is None and isinstance(other, int) and other < 0:
            return normalize(Fraction(1, int(self) ** -int(other)))
        return normalize(int.__pow__(self, other, modulo))

    def __rpow__(self, other: Any) -> Any:  # type: ignore[override]
        """Return ``other ** self``; a negative exponent gives a Rational."""
        if isinstance(other, int) and self < 0:
            return normalize(Fraction(1, int(other) ** -int(self)))
        return normalize(int.__rpow__(self, other))

    __add__ = _int_binary(int.__add__)
    __radd__ = _int_binary(int.__radd__)
    __sub__ = _int_binary(int.__sub__)
    __rsub__ = _int_binary(int.__rsub__)
    __mul__ = _int_binary(int.__mul__)
    __rmul__ = _int_binary(int.__rmul__)
    __floordiv__ = _int_binary(int.__floordiv__)
    __rfloordiv__ = _int_binary(int.__rfloordiv__)
    __mod__ = _int_binary(int.__mod__)
    __rmod__ = _int_binary(int.__rmod__)
    __and__ = _int_binary(int.__and__)
    __rand__ = _int_binary(int.__rand__)
    __or__ = _int_binary(int.__or__)
    __ror__ = _int_binary(int.__ror__)
    __xor__ = _int_binary(int.__xor__)
    __rxor__ = _int_binary(int.__rxor__)
    __lshift__ = _int_binary(int.__lshift__)
    __rlshift__ = _int_binary(int.__rlshift__)
    __rshift__ = _int_binary(int.__rshift__)
    __rrshift__ = _int_binary(int.__rrshift__)
    __neg__ = _int_unary(int.__neg__)
    __pos__ = _int_unary(int.__pos__)
    __abs__ = _int_unary(int.__abs__)
    __invert__ = _int_unary(int.__invert__)
    # ``math.floor``, ``math.ceil``, ``math.trunc`` and ``round``.
    __floor__ = _int_unary(int.__floor__)
    __ceil__ = _int_unary(int.__ceil__)
    __trunc__ = _int_unary(int.__trunc__)
    __round__ = _int_unary(int.__round__)
    __divmod__ = _exact_pair(int.__divmod__)
    __rdivmod__ = _exact_pair(int.__rdivmod__)


# Rational arithmetic is the other hot path (benchmarks: ``a + b`` was
# about 3 times ``Fraction``'s).  ``+ - * /`` between rationals and
# integers run the same algorithms as ``fractions.Fraction`` (so the
# results are identical) and build the ER2 number directly, instead of
# making a ``Fraction`` and converting it.  Anything else (``float``,
# ``complex``, SymPy, ...) takes the generic route below.


_new = object.__new__


def _parts(x):
    """Return ``(numerator, denominator)`` of an exact rational, or None."""
    if isinstance(x, Fraction):
        return x._numerator, x._denominator
    if isinstance(x, int) and type(x) is not bool:
        return (x if type(x) is int else int(x)), 1
    return None


def _number(n: int, d: int) -> int | Rational:
    """Return ``n/d`` (lowest terms, ``d > 0``) as an ER2 number.

    Built with ``object.__new__`` and the two slots: half the time of
    ``Fraction._from_coprime_ints``, which is most of a small sum.
    """
    if d == 1:
        return n
    obj = _new(Rational)
    obj._numerator = n
    obj._denominator = d
    return obj


def _add(na, da, nb, db):
    """``na/da + nb/db`` as ``Fraction._add`` computes it."""
    g = math.gcd(da, db)
    if g == 1:
        return _number(na * db + da * nb, da * db)
    s = da // g
    t = na * (db // g) + nb * s
    g2 = math.gcd(t, g)
    if g2 == 1:
        return _number(t, s * db)
    return _number(t // g2, s * (db // g2))


def _mul(na, da, nb, db):
    """``na/da * nb/db`` as ``Fraction._mul`` computes it."""
    g1 = math.gcd(na, db)
    if g1 > 1:
        na //= g1
        db //= g1
    g2 = math.gcd(nb, da)
    if g2 > 1:
        nb //= g2
        da //= g2
    return _number(na * nb, db * da)


def _div(na, da, nb, db):
    """``(na/da) / (nb/db)`` as ``Fraction._div`` computes it."""
    if nb == 0:
        raise ZeroDivisionError(f"Fraction({db}, 0)")
    g1 = math.gcd(na, nb)
    if g1 > 1:
        na //= g1
        nb //= g1
    g2 = math.gcd(db, da)
    if g2 > 1:
        da //= g2
        db //= g2
    n, d = na * db, nb * da
    if d < 0:
        n, d = -n, -d
    return _number(n, d)


def _fast(
    compute: Callable[[int, int, int, int], Any],
    fallback: Callable[..., Any],
    reflected: bool = False,
    negate: bool = False,
) -> _Operator:
    """Operator with the exact fast path and ``fallback`` for the rest.

    The operand is read inline, not through ``_parts``: one call less
    on every ``+ - * /``.  ``negate`` turns ``_add`` into subtraction.
    """
    if reflected:

        def method(self, other):
            if isinstance(other, Fraction):
                nb, db = other._numerator, other._denominator
            elif type(other) is int:
                nb, db = other, 1
            else:
                b = _parts(other)
                if b is None:
                    return fallback(self, other)
                nb, db = b
            na = -self._numerator if negate else self._numerator
            return compute(nb, db, na, self._denominator)

    else:

        def method(self, other):
            if isinstance(other, Fraction):
                nb, db = other._numerator, other._denominator
            elif type(other) is int:
                nb, db = other, 1
            else:
                b = _parts(other)
                if b is None:
                    return fallback(self, other)
                nb, db = b
            if negate:
                nb = -nb
            return compute(self._numerator, self._denominator, nb, db)

    method.__name__ = fallback.__name__
    method.__doc__ = f"Exact version of ``{fallback.__name__}``."
    return method


def _floordiv(na, da, nb, db):
    """``(na/da) // (nb/db)`` as ``Fraction._floordiv``: an ``int``."""
    return (na * db) // (da * nb)


def _mod(na, da, nb, db):
    """``(na/da) % (nb/db)`` as ``Fraction._mod``, in lowest terms."""
    n, d = (na * db) % (nb * da), da * db
    g = math.gcd(n, d)
    return _number(n // g, d // g)


# ``**`` with a float, a rational exponent or a modulus
_SLOW_POW = _exact(Fraction.__pow__)


class Rational(Fraction):
    """Exact rational number; integral results become ``int``."""

    __slots__ = ()
    # ``Fraction``'s own slots, read directly on the hot path
    _numerator: int
    _denominator: int

    def __repr__(self) -> str:
        """Return ``1/3`` instead of ``Rational(1, 3)``."""
        return str(self)

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto."""
        return latex(self)._repr_latex_()

    __add__ = _fast(_add, _exact(Fraction.__add__))
    __radd__ = _fast(_add, _exact(Fraction.__radd__), reflected=True)
    __sub__ = _fast(_add, _exact(Fraction.__sub__), negate=True)
    __rsub__ = _fast(
        _add, _exact(Fraction.__rsub__), reflected=True, negate=True
    )
    __mul__ = _fast(_mul, _exact(Fraction.__mul__))
    __rmul__ = _fast(_mul, _exact(Fraction.__rmul__), reflected=True)
    __truediv__ = _fast(_div, _exact(Fraction.__truediv__))
    __rtruediv__ = _fast(_div, _exact(Fraction.__rtruediv__), reflected=True)
    __floordiv__ = _fast(_floordiv, _exact(Fraction.__floordiv__))
    __rfloordiv__ = _fast(
        _floordiv, _exact(Fraction.__rfloordiv__), reflected=True
    )
    __mod__ = _fast(_mod, _exact(Fraction.__mod__))
    __rmod__ = _fast(_mod, _exact(Fraction.__rmod__), reflected=True)

    def __rpow__(self, other: Any, modulo: Any = None) -> Any:
        """Exact ``other ** self``, as ``Fraction.__rpow__`` (§3.7 R3).

        ``Fraction.__rpow__`` computes ``Fraction(other) ** self``, and
        with ``self`` a subclass of ``Fraction`` Python tries this method
        first again, without end (``7 ** Rational(1, 2)``).  A plain
        ``Fraction`` copy of ``self`` ends it: ``7^(1/2)`` is the float
        Python gives.
        """
        if modulo is not None:
            return NotImplemented
        plain = Fraction(self.numerator, self.denominator)
        return normalize(Fraction.__rpow__(plain, other))

    def __pow__(self, other: Any, modulo: Any = None) -> Any:
        """Exact ``**``; an ``int`` exponent as ``Fraction.__pow__``."""
        if modulo is not None or type(other) is not int:
            # ``Fraction.__pow__`` takes a modulus only from Python 3.14
            if modulo is None:
                return _SLOW_POW(self, other)
            return _SLOW_POW(self, other, modulo)
        n, d = self._numerator, self._denominator
        if other >= 0:
            return _number(n**other, d**other)
        if n > 0:
            return _number(d**-other, n**-other)
        if n == 0:
            raise ZeroDivisionError(f"Fraction({d**-other}, 0)")
        return _number((-d) ** -other, (-n) ** -other)

    def __neg__(self) -> Rational:
        """Exact version of ``__neg__``."""
        value = _number(-self._numerator, self._denominator)
        return value  # type: ignore[return-value]  # d > 1

    def __pos__(self) -> Rational:
        """Return the number itself: ER2 rationals are immutable."""
        return self

    def __abs__(self) -> Rational:
        """Exact version of ``__abs__``."""
        if self._numerator >= 0:
            return self
        value = _number(-self._numerator, self._denominator)
        return value  # type: ignore[return-value]  # d > 1

    # ``math.floor``, ``math.ceil``, ``math.trunc`` and ``round``.
    __floor__ = _exact(Fraction.__floor__)
    __ceil__ = _exact(Fraction.__ceil__)
    __trunc__ = _exact(Fraction.__trunc__)
    __round__ = _exact(Fraction.__round__)
    __divmod__ = _exact_pair(Fraction.__divmod__)
    __rdivmod__ = _exact_pair(Fraction.__rdivmod__)


def exact_div(a: Any, b: Any) -> Any:
    """Return ``a / b``, exact when both are integers or rationals.

    The ER2 compiler turns every ``/`` into this call (perf/plain-int),
    so integers can stay plain ``int``: ``1/3`` is still ``Rational``.
    """
    if isinstance(a, int) and isinstance(b, int):
        if b == 0:
            raise ZeroDivisionError("division by zero")
        if a % b == 0:
            return a // b
        return Rational(a, b)
    if isinstance(a, (int, Fraction)) and isinstance(b, (int, Fraction)):
        return normalize(Fraction(a) / Fraction(b))
    return a / b


def exact_pow(a: Any, b: Any) -> Any:
    """Return ``a ** b``; a negative integer exponent gives a Rational."""
    if isinstance(b, int) and b < 0 and isinstance(a, (int, Fraction)):
        return normalize(Fraction(a) ** b)
    return a**b


class _LiteralCache(dict):
    """Integer literals, created once: ``cache[5]`` is ``5``.

    The preparser wraps every integer literal in a call, which runs on
    every evaluation.  ``Integer`` is immutable, so a literal can be shared,
    and a dict lookup costs half of creating a new ``Integer``.
    """

    __slots__ = ()

    def __missing__(self, value: str) -> int:
        """Create and remember the ``int`` for a new literal."""
        integer = self[value] = int(value)
        return integer


literal = _LiteralCache().__getitem__
