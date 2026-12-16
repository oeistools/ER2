# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""PARI for ER2 elementary values: trigonometric and exponential (D27, D28).

The dispatcher sends here the calls whose arguments are
``ElementaryFunction`` values (with symbols and exact numbers), so they
run on the PARI object in the ``z = e^(i x/d)``, ``w = e^(x/d)`` form
instead of SymPy's ``trigsimp`` and friends.  A function returns
``NotImplemented`` for a case it leaves to SymPy.  "Same answer" is
equality of value (D27d, D28d), except ``integrate``, whose
antiderivative may differ from SymPy's by a constant (D27f).
"""

from __future__ import annotations

from math import lcm

from er2.backends import pari_backend, pari_rational
from er2.runtime import elementary, rational

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any


def is_elementary(value: Any) -> bool:
    """Whether ``value`` is an ElementaryFunction."""
    return isinstance(value, elementary.ElementaryFunction)


def accepts(value: Any) -> bool:
    """Whether ``value`` may be an argument of the functions here."""
    return (
        is_elementary(value)
        or pari_rational.is_rational(value)
        or pari_rational.is_symbol(value)
    )


def unchanged(f: Any, *args: Any, **kwargs: Any) -> Any:
    """Return ``f``: it is already in its normal form (D27c, D28c).

    For ``expand``, ``cancel`` and ``simplify``; with options, SymPy.
    """
    return NotImplemented if args or kwargs else f


def _gen(f):
    """Return ``(gen, scales)``: the PARI object, copied to the stack."""
    if is_elementary(f):
        return f._pari() + 0, dict(f._scales)
    return pari_rational._pari(f), {}


def _symbols(f):
    """Return the names of the symbols of ``f`` (also inside functions)."""
    names = set()
    for v in pari_backend.PARI.variables(_gen(f)[0]):
        text = str(v)
        if text.startswith(elementary._EXP):
            text = elementary._split(text)[1]
        names.add(text)
    return names


def _name(symbol):
    """Return the name of a symbol (ER2's or SymPy's)."""
    if not pari_rational.is_symbol(symbol):
        raise TypeError(f"{symbol!r} is not a symbol")
    return symbol.name


def _rate(trig, d):
    """Return the rate of ``e^(i x/d)`` or ``e^(x/d)``: ``i/d``, ``1/d``."""
    one = pari_backend.PARI("I") if trig else pari_backend.PARI(1)
    return one / d


def _derivative(g, name, scales):
    """Return ``d g / d name``: ``∂g/∂x + sum ∂g/∂v * rate * v``."""
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    result = PARI.deriv(g, pari_backend.variable(name))
    for trig in (True, False):
        key = elementary._key(trig, name)
        if key in scales:
            v = elementary._var(key)
            result = result + PARI.deriv(g, v) * v * _rate(trig, scales[key])
    return result


def diff(f: Any, *symbols: Any) -> Any:
    """Differentiate: ``diff(f, x)``, ``diff(f, x, 2)``, ``diff(f, x, y)``."""
    order: list[tuple[Any, int]] = []
    for item in symbols:
        if isinstance(item, int) and not isinstance(item, bool):
            if not order:
                raise TypeError("diff(f, n) needs the variable first")
            order[-1] = (order[-1][0], order[-1][1] + item - 1)
        else:
            order.append((_name(item), 1))
    if not order:
        names = _symbols(f)
        if len(names) != 1:
            raise ValueError(
                "the variable is needed: diff(f, x) (f has "
                f"{len(names)} variables)"
            )
        order = [(names.pop(), 1)]
    g, scales = _gen(f)
    for name, times in order:
        for _ in range(times):
            g = _derivative(g, name, scales)
    return elementary._make(g, scales)


def integrate(f: Any, x: Any = None) -> Any:
    """Antiderivative in ``x`` of an exponential polynomial (D27f).

    ``f`` must be ``sum p_k(x) e^(a_k x)`` (``a_k`` complex: the
    ``e^(ix)`` and ``e^x`` of ``x`` together) divided by something that
    does not depend on ``x``: each term integrates in closed form,
    ``∫ p e^(ax) = e^(ax) sum_j (-1)^j p^(j) / a^(j+1)`` and ``∫ p``
    termwise, with no constant added.  The result may differ from
    SymPy's by a constant (D27f, D28d).  Anything else goes to SymPy.
    """
    if x is None:
        names = _symbols(f)
        if len(names) != 1:
            return NotImplemented
        name = names.pop()
    elif pari_rational.is_symbol(x):
        name = x.name
    else:
        return NotImplemented  # (x, a, b): a definite integral
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    g, scales = _gen(f)
    xv = pari_backend.variable(name)
    numerator, denominator = pari_rational.numerator_denominator(g)
    if PARI.poldegree(denominator, xv) > 0:
        return NotImplemented
    keys = [
        elementary._key(t, name)
        for t in (True, False)
        if elementary._key(t, name) in scales
    ]
    variables = [elementary._var(k) for k in keys]
    terms = elementary._terms(denominator, variables)
    if len(terms) != 1:
        return NotImplemented  # a denominator in e^(x): not a polynomial
    ((shift, monomial),) = terms.items()
    result = PARI(0)
    for powers, p in elementary._terms(numerator, variables).items():
        exponents = [k - s for k, s in zip(powers, shift, strict=True)]
        rate = sum(
            (
                e * _rate(elementary._split(k)[0], scales[k])
                for e, k in zip(exponents, keys, strict=True)
            ),
            PARI(0),
        )
        if rate == 0:
            result = result + PARI.intformal(p, xv)
            continue
        term, sign, power = PARI(0), 1, rate
        while p != 0:
            term = term + sign * p / power
            p, sign, power = PARI.deriv(p, xv), -sign, power * rate
        for e, v in zip(exponents, variables, strict=True):
            term = term * v**e
        result = result + term
    return elementary._make(result / monomial, scales)


def series(
    f: Any,
    x: Any = None,
    x0: Any = 0,
    n: Any = 6,
    dir: str = "+",  # noqa: A002 (SymPy's name)
) -> Any:
    """Power series around 0 in one variable, as ``sympy.series`` gives it.

    ``e^(i x/d)`` and ``e^(x/d)`` become PARI's series of the
    exponential, computed with extra precision so that a pole (``cot``)
    loses no terms.  Another point, a direction or several symbols go to
    SymPy.
    """
    names = _symbols(f)
    if (
        x0 != 0
        or dir != "+"
        or not isinstance(n, int)
        or isinstance(n, bool)
        or n < 1
        or len(names) != 1
        or (x is not None and _name(x) not in names)
    ):
        return NotImplemented
    s = _series_gen(f, n, 2 * n + 10)
    if s is None:
        return NotImplemented
    return pari_backend.from_pari(s)


def _series_gen(f, n, precision):
    """Return the real PARI series of ``f`` to ``O(x^n)``, or None."""
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    (name,) = _symbols(f)
    g, scales = _gen(f)
    xv = pari_backend.variable(name)
    for key, d in scales.items():
        trig = elementary._split(key)[0]
        angle = pari_backend._GP_SERIES(_rate(trig, d) * xv, xv, precision)
        g = PARI.subst(g, elementary._var(key), PARI.exp(angle))
    s = pari_backend._GP_SERIES(g, xv, n)
    if PARI.imag(s) != 0:
        return None  # not real: cannot happen for these values
    return PARI.real(s)


def limit(
    f: Any,
    x: Any,
    point: Any,
    dir: str = "+",  # noqa: A002 (SymPy's name)
) -> Any:
    """Return the limit at 0 of an elementary value in one variable (D35b).

    From its series in PARI (``pari_rational.limit_of_series``): what
    SymPy's ``limit`` gives, ``1`` for ``sin(x)/x``.  Another point or
    more variables go to SymPy.
    """
    if not is_elementary(f):
        return pari_rational.limit(f, x, point, dir)
    names = _symbols(f)
    if (
        not pari_rational.is_symbol(x)
        or isinstance(point, bool)
        or not (isinstance(point, int) and point == 0)
        or len(names) != 1
        or _name(x) not in names
        or dir not in ("+", "-", "+-")
    ):
        return NotImplemented
    # n = 1 is the constant term; the extra precision covers a pole
    s = _series_gen(f, 1, 40)
    if s is None:
        return NotImplemented
    return pari_rational.limit_of_series(s, dir)


def subs(f: Any, *args: Any) -> Any:
    """Substitute symbols by 0 or by linear combinations of symbols.

    ``f.subs(x, 2*y)``, ``f.subs({x: x - y})`` (new values without the
    old symbols), ``f.subs(x, 0)``.  A number other than 0 would give
    ``sin(2)``, a constant outside the fragment: SymPy's answer.
    """
    pairs = _substitution_pairs(args)
    if pairs is None:
        return NotImplemented
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    g, scales = _gen(f)
    for name, value in pairs:
        g = PARI.subst(
            g, pari_backend.variable(name), rational._operand(value)
        )
        for trig in (True, False):
            key = elementary._key(trig, name)
            if key not in scales:
                continue
            d = scales.pop(key)
            replacement = PARI(1)
            for other, c in (elementary._linear(value) or {}).items():
                step = c / d  # e^(x/d) -> prod e^(c y/d)
                okey = elementary._key(trig, other)
                new = lcm(scales.get(okey, 1), step.denominator)
                if okey in scales:
                    g = elementary._rescale(g, okey, scales[okey], new)
                scales[okey] = new
                replacement = replacement * elementary._var(okey) ** int(
                    step * new
                )
            g = PARI.subst(g, elementary._var(key), replacement)
    return elementary._make(g, scales)


def _substitution_pairs(args):
    """Return ``[(name, value)]`` for :func:`subs`, or None for SymPy."""
    if len(args) == 2:
        items = [tuple(args)]
    elif len(args) == 1 and isinstance(args[0], dict):
        items = list(args[0].items())
    elif len(args) == 1 and isinstance(args[0], (list, tuple)):
        items = list(args[0])
        if not all(
            isinstance(i, (list, tuple)) and len(i) == 2 for i in items
        ):
            return None
    else:
        return None
    pairs, old = [], set()
    for var, value in items:
        if not isinstance(var, rational.Symbol):
            return None
        if value == 0 and not isinstance(value, bool):
            value = 0
        elif elementary._linear(value) is None:
            return None
        pairs.append((var.name, value))
        old.add(var.name)
    for _, value in pairs:
        if value != 0 and old & set(elementary._linear(value)):
            return None
    return pairs
