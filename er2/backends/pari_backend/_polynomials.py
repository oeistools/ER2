# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Polynomials over Q: factorization, roots and series expansion."""

from er2 import _sympy_internals

from ._input import to_pari, variable
from ._numbers import _factor_rows
from ._start import PARI, PariError, _gp, register, sympy

register(globals())  # PARI and the GP functions, once PARI starts


def factor_extension(expr, extension):
    """Factor a univariate polynomial over Q(alpha) with PARI's ``nffactor``.

    ``extension`` is one algebraic number ``alpha`` (``sqrt(2)``, ``I``,
    ``cbrt(3)``, ``sqrt(2) + sqrt(3)``) or a list of one.  The answer is
    written as ``sympy.factor(f, extension=alpha)`` writes it: monic
    factors with coefficients in ``alpha``, the leading coefficient in
    front.  SymPy gives the minimal polynomial of ``alpha``; PARI
    factors, 15 times faster than SymPy at degree 11 to 27.
    """
    _keep_coeff = _sympy_internals.keep_coeff

    alpha = extension[0] if isinstance(extension, (list, tuple)) else extension
    alpha = sympy.sympify(alpha)
    poly = _univariate_poly(expr)
    x, xv = poly.gen, variable(poly.gen.name)
    dummy = sympy.Dummy("alpha")
    minimal = sympy.Poly(sympy.minimal_polynomial(alpha, dummy), dummy)
    t = PARI.varlower("er2_alpha")  # below x: nffactor's requirement
    field = sum(
        (
            to_pari(c) * t**k
            for k, c in enumerate(reversed(minimal.all_coeffs()))
        ),
        PARI(0),
    )
    powers = [alpha**j for j in range(minimal.degree())]
    factors = []
    for g, e in _factor_rows(PARI.nffactor(field, to_pari(expr))):
        g = PARI.lift(g)
        terms = []
        for k in range(int(PARI.poldegree(g, xv)) + 1):
            c = PARI.polcoef(g, k, xv)
            value = sympy.Add(
                *[
                    _sympy_rational(PARI.polcoef(c, j, t)) * powers[j]
                    for j in range(len(powers))
                ]
            )
            terms.append(sympy.expand(value) * x**k)
        factors.append(sympy.Add(*terms) ** e)
    return _keep_coeff(sympy.sympify(poly.LC()), sympy.Mul(*factors))


def nroots(expr, n=15):
    """Return the numerical roots of a polynomial over Q, as ``nroots``.

    PARI's ``polroots`` computes them with about 40 extra decimal digits
    (``precision=`` in bits; the global ``realprecision`` is not
    touched), and each part is rounded to nearest with ``n`` digits: the
    correctly rounded value, which is also what SymPy gives (ARCHITECTURE
    §3.4).  Real roots first, in increasing order, then the complex ones
    by real and imaginary part, as SymPy orders them.
    """
    if _univariate_poly(expr).degree() < 1:
        return []
    reals, complexes = polynomial_roots(to_pari(expr), n)

    def q(value):
        return sympy.Rational(value.numerator, value.denominator)

    # a root at 0 is SymPy's exact 0, not 0.0
    return [sympy.Float(q(re), n) if re else sympy.S.Zero for re in reals] + [
        sympy.Float(q(re), n) + sympy.Float(q(im), n) * sympy.I
        for re, im in complexes
    ]


def polynomial_roots(f, n):
    """Return the roots of a PARI polynomial over Q, for ``nroots``.

    ``(reals, complexes)``: the real roots as ``Fraction`` in increasing
    order, and the others as ``(re, im)`` pairs, sorted; each part exact
    to ``n + 30`` digits, so that rounding it to ``n`` digits gives the
    correctly rounded value.
    """
    from fractions import Fraction

    bits = int((n + 40) * 3.33) + 64
    scale = 10 ** (n + 30)
    reals, complexes = [], []
    for r in PARI.polroots(f, precision=bits):
        re = Fraction(int(PARI.round(PARI.real(r) * scale)), scale)
        im = Fraction(int(PARI.round(PARI.imag(r) * scale)), scale)
        if im == 0:
            reals.append(re)
        else:
            complexes.append((re, im))
    reals.sort()
    complexes.sort()
    return reals, complexes


def _sympy_rational(c):
    """Return a PARI rational as a SymPy ``Rational``."""
    return sympy.Rational(int(c.numerator()), int(c.denominator()))


def is_rational_univariate(expr):
    """Whether ``expr`` is a univariate polynomial over Q.

    That is the case where PARI factors much faster than SymPy.

    ``Poly`` answers both questions at once, so this does not also call
    ``is_polynomial``, which walked the expression a second time: a
    generator other than ``var`` (``Poly(sin(x), x)``) means the same
    as ``is_polynomial`` returning False.  A dispatch predicate runs
    before any work is done, so its own cost is pure overhead (§2.1).
    """
    poly = _univariate_poly(expr)
    return poly is not None and poly.domain in (sympy.ZZ, sympy.QQ)


def _univariate_poly(expr):
    """Return ``expr`` as a univariate SymPy ``Poly``, or None.

    The one place that builds it, so a caller can keep the ``Poly``
    instead of building it again (each build of a degree-12 polynomial
    costs more than PARI's whole ``factormod``).
    """
    if not isinstance(expr, sympy.Expr):
        return None
    symbols = expr.free_symbols
    if len(symbols) != 1:
        return None
    (var,) = symbols
    try:
        poly = sympy.Poly(expr, var)
    except sympy.PolynomialError:
        return None
    return poly if poly.gens == (var,) else None


def expand_series(expr):
    """Expand arithmetic on truncated power series with PARI.

    SymPy leaves ``s * t`` unevaluated, so a user writes ``expand(s * t)``
    — and SymPy's ``expand`` on series is very slow: 11 ms for two
    six-term series, 612 ms at eighty terms, against 3.9 ms and 51 ms
    here (ARCHITECTURE §2.1).  PARI's ``t_SER`` arithmetic is eager and
    truncates the way SymPy does, including when the two operands have
    different precisions.

    The tree is walked rather than converted in one call because
    ``to_pari`` cannot convert an unevaluated ``Mul``.
    """
    try:
        return from_pari(_series_tree(expr))
    except (TypeError, PariError):
        # The predicate cannot prove that every leaf converts, so this
        # is a safety net rather than a path: the answer a user gets
        # must never depend on which backend ran (CLAUDE.md).
        from er2.backends import sympy_backend

        return sympy_backend.expand(expr)


def _series_tree(node):
    """Evaluate a SymPy ``Add``/``Mul``/``Pow`` tree with PARI operands."""
    if node.is_Add:
        total = PARI(0)
        for term in node.args:
            total = total + _series_tree(term)
        return total
    if node.is_Mul:
        product = PARI(1)
        for factor in node.args:
            product = product * _series_tree(factor)
        return product
    if node.is_Pow and node.args[1].is_Integer:
        return _series_tree(node.args[0]) ** int(node.args[1])
    return to_pari(node)


def factor_polynomial(expr):
    """Factor a univariate polynomial over Q with PARI, as SymPy would.

    The result has SymPy's form, ``-(x - 1)*(x + 1)``: PARI's primitive
    factors with the rational unit kept in front.
    """
    _keep_coeff = _sympy_internals.keep_coeff

    poly = to_pari(expr)
    matrix = PARI.factor(poly)
    factors = [(sympy_form(f), e) for f, e in _factor_rows(matrix)]
    unit = from_pari(poly / PARI.factorback(matrix))
    product = sympy.Mul(*(f**e for f, e in factors))
    return _keep_coeff(sympy.sympify(unit), product)


# Last: these modules import this one, and the names are
# used only when called.
from ._output import from_pari, sympy_form  # noqa: E402

# Partial fractions over Q in one GP call (D35d): with the denominator d
# made primitive (positive leading coefficient), for each irreducible
# factor g^e of d, the numerator a of g^e is r/h mod g^e, and a in powers
# of g gives the terms a_j/g^(e - j).  [polynomial part, [[a_j, g, k]..]].
_GP_APART = _gp(
    "_GP_APART",
    "(f) -> my(n = numerator(f), d = denominator(f), c, q, r, F,"
    " out = List());"
    " c = content(d) * sign(pollead(d)); d = d / c; n = n / c;"
    " q = n \\ d; r = n % d; if(r == 0, return([q, []]));"
    " F = factor(d);"
    " for(i = 1, #F~, my(g = F[i, 1], e = F[i, 2], ge, h, a);"
    "  ge = g^e; h = d / ge; a = lift(Mod(r, ge) / Mod(h, ge));"
    "  r = (r - a * h) / ge; d = h;"
    "  for(j = 0, e - 1, my(cj = a % g); a = a \\ g;"
    "   if(cj, listput(out, [cj, g, e - j]))));"
    " [q, Vec(out)]",
)


# factor(f, modulus=p) in SymPy's form, in one GP call (the profile showed
# a dozen separate PARI calls costing three times factormod itself): the
# integer content kept, the coefficients nearest to 0 (centerlift), the
# value the product over Z.  0 when f is not a univariate polynomial over
# Z that survives modulo p, so that the caller leaves it to SymPy.
_GP_FACTOR_MOD = _gp(
    "_GP_FACTOR_MOD",
    "(g, p) -> my(v, c, h, u, F, H, E);"
    ' if(type(g) != "t_POL" || #variables(g) != 1, return(0));'
    ' v = Vec(g); for(i = 1, #v, if(type(v[i]) != "t_INT", return(0)));'
    " if(Mod(1, p) * g == 0, return(0));"
    " c = content(g); h = g / c;"
    " u = c * centerlift(pollead(Mod(1, p) * h));"
    " F = factormod(h, p); H = vector(#F~, i, centerlift(F[i, 1]));"
    " E = vector(#F~, i, F[i, 2]);"
    " [u, u * prod(i = 1, #H, H[i]^E[i]), H, E]",
)
