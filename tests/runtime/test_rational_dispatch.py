# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""D26 step 2: operations on rational functions run on PARI.

"Same answer from both backends": each routed function is compared, on
random input, with what ER2 returns for the same SymPy expression (the
SymPy route).  ``factor`` must match SymPy's form exactly; the others
must be the same rational function.
"""

import random
from fractions import Fraction

import pytest
import sympy

from er2 import dispatch
from er2.config import ER2PerformanceWarning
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


# -- step 2b: SymPy's methods, collect, series, matrices, Mod ----------


def _sympy_form(value):
    """Return ER2 values (also inside dicts and pairs) in SymPy form."""
    if isinstance(value, RationalFunction):
        return value._sympy_()
    if isinstance(value, dict):
        return {_sympy_form(k): _sympy_form(v) for k, v in value.items()}
    if isinstance(value, list):
        return [tuple(map(_sympy_form, pair)) for pair in value]
    return value


@pytest.mark.parametrize("seed", SEEDS)
def test_methods_match_sympy(seed):
    rnd = random.Random(seed)
    f = polynomial(rnd) / polynomial(rnd, 2, 2)
    if not isinstance(f, RationalFunction):
        return
    form = f._sympy_()
    assert tuple(map(_sympy_form, f.as_numer_denom())) == (
        form.as_numer_denom()
    )
    assert f.free_symbols == form.free_symbols
    for args in (
        (x, 2),
        (x, 0),
        ({x: y + 1},),
        ([(y, 3), (x, Fraction(1, 2))],),
    ):
        result = _sympy_form(f.subs(*args))
        expected = form.subs(*map(_sympy_form, args))
        assert same_value(result, expected), (f, args)
    p = polynomial(rnd)
    if isinstance(p, RationalFunction):
        for k in range(4):
            assert same_value(p.coeff(x, k), p._sympy_().coeff(X, k))
        assert dispatch.collect(p, x) == sympy.collect(p._sympy_(), X)


@pytest.mark.parametrize("seed", SEEDS)
def test_series_matches_sympy(seed):
    rnd = random.Random(seed)
    num = rnd.randint(1, 3) + rnd.randint(-3, 3) * x
    den = rnd.choice([1, -1, 2]) + rnd.randint(-3, 3) * x + x**3
    f = num / den * x ** rnd.randint(-2, 1)
    if not isinstance(f, RationalFunction):
        return
    for n in (1, 4, 6):
        assert dispatch.series(f, x, 0, n) == sympy.series(
            f._sympy_(), X, 0, n
        )
    assert dispatch.series(f, n=5) == sympy.series(f._sympy_(), X, n=5)


def test_cases_pari_leaves_to_sympy():
    f = 1 / (1 - x)
    assert dispatch.series(f, x, 1, 3) == sympy.series(1 / (1 - X), X, 1, 3)
    assert dispatch.series(x**2 + 1, x) == X**2 + 1  # no O term, as SymPy
    assert dispatch.collect((x + 1) / y, x) == sympy.collect((X + 1) / Y, X)
    from er2.runtime import rational

    rational._WARNED.discard("subs")
    with pytest.warns(ER2PerformanceWarning):
        assert (1 / x).subs(x, 0) == sympy.zoo  # SymPy's answer, no error


def test_det_of_rational_functions(monkeypatch):
    from er2 import config

    m = sympy.Matrix(
        [
            [x, 1, y, 0],
            [y, x + 1, 2, x],
            [1, x * y, 1 / x, 3],
            [y**2, 0, x - y, 1],
        ]
    )
    monkeypatch.setattr(config, "rational_core", True)
    result = dispatch.det(m)
    assert isinstance(result, RationalFunction)
    assert same_value(result, m.det())
    small = m[:3, :3]  # below the crossover: SymPy is faster
    assert not isinstance(dispatch.det(small), RationalFunction)
    monkeypatch.setattr(config, "rational_core", False)
    assert not isinstance(dispatch.det(m), RationalFunction)
    assert dispatch.det(sympy.Matrix([[sympy.sin(X)]])) == sympy.sin(X)


def test_mod_takes_rational_functions():
    from er2.runtime.modular import Mod

    r = Mod(x**3, x**2 + 1)
    assert r == Mod(X**3, X**2 + 1) and r.lift() == -X
    assert Mod(x, x**2 + 1) * Mod(x, x**2 + 1) == Mod(-1, X**2 + 1)


# -- solve: roots of degree <= 2 in PARI --------------------------------


def _random_equation(rnd):
    """Return a product of random factors of degree 1 to 3 in x."""
    f = rnd.choice([1, 2, -3])
    for _ in range(rnd.randint(1, 3)):
        degree = rnd.choice([1, 1, 2, 2, 3])
        lead = 1 if rnd.random() < 0.5 else rnd.randint(1, 3)
        f = f * (
            sum(rnd.randint(-4, 4) * x**k for k in range(degree))
            + lead * x**degree
        )
    if rnd.random() < 0.3:
        f = f / (x - rnd.randint(-3, 3))
    return f


@pytest.mark.parametrize("seed", range(60))
def test_solve_matches_sympy(seed):
    """Same list, order and text as SymPy's route; ER2 numbers for roots."""
    from er2.backends import sympy_backend

    f = _random_equation(random.Random(seed))
    if not isinstance(f, RationalFunction):
        return
    result = dispatch.solve(f, x)
    expected = sympy_backend.solve(f._sympy_(), X)
    assert result == expected, f
    assert str(result) == str(expected)
    from er2.runtime.quadratic import QuadraticNumber

    for ours, theirs in zip(result, expected, strict=True):
        if isinstance(ours, QuadraticNumber):  # irrational roots (D36)
            assert not getattr(theirs, "is_Rational", True)
        else:  # rational roots: the same ER2 number types
            assert type(ours) is type(theirs)


def test_solve_cases():
    from er2.backends import pari_rational

    assert dispatch.solve(x**2 + 1) == [-sympy.I, sympy.I]
    assert dispatch.solve(1 / x, x) == []
    assert dispatch.solve((x**2 - 2) / (x - 1)) == [
        -sympy.sqrt(2),
        sympy.sqrt(2),
    ]
    assert dispatch.solve(3 * x - 1, X) == [Fraction(1, 3)]
    # left to SymPy: a cubic factor, another symbol, options
    assert pari_rational.solve(x**3 - 2, x) is NotImplemented
    assert pari_rational.solve(x * y - 1, x) is NotImplemented
    assert dispatch.solve(x * y - 1, x) == [1 / Y]
    assert dispatch.solve(x**2 - 4, x, dict=True) == [{X: -2}, {X: 2}]


@pytest.mark.parametrize("seed", range(10))
def test_linear_system_of_rational_functions(seed, monkeypatch):
    from er2 import config

    monkeypatch.setattr(config, "rational_core", True)
    rnd = random.Random(seed)
    n = rnd.randint(2, 3)

    def entry(i, j):
        return sum(
            rnd.randint(-3, 3)
            * X ** rnd.randint(0, 2)
            * Y ** rnd.randint(0, 1)
            for _ in range(3)
        )

    a = sympy.Matrix(n, n, entry)
    if a.det() == 0:
        return
    b = sympy.Matrix(n, 1, lambda i, j: rnd.randint(-3, 3) * X + 1)
    route = next(  # rational_function_system's route, wherever it is
        f
        for accepts, f in dispatch.TABLE["solve"]
        if accepts.__name__ == "rational_function_system"
    )
    assert dispatch.implementation("solve", (a, b)) is route
    v = dispatch.solve(a, b)
    assert sympy.simplify(v - a.solve(b)) == sympy.zeros(n, 1)
    assert all(e == sympy.cancel(e) for e in v)  # lowest terms


def test_singular_system_of_rational_functions(monkeypatch):
    from er2 import config

    monkeypatch.setattr(config, "rational_core", True)
    a = sympy.Matrix([[X, Y], [2 * X, 2 * Y]])
    with pytest.raises(ValueError):
        dispatch.solve(a, sympy.Matrix([1, X]))


def test_routes_survive_set_stack():
    """Kept PARI objects live off the stack after ``set_stack``."""
    from er2.backends import pari_backend

    f = (x**2 - 1) * (x + y) / (y - 1)
    g = x**2 - 3 * x + 2
    pari_backend.set_stack(10**8)
    assert dispatch.factor(f) == sympy.factor(f._sympy_())
    assert f.as_numer_denom()[1] == Y - 1
    assert dispatch.solve(g, x) == [1, 2]
    assert g.coeff(x, 1) == -3
    assert dispatch.collect(g * y, x) == sympy.collect((g * y)._sympy_(), X)


# -- interpolate and summation in PARI -------------------------------------


@pytest.mark.parametrize("seed", range(20))
def test_interpolate_matches_sympy(seed):
    rnd = random.Random(seed)
    xs = rnd.sample(range(-20, 20), rnd.randint(1, 12))
    ys = [Fraction(rnd.randint(-50, 50), rnd.randint(1, 4)) for _ in xs]
    points = list(zip(xs, ys, strict=True))
    expected = sympy.interpolate(
        [(a, sympy.Rational(b.numerator, b.denominator)) for a, b in points], X
    )
    assert same_value(dispatch.interpolate(points, x), expected)
    values = [rnd.randint(-9, 9) for _ in range(rnd.randint(1, 8))]
    assert same_value(
        dispatch.interpolate(values, x), sympy.interpolate(values, X)
    )


@pytest.mark.parametrize("seed", range(20))
def test_summation_matches_sympy(seed):
    rnd = random.Random(seed)
    k, n = symbol("k"), symbol("n")
    K, N = sympy.symbols("k n")  # noqa: N806 (SymPy's side)
    f = (
        sum(
            rnd.randint(-5, 5) * k**e * y ** rnd.randint(0, 1)
            for e in range(rnd.randint(1, 6))
        )
        + k
    )
    if not isinstance(f, RationalFunction):
        return  # the random terms cancelled
    for a, b, sa, sb in (
        (1, n, 1, N),
        (0, 10, 0, 10),
        (3, n + 2, 3, N + 2),
        (5, 2, 5, 2),
    ):
        result = dispatch.summation(f, (k, a, b))
        expected = sympy.summation(f._sympy_(), (K, sa, sb))
        assert same_value(result, expected), (f, a, b)


def test_interpolate_and_summation_cases():
    from er2.backends import pari_rational

    k, n = symbol("k"), symbol("n")
    assert dispatch.summation(k**12, (k, 1, n)) == sympy.summation(
        sympy.Symbol("k") ** 12, (sympy.Symbol("k"), 1, sympy.Symbol("n"))
    )
    assert dispatch.interpolate([(0, 1), (1, 2), (2, 5)], x) == x**2 + 1
    # SymPy's: a rational function, a symbolic value, repeated points
    assert pari_rational.summation(1 / k, (k, 1, n)) is NotImplemented
    assert dispatch.summation(1 / k, (k, 1, 3)) == Fraction(11, 6)
    assert pari_rational.interpolate([(0, y), (1, 2)], x) is NotImplemented
