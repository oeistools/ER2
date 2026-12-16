# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""ElementaryFunction: sin, cos, exp... of linear arguments in PARI.

D27 step 1: the type, its arithmetic, the zero test, the linearized
printed form (D27c), LaTeX, pickling and the ``er2.config.elementary_core``
switch.  "Same answer" is equality of value with SymPy (D27d): random
expressions are compared with the same expression built in SymPy, at
random points with 30 digits.
"""

import copy
import pickle
import random
from fractions import Fraction

import pytest
import sympy

from er2 import config, prelude
from er2.preparser import compile_er2, preparse
from er2.printing import latex
from er2.runtime.elementary import (
    ElementaryFunction,
    cos,
    from_sympy,
    sin,
    tan,
)
from er2.runtime.rational import RationalFunction, symbol

x, y = symbol("x"), symbol("y")
X, Y = sympy.symbols("x y")


@pytest.fixture(autouse=True)
def trig_on(monkeypatch):
    """Every test here runs with the switch on, unless it says otherwise.

    D27 needs D26: ``sym t`` must give an ER2 symbol.
    """
    monkeypatch.setattr(config, "rational_core", True)
    monkeypatch.setattr(config, "elementary_core", True)


def same_value(value, expected, points=3):
    """Whether ``value`` equals the SymPy ``expected`` at random points."""
    form = value._sympy_() if hasattr(value, "_sympy_") else value
    rnd = random.Random(0)
    difference = sympy.sympify(form) - expected
    for _ in range(points):
        at = {X: sympy.Rational(rnd.randint(1, 97), 31)}
        at[Y] = sympy.Rational(rnd.randint(1, 97), 37)
        number = difference.subs(at).evalf(30)
        if abs(number) > 1e-20:
            return False
    return True


def test_values_and_their_printed_form():
    assert isinstance(sin(x), ElementaryFunction)
    assert str(sin(x)) == "sin(x)" and str(cos(x)) == "cos(x)"
    assert str(sin(x) ** 2) == "1/2 - cos(2*x)/2"
    assert str(tan(x)) == "sin(x)/cos(x)"
    assert str(cos(x) * cos(y)) == "cos(x - y)/2 + cos(x + y)/2"
    assert str(sin(x / 2) ** 2) == "1/2 - cos(x)/2"
    assert str(x * sin(x)) == "x*sin(x)"
    assert str(sin(x) ** 5 * cos(x) ** 4) == (
        "3*sin(x)/128 + sin(3*x)/64 - sin(5*x)/64 - sin(7*x)/256"
        " + sin(9*x)/256"
    )


def test_identities_are_decided_when_built():
    assert (
        sin(x) ** 2 + cos(x) ** 2 == 1
        and type(sin(x) ** 2 + cos(x) ** 2) is int
    )
    assert sin(2 * x) - 2 * sin(x) * cos(x) == 0
    assert (sin(x) + cos(x)) ** 8 - (1 + sin(2 * x)) ** 4 == 0
    assert 1 / cos(x) ** 2 - tan(x) ** 2 == 1
    assert sin(3 * x) == 3 * sin(x) - 4 * sin(x) ** 3
    assert tan(x) * cos(x) == sin(x)
    assert sin(x / 2) * 2 * cos(x / 2) == sin(x)  # different denominators
    assert cos(x - y) == cos(x) * cos(y) + sin(x) * sin(y)


def test_rational_results_are_rational_functions():
    value = x * (sin(x) ** 2 + cos(x) ** 2) + y
    assert isinstance(value, RationalFunction) and value == x + y


def _random_value(rnd):
    """Return a random value and the same expression built in SymPy."""
    atoms = [
        (sin(x), sympy.sin(X)),
        (cos(x), sympy.cos(X)),
        (sin(2 * x), sympy.sin(2 * X)),
        (cos(3 * x), sympy.cos(3 * X)),
        (sin(x / 2), sympy.sin(X / 2)),
        (cos(x - y), sympy.cos(X - Y)),
        (tan(y), sympy.tan(Y)),
        (x, X),
        (Fraction(1, 2), sympy.Rational(1, 2)),
        (3, 3),
    ]
    value, expr = atoms[rnd.randrange(len(atoms))]
    for _ in range(rnd.randint(1, 4)):
        a, b = atoms[rnd.randrange(len(atoms))]
        op = rnd.choice("+-*/^")
        if op == "+":
            value, expr = value + a, expr + b
        elif op == "-":
            value, expr = value - a, expr - b
        elif op == "*":
            value, expr = value * a, expr * b
        elif op == "/" and a != 0:
            value, expr = value / (a + 2), expr / (b + 2)
        else:
            k = rnd.randint(2, 3)
            value, expr = value**k, expr**k
    return value, expr


@pytest.mark.parametrize("seed", range(40))
def test_same_value_as_sympy(seed):
    value, expr = _random_value(random.Random(seed))
    assert same_value(value, expr), (value, expr)


@pytest.mark.parametrize("seed", range(20))
def test_round_trip_through_sympy(seed):
    """``from_sympy`` of the printed form gives the same value back."""
    value, _ = _random_value(random.Random(seed))
    if isinstance(value, ElementaryFunction):
        assert from_sympy(value._sympy_()) == value


def test_canonical_form_does_not_depend_on_the_construction():
    pairs = [
        (sin(2 * x), 2 * sin(x) * cos(x)),
        (cos(2 * x), cos(x) ** 2 - sin(x) ** 2),
        (cos(x), 2 * cos(x / 2) ** 2 - 1),
    ]
    for a, b in pairs:
        assert a == b and str(a) == str(b) and hash(a) == hash(b)


def test_mixed_with_numbers_rational_functions_and_sympy():
    assert str(1 + sin(x)) == str(sin(x) + 1) == "sin(x) + 1"
    assert str((x**2 + 1) * cos(x)) == "(x^2 + 1)*cos(x)"
    assert sin(x) * Fraction(2, 3) == Fraction(2, 3) * sin(x)
    assert isinstance(sin(x) + sympy.exp(X), sympy.Basic)
    assert isinstance(sin(x) + 0.5, sympy.Basic)
    assert sin(x) != x and sin(x) != 1


def test_outside_the_fragment_gives_sympy():
    for value in (sin(x**2), sin(x + 1), cos(x * y), sin(2), tan(sympy.pi)):
        assert not isinstance(value, ElementaryFunction)
    assert sin(x**2) == sympy.sin(X**2)


def test_division_by_zero():
    with pytest.raises(ZeroDivisionError):
        sin(x) / 0


def test_display_math_switch(monkeypatch):
    f = sin(x) ** 2
    monkeypatch.setattr(config, "display_math", False)
    assert f._repr_latex_() == f"${latex(f)}$"


def test_latex_pickle_copy():
    f = sin(x) ** 2
    assert latex(f) == r"\frac{1}{2} - \frac{\cos{\left(2 x \right)}}{2}"
    assert f._repr_latex_() == f"$${latex(f)}$$"
    assert pickle.loads(pickle.dumps(f)) == f
    assert copy.copy(f) is f and copy.deepcopy(f) is f


@pytest.mark.filterwarnings("ignore::er2.config.ER2PerformanceWarning")
def test_sympy_functions_accept_the_values():
    """Through ``_sympy_()`` (``diff`` becomes native in step 2)."""
    assert sympy.simplify(sympy.diff(sin(x), X) - sympy.cos(X)) == 0
    assert sympy.integrate(cos(x), X) == sympy.sin(X)


def run(source):
    """Run ER2 source with the prelude; return its namespace."""
    ns = prelude.namespace()
    exec(compile_er2(preparse(source), "<test>"), ns)
    return ns


def test_switch_on_in_programs():
    ns = run("sym t\nf = sin(t)^2 + cos(t)^2\ng = sin(t)^2\n")
    assert ns["f"] == 1 and isinstance(ns["g"], ElementaryFunction)


def test_switch_off_keeps_sympy(monkeypatch):
    monkeypatch.setattr(config, "elementary_core", False)
    ns = run("sym t\ng = sin(t)^2\n")
    assert ns["sin"] is sympy.sin
    assert isinstance(ns["g"], sympy.Basic)
    assert not isinstance(sin(x), ElementaryFunction)


def test_made_inside_a_pari_callback():
    ns = run(
        "sym t\nkept = []\n"
        "def f(n):\n"
        "    kept.append(sin(n*t)^2)\n"
        "    return n\n"
        "s = pari.sum(f, 1, 3)\n"
        "pari.set_stack(10^8)\n"
        "last = kept[-1] + cos(3*t)^2\n"
    )
    assert ns["s"] == 6 and ns["last"] == 1


def test_survives_set_stack():
    from er2.backends import pari_backend

    f = tan(x) ** 2 + sin(x / 2)
    pari_backend.set_stack(10**8)
    assert same_value(f, sympy.tan(X) ** 2 + sympy.sin(X / 2))
    assert f - sin(x / 2) == tan(x) ** 2


# -- step 2: operations in PARI ------------------------------------------


@pytest.mark.filterwarnings("ignore::er2.config.ER2PerformanceWarning")
@pytest.mark.parametrize("seed", range(30))
def test_diff_and_subs_match_sympy(seed):
    """``subs({x: x - y})`` has the old symbol in the new value: SymPy's."""
    from er2 import dispatch

    value, expr = _random_value(random.Random(seed))
    if not isinstance(value, ElementaryFunction):
        return
    assert same_value(dispatch.diff(value, x), sympy.diff(expr, X))
    assert same_value(value.diff(y, 2), sympy.diff(expr, Y, 2))
    assert same_value(value.subs(x, 2 * y), expr.subs(X, 2 * Y))
    assert same_value(value.subs({x: x - y}), expr.subs(X, X - Y))
    assert same_value(value.subs(x, 0), expr.subs(X, 0))


@pytest.mark.parametrize("seed", range(30))
def test_integrate_is_an_antiderivative(seed):
    """D27f: d/dx of the result is the integrand (up to a constant)."""
    from er2 import dispatch
    from er2.backends import pari_elementary

    value, expr = _random_value(random.Random(seed))
    if not isinstance(value, ElementaryFunction):
        return
    result = pari_elementary.integrate(value, x)
    if result is NotImplemented:
        return
    assert same_value(dispatch.diff(result, x), expr)


def test_integrate_cases():
    from er2 import dispatch

    assert str(dispatch.integrate(sin(x) * cos(x), x)) == "-cos(2*x)/4"
    assert str(dispatch.integrate(sin(x) ** 2, x)) == "x/2 - sin(2*x)/4"
    assert str(dispatch.integrate(x**2 * sin(x), x)) == (
        "2*x*sin(x) + (2 - x^2)*cos(x)"
    )
    assert dispatch.integrate(cos(x) * y, x) == y * sin(x)
    # SymPy's own: definite integrals, quotients by sin/cos
    assert dispatch.integrate(cos(x), (X, 0, sympy.pi / 2)) == 1
    assert dispatch.integrate(sin(x) / cos(x), x) == -sympy.log(sympy.cos(X))


@pytest.mark.parametrize("seed", range(20))
def test_series_matches_sympy(seed):
    from er2 import dispatch
    from er2.backends import pari_elementary

    rnd = random.Random(seed)
    atoms = [sin(x), cos(2 * x), tan(x), sin(x / 2), x, 1]
    value = rnd.choice(atoms)
    for _ in range(rnd.randint(1, 3)):
        value = value * rnd.choice(atoms) + rnd.choice(atoms)
    if not isinstance(value, ElementaryFunction):
        return
    for n in (3, 6):
        assert pari_elementary.series(value, x, 0, n) is not NotImplemented
        assert dispatch.series(value, x, 0, n) == sympy.series(
            value._sympy_(), X, 0, n
        )


def test_series_cases():
    from er2 import dispatch

    assert dispatch.series(cos(x) / sin(x), x, 0, 6) == sympy.series(
        sympy.cot(X), X, 0, 6
    )
    assert dispatch.series(sin(x), x, 1, 3) == sympy.series(
        sympy.sin(X), X, 1, 3
    )  # another point: SymPy's


def test_simplify_and_expand_return_the_value():
    from er2 import dispatch

    f = sin(x) ** 2
    assert dispatch.simplify(f) is f and dispatch.expand(f) is f
    assert f.trigsimp() is f and f.simplify() is f and f.expand() is f
    assert str(dispatch.diff(tan(x), x)) == "2/(cos(2*x) + 1)"


def test_cot_sec_csc():
    from er2.runtime.elementary import cot, csc, sec

    assert cot(x) == cos(x) / sin(x) and str(cot(x)) == "cos(x)/sin(x)"
    assert sec(x) * cos(x) == 1 and csc(x) * sin(x) == 1
    assert 1 + cot(x) ** 2 == csc(x) ** 2  # an identity, decided
    assert sec(x) ** 2 - tan(x) ** 2 == 1
    assert same_value(
        cot(2 * x) + sec(x / 2), sympy.cot(2 * X) + sympy.sec(X / 2)
    )
    ns = run("sym t\nf = 1 + cot(t)^2 - csc(t)^2\n")
    assert ns["f"] == 0 and ns["cot"] is cot


def test_inverse_functions_are_sympys():
    """asin, acos... are not rational in e^(ix): SymPy's, as they are."""
    ns = run("sym t\na = acos(t)\nb = diff(atan(t), t)\nc = sin(asin(t))\n")
    assert ns["acos"] is sympy.acos and ns["a"] == sympy.acos(
        sympy.Symbol("t")
    )
    assert ns["b"] == 1 / (sympy.Symbol("t") ** 2 + 1)
    assert ns["c"] == sympy.Symbol("t")


# -- D28 step 1: exponentials and hyperbolic functions ------------------

from er2.runtime.elementary import (  # noqa: E402
    cosh,
    coth,
    exp,
    sech,
    sinh,
    tanh,
)


def test_exponential_values_and_printed_form():
    assert isinstance(exp(x), ElementaryFunction)
    assert str(exp(x)) == "exp(x)" and str(exp(-2 * x)) == "exp(-2*x)"
    assert str(cosh(x)) == "exp(x)/2 + exp(-x)/2"
    assert str(sinh(x) ** 2) == "exp(2*x)/4 - 1/2 + exp(-2*x)/4"
    assert str(exp(-x) * sin(x)) == "exp(-x)*sin(x)"
    assert str(1 / (1 + exp(x))) == "1/(exp(x) + 1)"
    assert str(x**2 * exp(x / 2)) == "x^2*exp(x/2)"


def test_exponential_identities():
    assert cosh(x) ** 2 - sinh(x) ** 2 == 1
    assert exp(x) * exp(-x) == 1 and exp(x) ** 2 == exp(2 * x)
    assert tanh(2 * x) == 2 * tanh(x) / (1 + tanh(x) ** 2)
    assert coth(x) * tanh(x) == 1 and sech(x) * cosh(x) == 1
    assert exp(x) == cosh(x) + sinh(x)
    assert exp(x) * exp(y) == exp(x + y)
    assert exp(x / 2) ** 2 == exp(x)
    # e^x and e^(ix) are independent: nothing collapses
    assert exp(x) * sin(x) != sin(x)


def _random_mixed(rnd):
    """Return a random value mixing exp/sinh with sin/cos, and SymPy's."""
    atoms = [
        (exp(x), sympy.exp(X)),
        (exp(-x / 2), sympy.exp(-X / 2)),
        (sinh(x), sympy.sinh(X)),
        (cosh(2 * x), sympy.cosh(2 * X)),
        (tanh(y), sympy.tanh(Y)),
        (sin(x), sympy.sin(X)),
        (cos(x - y), sympy.cos(X - Y)),
        (x, X),
        (Fraction(1, 3), sympy.Rational(1, 3)),
    ]
    value, expr = atoms[rnd.randrange(len(atoms))]
    for _ in range(rnd.randint(1, 4)):
        a, b = atoms[rnd.randrange(len(atoms))]
        op = rnd.choice("+-*/^")
        if op == "+":
            value, expr = value + a, expr + b
        elif op == "-":
            value, expr = value - a, expr - b
        elif op == "*":
            value, expr = value * a, expr * b
        elif op == "/":
            value, expr = value / (a + 3), expr / (b + 3)
        else:
            k = rnd.randint(2, 3)
            value, expr = value**k, expr**k
    return value, expr


@pytest.mark.parametrize("seed", range(40))
def test_mixed_values_match_sympy(seed):
    value, expr = _random_mixed(random.Random(seed))
    assert same_value(value, expr), (value, expr)
    if isinstance(value, ElementaryFunction):
        assert from_sympy(value._sympy_()) == value


@pytest.mark.filterwarnings("ignore::er2.config.ER2PerformanceWarning")
@pytest.mark.parametrize("seed", range(30))
def test_mixed_calculus_matches_sympy(seed):
    from er2 import dispatch
    from er2.backends import pari_elementary

    value, expr = _random_mixed(random.Random(seed))
    if not isinstance(value, ElementaryFunction):
        return
    assert same_value(dispatch.diff(value, x), sympy.diff(expr, X))
    assert same_value(value.subs(x, 2 * y), expr.subs(X, 2 * Y))
    assert same_value(value.subs(x, 0), expr.subs(X, 0))
    result = pari_elementary.integrate(value, x)
    if result is not NotImplemented:
        assert same_value(dispatch.diff(result, x), expr)


def test_exponential_calculus_cases():
    from er2 import dispatch

    assert dispatch.diff(exp(3 * x), x) == 3 * exp(3 * x)
    assert str(dispatch.integrate(x * exp(x), x)) == "(x - 1)*exp(x)"
    f = exp(-x) * sin(x)
    assert same_value(
        dispatch.integrate(f, x),
        sympy.integrate(sympy.exp(-X) * sympy.sin(X), X),
    )
    for g, e in (
        (exp(x), sympy.exp(X)),
        (tanh(x), sympy.tanh(X)),
        (exp(x) * cos(x), sympy.exp(X) * sympy.cos(X)),
    ):
        assert dispatch.series(g, x, 0, 7) == sympy.series(e, X, 0, 7)


def test_exponential_outside_the_fragment():
    for value in (exp(x + 1), exp(x**2), sinh(x * y), exp(2)):
        assert not isinstance(value, ElementaryFunction)
    ns = run("sym t\nf = cosh(t)^2 - sinh(t)^2\ng = exp(t)\n")
    assert ns["f"] == 1 and isinstance(ns["g"], ElementaryFunction)
