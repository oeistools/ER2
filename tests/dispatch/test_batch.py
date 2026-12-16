# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Arithmetic functions over a ``range``, in one GP call (D37a).

``f(range(a, b, s))`` is ``[f(n) for n in range(a, b, s)]``: the same
values and types, computed by PARI at once.
"""

import random

import pytest

from er2 import dispatch
from er2.backends import pari_backend

F = dispatch.FUNCTIONS


def _integer_functions():
    """Return the prelude's PARI functions that take one integer."""
    pari_backend.start()
    names = []
    for name in sorted(pari_backend.PRELUDE):
        if name in ("factor", "primes"):  # not number -> number
            continue
        try:
            F[name](12)
        except Exception:
            continue
        names.append(name)
    return names


@pytest.mark.parametrize("name", _integer_functions())
def test_a_range_gives_the_loop(name):
    rng = random.Random(name)
    for _ in range(3):
        start, step = rng.randint(1, 50), rng.choice([1, 1, 2, 3, -1])
        stop = start + step * rng.randint(0, 40)
        numbers = range(start, stop, step)
        if any(n < 1 for n in numbers):
            continue
        assert F[name](numbers) == [F[name](n) for n in numbers]


def test_extra_arguments_and_empty_ranges():
    assert F["sigma"](range(1, 7), 2) == [
        F["sigma"](n, 2) for n in range(1, 7)
    ]
    assert F["kronecker"](range(1, 9), 5) == [
        F["kronecker"](n, 5) for n in range(1, 9)
    ]
    assert F["phi"](range(5, 5)) == []
    assert F["isprime"](range(1, 12)) == [
        False, True, True, False, True, False, True, False, False, False, True
    ]  # fmt: skip
