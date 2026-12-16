# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""The optional FLINT engine, through python-flint (D37b).

Installed with ``pip install "er2[flint]"``.  FLINT computes some of what
PARI does several times faster (``docs/BATCH_FLINT_PROPOSAL.md``): with
it installed, dispatch sends it, end to end with ER2's conversions,

- ``det`` of an ER2 ``Matrix`` over Z (×4 at 10x10 to 50x50),
- ``rank`` of an ER2 ``Matrix`` over Z (×2–4.4),
- ``charpoly`` of a square ER2 ``Matrix`` over Z (×1.9–7.4),
- ``factor`` of an ER2 polynomial over Q in one variable (×3–9.5 over
  Z, ×5–7 with rational coefficients),
- ``gcd`` of two ER2 polynomials over Z in one variable (×2–2.8),

and every other call goes where it went before (FLINT's ``inverse``
and ``det`` over Q were measured slower or no faster).  The answers are
PARI's, in the same type (``tests/dispatch/test_flint.py`` compares them on
random input).  Without python-flint nothing here runs.  The PARI
objects of the results come from ``RationalFunction``'s own access to
PARI: backends never import each other.
"""

from __future__ import annotations

import importlib.util
import math
from fractions import Fraction

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any

_AVAILABLE: list[bool] = []


def available() -> bool:
    """Whether python-flint is installed (checked once, without importing).

    A program called ``flint.er2`` (or ``flint.py``) next to the one that
    runs would be what ``import flint`` finds, as in Python; ER2 then
    runs without FLINT, on PARI, with the same answers, instead of
    importing the user's file.
    """
    if not _AVAILABLE:
        try:
            spec = importlib.util.find_spec("flint")
        except (ImportError, ValueError):
            spec = None
        # python-flint is a package; a user's flint.er2 or flint.py is not
        _AVAILABLE.append(
            spec is not None and spec.submodule_search_locations is not None
        )
    return _AVAILABLE[0]


def det(matrix: Any) -> int:
    """Return the determinant of a square ER2 ``Matrix`` over Z."""
    import flint

    if not matrix.rows:
        return 1
    return int(flint.fmpz_mat(matrix.tolist()).det())


def _pari():
    """Return PARI, through the runtime's access (not the PARI backend)."""
    from er2.runtime import rational

    return rational._backend().PARI


def rank(matrix: Any) -> int:
    """Return the rank of an ER2 ``Matrix`` over Z."""
    import flint

    if not matrix.rows or not matrix.cols:
        return 0
    return int(flint.fmpz_mat(matrix.tolist()).rank())


def charpoly(matrix: Any, var: Any) -> Any:
    """Return ``det(var*I - matrix)`` of a square ER2 ``Matrix`` over Z."""
    import flint

    from er2.runtime import rational

    PARI = _pari()  # noqa: N806 (PARI's name)
    coefficients = flint.fmpz_mat(matrix.tolist()).charpoly().coeffs()
    return rational._wrap(
        PARI.Pol([int(c) for c in coefficients][::-1], var._pari())
    )


def _integer_polynomial(f):
    """Return ``(coefficients, variable)`` of a polynomial over Z, or None."""
    from er2.runtime import rational

    if not isinstance(f, rational.RationalFunction) or f._gen is None:
        return None
    PARI = _pari()  # noqa: N806 (PARI's name)
    g = f._pari()
    if str(g.type()) != "t_POL" or len(PARI.variables(g)) != 1:
        return None
    vector = PARI.Vec(g)
    if any(str(c.type()) != "t_INT" for c in vector):
        return None
    return [int(c) for c in vector][::-1], PARI.variable(g)


def gcd(f: Any, g: Any) -> Any:
    """Return the gcd of two ER2 polynomials over Z, as SymPy normalizes it.

    FLINT gives it with a positive leading coefficient, which is
    SymPy's (and the PARI route's) normalization.  Other values return
    ``NotImplemented``: the call goes on to PARI.
    """
    import flint

    from er2.runtime import rational

    a, b = _integer_polynomial(f), _integer_polynomial(g)
    if a is None or b is None or str(a[1]) != str(b[1]):
        return NotImplemented
    result = flint.fmpz_poly(a[0]).gcd(flint.fmpz_poly(b[0]))
    PARI = _pari()  # noqa: N806 (PARI's name)
    return rational._wrap(
        PARI.Pol([int(c) for c in result.coeffs()][::-1], a[1])
    )


def factor(f: Any, **options: Any) -> Any:
    """Factor an ER2 polynomial over Q in one variable, as ``factor`` does.

    The result is the ``FactoredForm`` PARI's route gives: the rational
    unit in front and primitive irreducible factors over Z.  Anything
    else, or options, returns ``NotImplemented``: the call goes on to
    PARI.
    """
    from er2.runtime import rational

    if set(options) == {"modulus"}:
        p = options["modulus"]
        if isinstance(p, bool) or not isinstance(p, int) or p < 2:
            return NotImplemented
        if not _pari().isprime(p):
            return NotImplemented
        return factor_mod(f, p)
    if options or not isinstance(f, rational.RationalFunction):
        return NotImplemented
    if f._gen is None:
        return NotImplemented
    PARI = _pari()  # noqa: N806 (PARI's name)
    g = f._pari()
    if str(g.type()) != "t_POL" or len(PARI.variables(g)) != 1:
        return NotImplemented
    vector = PARI.Vec(g)
    if any(str(c.type()) not in ("t_INT", "t_FRAC") for c in vector):
        return NotImplemented
    import flint

    var = PARI.variable(g)
    values = [
        Fraction(int(c.numerator()), int(c.denominator())) for c in vector
    ]
    found: Any
    if all(v.denominator == 1 for v in values):
        content, found = flint.fmpz_poly(
            [int(v) for v in values][::-1]
        ).factor()
        unit = Fraction(int(content))
    else:
        poly = flint.fmpq_poly(
            [flint.fmpq(v.numerator, v.denominator) for v in values][::-1]
        )
        rational_content, found = poly.factor()
        unit = Fraction(int(rational_content.p), int(rational_content.q))
    pieces = []
    for h, e in found:
        coefficients = [_fraction(c) for c in h.coeffs()]
        # primitive over Z with a positive leading coefficient, as PARI
        denominator = 1
        for c in coefficients:
            denominator = (
                denominator
                * c.denominator
                // math.gcd(denominator, c.denominator)
            )
        integers = [int(c * denominator) for c in coefficients]
        common = math.gcd(*integers) or 1
        if integers[-1] < 0:
            common = -common
        primitive = [n // common for n in integers]
        unit *= Fraction(common, denominator) ** int(e)
        pieces.append((PARI.Pol(primitive[::-1], var), int(e)))
    return rational.factored(f, unit, pieces)


def _fraction(c: Any) -> Fraction:
    """Return an ``fmpz`` or ``fmpq`` coefficient as a ``Fraction``."""
    if hasattr(c, "q"):
        return Fraction(int(c.p), int(c.q))
    return Fraction(int(c))


# -- more routes (2026-12-06), measured end to end against PARI's ---------


def _rational_matrix(matrix):
    """Return an ER2 ``Matrix`` over Z or Q as FLINT's ``fmpq_mat``."""
    import flint

    fmpq = flint.fmpq
    flat = [
        fmpq(e) if type(e) is int else fmpq(e.numerator, e.denominator)
        for e in matrix._flat
    ]
    return flint.fmpq_mat(matrix.rows, matrix.cols, flat)


def _er2_matrix(rows, cols, values):
    """Return FLINT's entries (row by row) as an ER2 ``Matrix``.

    FLINT keeps fractions in lowest terms with a positive denominator,
    so each becomes an ER2 ``Rational`` without another gcd.
    """
    from er2.runtime import matrix as er2_matrix
    from er2.runtime.numbers import Rational

    make = Rational._from_coprime_ints
    flat = []
    for v in values:
        if hasattr(v, "q"):
            q = int(v.q)
            flat.append(int(v.p) if q == 1 else make(int(v.p), q))
        else:
            flat.append(int(v))
    return er2_matrix.make(rows, cols, flat)


def minpoly(matrix: Any, var: Any) -> Any:
    """Return the minimal polynomial of a square ER2 ``Matrix`` over Q.

    ×4 at 5x5 to ×250 at 20x20 against PARI's, end to end.
    """
    from er2.runtime import rational

    PARI = _pari()  # noqa: N806 (PARI's name)
    if matrix._kind() == "ZZ":
        import flint

        found = flint.fmpz_mat(matrix.tolist()).minpoly()
    else:
        found = _rational_matrix(matrix).minpoly()
    coefficients = [_fraction(c) for c in found.coeffs()]
    return rational._wrap(
        PARI.Pol(
            [PARI(c.numerator) / c.denominator for c in coefficients][::-1],
            var._pari(),
        )
    )


class _EchelonBasis(list):
    """A kernel basis already in reduced echelon form (``dispatch.kernel``)."""

    echelon = True


def kernel(matrix: Any) -> list[Any]:
    """Return a basis of the right kernel of an ER2 ``Matrix`` over Q.

    FLINT's nullspace, put in reduced echelon form by FLINT's ``rref``:
    the basis every engine gives (``dispatch.kernel``).
    """
    import flint

    if not matrix.rows or not matrix.cols:
        return NotImplemented
    if matrix._kind() == "ZZ":
        rows = matrix.tolist()
    else:  # a matrix over Q has the kernel of its integer multiple
        rows = []
        for row in matrix.tolist():
            scale = math.lcm(*(getattr(e, "denominator", 1) for e in row))
            rows.append([int(e * scale) for e in row])
    space, nullity = flint.fmpz_mat(rows).nullspace()
    k, n = int(nullity), matrix.cols
    if not k:
        return _EchelonBasis()
    # the basis as rows, in reduced echelon form, by FLINT too
    columns = space.tolist()
    basis = flint.fmpq_mat(
        k, n, [columns[i][j] for j in range(k) for i in range(n)]
    )
    form = basis.rref()[0].entries()
    return _EchelonBasis(
        _er2_matrix(n, 1, form[j * n : (j + 1) * n]) for j in range(k)
    )


def rref(matrix: Any) -> tuple[Any, tuple[int, ...]]:
    """Return ``(reduced row echelon form, pivot columns)`` over Q (×16–23)."""
    form, _ = _rational_matrix(matrix).rref()
    result = _er2_matrix(matrix.rows, matrix.cols, form.entries())
    pivots = []
    for i in range(matrix.rows):
        row = result._flat[i * matrix.cols : (i + 1) * matrix.cols]
        pivot = next((j for j, v in enumerate(row) if v != 0), None)
        if pivot is None:
            break
        pivots.append(pivot)
    return result, tuple(pivots)


def smith_form(matrix: Any) -> Any:
    """Return the Smith normal form of an ER2 ``Matrix`` over Z (×2.6–4.2)."""
    import flint

    if not matrix.rows or not matrix.cols:
        return NotImplemented
    form = flint.fmpz_mat(matrix.tolist()).snf()
    return _er2_matrix(matrix.rows, matrix.cols, form.entries())


def hermite_form(matrix: Any) -> Any:
    """Return the Hermite normal form of an ER2 ``Matrix`` over Z (×2–3).

    The same matrix as PARI's ``mathnf``, whose form is by columns:
    upper triangular, its columns a basis of the lattice of the columns.
    FLINT's ``hnf`` works by rows, so it runs on the transpose of the
    matrix with its rows in reverse order; the nonzero rows of its
    result, transposed and turned half a turn, are PARI's columns
    (checked against ``mathnf`` in tests/dispatch/test_flint.py).  The
    zero matrix, whose form has no columns, keeps PARI's answer.
    """
    import flint

    from er2.runtime import matrix as er2_matrix

    rows, cols, flat = matrix._r, matrix._c, matrix._flat
    # the rows in reverse order, then FLINT's transpose (in C)
    reverse = [
        v
        for i in range(rows - 1, -1, -1)
        for v in flat[i * cols : (i + 1) * cols]
    ]
    form = flint.fmpz_mat(rows, cols, reverse).transpose().hnf()
    kept = [r for r in form.tolist() if any(r)]
    if not kept:
        from er2.backends import pari_backend

        return pari_backend.hermite_form(matrix)
    # entry (i, j) of the result, from the kept rows turned half a turn
    m = len(kept)
    entries = [
        int(kept[m - 1 - j][rows - 1 - i])
        for i in range(rows)
        for j in range(m)
    ]
    return er2_matrix.make(rows, m, entries)


def _same_variable(polynomials, x):
    """Return the integer coefficients of each polynomial in ``x``, or None."""
    found = [_integer_polynomial(p) for p in polynomials]
    if any(f is None for f in found):
        return None
    name = str(x._pari()) if hasattr(x, "_pari") else str(x)
    if any(str(f[1]) != name or len(f[0]) < 2 for f in found):
        return None
    return [f[0] for f in found]


def resultant(f: Any, g: Any, x: Any = None) -> Any:
    """Return the resultant of two ER2 polynomials over Z in ``x`` (×1.7–2)."""
    import flint

    found = _same_variable((f, g), x if x is not None else f)
    if found is None:
        return NotImplemented
    a, b = found
    return int(flint.fmpz_poly(a).resultant(flint.fmpz_poly(b)))


def discriminant(f: Any, x: Any = None) -> Any:
    """Return the discriminant of an ER2 polynomial over Z (×2–2.8)."""
    import flint

    found = _same_variable((f,), x if x is not None else f)
    if found is None:
        return NotImplemented
    return int(flint.fmpz_poly(found[0]).discriminant())


def factor_mod(f: Any, p: int) -> Any:
    """Factor an ER2 polynomial over Z modulo a prime ``p`` (×2.9–4.6).

    SymPy's form, as PARI's route gives it (``_GP_FACTOR_MOD``): the
    integer content kept, the coefficients nearest to 0, and the value
    the product of what is printed, over Z.
    """
    import flint

    from er2.runtime import rational

    found = _integer_polynomial(f)
    if found is None:
        return NotImplemented
    coefficients, var = found
    if all(c % p == 0 for c in coefficients):
        return NotImplemented  # zero modulo p: SymPy's answer, as PARI's route
    content = math.gcd(*coefficients)
    primitive = [c // content for c in coefficients]
    reduced = flint.nmod_poly([c % p for c in primitive], p)
    if reduced.is_zero():
        return NotImplemented

    def centered(c):
        c = int(c)
        return c if c <= p // 2 else c - p

    unit = content * centered(reduced.leading_coefficient())
    PARI = _pari()  # noqa: N806 (PARI's name)
    value = PARI(unit)
    pieces = []
    for h, e in reduced.factor()[1]:
        lifted = PARI.Pol([centered(c) for c in h.coeffs()][::-1], var)
        value *= lifted ** int(e)
        pieces.append((lifted, int(e)))
    product = rational._wrap(value)
    if not isinstance(product, rational.RationalFunction):
        return product
    return rational.factored(product, Fraction(unit), pieces)


# Primality (2026-12-06; BATCH_FLINT_PROPOSAL.md §5, §7).
WORD = 2**64
# isprime: FLINT's ``fmpz_is_prime`` is a proof at every size (below 2^64
# deterministic BPSW, above it Pocklington, Morrison, ECPP or APRCL, and
# an error rather than a probable answer).  It is faster than PARI's
# APRCL below 2^80 (×50–120, two words certified at once) and from 2^360
# (×1.3–2, ECPP); in between they tie, and PARI keeps it.
PRIME_FAST_BELOW = 2**80
PRIME_FAST_FROM = 2**360


def isprime(n: Any) -> Any:
    """Return ``isprime`` of an ``int`` (or a ``range``), proven."""
    import flint

    if type(n) is range:
        return [bool(flint.fmpz(k).is_prime()) for k in n]
    return bool(flint.fmpz(n).is_prime())


# Arithmetic functions of 1 <= n < 2^64 (2026-12-06).  Below 2^64 FLINT's
# factorization is certain (BPSW is deterministic there), and it is ×7–55
# faster than PARI's proven one on random n near 10^18.  0 and negative n
# keep PARI's conventions (eulerphi(0) is 2, sigma(0) is an error).


def _factors(n):
    import flint

    # increasing primes, as PARI's and ER2's (FLINT's order may differ)
    return sorted((int(p), int(e)) for p, e in flint.fmpz(n).factor())


def factor_integer(n: int) -> Any:
    """Return ``factor(n)`` as an ER2 ``Factorization``."""
    from er2.runtime.factorization import Factorization

    return Factorization(_factors(n))


def phi(n: int) -> int:
    """Return Euler's totient of ``n``."""
    import flint

    return int(flint.fmpz(n).euler_phi())


def sigma(n: int, k: int = 1) -> int:
    """Return the sum of the ``k``-th powers of the divisors of ``n``."""
    import flint

    return int(flint.fmpz(n).divisor_sigma(k))


def mu(n: int) -> int:
    """Return the Moebius function of ``n``."""
    import flint

    return int(flint.fmpz(n).moebius_mu())


def numdiv(n: int) -> int:
    """Return the number of divisors of ``n``."""
    import flint

    return int(flint.fmpz(n).divisor_sigma(0))


def omega(n: int) -> int:
    """Return the number of distinct prime factors of ``n``."""
    return len(_factors(n))


def bigomega(n: int) -> int:
    """Return the number of prime factors of ``n``, with multiplicity."""
    return sum(e for _, e in _factors(n))


def issquarefree(n: int) -> bool:
    """Return whether no square of a prime divides ``n``."""
    return all(e == 1 for _, e in _factors(n))


ARITHMETIC = {
    "factor": "factor_integer",
    "phi": "phi",
    "sigma": "sigma",
    "mu": "mu",
    "numdiv": "numdiv",
    "omega": "omega",
    "bigomega": "bigomega",
    "issquarefree": "issquarefree",
}


def _flint_matrix(matrix):
    """Return an ER2 ``Matrix`` as ``fmpz_mat`` (over Z) or ``fmpq_mat``."""
    import flint

    if matrix._kind() == "ZZ":
        return flint.fmpz_mat(matrix.tolist())
    return _rational_matrix(matrix)


def matmul(a: Any, b: Any) -> Any:
    """Return the product of two ER2 matrices over Q (×2.3–2.9 over PARI)."""
    product = _flint_matrix(a) * _flint_matrix(b)
    return _er2_matrix(a.rows, b.cols, product.entries())


def solve_linear(matrix: Any, rhs: Any) -> Any:
    """Return ``v`` with ``matrix * v = rhs`` over Q (×1.3–2.5 over PARI).

    A singular matrix raises ``ZeroDivisionError``; ``dispatch`` then asks
    PARI, so the error is the one PARI's route raises.
    """
    solution = _rational_matrix(matrix).solve(_rational_matrix(rhs))
    return _er2_matrix(rhs.rows, rhs.cols, solution.entries())
