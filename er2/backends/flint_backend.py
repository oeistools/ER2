# (c) ER2 2026
"""The optional FLINT engine, through python-flint (D37b).

Installed with ``pip install "er2[flint]"``.  FLINT computes some of what
PARI does several times faster (``docs/BATCH_FLINT_PROPOSAL.md``): with
it installed, dispatch sends it

- ``det`` of an ER2 ``Matrix`` over Z (×4 at 10x10 to 50x50, end to end),
- ``factor`` of an ER2 polynomial over Z in one variable (×3–9.5 at
  degree 24 to 120),

and every other call goes where it went before.  The answers are PARI's
(``tests/test_flint.py`` compares them on random input), and so is their
type: an ``int``, a ``FactoredForm``.  Without python-flint nothing here
runs and nothing changes.
"""

from __future__ import annotations

import importlib.util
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


def factor(f: Any, **options: Any) -> Any:
    """Factor an ER2 polynomial over Z in one variable, as ``factor`` does.

    The result is the ``FactoredForm`` PARI's route gives (the content in
    front, the irreducible factors over Z).  Anything else, or options,
    returns ``NotImplemented``: the call goes on to PARI.
    """
    from er2.backends import pari_backend
    from er2.runtime import rational

    if options or not isinstance(f, rational.RationalFunction):
        return NotImplemented
    if f._gen is None:
        return NotImplemented
    PARI = pari_backend.PARI  # noqa: N806 (PARI's name)
    g = f._pari()
    if str(g.type()) != "t_POL" or len(PARI.variables(g)) != 1:
        return NotImplemented
    vector = PARI.Vec(g)
    if any(str(c.type()) != "t_INT" for c in vector):
        return NotImplemented  # rational coefficients: PARI's route
    import flint

    var = PARI.variable(g)
    content, factors = flint.fmpz_poly([int(c) for c in vector][::-1]).factor()
    pieces = [
        (PARI.Pol([int(c) for c in h.coeffs()][::-1], var), int(e))
        for h, e in factors
    ]
    return rational.factored(f, Fraction(int(content)), pieces)
