# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""RationalFunction: the rational fragment computed by PARI (D25, D26).

Step 1: the type, its arithmetic, printing, LaTeX, pickling and the
``er2.config.rational_core`` switch.  Values are compared with what SymPy
gives for the same expression, as the "same answer" rule asks.
"""

import copy
import pickle
import random
from fractions import Fraction

import pytest
import sympy

from er2 import config, prelude
from er2.config import ER2PerformanceWarning
from er2.preparser import compile_er2, preparse
from er2.printing import er2_str, latex
from er2.runtime.numbers import Rational
from er2.runtime.rational import RationalFunction, Symbol, symbol

x, y = symbol("x"), symbol("y")
X, Y = sympy.symbols("x y")


def run(source, switch=True, monkeypatch=None):
    """Run ER2 source with the switch set; return its namespace."""
    monkeypatch.setattr(config, "rational_core", switch)
    ns = prelude.namespace()
    exec(compile_er2(preparse(source), "<test>"), ns)
    return ns


def test_symbols_are_rational_functions():
    assert isinstance(x, Symbol) and isinstance(x, RationalFunction)
    assert x.name == "x" and str(x) == "x"
    with pytest.raises(TypeError):
        RationalFunction()


def test_canonical_form():
    assert str((x + 1) ** 2) == "x^2 + 2*x + 1"
    assert str(1 / (x - 1) - 1 / (x + 1)) == "2/(x^2 - 1)"
    assert (x**2 - 1) / (x - 1) == x + 1


def test_numbers_come_back_as_er2_numbers():
    assert (x - x) == 0 and type(x - x) is int
    assert (2 * x) / (4 * x) == Rational(1, 2)
    assert type((2 * x) / (4 * x)) is Rational


def test_mixed_with_exact_numbers():
    assert 3 + x == x + 3 and 3 - x == -(x - 3)
    assert Fraction(1, 2) * x == x / 2
    assert str(x / Fraction(2, 3)) == "3*x/2"


def test_division_by_zero():
    with pytest.raises(ZeroDivisionError):
        x / 0
    with pytest.raises(ZeroDivisionError):
        (x + 1) / (x - x + 0 * y)


def test_leaving_the_fragment_gives_sympy():
    for value in (x + sympy.sin(X), x + 1.5, x ** Fraction(1, 2), 2**x):
        assert isinstance(value, sympy.Basic)
    assert sympy.sin(x) == sympy.sin(X)  # through _sympy_()


@pytest.mark.parametrize("seed", range(20))
def test_same_answer_as_sympy(seed):
    """Random rational functions: PARI's value equals SymPy's."""
    rnd = random.Random(seed)

    def term(a, b):
        return (
            rnd.randint(-5, 5)
            * a ** rnd.randint(0, 3)
            * b ** rnd.randint(0, 2)
        )

    num = sum(term(x, y) for _ in range(3)) + 1
    den = sum(term(x, y) for _ in range(2)) + x + 2
    value = num / den
    expected = sympy.cancel(num._sympy_() / den._sympy_())
    assert sympy.simplify(value._sympy_() - expected) == 0


def test_equality_and_hash_with_sympy():
    f = (x + 1) ** 2
    assert f == X**2 + 2 * X + 1
    assert hash(f) == hash(X**2 + 2 * X + 1)
    assert {f: 1}[X**2 + 2 * X + 1] == 1


def test_printing_and_latex():
    f = (x**2 + 1) / y
    assert str(f) == "(x^2 + 1)/y"
    assert latex(f) == r"\frac{x^{2} + 1}{y}"
    assert f._repr_latex_() == r"$$\frac{x^{2} + 1}{y}$$"


def test_display_math_switch(monkeypatch):
    f = (x**2 + 1) / y
    monkeypatch.setattr(config, "display_math", False)
    assert f._repr_latex_() == r"$\frac{x^{2} + 1}{y}$"
    assert latex(f, display=True)._repr_latex_().startswith("$$")


def test_pickle_and_copy():
    f = 1 / (x - 1) - y
    assert pickle.loads(pickle.dumps(f)) == f
    assert pickle.loads(pickle.dumps(x)) == x
    assert copy.copy(f) is f and copy.deepcopy(f) is f


def test_sympy_methods_fall_back_with_a_warning():
    f = (x + 1) ** 2
    with pytest.warns(ER2PerformanceWarning):
        assert f.coeff(X, 1) == 2


def test_survives_set_stack():
    from er2.backends import pari_backend

    f = (x + y) ** 5
    pari_backend.set_stack(10**8)
    assert f == sympy.expand((X + Y) ** 5) and str(f * 2 / 2) == str(f)


def test_switch_off_keeps_sympy(monkeypatch):
    ns = run("sym a\nf = (a + 1)^2\n", switch=False, monkeypatch=monkeypatch)
    assert isinstance(ns["f"], sympy.Basic)
    assert er2_str(ns["f"]) == "(a + 1)^2"


def test_switch_on(monkeypatch):
    ns = run(
        "sym a, b\nf = (a + 1)^2 / b\ng = diff(f, a)\nh = _x + 1\n",
        monkeypatch=monkeypatch,
    )
    assert isinstance(ns["f"], RationalFunction)
    assert str(ns["f"]) == "(a^2 + 2*a + 1)/b"
    assert ns["g"] == (2 * sympy.Symbol("a") + 2) / sympy.Symbol("b")
    assert isinstance(ns["h"], RationalFunction)


def test_made_inside_a_pari_callback(monkeypatch):
    """A value made in a callback PARI runs can be kept and used later."""
    ns = run(
        "sym a\nkept = []\n"
        "def f(n):\n"
        "    kept.append((a + n)^2)\n"
        "    return n^2\n"
        "s = pari.sum(f, 1, 3)\n"
        "pari.set_stack(10^8)\n"
        "last = kept[-1] * a\n",
        monkeypatch=monkeypatch,
    )
    assert ns["s"] == 14
    assert str(ns["last"]) == "a^3 + 6*a^2 + 9*a"
