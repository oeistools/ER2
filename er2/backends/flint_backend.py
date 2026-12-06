# (c) ER2 2026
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
PARI's, in the same type (``tests/test_flint.py`` compares them on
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
