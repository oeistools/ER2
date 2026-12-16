# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``limit`` of ER2 rational functions and elementary values (D35b).

PARI's limit (from the Laurent expansion at the point) gives SymPy's
answer on random rational functions over Q, at rational points (with a
removable singularity or a pole) and at ``oo``/``-oo``, in every
direction; and on elementary values at 0.
"""

import random

import pytest
import sympy

from er2 import dispatch
from er2.runtime import elementary as e
from er2.runtime.numbers import Rational
from er2.runtime.rational import symbol

x = symbol("x")
X = sympy.Symbol("x")
limit = dispatch.FUNCTIONS["limit"]


def _polynomial(rng, degree):
    f = 0
    for k in range(degree + 1):
        f = f + rng.randint(-5, 5) * x**k
    return f


@pytest.mark.parametrize("seed", range(60))
def test_rational_limits_match_sympy(seed):
    rng = random.Random(seed)
    a = Rational(rng.randint(-4, 4), rng.randint(1, 3))
    # a zero of the denominator at a, and sometimes of the numerator too
    num = _polynomial(rng, rng.randint(0, 3)) * (x - a) ** rng.randint(0, 2)
    den = _polynomial(rng, rng.randint(0, 2)) * (x - a) ** rng.randint(0, 2)
    if den == 0 or num == 0:
        return
    f = num / den
    point = rng.choice([a, a, sympy.oo, -sympy.oo])
    direction = rng.choice(["+", "-", "+-"])
    try:
        expected = sympy.limit(sympy.sympify(f), X, point, dir=direction)
    except ValueError:  # SymPy: the two one-sided limits differ
        with pytest.raises(ValueError):
            limit(f, x, point, dir=direction)
        return
    assert limit(f, x, point, dir=direction) == expected


@pytest.mark.parametrize(
    "f",
    [
        e.sin(x) / x,
        (1 - e.cos(x)) / x**2,
        (e.sin(x) - x) / x**3,
        e.exp(x) / x,
        (e.exp(2 * x) - 1) / x,
        e.tan(x) / x,
        e.cos(x),
    ],
)
@pytest.mark.parametrize("direction", ["+", "-"])
def test_elementary_limits_at_zero_match_sympy(f, direction):
    expected = sympy.limit(f._sympy_(), X, 0, dir=direction)
    assert limit(f, x, 0, dir=direction) == expected
