# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``solve`` of a linear system of equations, on PARI: SymPy's answer.

``solve([x + y - 3, x - y - 1], [x, y])`` is ``{x: 2, y: 1}`` without
SymPy; a system with no unique solution, or not linear, keeps going to
SymPy, which gives ``[]`` or a family.
"""

import random
from fractions import Fraction

import pytest
import sympy

from er2 import dispatch, printing
from er2.backends import pari_rational
from er2.runtime.rational import symbol

x, y, z, w, a = (symbol(n) for n in "xyzwa")
UNKNOWNS = [x, y, z, w]


@pytest.fixture(autouse=True)
def _er2_printing():
    printing.install()


def _sympy(value):
    return sympy.sympify(value)


def _same_as_sympy(equations, unknowns=None):
    ours = (
        dispatch.solve(equations, unknowns)
        if unknowns
        else (dispatch.solve(equations))
    )
    args = [[_sympy(e) for e in equations]]
    if unknowns:
        args.append([_sympy(u) for u in unknowns])
    theirs = sympy.solve(*args)
    assert ours == theirs, (equations, ours, theirs)
    if isinstance(theirs, dict):
        assert str(ours) == str(sympy.sympify(theirs)) or str(ours) == str(
            theirs
        ), (ours, theirs)
    return ours


def _random_system(rng, n, symbolic=False):
    unknowns = UNKNOWNS[:n]
    equations = []
    for _ in range(n):
        e = Fraction(rng.randint(-9, 9), rng.randint(1, 3))
        for u in unknowns:
            c = Fraction(rng.randint(-5, 5), rng.randint(1, 3))
            if symbolic and rng.random() < 0.3:
                c = c + a
            e = e + c * u
        equations.append(e)
    return equations, unknowns


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_random_systems_match_sympy(n):
    rng = random.Random(n)
    for _ in range(25):
        equations, unknowns = _random_system(rng, n)
        _same_as_sympy(equations, unknowns)


def test_symbolic_coefficients_match_sympy():
    rng = random.Random(7)
    for n in (2, 3):
        for _ in range(8):
            equations, unknowns = _random_system(rng, n, symbolic=True)
            _same_as_sympy(equations, unknowns)


def test_the_unique_solution_is_computed_on_pari():
    system = ([x + y - 3, x - y - 1], [x, y])
    assert pari_rational.solve(*system) == {x: 2, y: 1}
    assert dispatch.solve(*system) == {x: 2, y: 1}
    assert dispatch.solve([x + y - 3, x - y - 1], (x, y)) == {x: 2, y: 1}
    assert dispatch.solve([x + y - 3, x - y - 1]) == {x: 2, y: 1}
    assert str(dispatch.solve(*system)) == "{x: 2, y: 1}"
    assert str(dispatch.solve([x + y - 3, x - y - 1], [y, x])) == (
        "{x: 2, y: 1}"  # SymPy's order: by name
    )


@pytest.mark.parametrize(
    "equations, unknowns",
    [
        ([x + y - 3, x + y - 1], [x, y]),  # no solution: SymPy's []
        ([x + y - 3, 2 * x + 2 * y - 6], [x, y]),  # a family
        ([x * y - 1, x - y], [x, y]),  # not linear
        ([1 / x - 1, y - 2], [x, y]),  # an unknown in a denominator
        ([x + y + z - 1, x - y], [x, y, z]),  # not square
    ],
)
def test_other_systems_go_to_sympy(equations, unknowns):
    assert pari_rational.solve(equations, unknowns) is NotImplemented
    _same_as_sympy(equations, unknowns)
