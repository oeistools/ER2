# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""ElementaryFunction values printed without SymPy, as SymPy (D32)."""

import random
from fractions import Fraction

import pytest
import sympy

from er2 import config, prelude
from er2.backends import sympy_like
from er2.printing import er2_str
from er2.runtime import elementary
from er2.runtime.rational import symbol

pytestmark = pytest.mark.skipif(
    not (config.rational_core and config.elementary_core),
    reason="ElementaryFunction needs the symbolic core (D26-D28)",
)
NAMES = ["x", "y", "a", "t"]


def functions():
    ns = prelude.namespace(compile("sin(1)", "<test>", "eval"))
    return [ns[n] for n in ("sin", "cos", "exp", "sinh", "cosh", "tan")]


def random_value(rng, funcs):
    """Return a random ElementaryFunction: terms c * x^k * f(linear)."""
    syms = [symbol(n) for n in rng.sample(NAMES, rng.randint(1, 2))]

    def linear():
        out = 0
        for s in rng.sample(syms, rng.randint(1, len(syms))):
            out = out + Fraction(rng.randint(-3, 3), rng.choice([1, 2])) * s
        return out if out != 0 else syms[0]

    total = 0
    for _ in range(rng.randint(1, 3)):
        term = Fraction(rng.randint(-5, 5), rng.choice([1, 2, 3]))
        if rng.random() < 0.4:
            term = term * rng.choice(syms) ** rng.randint(1, 2)
        for _ in range(rng.randint(1, 2)):
            term = term * rng.choice(funcs)(linear())
        total = total + term
    if rng.random() < 0.15:
        total = total / (1 + rng.choice(funcs[:2])(syms[0]))
    return total


@pytest.mark.parametrize("seed", range(3))
def test_same_text_and_latex_as_sympy(seed):
    # 1800 values agreed when phase 3 was written; 3 x 60 here
    rng, funcs = random.Random(seed), functions()
    for _ in range(60):
        value = random_value(rng, funcs)
        if not isinstance(value, elementary.ElementaryFunction):
            continue
        nodes = elementary.printed_form(value._gen, value._scales)
        want = value._sympy_()
        assert sympy_like.text(nodes) == er2_str(want), want
        assert sympy_like.latex(nodes) == sympy.latex(want), want


@pytest.mark.parametrize(
    ("source", "text", "tex"),
    [
        ("sin(x)^2", "1/2 - cos(2*x)/2",
         r"\frac{1}{2} - \frac{\cos{\left(2 x \right)}}{2}"),
        ("cosh(x)", "exp(x)/2 + exp(-x)/2",
         r"\frac{e^{x}}{2} + \frac{e^{- x}}{2}"),
        ("(x + 1)*exp(-x)*sin(3*x)", "(x + 1)*exp(-x)*sin(3*x)",
         r"\left(x + 1\right) e^{- x} \sin{\left(3 x \right)}"),
        ("tan(x)", "sin(x)/cos(x)",
         r"\frac{\sin{\left(x \right)}}{\cos{\left(x \right)}}"),
        ("sin(y - x)", "-sin(x - y)", r"- \sin{\left(x - y \right)}"),
        ("exp(2*x) - 3*exp(x) + 2", "exp(2*x) - 3*exp(x) + 2",
         r"e^{2 x} - 3 e^{x} + 2"),
    ],
)  # fmt: skip
def test_sympy_rules(source, text, tex):
    ns = prelude.namespace(compile(source, "<test>", "eval"))
    ns["x"], ns["y"] = symbol("x"), symbol("y")
    value = eval(source.replace("^", "**"), ns)
    assert repr(value) == text
    assert value._latex(type("P", (), {"options": {}})()) == tex
