# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
r"""Real numbers from PARI, without SymPy (D34 step 3, D34c).

A ``Real`` is a binary floating-point number with a precision in bits:
``man * 2^exp`` held as plain Python integers, the way mpmath holds the
value of a SymPy ``Float``.  PARI's ``t_REAL`` results (``zeta(2)``,
``Pi()``) come back as one; it prints, typesets and computes exactly as
the SymPy ``Float`` ER2 returned before, without loading SymPy:

- arithmetic with ER2 numbers and other reals rounds to nearest (ties to
  even) at the larger precision, as ``Float`` does, including its double
  rounding (a rational operand is rounded to the precision first);
- integer powers follow ``mpmath.libmp.mpf_pow_int``;
- ``str`` and LaTeX follow ``mpmath.libmp.to_str`` and SymPy's
  ``_print_Float`` (all digits of the precision at the top level);
- ``==`` is SymPy's: another real with the same value and precision.

The rounding and printing are ported from mpmath and SymPy (BSD
licence).  What is not here (other exponents, ``%``, ``round``,
SymPy's methods) runs on the SymPy ``Float``.
"""

from __future__ import annotations

import decimal
import math
import warnings
from fractions import Fraction

from er2 import _lazy
from er2.config import ER2PerformanceWarning
from er2.printing import latex

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any

__all__ = ["Real"]

_WARNED: set[str] = set()


def _warn_slow(name, stacklevel=3):
    """Warn once per method name that it runs on the SymPy form."""
    if name not in _WARNED:
        _WARNED.add(name)
        warnings.warn(
            f"Real.{name} runs on the SymPy form, which is slower; it may "
            "become native in a later version",
            ER2PerformanceWarning,
            stacklevel=stacklevel,
        )


def prec_to_dps(n: int) -> int:
    """Return mpmath's ``prec_to_dps``: decimal digits of ``n`` bits."""
    return max(1, int(round(int(n) / 3.3219280948873626) - 1))


def dps_to_prec(n: int) -> int:
    """Return mpmath's ``dps_to_prec``: bits for ``n`` decimal digits."""
    return max(1, int(round((int(n) + 1) * 3.3219280948873626)))


# -- rounding ---------------------------------------------------------------


def _strip(man, exp):
    """Return ``(man, exp)`` with ``man`` odd (or 0)."""
    if not man:
        return 0, 0
    zeros = (man & -man).bit_length() - 1
    return man >> zeros, exp + zeros


def _round_bits(man, exp, prec):
    """Round ``man * 2^exp`` to ``prec`` bits, to nearest, ties to even."""
    sign = -1 if man < 0 else 1
    man = abs(man)
    extra = man.bit_length() - prec
    if extra > 0:
        t = man >> (extra - 1)
        below = man & ((1 << (extra - 1)) - 1)
        man = (t >> 1) + 1 if t & 1 and (t & 2 or below) else t >> 1
        exp += extra
    return _strip(sign * man, exp)


def _round_fraction(value: Fraction, prec):
    """Round a rational to ``prec`` bits, to nearest, ties to even."""
    num, den = value.numerator, value.denominator
    if not num:
        return 0, 0
    sign = -1 if num < 0 else 1
    num = abs(num)
    e = num.bit_length() - den.bit_length() - prec - 1
    while True:
        n, d = (num, den << e) if e >= 0 else (num << -e, den)
        q, r = divmod(n, d)
        if q < 1 << prec:
            break
        e += 1
    if 2 * r > d or (2 * r == d and q & 1):
        q += 1
    return _strip(sign * q, e)


def _pow_int(man, exp, n, prec):
    """Return ``(man * 2^exp)^n`` as ``mpmath.libmp.mpf_pow_int``."""
    if n == 0:
        return 1, 0
    if n == 1:
        return _round_bits(man, exp, prec)
    if n == 2:
        return _round_bits(man * man, 2 * exp, prec)
    if n == -1:
        return _round_fraction(1 / _value(man, exp), prec)
    if n < 0:
        inverse = _pow_int(man, exp, -n, prec + 5)
        return _round_fraction(1 / _value(*inverse), prec)
    sign = -1 if man < 0 and n & 1 else 1
    man = abs(man)
    if man == 1:
        return sign, exp * n
    if man.bit_length() * n < 1000:
        return _round_bits(sign * man**n, exp * n, prec)
    workprec = prec + 4 * n.bit_length() + 4
    pm, pe = 1, 0
    while True:
        if n & 1:
            pm, pe = pm * man, pe + exp
            excess = pm.bit_length() - workprec
            if excess > 0:
                pm, pe = pm >> excess, pe + excess
            n -= 1
            if not n:
                break
        man, exp = man * man, exp + exp
        excess = man.bit_length() - workprec
        if excess > 0:
            man, exp = man >> excess, exp + excess
        n //= 2
    return _round_bits(sign * pm, pe, prec)


def _value(man, exp):
    """Return ``man * 2^exp`` as a Fraction."""
    return Fraction(man << exp) if exp >= 0 else Fraction(man, 1 << -exp)


# -- printing (mpmath's to_str, SymPy's _print_Float) -----------------------


class _TooLargeError(Exception):
    """An exponent too large for the port: SymPy prints it."""


def _to_str(man, exp, dps, strip_zeros):
    """Return ``mpmath.libmp.to_str`` for ``man * 2^exp``."""
    if not man:
        return "0.0" if dps else ".0"
    min_fixed, max_fixed = min(-(dps // 3), -5), dps
    sign = "-" if man < 0 else ""
    man = abs(man)
    bc = man.bit_length()
    # to_digits_exp(s, dps + 3), which rounds toward zero
    bitprec = int((dps + 3) * math.log(10, 2)) + 10
    if abs(exp + bc) > 3500:
        raise _TooLargeError
    fixprec = max(bitprec - exp - bc, 0)
    fixdps = int(fixprec / math.log(10, 2) + 0.5)
    offset = exp + fixprec
    fixed = man << offset if offset >= 0 else man >> -offset
    digits = str(fixed * 10**fixdps >> fixprec)
    exponent = len(digits) - fixdps - 1
    if not dps:
        if digits[0] in "56789":
            exponent += 1
        digits = ".0"
    else:
        if len(digits) > dps and digits[dps] in "56789":
            digits = digits[:dps]
            i = dps - 1
            while i >= 0 and digits[i] == "9":
                i -= 1
            if i >= 0:
                digits = (
                    digits[:i] + str(int(digits[i]) + 1) + "0" * (dps - i - 1)
                )
            else:
                digits = "1" + "0" * (dps - 1)
                exponent += 1
        else:
            digits = digits[:dps]
        if min_fixed < exponent < max_fixed:
            if exponent < 0:
                digits = "0" * int(-exponent) + digits
                split = 1
            else:
                split = exponent + 1
                if split > dps:
                    digits += "0" * (split - dps)
            exponent = 0
        else:
            split = 1
        digits = digits[:split] + "." + digits[split:]
        if strip_zeros:
            digits = digits.rstrip("0")
            if digits[-1] == ".":
                digits += "0"
    if exponent == 0 and dps:
        return sign + digits
    if exponent >= 0:
        return sign + digits + "e+" + str(exponent)
    return sign + digits + "e" + str(exponent)


# -- the type ---------------------------------------------------------------


def make(man: int, exp: int, prec: int) -> Real:
    """Return the real ``man * 2^exp`` (exact) with ``prec`` bits."""
    value = Real.__new__(Real)
    value._man, value._exp = _strip(man, exp)
    value._prec = int(prec)
    return value


def _result(man, exp, prec):
    """Return an arithmetic result: an exact 0 is the integer 0, as SymPy's."""
    return make(man, exp, prec) if man else 0


def from_fraction(value: Fraction, prec: int) -> Real:
    """Return ``value`` rounded to ``prec`` bits, as SymPy's ``Float``."""
    man, exp = _round_fraction(Fraction(value), prec)
    return make(man, exp, prec)


def _operand(other, prec):
    """Return ``(man, exp, prec)`` of an operand, as SymPy rounds it."""
    if isinstance(other, Real):
        return other._man, other._exp, max(prec, other._prec)
    if isinstance(other, bool):
        return None
    if isinstance(other, (int, Fraction)):
        return (*_round_fraction(Fraction(other), prec), prec)
    if isinstance(other, float):
        if not math.isfinite(other):
            return None
        return (*_round_fraction(Fraction(other), 53), max(prec, 53))
    return None


def _sympy_operand(other):
    """Whether ``other`` makes the operation SymPy's (a SymPy object)."""
    if _lazy.sympy_loaded():
        return isinstance(other, _lazy.sympy().Basic) or hasattr(
            other, "_sympy_"
        )
    return False


def _binary(name, operation, reverse=False):
    """Build an arithmetic operator, rounded as SymPy's ``Float``."""

    def method(self, other):
        o = _operand(other, self._prec)
        if o is None:
            if _sympy_operand(other) or isinstance(other, float):
                sympy = _lazy.sympy()
                a, b = self._sympy_(), sympy.sympify(other)
                return operation(b, a) if reverse else operation(a, b)
            return NotImplemented
        man, exp, prec = o
        a, b = _value(self._man, self._exp), _value(man, exp)
        if reverse:
            a, b = b, a
        if name.endswith("truediv__") and not b:
            sympy = _lazy.sympy()  # SymPy's zoo or nan
            x, y = self._sympy_(), sympy.sympify(other)
            return operation(y, x) if reverse else operation(x, y)
        if name == "__rtruediv__":
            # q/r is q*(1/r) in SymPy: two roundings
            inverse = _value(*_round_fraction(1 / b, prec))
            return _result(*_round_fraction(a * inverse, prec), prec)
        return _result(*_round_fraction(operation(a, b), prec), prec)

    method.__name__ = name
    method.__doc__ = f"``{name}``, rounded as SymPy's ``Float``."
    return method


class Real:
    """A real number with a precision in bits (see the module docstring)."""

    __slots__ = ("_exp", "_man", "_prec")
    _man: int
    _exp: int
    _prec: int

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Refuse direct creation: values come from PARI."""
        raise TypeError("Real values come from PARI: pari.zeta(2)")

    # -- arithmetic ---------------------------------------------------

    __add__ = _binary("__add__", lambda a, b: a + b)
    __radd__ = _binary("__radd__", lambda a, b: a + b, reverse=True)
    __sub__ = _binary("__sub__", lambda a, b: a - b)
    __rsub__ = _binary("__rsub__", lambda a, b: a - b, reverse=True)
    __mul__ = _binary("__mul__", lambda a, b: a * b)
    __rmul__ = _binary("__rmul__", lambda a, b: a * b, reverse=True)
    __truediv__ = _binary("__truediv__", lambda a, b: a / b)
    __rtruediv__ = _binary("__rtruediv__", lambda a, b: a / b, reverse=True)

    def __neg__(self) -> Real:
        """Return ``-self`` (a zero stays itself, as SymPy's)."""
        return make(-self._man, self._exp, self._prec) if self else self

    def __pos__(self) -> Real:
        """Return ``self``."""
        return self

    def __abs__(self) -> Real:
        """Return ``|self|``."""
        return _result(abs(self._man), self._exp, self._prec)

    def __pow__(self, exponent: Any) -> Any:
        """Integer powers as SymPy's ``Float``; others in SymPy."""
        if isinstance(exponent, int) and not isinstance(exponent, bool):
            if exponent == 0:
                return 1
            if not self._man and exponent > 0:
                return self
            if self._man:
                man, exp = _pow_int(
                    self._man, self._exp, int(exponent), self._prec
                )
                return _result(man, exp, self._prec)
        return self._sympy_() ** _lazy.sympy().sympify(exponent)

    def __rpow__(self, base: Any) -> Any:
        """Return ``base^self`` (SymPy)."""
        return _lazy.sympy().sympify(base) ** self._sympy_()

    # -- comparison and conversion --------------------------------------

    def _fraction(self) -> Fraction:
        return _value(self._man, self._exp)

    def __eq__(self, other: object) -> bool:
        """SymPy's ``==``: a real with the same value and precision."""
        if isinstance(other, float):
            if not math.isfinite(other):
                return False
            other = from_fraction(Fraction(other), 53)
        if isinstance(other, Real):
            return (self._man, self._exp, self._prec) == (
                other._man,
                other._exp,
                other._prec,
            )
        if _sympy_operand(other):
            return bool(self._sympy_() == other)
        return False

    def __hash__(self) -> int:
        """Hash as SymPy's ``Float``: the hash of ``float(self)``."""
        value = float(self)
        if math.isinf(value):
            return hash(self._sympy_())
        return hash(value)

    def _compare(self, other, op):
        if isinstance(other, Real):
            return op(self._fraction(), other._fraction())
        if isinstance(other, (int, Fraction)) and not isinstance(other, bool):
            return op(self._fraction(), Fraction(other))
        if isinstance(other, float) and math.isfinite(other):
            return op(self._fraction(), Fraction(other))
        if _sympy_operand(other):
            return op(self._sympy_(), other)
        return NotImplemented

    def __lt__(self, other: Any) -> Any:
        """Compare exactly, as SymPy's ``Float``."""
        return self._compare(other, lambda a, b: a < b)

    def __le__(self, other: Any) -> Any:
        """Compare exactly, as SymPy's ``Float``."""
        return self._compare(other, lambda a, b: a <= b)

    def __gt__(self, other: Any) -> Any:
        """Compare exactly, as SymPy's ``Float``."""
        return self._compare(other, lambda a, b: a > b)

    def __ge__(self, other: Any) -> Any:
        """Compare exactly, as SymPy's ``Float``."""
        return self._compare(other, lambda a, b: a >= b)

    def __bool__(self) -> bool:
        """Return whether ``self`` is not zero."""
        return bool(self._man)

    def __float__(self) -> float:
        """Return the nearest float, as SymPy's."""
        return float(self._fraction())

    def __int__(self) -> int:
        """Return the integer part, rounded toward zero."""
        return int(self._fraction())

    __trunc__ = __int__

    def __format__(self, format_spec: str) -> str:
        """Format as SymPy's ``Float``: the decimal ``str``."""
        return format(decimal.Decimal(str(self)), format_spec)

    # -- the SymPy form -------------------------------------------------

    def _sympy_(self) -> Any:
        """Return the SymPy ``Float`` with the same value and precision."""
        sympy = _lazy.sympy()
        f = self._fraction()
        return sympy.Float(
            sympy.Rational(f.numerator, f.denominator), precision=self._prec
        )

    def __getattr__(self, name: str) -> Any:
        """Fall back to the SymPy ``Float`` for its other methods."""
        if name.startswith("_"):
            raise AttributeError(name)
        _warn_slow(name)
        return getattr(self._sympy_(), name)

    def __round__(self, *args: Any) -> Any:
        """Round as SymPy's ``Float`` (SymPy form)."""
        _warn_slow("__round__")
        return round(self._sympy_(), *args)

    def __mod__(self, other: Any) -> Any:
        """Return ``self % other`` (SymPy form)."""
        _warn_slow("__mod__")
        return self._sympy_() % other

    # -- output ---------------------------------------------------------

    def _dps(self):
        return 0 if self._prec < 5 else prec_to_dps(self._prec)

    def __repr__(self) -> str:
        """Return all the digits of the precision, as SymPy prints it."""
        try:
            out = _to_str(self._man, self._exp, self._dps(), False)
        except _TooLargeError:
            from er2.printing import er2_str

            return er2_str(self._sympy_())
        if out.startswith("-.0"):
            out = "-0." + out[3:]
        elif out.startswith(".0"):
            out = "0." + out[2:]
        return out

    __str__ = __repr__

    def _latex(self, printer: Any) -> str:
        """Return the LaTeX SymPy writes (its printer protocol)."""
        if getattr(printer, "options", None) == {}:
            try:
                dps = prec_to_dps(self._prec)
                out = _to_str(self._man, self._exp, dps, True)
            except _TooLargeError:
                pass
            else:
                if "e" in out:
                    mant, exp = out.split("e")
                    return rf"{mant} \cdot 10^{{{exp.removeprefix('+')}}}"
                return out
        return printer._print(self._sympy_())

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto."""
        return latex(self, display=False)._repr_latex_()

    # -- copying and pickling -------------------------------------------

    def __copy__(self) -> Real:
        """Return ``self``: values are immutable."""
        return self

    def __deepcopy__(self, memo: Any) -> Real:
        """Return ``self``: values are immutable."""
        return self

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle as plain integers."""
        return (make, (self._man, self._exp, self._prec))
