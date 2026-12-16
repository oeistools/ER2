# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Rational functions printed from PARI as SymPy prints them (D32)."""

import random
from fractions import Fraction

import pytest
import sympy

from er2.backends import pari_printing
from er2.backends.pari_backend import PARI
from er2.printing import er2_str

NAMES = ["x", "y", "z", "a", "b", "X", "t"]


def random_polynomial(rng):
    """Return a random expanded SymPy polynomial over Q."""
    symbols = [sympy.Symbol(n) for n in rng.sample(NAMES, rng.randint(1, 3))]
    expr = 0
    for _ in range(rng.randint(1, 5)):
        c = Fraction(rng.randint(-9, 9), rng.choice([1, 1, 1, 2, 3, 5]))
        term = sympy.Rational(c.numerator, c.denominator)
        for s in symbols:
            term *= s ** rng.randint(0, 3)
        expr += term
    return sympy.expand(expr)


def random_fraction(rng):
    """Return random polynomials ``(p, q)``, sometimes with a factor."""
    p, q = random_polynomial(rng), random_polynomial(rng)
    if rng.random() < 0.3:
        common = random_polynomial(rng)
        p, q = p * common, q * common
    return p, q


def gp(expr):
    """Return a SymPy polynomial as a PARI object."""
    return PARI(str(sympy.expand(expr)).replace("**", "^"))


@pytest.mark.parametrize("seed", range(4))
def test_same_text_and_latex_as_sympy(seed):
    # 20000 cases agreed when D32 was written; 4 x 300 here
    rng = random.Random(seed)
    for _ in range(300):
        expr = random_polynomial(rng)
        gen = PARI(str(expr).replace("**", "^"))
        assert pari_printing.text(gen) == er2_str(expr), expr
        assert pari_printing.latex(gen) == sympy.latex(expr), expr


@pytest.mark.parametrize(
    ("gp", "text", "tex"),
    [
        ("1 - x^2", "1 - x^2", "1 - x^{2}"),  # constant first: one symbol
        ("1 - x*y", "-x*y + 1", "- x y + 1"),  # but not with two
        ("-x^2 + x + 1", "-x^2 + x + 1", "- x^{2} + x + 1"),
        ("x^3/3 - 2/5*x", "x^3/3 - 2*x/5", r"\frac{x^{3}}{3} - \frac{2 x}{5}"),
        ("-3", "-3", "-3"),
        ("-2/5", "-2/5", r"- \frac{2}{5}"),
        ("0", "0", "0"),
    ],
)
def test_sympy_rules(gp, text, tex):
    assert pari_printing.text(PARI(gp)) == text
    assert pari_printing.latex(PARI(gp)) == tex


@pytest.mark.parametrize("seed", range(4))
def test_fractions_as_sympy_cancel_prints_them(seed):
    # 15000 cases agreed when phase 2 was written; 4 x 200 here
    rng = random.Random(100 + seed)
    for _ in range(200):
        p, q = random_fraction(rng)
        if p == 0 or q == 0:
            continue
        want = sympy.cancel(p / q)
        if want.as_numer_denom()[1] == 1:
            want = sympy.expand(want)
        gen = gp(p) / gp(q)
        assert pari_printing.text(gen) == er2_str(want), want
        assert pari_printing.latex(gen) == sympy.latex(want), want


@pytest.mark.parametrize(
    ("gp_text", "text", "tex"),
    [
        ("(x^2 + 1)/y", "(x^2 + 1)/y", r"\frac{x^{2} + 1}{y}"),
        ("(2*x + 2)/(4*y)", "(x + 1)/(2*y)", r"\frac{x + 1}{2 y}"),
        ("(x/2 + 1)/(y/3)", "(3*x + 6)/(2*y)", r"\frac{3 x + 6}{2 y}"),
        ("-2/(3*x)", "-2/(3*x)", r"- \frac{2}{3 x}"),
        ("(x^2 + 1)^2/(y - x)", "(-x^4 - 2*x^2 - 1)/(x - y)",
         r"\frac{- x^{4} - 2 x^{2} - 1}{x - y}"),
        ("(1 - x)/(x + 1)", "(1 - x)/(x + 1)", r"\frac{1 - x}{x + 1}"),
        ("1/y^2", "y^(-2)", r"\frac{1}{y^{2}}"),
        # the denominator's sign follows SymPy's ring order: x, y, z
        # before p...w before a...o
        ("1/(a - x)", "-1/(-a + x)", r"- \frac{1}{- a + x}"),
    ],
)  # fmt: skip
def test_fraction_rules(gp_text, text, tex):
    assert pari_printing.text(PARI(gp_text)) == text
    assert pari_printing.latex(PARI(gp_text)) == tex


def test_what_it_leaves_to_sympy():
    assert pari_printing.latex(PARI("alpha^2")) is None  # \alpha
    assert pari_printing.text(PARI("alpha^2")) == "alpha^2"
    assert pari_printing.text(PARI("x + O(x^3)")) is None  # a series
