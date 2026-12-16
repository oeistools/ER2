# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``nroots`` of an ER2 polynomial: PARI's roots, real ones as ``Real``.

The same roots, text and values as SymPy's ``nroots`` on the same
polynomial, on random input (D34).
"""

import random

import pytest
import sympy

from er2 import dispatch
from er2.runtime.rational import symbol
from er2.runtime.real import Real

x = symbol("x")
X = sympy.Symbol("x")
nroots = dispatch.FUNCTIONS["nroots"]


def _random_polynomial(rng):
    if rng.random() < 0.5:  # real roots only, all distinct
        f = 1
        for r in rng.sample(range(-6, 7), rng.randint(1, 5)):
            f = f * (x - r)
        return f * rng.randint(1, 3) + (
            rng.randint(0, 2) if rng.random() < 0.3 else 0
        )
    f = 0
    for k in range(rng.randint(1, 6) + 1):
        f = f + rng.randint(-9, 9) * x**k
    return f + x**7


@pytest.mark.parametrize("seed", range(40))
def test_roots_match_sympy(seed):
    rng = random.Random(seed)
    f = _random_polynomial(rng)
    n = rng.choice([5, 15, 30])
    ours = nroots(f, n=n)
    theirs = sympy.nroots(f._sympy_(), n=n)
    assert len(ours) == len(theirs)
    assert str(ours) == str(theirs)
    for a, b in zip(ours, theirs, strict=True):
        assert a == b
        if isinstance(a, Real):
            assert b.is_Float and not b.is_zero


def test_real_roots_are_er2_values():
    roots = nroots(x**3 - x)
    assert [type(r) for r in roots] == [Real, int, Real]
    assert str(roots) == "[-1.00000000000000, 0, 1.00000000000000]"


def test_options_go_to_sympy():
    assert nroots(x**2 - 2, maxsteps=100) == sympy.nroots(
        X**2 - 2, maxsteps=100
    )


def test_a_repeated_root_is_exact():
    """PARI finds a double root exactly; SymPy's nroots does not.

    sympy.nroots((x + 3)^2 (x - 1)) gives -3.00000000000002 and
    -2.99999999999998 (and does not converge at 30 digits): ER2 gives
    the correctly rounded value, as the PARI route always did.
    """
    roots = nroots((x + 3) ** 2 * (x - 1))
    assert str(roots) == (
        "[-3.00000000000000, -3.00000000000000, 1.00000000000000]"
    )
