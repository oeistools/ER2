# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Public functions of algebra and calculus."""

from er2.backends import pari_backend
from er2.runtime.finite_field import FiniteField

from ._route import _call


def expand(expr, *args, **kwargs):
    """Expand products and powers: ``(x + 1)^2`` gives ``x^2 + 2*x + 1``."""
    return _call("expand", expr, *args, **kwargs)


def factor(obj, *args, **kwargs):
    """Factor an integer, a rational number, or an expression.

    ``factor(12)`` gives ``2^2 * 3`` (PARI); ``factor(x^2 - 1)`` gives
    ``(x - 1)*(x + 1)`` (SymPy).  For numbers, ``limit=B`` gives a
    partial factorization by trial division up to ``B`` (D7).
    ``modulus=p`` (or ``domain=GF(p)``) factors over the field ``F_p``.
    """
    return _call("factor", obj, *args, **_modulus(kwargs))


def isirreducible(obj, **options):
    """Whether a polynomial is irreducible.

    Over Q by default; ``modulus=p`` (or ``domain=GF(p)``) asks over the
    field ``F_p``: ``isirreducible(x^2 + x + 1, modulus=2)`` is true.
    A constant polynomial is not irreducible (PARI's convention).
    """
    return _call("isirreducible", obj, **_modulus(options))


def _modulus(options):
    """Turn ``domain=GF(p)`` into ``modulus=p``, PARI's own option.

    Polynomials over ``GF(p^k)`` with ``k > 1`` need coefficients that are
    field elements, which no ER2 polynomial type has yet; PARI's
    ``pari.factormod`` factors them.
    """
    domain = options.get("domain")
    if not isinstance(domain, FiniteField):
        modulus = options.get("modulus")
        if (
            isinstance(modulus, int)
            and not isinstance(modulus, bool)
            and not pari_backend.is_prime_number(modulus)
        ):
            # SymPy would fail deep inside with "zero divisor"
            raise ValueError(
                f"modulus={modulus} is not a prime: factoring is over "
                "the field F_p, so the modulus must be prime"
            )
        return options
    if domain.degree > 1:
        raise NotImplementedError(
            f"ER2 has no polynomials over {domain!r} yet; "
            "pari.raw.factormod gives PARI's own factorization"
        )
    options = dict(options)
    del options["domain"]
    options["modulus"] = int(domain.characteristic)
    return options


def simplify(expr, *args, **kwargs):
    """Return the simplest form of ``expr`` that SymPy finds."""
    return _call("simplify", expr, *args, **kwargs)


def collect(expr, syms, *args, **kwargs):
    """Collect the terms of ``expr`` by powers of ``syms``."""
    return _call("collect", expr, syms, *args, **kwargs)


def cancel(expr, *args, **kwargs):
    """Write a rational function as ``p/q`` in lowest terms."""
    return _call("cancel", expr, *args, **kwargs)


def diff(expr, *symbols, **kwargs):
    """Differentiate: ``diff(f, x)``, ``diff(f, x, 2)``, ``diff(f, x, y)``."""
    return _call("diff", expr, *symbols, **kwargs)


def integrate(expr, *limits, **kwargs):
    """Integrate: ``integrate(f, x)`` or ``integrate(f, (x, a, b))``."""
    return _call("integrate", expr, *limits, **kwargs)


def interpolate(data, x):
    """Return the polynomial in ``x`` through ``data``.

    ``data`` is a list of points ``(x_k, y_k)``, or of values ``y_k`` at
    ``x = 1, 2, ...``, as SymPy's ``interpolate``.  Rational points go to
    PARI's ``polinterpolate``.
    """
    return _call("interpolate", data, x)


def summation(f, *limits):
    """Return ``sum(f, k = a..b)``: ``summation(f, (k, a, b))``.

    A polynomial in ``k`` is summed in closed form by PARI's
    ``sumformal``; anything else by SymPy.
    """
    return _call("summation", f, *limits)


def nroots(f, n=15, maxsteps=50, cleanup=True):
    """Return the numerical roots of a polynomial, with ``n`` digits.

    A univariate polynomial over Q goes to PARI's ``polroots``, with
    SymPy's answer: the same correctly rounded values, in the same order
    (ARCHITECTURE §3.4).  Anything else, or other options, SymPy's.
    """
    if maxsteps == 50 and cleanup is True:
        return _call("nroots", f, n=n)
    return _call("nroots", f, n=n, maxsteps=maxsteps, cleanup=cleanup)


def limit(expr, var, point, dir="+"):  # noqa: A002 (SymPy's name)
    """Return the limit of ``expr`` as ``var`` tends to ``point``."""
    return _call("limit", expr, var, point, dir=dir)


def apart(expr, x=None):
    """Return the partial fraction decomposition of a rational function.

    ``apart(1/((x - 1)*(2*x + 1)), x)`` is ``-2/(3*(2*x + 1)) + 1/(3*(x -
    1))``, as SymPy's ``apart`` writes it.  Over Q in one variable it is
    computed by PARI and is still the rational function for arithmetic
    (D35d); other input goes to SymPy.
    """
    if x is None:
        return _call("apart", expr)
    return _call("apart", expr, x)


def solve(expr, *symbols, **kwargs):
    """Solve ``expr = 0`` (or an ``Eq``, or a list of them).

    ``solve(A, b)`` with two matrices solves the linear system
    ``A * v = b`` and returns ``v``.  A list of linear equations with a
    unique solution gives a dict, as SymPy's:
    ``solve([x + y - 3, x - y - 1], [x, y])`` is ``{x: 2, y: 1}``.
    """
    return _call("solve", expr, *symbols, **kwargs)


def series(expr, x=None, x0=0, n=6, dir="+"):  # noqa: A002 (SymPy's name)
    """Return the power series of ``expr`` around ``x = x0``.

    The series is truncated with an ``O((x - x0)^n)`` term.
    """
    return _call("series", expr, x, x0, n, dir)


def resultant(f, g, x=None):
    """Return the resultant of ``f`` and ``g`` with respect to ``x``.

    It is zero exactly when ``f`` and ``g`` have a common root:
    ``resultant(x^2 + 1, x^3 - 2, x)`` is ``5``.  ``x`` may be left out
    when ``f`` and ``g`` have a single variable between them.

    ER2 follows the standard definition, ``Res(f, g) = lc(f)^deg(g) *
    prod g(a)`` over the roots ``a`` of ``f``, which is PARI's.  It is
    not symmetric: ``resultant(f, g) = (-1)^(deg f * deg g) *
    resultant(g, f)``, and it differs in sign from ``sympy.resultant``
    when ``deg f < deg g`` and both degrees are odd (ARCHITECTURE §3.4).
    """
    return _call("resultant", f, g, _polynomial_variable((f, g), x))


def discriminant(f, x=None):
    """Return the discriminant of ``f`` with respect to ``x``.

    ``discriminant(x^3 + x + 1)`` is ``-31``.  It is zero exactly when
    ``f`` has a repeated root.  ``x`` may be left out when ``f`` has a
    single variable.
    """
    return _call("discriminant", f, _polynomial_variable((f,), x))


def _polynomial_variable(polynomials, x):
    """Return ``x``, or the single variable of ``polynomials``."""
    if x is not None:
        return x
    symbols = set()
    for polynomial in polynomials:
        symbols |= getattr(polynomial, "free_symbols", set())
    if len(symbols) != 1:
        raise TypeError("the variable is needed: resultant(f, g, x)")
    return symbols.pop()


def groebner(seq, *gens, order="lex", **options):
    """Return a Gröbner basis of the ideal generated by ``seq``.

    ``groebner([x^2 + y^2 - 1, x - y], x, y)`` gives
    ``[x - y, 2*y^2 - 1]``.  The monomial order is ``"lex"`` unless
    given; ``"grlex"`` and ``"grevlex"`` are the other usual ones.

    The result is SymPy's ``GroebnerBasis``, a sequence of the basis
    polynomials.  Beware that ``f in G`` is Python's list membership,
    which asks whether ``f`` is one of those polynomials; membership of
    the *ideal* is ``reduce(f, G) == 0``, or SymPy's ``G.contains(f)``.
    """
    return _call("groebner", seq, *gens, order=order, **options)


def reduce(f, basis, *gens, **options):  # noqa: A001 (the mathematical name)
    """Return the remainder of ``f`` modulo ``basis``.

    ``reduce(x^2 + y^2, G)`` is ``1`` for the basis above.  Modulo a
    Gröbner basis the remainder is the normal form of ``f``: it is zero
    exactly when ``f`` belongs to the ideal, and it does not depend on
    the order of the basis.  Modulo a plain list of polynomials the
    remainder is whatever division by them in that order leaves.

    This is not ``functools.reduce``; import that one to use it.
    """
    return _call("reduce", f, basis, *gens, **options)
