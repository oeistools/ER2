# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""PARI for ER2 rational functions (D26, step 2).

The dispatcher sends here the calls whose arguments are ER2
``RationalFunction`` values (and exact numbers), so they never go
through SymPy: the operations run on the PARI object the value already
holds.  Results are ``RationalFunction`` values or ER2 numbers, except
``factor``, whose factored form is a SymPy product, as SymPy returns it
("same answer from both backends": tests compare every function here
with SymPy on random input).
"""

from __future__ import annotations

from fractions import Fraction

from er2.backends import pari_backend
from er2.backends.pari_backend import _output
from er2.runtime import rational

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any


def is_rational(value: Any) -> bool:
    """Whether ``value`` is a RationalFunction or an exact number."""
    if isinstance(value, bool):
        return False
    return isinstance(value, (rational.RationalFunction, int, Fraction))


def _constant(value: Any) -> bool:
    """Whether ``value`` is an exact number (not a RationalFunction)."""
    return not isinstance(value, (bool, rational.RationalFunction)) and (
        isinstance(value, (int, Fraction))
    )


def _pari(value):
    """Return a value as a PARI object on PARI's stack.

    A kept object (a ``RationalFunction``'s, D26c) lives off the stack
    after ``set_stack``, and PARI functions such as ``denominator`` or
    ``polcoef`` may answer a piece of it, which cypari2 refuses to wrap
    ("not on PARI stack").  Adding 0 makes a copy on the stack first.
    """
    if isinstance(value, rational.RationalFunction):
        return value._pari() + 0
    return pari_backend.to_pari(value) + 0


def is_symbol(value: Any) -> bool:
    """Whether ``value`` is a symbol (ER2's, or SymPy's ``Symbol``)."""
    if isinstance(value, rational.Symbol):
        return True
    from er2 import _lazy

    return _lazy.sympy_loaded() and isinstance(value, _lazy.sympy().Symbol)


def _variable(symbol):
    """Return the PARI variable of a symbol (ER2's or SymPy's)."""
    if isinstance(symbol, rational.Symbol):
        return symbol._pari()
    if is_symbol(symbol):
        return pari_backend.variable(symbol.name)
    raise TypeError(f"{symbol!r} is not a symbol")


def _variables(value):
    """Return the PARI variables of a value."""
    return list(pari_backend.PARI.variables(_pari(value)))


def numerator_denominator(f: Any) -> tuple[Any, Any]:
    """Return PARI polynomials ``(p, q)`` with ``f = p / q``.

    PARI keeps ``(x^2 + 1)/y`` as a polynomial in ``x`` with coefficients
    in ``y``, whose ``denominator`` is 1; the common denominator is the
    lcm of the denominators with respect to each variable.
    """
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    g = _pari(f)
    q = PARI(1)
    for var in PARI.variables(g):
        q = PARI.lcm(q, PARI.denominator(g, var))
    # a polynomial over Q (x/2 + 1/3) has denominator 1 in every variable;
    # SymPy clears its coefficients' denominators: (3*x + 2, 6)
    content = PARI.simplify(PARI.content(PARI.simplify(g * q)))
    q = q * PARI.denominator(content)
    return PARI.simplify(g * q), q


def unchanged(f: Any, *args: Any, **kwargs: Any) -> Any:
    """Return ``f``: it is already expanded and in lowest terms.

    For ``expand``, ``cancel`` and ``together``.
    """
    return f


def diff(f: Any, *symbols: Any) -> Any:
    """Differentiate: ``diff(f, x)``, ``diff(f, x, 2)``, ``diff(f, x, y)``."""
    order: list[tuple[Any, int]] = []
    for item in symbols:
        if isinstance(item, int) and not isinstance(item, bool):
            if not order:
                raise TypeError("diff(f, n) needs the variable first")
            order[-1] = (order[-1][0], order[-1][1] + item - 1)
        else:
            order.append((_variable(item), 1))
    if not order:
        variables = _variables(f)
        if len(variables) != 1:
            raise ValueError(
                "the variable is needed: diff(f, x) (f has "
                f"{len(variables)} variables)"
            )
        order = [(variables[0], 1)]
    result = _pari(f)
    for var, times in order:
        for _ in range(times):
            result = pari_backend.PARI.deriv(result, var)
    return rational._wrap(result)


def _sympy_sign(g):
    """Return ``g`` with SymPy's sign: a positive leading coefficient.

    SymPy orders the variables by name (lex) and makes the leading
    coefficient positive; PARI does it with respect to its own main
    variable, whose leading coefficient may be a polynomial.
    """
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    lead = g
    for var in sorted(PARI.variables(g), key=str):
        lead = PARI.pollead(lead, var)
    return -g if lead < 0 else g


def gcd(f: Any, g: Any) -> Any:
    """Greatest common divisor of two polynomials, as SymPy normalizes it."""
    return rational._wrap(
        _sympy_sign(pari_backend.PARI.gcd(_pari(f), _pari(g)))
    )


def lcm(f: Any, g: Any) -> Any:
    """Least common multiple: ``f*g / gcd(f, g)``, exactly as SymPy.

    SymPy does not normalize its sign (measured on 30 random pairs), so
    neither does ER2: it divides by the gcd with SymPy's sign.
    """
    a, b = _pari(f), _pari(g)
    divisor = _sympy_sign(pari_backend.PARI.gcd(a, b))
    return rational._wrap(a * b / divisor)


def _single_variable(*values):
    """Return the one PARI variable of ``values``, or raise TypeError."""
    found = {str(v): v for value in values for v in _variables(value)}
    if len(found) != 1:
        raise TypeError("the variable is needed: resultant(f, g, x)")
    return next(iter(found.values()))


def resultant(f: Any, g: Any, x: Any = None) -> Any:
    """Resultant with respect to ``x``, standard sign (D16)."""
    var = _single_variable(f, g) if x is None else _variable(x)
    return rational._wrap(
        pari_backend.PARI.polresultant(_pari(f), _pari(g), var)
    )


def discriminant(f: Any, x: Any = None) -> Any:
    """Discriminant with respect to ``x``."""
    var = _single_variable(f) if x is None else _variable(x)
    return rational._wrap(pari_backend.PARI.poldisc(_pari(f), var))


def factor(f: Any, **options: Any) -> Any:
    """Factor over Q, in SymPy's form: ``-(x - y)*(x + y)``.

    A quotient is factored above and below.  The rational unit is kept
    in front, as ``sympy.factor`` writes it.  The result is a
    ``FactoredForm`` (D34): the value of ``f``, printed factored.
    ``modulus=p`` factors over F_p (:func:`_factor_mod`); other options
    go to SymPy.
    """
    from fractions import Fraction

    if set(options) - {"modulus"}:
        return NotImplemented
    if "modulus" in options:
        return _factor_mod(f, options["modulus"])
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    if not isinstance(f, rational.RationalFunction) or f._gen is None:
        return _factor_sympy(f)  # made inside a PARI callback (D26c)
    numerator, denominator = numerator_denominator(f)
    unit, factors = Fraction(1), []
    for piece, sign in ((numerator, 1), (denominator, -1)):
        matrix = PARI.factor(piece)
        # a constant polynomial in several variables: a number first
        u = PARI.simplify(piece / PARI.factorback(matrix))
        unit *= Fraction(int(u.numerator()), int(u.denominator())) ** sign
        for p, e in pari_backend._factor_rows(matrix):
            factors.append((p, sign * int(e)))  # terms ordered when printed
    return rational.factored(f, unit, factors)


def _factor_mod(f: Any, modulus: Any) -> Any:
    """Factor a univariate polynomial over Z modulo a prime, as SymPy.

    SymPy's form (the PARI route for SymPy input,
    ``pari_backend.factor_polynomial_mod``): the integer content is not
    reduced modulo ``p``, the coefficients are the representatives
    nearest to 0, and the value is the product of what is printed, over
    Z (``factor(x^4 + 1, modulus=3)`` is ``x^4 - 3*x^2 + 1``).
    Anything else, or a polynomial that vanishes modulo ``p``, goes to
    SymPy (``NotImplemented``).
    """
    from fractions import Fraction

    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    if isinstance(modulus, bool) or not isinstance(modulus, int):
        return NotImplemented
    p = int(modulus)
    if p < 2 or not PARI.isprime(p) or f._gen is None:
        return NotImplemented
    result = pari_backend._GP_FACTOR_MOD(_pari(f), p)
    if result == 0:
        return NotImplemented
    unit, value, polynomials, exponents = result
    factors = [
        (h, int(e)) for h, e in zip(polynomials, exponents, strict=True)
    ]
    product = rational._wrap(value)
    if not isinstance(product, rational.RationalFunction):
        return product
    return rational.factored(product, Fraction(int(unit)), factors)


def _factor_sympy(f: Any) -> Any:
    """Return ``factor(f)`` as a SymPy product (the route before D34)."""
    from er2._sympy_internals import keep_coeff as _keep_coeff

    sympy = pari_backend.sympy
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    numerator, denominator = numerator_denominator(f)
    parts = []
    for piece, sign in ((numerator, 1), (denominator, -1)):
        matrix = PARI.factor(piece)
        unit = pari_backend.from_pari(piece / PARI.factorback(matrix))
        factors = [
            sympy.expand(pari_backend.from_pari(p)) ** (sign * int(e))
            for p, e in pari_backend._factor_rows(matrix)
        ]
        parts.append((sympy.sympify(unit) ** sign, factors))
    unit = parts[0][0] * parts[1][0]
    product = sympy.Mul(*parts[0][1], *parts[1][1])
    return _keep_coeff(sympy.sympify(unit), product)


def is_polynomial(f: Any) -> bool:
    """Whether ``f`` is a polynomial: no denominator in any variable."""
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    g = _pari(f)
    return all(PARI.denominator(g, v) == 1 for v in PARI.variables(g))


def collect(f: Any, x: Any) -> Any:
    """Return a polynomial collected by powers of ``x``, as SymPy does.

    The result is SymPy's ``x^2*(y + 1) + x*y``, a form that is not
    canonical, so it is a SymPy expression.  Quotients go to SymPy.
    """
    if not is_symbol(x):
        return NotImplemented
    if _constant(f):
        return f
    if not is_polynomial(f):
        return NotImplemented
    sympy = pari_backend.sympy
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    g, var = _pari(f), _variable(x)
    terms = []
    for k in range(int(PARI.poldegree(g, var)) + 1):
        c = PARI.polcoef(g, k, var)
        if c != 0:
            # a coefficient in the other variables goes straight to
            # SymPy: through from_pari it would become a RationalFunction
            # first, 2-3x slower (benchmarks, 2026-12-11)
            coefficient = sympy.expand(
                _output.sympy_form(c)
                if c.type() == "t_POL"
                else pari_backend.from_pari(c)
            )
            terms.append(sympy.Mul(coefficient, sympy.Symbol(str(var)) ** k))
    return sympy.Add(*terms)


def series(
    f: Any,
    x: Any = None,
    x0: Any = 0,
    n: Any = 6,
    dir: str = "+",  # noqa: A002 (SymPy's name)
) -> Any:
    """Return the power series around 0 of a rational function in x.

    The result is ER2's ``PowerSeries`` ``p + O(x^n)``, the same as
    ``sympy.series``.  A Laurent polynomial whose terms all have degree
    below ``n`` is its own series, without ``O``, as SymPy gives it.
    Any other case (another point, a direction, several variables) goes
    to SymPy.  A constant is its own series, at any point.
    """
    if _constant(f) and (x is None or is_symbol(x)):
        return f
    variables = _variables(f)
    if (
        x0 != 0
        or dir != "+"
        or not isinstance(n, int)
        or isinstance(n, bool)
        or n < 1
        or len(variables) != 1
        or (x is not None and str(_variable(x)) != str(variables[0]))
    ):
        return NotImplemented
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    var = variables[0]
    numerator, denominator = numerator_denominator(f)
    if int(PARI.poldegree(denominator, var)) == int(
        PARI.valuation(denominator, var)
    ) and int(PARI.poldegree(numerator, var)) - int(
        PARI.poldegree(denominator, var)
    ) < int(n):
        return f  # exact: SymPy writes no O term
    s = pari_backend._GP_SERIES(_pari(f), var, int(n))
    return pari_backend.from_pari(s)


def det(matrix: Any) -> Any:
    """Return the determinant of a matrix of rational functions (PARI)."""
    return rational._wrap(
        pari_backend.PARI.matdet(pari_backend.to_pari(matrix))
    )


def solve(f: Any, x: Any = None) -> Any:
    """Solve ``f = 0`` for one variable, when every root has degree <= 2.

    PARI factors the numerator over Q; a linear factor gives a rational
    root and a quadratic one the two roots of the formula, exact ER2
    quadratic numbers (``5/6 - sqrt(13)/6``, ``-1/2 - sqrt(3)*I/2``,
    D36).  The list is SymPy's: distinct roots sorted by
    ``default_sort_key``, computed without SymPy
    (``quadratic.sort_key``).  A factor of degree 3 or more, or another
    symbol in ``f``, leaves the whole call to SymPy (``NotImplemented``).
    """
    if isinstance(f, (list, tuple)):
        return _solve_system(f, x)
    if _constant(f) and (x is None or is_symbol(x)):
        return []  # SymPy's answer for a constant, 0 included
    variables = _variables(f)
    if len(variables) != 1 or (
        x is not None and str(_variable(x)) != str(variables[0])
    ):
        return NotImplemented
    from er2.runtime import quadratic
    from er2.runtime.numbers import normalize

    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    numerator, _ = numerator_denominator(f)
    if int(PARI.poldegree(numerator)) < 1:
        return []
    roots: list[Any] = []
    for p, _ in pari_backend._factor_rows(PARI.factor(numerator)):
        coefficients = [
            Fraction(int(c.numerator()), int(c.denominator()))
            for c in reversed(list(PARI.Vec(p)))
        ]  # constant term first
        if len(coefficients) == 2:
            c0, c1 = coefficients
            roots.append(normalize(-c0 / c1))
        elif len(coefficients) == 3:
            c, b, a = coefficients
            root = quadratic.sqrt(b * b - 4 * a * c)  # exact (D36)
            roots += [(-b - root) / (2 * a), (-b + root) / (2 * a)]
        else:
            return NotImplemented
    distinct = list(dict.fromkeys(roots))
    if all(isinstance(r, (int, Fraction)) for r in distinct):
        return sorted(distinct)  # SymPy's order for rationals: by value
    # SymPy's order (default_sort_key), computed without SymPy
    return sorted(distinct, key=quadratic.sort_key)


def _solve_system(equations: Any, unknowns: Any) -> Any:
    """Solve a linear system given as equations, as ``sympy.solve`` does.

    ``solve([x + y - 3, x - y - 1], [x, y])`` is ``{x: 2, y: 1}``: each
    equation is ``e = 0`` with ``e`` linear in the unknowns, whose
    coefficients may hold other symbols (``a*x + y``).  PARI solves the
    matrix form (``solve_linear``).  Only a unique solution is computed
    here; a system that is not linear, not square, singular (no
    solution, or infinitely many) or not in ER2 values goes to SymPy.
    Without unknowns, they are the variables of the equations, as
    SymPy's, when there are as many as equations.
    """
    from er2.runtime.matrix import Matrix

    if not equations or not all(
        isinstance(e, rational.RationalFunction) or _constant(e)
        for e in equations
    ):
        return NotImplemented
    if unknowns is None:
        names = sorted({str(v) for e in equations for v in _variables(e)})
        unknowns = [rational.symbol(name) for name in names]
    if isinstance(unknowns, tuple):
        unknowns = list(unknowns)
    if (
        not isinstance(unknowns, list)
        or len(unknowns) != len(equations)
        or not all(isinstance(u, rational.Symbol) for u in unknowns)
        or len({str(u) for u in unknowns}) != len(unknowns)
    ):
        return NotImplemented
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    variables = [_variable(u) for u in unknowns]
    rows, rhs = [], []
    for e in equations:
        g = _pari(e)
        if str(g.type()) == "t_RFRAC" and any(
            int(PARI.poldegree(PARI.denominator(g), v)) > 0 for v in variables
        ):
            return NotImplemented  # an unknown in a denominator
        coefficients = [PARI.deriv(g, v) for v in variables]
        constant = g
        for v in variables:
            constant = PARI.subst(constant, v, 0)
        linear = constant + sum(
            c * v for c, v in zip(coefficients, variables, strict=True)
        )
        if PARI.simplify(g - linear) != 0 or any(
            c != 0 and int(PARI.poldegree(c, v)) > 0
            for c in coefficients
            for v in variables
        ):
            return NotImplemented  # not linear in the unknowns
        rows.append([pari_backend.from_pari(c) for c in coefficients])
        rhs.append(pari_backend.from_pari(-constant))
    n = len(unknowns)
    matrix = Matrix(n, n, [c for row in rows for c in row])
    try:
        values = solve_linear(matrix, Matrix(n, 1, rhs))
    except (ZeroDivisionError, ValueError, pari_backend.PariError):
        return NotImplemented  # singular: SymPy's [] or its family
    solution = {u: values[i, 0] for i, u in enumerate(unknowns)}
    # SymPy's order: the unknowns by name (default_sort_key of a symbol)
    return {u: solution[u] for u in sorted(unknowns, key=str)}


def solve_linear(matrix: Any, rhs: Any) -> Any:
    """Solve ``matrix * v = rhs`` over Q(x, y, ...) with PARI's ``matsolve``.

    ``v`` is an ER2 ``Matrix`` (D34 step 5) of rational functions in
    lowest terms, expanded above and below (SymPy's ``Matrix.solve``
    leaves them in other, equal forms).  A
    singular matrix raises the error the rational route raises.
    """
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    try:
        v = PARI.matsolve(
            pari_backend.to_pari(matrix), pari_backend.to_pari(rhs)
        )
    except pari_backend.PariError as error:
        raise pari_backend._singular_or_other(error) from None
    return pari_backend.from_pari(v)


def apart(f: Any, x: Any = None) -> Any:
    """Return the partial fractions of a rational function over Q (D35d).

    A ``PartialFractions`` value: the function itself, printed as
    SymPy's ``apart`` prints it (the polynomial part, then ``c*P/g^k``
    for each power of each irreducible factor ``g`` of the denominator).
    Computed in PARI: ×190 faster than ``sympy.apart``.  Several
    variables go to SymPy.
    """
    from er2.backends import pari_printing

    if not isinstance(f, rational.RationalFunction):
        return f if is_rational(f) else NotImplemented
    variables = _variables(f)
    if len(variables) != 1 or (
        x is not None
        and (not is_symbol(x) or str(_variable(x)) != str(variables[0]))
    ):
        return NotImplemented
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    q, parts = pari_backend._GP_APART(_pari(f))
    polynomial = pari_printing.polynomial_terms(q) if q != 0 else []
    if polynomial is None:
        return NotImplemented
    fractions = []
    for numerator, g, k in parts:
        c = PARI.content(numerator) * PARI.sign(PARI.pollead(numerator))
        terms = pari_printing.polynomial_terms(numerator / c)
        factor = pari_printing.polynomial_terms(g)
        if terms is None or factor is None:
            return NotImplemented
        value = Fraction(int(c.numerator()), int(c.denominator()))
        fractions.append((value, terms, factor, int(k)))
    return rational.partial_fractions(f, polynomial, fractions)


def integrate(f: Any, *args: Any) -> Any:
    """Integrate a rational function over Q in one variable (D36a).

    ``integrate(f, x)``, indefinite: the polynomial part with
    ``intformal``, then each partial fraction (``apart``, D35d) by its
    formula, ``log`` for a linear factor, ``log`` and ``atan`` for an
    irreducible quadratic one with complex roots, reducing powers with
    Hermite's formula.  The same antiderivative as SymPy's up to a
    constant (as D27f), in a fraction of its time.  With no ``log`` or
    ``atan`` term the result is a rational function, otherwise a
    ``LogarithmicFunction`` (D39), both with no SymPy; a
    quadratic factor with real roots, a factor of degree 3 or more, or a
    definite integral go to SymPy.
    """
    if len(args) != 1 or not is_symbol(args[0]):
        return NotImplemented
    (x,) = args
    if _constant(f):
        return f * x  # c*x, as SymPy writes it
    if not isinstance(f, rational.RationalFunction):
        return NotImplemented
    variables = _variables(f)
    xv = _variable(x)
    if any(str(v) != str(xv) for v in variables):
        return NotImplemented
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    q, parts = pari_backend._GP_APART(_pari(f))
    result = PARI.intformal(q, xv) if q != 0 else PARI(0)
    logs: dict[str, list[Any]] = {}  # argument -> [coefficient, poly]
    atans: list[tuple[Any, Any, Any]] = []  # (coefficient, 2ax + b, Δ)
    reals: dict[str, list[Any]] = {}  # g -> [K, a, b, -Δ]: K/g (D41)

    def add_log(coefficient, g):
        # g is primitive over Z, as SymPy writes it: log(3*x + 4)
        entry = logs.setdefault(str(g), [PARI(0), g])
        entry[0] += coefficient

    for numerator, g, k in parts:
        k = int(k)
        degree = int(PARI.poldegree(g, xv))
        if degree == 1:
            a = PARI.polcoef(g, 1, xv)
            p = PARI.polcoef(numerator, 0, xv)
            if k == 1:
                add_log(p / a, g)
            else:
                result += -p / (a * (k - 1)) / g ** (k - 1)
            continue
        if degree != 2:
            return NotImplemented
        a, b, c = (PARI.polcoef(g, i, xv) for i in (2, 1, 0))
        delta = 4 * a * c - b * b  # < 0: real irrational roots (D41)
        u, v = PARI.polcoef(numerator, 1, xv), PARI.polcoef(numerator, 0, xv)
        alpha, beta = u / (2 * a), v - u * b / (2 * a)
        if alpha != 0:  # alpha g'/g^k
            if k == 1:
                add_log(alpha, g)
            else:
                result += -alpha / ((k - 1) * g ** (k - 1))
        if beta != 0:  # beta/g^k, reduced to beta'/g (Hermite)
            coefficient = beta
            for j in range(k, 1, -1):
                result += (
                    coefficient
                    * (2 * a * xv + b)
                    / ((j - 1) * delta * g ** (j - 1))
                )
                coefficient *= 2 * (2 * j - 3) * a / ((j - 1) * delta)
            if delta > 0:
                atans.append((coefficient, 2 * a * xv + b, delta))
            else:  # coefficient/g, a pair of logarithms
                entry = reals.setdefault(str(g), [PARI(0), a, b, -delta])
                entry[0] += coefficient
    from er2.runtime import logarithmic

    def fraction(gen):
        return Fraction(int(gen.numerator()), int(gen.denominator()))

    def coefficients(g):
        return tuple(
            fraction(PARI.polcoef(g, i, xv))
            for i in range(int(PARI.poldegree(g, xv)) + 1)
        )

    pairs = []
    for key, (k, a, b, d) in reals.items():
        # K/g = K/sqrt(D) (1/(x - r1) - 1/(x - r2)), r = (-b ± sqrt(D))/2a;
        # with the factor's own log(g) = log(x - r1) + log(x - r2) + C
        s, r = logarithmic._square_part(fraction(d))
        c0 = fraction(logs.pop(key)[0]) if key in logs else Fraction(0)
        a, b = fraction(a), fraction(b)
        pairs.append((c0, fraction(k) / (s * r), -b / (2 * a), s / (2 * a), r))
    return logarithmic.make(
        rational._wrap(result),
        str(x),
        [(fraction(c), coefficients(g)) for c, g in logs.values()],
        [
            (
                fraction(c),
                fraction(PARI.polcoef(linear, 1, xv)),
                fraction(PARI.polcoef(linear, 0, xv)),
                fraction(delta),
            )
            for c, linear, delta in atans
        ],
        pairs,
    )


def _infinity(point: Any) -> int:
    """Return 1 for ``oo``, -1 for ``-oo`` (ER2's or SymPy's), else 0."""
    from er2 import _lazy
    from er2.runtime.infinity import Infinity

    if isinstance(point, Infinity):
        return point._sign
    if not _lazy.is_sympy(point):
        return 0
    sympy = _lazy.sympy()
    if point is sympy.S.Infinity:
        return 1
    if point is sympy.S.NegativeInfinity:
        return -1
    return 0


def limit_of_series(s: Any, dir: str) -> Any:  # noqa: A002 (SymPy's name)
    """Return the limit at 0 of a PARI Laurent series or rational function.

    From the valuation ``v`` and the leading coefficient ``c``: 0 when
    ``v > 0``, ``c`` when ``v = 0``, and ``oo`` or ``-oo`` (D38) when
    ``v < 0``, as the sign of ``c t^v`` for ``t`` on the side ``dir``
    gives it (``"+-"`` needs both sides to agree; if they do not, the
    call goes to SymPy, which raises its own error).
    """
    from er2.runtime.infinity import oo

    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    if s == 0:
        return 0
    var = PARI.variable(s)
    v = int(PARI.valuation(s, var))
    if v > 0:
        return 0
    if str(s.type()) == "t_RFRAC":
        s = pari_backend._GP_SERIES(s, var, v + 1)  # polcoef needs a series
    c = PARI.polcoef(s, v, var)
    if str(c.type()) not in ("t_INT", "t_FRAC"):
        return NotImplemented
    if v == 0:
        return pari_backend.from_pari(c)
    sign = 1 if c > 0 else -1
    left = sign * (-1) ** (-v)
    if dir == "+":
        result = sign
    elif dir == "-":
        result = left
    elif dir == "+-" and sign == left:
        result = sign
    else:
        return NotImplemented
    return oo if result > 0 else -oo


def limit(
    f: Any,
    x: Any,
    point: Any,
    dir: str = "+",  # noqa: A002 (SymPy's name)
) -> Any:
    """Return the limit of a rational function over Q, as SymPy's (D35b).

    At a rational point or at SymPy's ``oo``/``-oo``, from the Laurent
    expansion of ``f`` there (``limit_of_series``).  Another point, a
    direction SymPy does not know or more variables go to SymPy.
    """
    if not is_symbol(x) or dir not in ("+", "-", "+-"):
        return NotImplemented
    if not isinstance(f, rational.RationalFunction):
        return f if is_rational(f) else NotImplemented
    variables = _variables(f)
    xv = _variable(x)
    if any(str(v) != str(xv) for v in variables):
        return NotImplemented
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    infinity = _infinity(point)
    a = _exact(point)
    if infinity:
        g = PARI.subst(_pari(f), xv, infinity / xv)
        side = "+"
    elif a is not None:
        g = PARI.subst(_pari(f), xv, pari_backend.to_pari(a) + xv)
        side = dir
    else:
        return NotImplemented
    return limit_of_series(g, side)


def _exact(a: Any) -> Fraction | None:
    """Return an exact number (int, Fraction, SymPy Rational), or None."""
    if type(a) is int or isinstance(a, Fraction):
        return Fraction(a)
    if getattr(a, "is_Rational", False) is True:
        return Fraction(int(a.p), int(a.q))
    return None


def generating_function(
    terms: list[Any], x: Any, exponential: bool = False
) -> Any:
    """Return ``sum a_k x^k + O(x^n)`` as a ``PowerSeries`` (D35c).

    Built in PARI, so no SymPy is needed; with ``exponential=True`` the
    coefficients are ``a_k / k!``.  It prints as SymPy's construction
    (``x + x^2 + 2*x^3 + O(x^4)``).  The route takes exact numbers and an
    ER2 symbol; anything else is left to SymPy.
    """
    from math import factorial

    from er2.runtime import series

    read = [_exact(a) for a in terms]
    exact = [a for a in read if a is not None]
    if not isinstance(x, rational.Symbol) or len(exact) < len(read):
        return NotImplemented
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    coefficients = [
        a / factorial(k) if exponential else a for k, a in enumerate(exact)
    ]
    g = PARI.Ser(
        [pari_backend.to_pari(c) for c in coefficients],
        _variable(x),
        len(coefficients),
    )
    return series.make(g)


def nroots(f: Any, n: int = 15, **options: Any) -> Any:
    """Return the numerical roots of a polynomial in one variable over Q.

    As SymPy's ``nroots``: real roots first, increasing, then the
    complex ones, each rounded to ``n`` digits.  The real roots are ER2
    ``Real`` values (D34), so a polynomial with only real roots needs no
    SymPy; complex roots are SymPy's ``a + b*I``.  Other options, or a
    rational function, go to SymPy.
    """
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    g = _pari(f)
    if (
        options
        or isinstance(n, bool)
        or not isinstance(n, int)
        or str(g.type()) != "t_POL"
        or len(PARI.variables(g)) != 1
    ):
        return NotImplemented
    from er2.backends.pari_backend._polynomials import polynomial_roots
    from er2.runtime import real

    reals, complexes = polynomial_roots(g, n)
    prec = real.dps_to_prec(n)
    roots: list[Any] = [real.from_fraction(r, prec) if r else 0 for r in reals]
    if complexes:
        from er2 import _lazy

        try:
            sympy = _lazy.sympy()
        except ModuleNotFoundError:
            raise _lazy.missing(
                "`nroots()` of a polynomial with complex roots"
            ) from None
        roots += [
            sympy.Float(sympy.Rational(re.numerator, re.denominator), n)
            + sympy.Float(sympy.Rational(im.numerator, im.denominator), n)
            * sympy.I
            for re, im in complexes
        ]
    return roots


def _number(value):
    """Whether ``value`` is an exact number (not a RationalFunction)."""
    return isinstance(value, (int, Fraction)) and not isinstance(value, bool)


def interpolate(data: Any, x: Any) -> Any:
    """Return the polynomial through rational points, as SymPy's.

    ``data`` is ``[(x_k, y_k), ...]`` or ``[y_1, y_2, ...]`` (at
    ``x = 1, 2, ...``).  The interpolating polynomial is unique, so
    PARI's ``polinterpolate`` gives SymPy's answer.
    """
    if not (is_symbol(x) and isinstance(data, (list, tuple)) and data):
        return NotImplemented
    xs: Any
    ys: Any
    if all(isinstance(d, (list, tuple)) and len(d) == 2 for d in data):
        xs, ys = zip(*data, strict=True)
    else:
        xs, ys = range(1, len(data) + 1), data
    if not all(map(_number, (*xs, *ys))) or len(set(xs)) != len(xs):
        return NotImplemented
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    g = PARI.polinterpolate(
        [_pari(v) for v in xs], [_pari(v) for v in ys], _variable(x)
    )
    return rational._wrap(g)


def summation(f: Any, *limits: Any) -> Any:
    """Return ``sum(f, k = a..b)`` for a polynomial ``f`` in ``k``.

    PARI's ``sumformal`` gives ``F`` with ``F(n) = sum(f, k = 1..n)``,
    and the sum is ``F(b) - F(a - 1)``, which is also SymPy's convention
    when ``b < a`` (Karr's).  ``a`` and ``b`` may be symbols.
    """
    if len(limits) != 1 or not isinstance(limits[0], (list, tuple)):
        return NotImplemented
    if len(limits[0]) != 3 or not is_symbol(limits[0][0]):
        return NotImplemented
    k, a, b = limits[0]
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    g, kv = _pari(f), _variable(k)
    if any(PARI.denominator(g, v) != 1 for v in PARI.variables(g)):
        return NotImplemented  # sumformal needs a polynomial
    if str(PARI.simplify(g).type()) not in ("t_POL", "t_INT", "t_FRAC"):
        return NotImplemented
    F = PARI.sumformal(g, kv)  # noqa: N806 (the antidifference)
    return rational._wrap(
        PARI.subst(F, kv, _pari(b)) - PARI.subst(F, kv, _pari(a) - 1)
    )
