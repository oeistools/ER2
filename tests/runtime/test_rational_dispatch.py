"""D26 step 2: operations on rational functions run on PARI.

"Same answer from both backends": each routed function is compared, on
random input, with what ER2 returns for the same SymPy expression (the
SymPy route).  ``factor`` must match SymPy's form exactly; the others
must be the same rational function.
"""

import random

import pytest
import sympy

from er2 import dispatch
from er2.runtime.rational import RationalFunction, symbol

x, y = symbol("x"), symbol("y")
X, Y = sympy.symbols("x y")
SEEDS = range(30)


def polynomial(rnd, terms=4, degree=3):
    """Return a random polynomial in x, y with small integer coefficients."""
    p = rnd.randint(1, 4)
    for _ in range(terms):
        p = p + rnd.randint(-4, 4) * x ** rnd.randint(0, degree) * y ** (
            rnd.randint(0, 2)
        )
    return p


def same_value(a, b):
    """Whether two values are the same rational function."""
    a = a._sympy_() if isinstance(a, RationalFunction) else a
    b = b._sympy_() if isinstance(b, RationalFunction) else b
    return sympy.cancel(sympy.sympify(a) - sympy.sympify(b)) == 0


def sympy_route(name, *args):
    """Call the public function with the SymPy forms (the old route)."""
    converted = [
        a._sympy_() if isinstance(a, RationalFunction) else a for a in args
    ]
    return dispatch.FUNCTIONS[name](*converted)


@pytest.mark.parametrize("seed", SEEDS)
def test_diff(seed):
    rnd = random.Random(seed)
    f = polynomial(rnd) / polynomial(rnd, 2, 2)
    if not isinstance(f, RationalFunction):
        return
    for symbols in ((x,), (y,), (x, 2), (x, y)):
        result = dispatch.diff(f, *symbols)
        expected = sympy_route("diff", f, *symbols)
        assert same_value(result, expected), (f, symbols)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", ["gcd", "lcm"])
def test_gcd_lcm(seed, name):
    rnd = random.Random(seed)
    common = polynomial(rnd, 2, 1)
    f = common * polynomial(rnd)
    g = common * polynomial(rnd)
    result = dispatch.FUNCTIONS[name](f, g)
    expected = sympy_route(name, f, g)
    assert same_value(result, expected), (name, f, g, result, expected)


@pytest.mark.parametrize("seed", SEEDS)
def test_resultant_and_discriminant(seed):
    rnd = random.Random(seed)
    f, g = polynomial(rnd), polynomial(rnd)
    if not (
        isinstance(f, RationalFunction) and isinstance(g, RationalFunction)
    ):
        return
    assert same_value(
        dispatch.resultant(f, g, x), sympy_route("resultant", f, g, X)
    )
    assert same_value(
        dispatch.discriminant(f, x), sympy_route("discriminant", f, X)
    )


@pytest.mark.parametrize("seed", SEEDS)
def test_factor_has_sympys_form(seed):
    rnd = random.Random(seed)
    f = polynomial(rnd, 2, 2) * polynomial(rnd, 2, 1)
    if rnd.random() < 0.3:
        f = f / polynomial(rnd, 1, 1)
    if not isinstance(f, RationalFunction):
        return
    assert dispatch.factor(f) == sympy.factor(f._sympy_()), f


def test_expand_and_cancel_return_the_value():
    f = (x + 1) ** 2 / (y - 1)
    assert dispatch.expand(f) is f and dispatch.cancel(f) is f


def test_other_functions_still_get_sympy():
    f = (x**2 - 1) / (x - 1)
    assert dispatch.simplify(f) == X + 1
    assert dispatch.integrate(x**2, x) == X**3 / 3


def test_options_go_to_the_sympy_route():
    assert dispatch.factor(x**2 + 1, extension=sympy.I) == sympy.factor(
        X**2 + 1, extension=sympy.I
    )
