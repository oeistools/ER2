"""PARI for ER2 trigonometric values (D27, step 2).

The dispatcher sends here the calls whose arguments are ``TrigFunction``
values (with symbols and exact numbers), so they run on the PARI object
in the ``z = e^(i x/d)`` form instead of SymPy's ``trigsimp`` and
friends.  A function returns ``NotImplemented`` for a case it leaves to
SymPy.  "Same answer" is equality of value (D27d), except ``integrate``,
whose antiderivative may differ from SymPy's by a constant (D27f).
"""

from __future__ import annotations

from fractions import Fraction

from er2.backends import pari_backend, pari_rational
from er2.runtime import rational, trig

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any


def is_trig(value: Any) -> bool:
    """Whether ``value`` is a TrigFunction."""
    return isinstance(value, trig.TrigFunction)


def accepts(value: Any) -> bool:
    """Whether ``value`` may be an argument of the functions here."""
    return (
        is_trig(value)
        or pari_rational.is_rational(value)
        or pari_rational.is_symbol(value)
    )


def unchanged(f: Any, *args: Any, **kwargs: Any) -> Any:
    """Return ``f``: it is already in its normal form (D27c).

    For ``expand``, ``cancel`` and ``simplify``; with options, SymPy.
    """
    return NotImplemented if args or kwargs else f


def _gen(f):
    """Return ``(gen, scales)``: the PARI object, copied to the stack."""
    if is_trig(f):
        return f._pari() + 0, dict(f._scales)
    return pari_rational._pari(f), {}


def _symbols(f):
    """Return the names of the symbols of ``f`` (also inside sin, cos)."""
    names = set(trig._z_names(_gen(f)[0]))
    for v in pari_backend.PARI.variables(_gen(f)[0]):
        if not str(v).startswith(trig._PREFIX):
            names.add(str(v))
    return names


def _name(symbol):
    """Return the name of a symbol (ER2's or SymPy's)."""
    if not pari_rational.is_symbol(symbol):
        raise TypeError(f"{symbol!r} is not a symbol")
    return symbol.name


def _derivative(g, name, scales):
    """Return ``d g / d name``: ``∂g/∂x + ∂g/∂z * (i/d) z``."""
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    result = PARI.deriv(g, pari_backend.variable(name))
    if name in scales:
        z = trig._z(name)
        result = result + PARI.deriv(g, z) * z * PARI("I") / scales[name]
    return result


def diff(f: Any, *symbols: Any) -> Any:
    """Differentiate: ``diff(f, x)``, ``diff(f, x, 2)``, ``diff(f, x, y)``."""
    order = []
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
    return trig._make(g, scales)


def integrate(f: Any, x: Any = None) -> Any:
    """Antiderivative in ``x`` of a trigonometric polynomial (D27f).

    ``f`` must be ``sum p_k(x) e^(i a_k x)`` divided by something that
    does not depend on ``x``: each term integrates in closed form,
    ``∫ p e^(iax) = e^(iax) sum_j (-1)^j p^(j) / (ia)^(j+1)`` and ``∫ p``
    termwise, with no constant added.  The result may differ from
    SymPy's by a constant (D27f).  Anything else goes to SymPy.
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
    if name not in scales:
        return trig._make(PARI.intformal(numerator, xv) / denominator, scales)
    z, d = trig._z(name), scales[name]
    terms = trig._terms(denominator, [z])
    if len(terms) != 1:
        return NotImplemented  # a denominator in e^(ix): not a polynomial
    ((shift,),) = terms.keys()
    denominator = denominator / z**shift
    i = PARI("I")
    result = PARI(0)
    for k in range(int(PARI.poldegree(numerator, z)) + 1):
        p = PARI.polcoef(numerator, k, z)
        if p == 0:
            continue
        a = Fraction(k - shift, d)
        if a == 0:
            result = result + PARI.intformal(p, xv)
            continue
        ia = i * PARI(a.numerator) / a.denominator
        term, sign, power = PARI(0), 1, ia
        while p != 0:
            term = term + sign * p / power
            p, sign, power = PARI.deriv(p, xv), -sign, power * ia
        result = result + term * z ** (k - shift)
    return trig._make(result / denominator, scales)


def series(
    f: Any,
    x: Any = None,
    x0: Any = 0,
    n: Any = 6,
    dir: str = "+",  # noqa: A002 (SymPy's name)
) -> Any:
    """Power series around 0 in one variable, as ``sympy.series`` gives it.

    ``e^(i x/d)`` becomes PARI's series of the exponential, computed with
    extra precision so that a pole (``cot``) loses no terms.  Another
    point, a direction or several symbols go to SymPy.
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
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    (name,) = names
    g, scales = _gen(f)
    xv = pari_backend.variable(name)
    precision = 2 * n + 10
    if name in scales:
        angle = pari_backend._GP_SERIES(
            PARI("I") * xv / scales[name], xv, precision
        )
        g = PARI.subst(g, trig._z(name), PARI.exp(angle))
    s = pari_backend._GP_SERIES(g, xv, n)
    if PARI.imag(s) != 0:
        return NotImplemented  # not real: cannot happen for these values
    return pari_backend.from_pari(PARI.real(s))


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
        if name not in scales:
            continue
        d = scales.pop(name)
        replacement = PARI(1)
        for other, c in (trig._linear(value) or {}).items():
            step = c / d  # e^(i x/d) -> prod e^(i c y/d)
            new = _lcm(scales.get(other, 1), step.denominator)
            if other in scales and scales[other] != new:
                zo = trig._z(other)
                g = PARI.subst(g, zo, zo ** (new // scales[other]))
            scales[other] = new
            replacement = replacement * trig._z(other) ** int(step * new)
        g = PARI.subst(g, trig._z(name), replacement)
    return trig._make(g, scales)


def _lcm(a, b):
    """Return the lcm of two positive integers."""
    from math import lcm

    return lcm(a, b)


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
        elif trig._linear(value) is None:
            return None
        pairs.append((var.name, value))
        old.add(var.name)
    for _, value in pairs:
        if value != 0 and old & set(trig._linear(value)):
            return None
    return pairs
