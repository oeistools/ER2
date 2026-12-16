# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
r"""Elliptic curves over Q and over F_p, computed by PARI (D29).

``EllipticCurve([a1, a2, a3, a4, a6])`` (or ``EllipticCurve(a4, a6)``)
is the curve ``y^2 + a1 x y + a3 y = x^3 + a2 x^2 + a4 x + a6``.  It holds
plain data, its a-invariants (D29b, the M4 rule): every method redoes
PARI's ``ellinit``, which costs microseconds, so values pickle and
survive ``pari.set_stack``.  Points are ``E(x, y)``, with ``E.zero``
the point at infinity; ``+``, ``-`` and ``n * P`` are the group law.
``EllipticCurve(a4, a6, modulus=p)`` is the curve over F_p (as SymPy
writes it); ``E.reduce(p)`` reduces a curve over Q.

Where SymPy's ``sympy.ntheory.elliptic_curve`` also answers
(discriminant, j-invariant, torsion points) the answer is SymPy's
(D29d).  ``rank()`` returns the rank only when PARI proves it (D29c).
Over F_p, ``order()`` is the order of the group, ``#E(F_p)`` with the
point at infinity; SymPy's ``order`` counts the affine points only, one
fewer (the user's decision, 2026-11-29; ELLIPTIC_PROPOSAL.md §5).
"""

from __future__ import annotations

from fractions import Fraction

from er2.printing import latex

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any

__all__ = ["EllipticCurve", "EllipticCurvePoint"]


def _backend():
    """Return the started PARI backend (imported lazily)."""
    from er2.backends import pari_backend

    pari_backend.start()
    return pari_backend


def _exact(value):
    """Return ``value`` as an exact ER2 number, or raise TypeError."""
    from er2.runtime.numbers import normalize

    if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
        backend = _backend()
        try:
            value = backend.from_pari(backend.to_pari(value))
        except Exception:
            raise TypeError(
                f"a curve over Q needs rational numbers, not {value!r}"
            ) from None
        if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
            raise TypeError(f"not a rational number: {value!r}")
    return normalize(Fraction(value))


class EllipticCurve:
    """The elliptic curve ``y^2 + a1 xy + a3 y = x^3 + a2 x^2 + a4 x + a6``."""

    __slots__ = ("_a", "_p")

    def __init__(self, *args: Any, modulus: int = 0) -> None:
        """Build from ``[a1, a2, a3, a4, a6]``, ``[a4, a6]`` or ``a4, a6``.

        ``modulus=p`` (a prime) gives the curve over F_p; 0, over Q.
        """
        if len(args) == 1 and isinstance(args[0], (list, tuple)):
            args = tuple(args[0])
        if len(args) == 2:
            args = (0, 0, 0, *args)
        if len(args) != 5:
            raise TypeError(
                "EllipticCurve([a1, a2, a3, a4, a6]) or EllipticCurve(a4, a6)"
            )
        self._p = _modulus(modulus)
        self._a = tuple(self._reduce(_exact(a)) for a in args)
        if len(self._ell()) == 0:  # PARI's ellinit of a singular curve
            raise ValueError(f"singular curve: {self} has discriminant 0")

    # -- PARI -----------------------------------------------------------

    def _ell(self):
        """Return PARI's ``ellinit`` of the curve (redone per call, D29b)."""
        backend = _backend()
        coefficients = [backend.to_pari(a) for a in self._a]
        if self._p:
            return backend.PARI.ellinit(coefficients, self._p)
        return backend.PARI.ellinit(coefficients)

    def _reduce(self, value):
        """Return a rational number as itself (Q) or in ``[0, p)`` (F_p)."""
        if not self._p:
            return value
        value = Fraction(value)
        if value.denominator % self._p == 0:
            raise ValueError(f"{value} has no value modulo {self._p}")
        inverse = pow(value.denominator, -1, self._p)
        return value.numerator * inverse % self._p

    def _value(self, gen):
        """Return a PARI result as an ER2 value (an ``int`` mod p over F_p)."""
        backend = _backend()
        if self._p:
            return int(backend.PARI.lift(gen))
        return backend.from_pari(gen)

    def _need(self, over_q, name):
        """Raise unless the curve is over Q (``over_q``) or over F_p."""
        if bool(self._p) == over_q:
            field = "Q" if over_q else "a finite field"
            raise ValueError(f"{name}() is for curves over {field}")

    @property
    def modulus(self) -> int:
        """The characteristic: ``p`` over F_p, 0 over Q (SymPy's name)."""
        return self._p

    # -- invariants -----------------------------------------------------

    def a_invariants(self) -> list[Any]:
        """Return ``[a1, a2, a3, a4, a6]``."""
        return list(self._a)

    def discriminant(self) -> Any:
        """Return the discriminant (SymPy's and PARI's convention)."""
        return self._value(self._ell()[11])

    def j_invariant(self) -> Any:
        """Return the j-invariant."""
        return self._value(self._ell()[12])

    def conductor(self) -> Any:
        """Return the conductor (PARI's ``ellglobalred``)."""
        self._need(True, "conductor")
        return self._value(_backend().PARI.ellglobalred(self._ell())[0])

    def minimal_model(self) -> EllipticCurve:
        """Return a global minimal model (PARI's ``ellminimalmodel``)."""
        self._need(True, "minimal_model")
        model = _backend().PARI.ellminimalmodel(self._ell())
        return EllipticCurve([self._value(model[i]) for i in range(5)])

    # -- the group --------------------------------------------------------

    @property
    def zero(self) -> EllipticCurvePoint:
        """The point at infinity, the identity of the group."""
        return EllipticCurvePoint(self, None)

    def __call__(self, x: Any, y: Any) -> EllipticCurvePoint:
        """Return the point ``(x, y)``, which must lie on the curve."""
        point = EllipticCurvePoint(
            self, (self._reduce(_exact(x)), self._reduce(_exact(y)))
        )
        backend = _backend()
        if not backend.PARI.ellisoncurve(self._ell(), point._pari()):
            raise ValueError(f"({x}, {y}) is not on {self}")
        return point

    def torsion_points(self) -> list[EllipticCurvePoint]:
        """Return the points of finite order, as SymPy lists them.

        The point at infinity first, then by ``x`` increasing and, for
        the same ``x``, by ``y`` decreasing (D29d).  SymPy's
        ``torsion_points`` gives the same list on short Weierstrass curves
        but is wrong in the general form (a1, a2 or a3 nonzero): it lists
        points of infinite order and misses torsion points.  This is
        PARI's ``elltors``, right in both (ARCHITECTURE D29).
        """
        self._need(True, "torsion_points")
        backend = _backend()
        e = self._ell()
        order, _, generators = backend.PARI.elltors(e)
        points: set[Any] = {None}
        frontier: list[Any] = [None]
        gens = [tuple(self._value(c) for c in g) for g in generators]
        while frontier:  # close the subgroup the generators span
            new: list[Any] = []
            for p in frontier:
                for g in gens:
                    q = self._add(p, g)
                    if q not in points:
                        points.add(q)
                        new.append(q)
            frontier = new
        if len(points) != int(order):
            raise ArithmeticError("torsion subgroup not closed")
        finite = sorted(
            (p for p in points if p is not None), key=lambda p: (p[0], -p[1])
        )
        return [self.zero] + [EllipticCurvePoint(self, p) for p in finite]

    def _add(self, p, q):
        """Return ``p + q`` of coordinate pairs (None at infinity)."""
        backend = _backend()
        s = backend.PARI.elladd(self._ell(), _point_pari(p), _point_pari(q))
        return self._coordinates(s)

    def _coordinates(self, gen):
        """Return a PARI point as a coordinate pair, or None at infinity."""
        if len(gen) == 1:
            return None
        return (self._value(gen[0]), self._value(gen[1]))

    # -- over F_p ---------------------------------------------------------

    def order(self) -> int:
        """Return ``#E(F_p)``, the order of the group (PARI's ``ellcard``).

        It counts the point at infinity: SymPy's ``order`` is one fewer
        (the affine points only).
        """
        self._need(False, "order")
        return int(_backend().PARI.ellcard(self._ell()))

    def group_structure(self) -> list[int]:
        """Return ``[d1]`` or ``[d1, d2]``: ``E(F_p) = Z/d1 x Z/d2``."""
        self._need(False, "group_structure")
        return [int(d) for d in _backend().PARI.ellgroup(self._ell())]

    def points(self) -> list[EllipticCurvePoint]:
        """Return all the points over F_p: ``O``, then by ``(x, y)``.

        By enumeration of ``x`` (PARI's ``ellordinate``), so it is meant
        for small ``p``; ``order()`` counts them for any ``p``.
        """
        self._need(False, "points")
        backend = _backend()
        e = self._ell()
        found = []
        for x in range(self._p):
            for y in backend.PARI.ellordinate(e, x):
                found.append((x, int(backend.PARI.lift(y))))
        return [self.zero] + [
            EllipticCurvePoint(self, c) for c in sorted(found)
        ]

    # -- reduction and L-function (over Q) --------------------------------

    def reduce(self, p: int) -> EllipticCurve:
        """Return this model reduced modulo the prime ``p``.

        Raises ``ValueError`` if it is singular modulo ``p`` (bad
        reduction of this model).
        """
        self._need(True, "reduce")
        return EllipticCurve(list(self._a), modulus=p)

    def ap(self, p: int) -> int:
        """Return the trace of Frobenius ``a_p`` (PARI's ``ellap``)."""
        self._need(True, "ap")
        return int(_backend().PARI.ellap(self._ell(), _modulus(p)))

    def count_points(self, p: int) -> int:
        """Return ``#E(F_p)`` of the reduction: ``p + 1 - a_p``."""
        return self.reduce(p).order()

    def lseries(self, s: Any) -> Any:
        """Return ``L(E, s)`` (PARI's ``lfun``), a real number."""
        self._need(True, "lseries")
        backend = _backend()
        return backend.from_pari(
            backend.PARI.lfun(self._ell(), backend.to_pari(s))
        )

    def rank(self) -> int:
        """Return the rank, when PARI proves it (D29c).

        ``ellrank`` gives lower and upper bounds; if they differ, the rank
        is not known and this raises ``ValueError`` with them
        (``rank_bounds()``; ``analytic_rank()`` is numerical).
        """
        self._need(True, "rank")
        low, high = self.rank_bounds()
        if low != high:
            raise ValueError(
                f"the rank of {self} is not proven: between {low} and "
                f"{high} (rank_bounds())"
            )
        return low

    def rank_bounds(self) -> tuple[int, int]:
        """Return ``(lower, upper)`` bounds for the rank (``ellrank``)."""
        self._need(True, "rank_bounds")
        result = _backend().PARI.ellrank(self._ell())
        return int(result[0]), int(result[1])

    def analytic_rank(self) -> int:
        """Return the analytic rank: numerical, from the L-function."""
        self._need(True, "analytic_rank")
        return int(_backend().PARI.ellanalyticrank(self._ell())[0])

    # -- equality, printing, pickling ------------------------------------

    def __eq__(self, other: object) -> bool:
        """Equal when the a-invariants are (the same equation)."""
        if not isinstance(other, EllipticCurve):
            return NotImplemented
        return self._a == other._a and self._p == other._p

    def __hash__(self) -> int:
        """Hash the a-invariants and the field."""
        return hash(("EllipticCurve", self._a, self._p))

    def _sides(self):
        """Return the two sides of the equation as SymPy expressions."""
        from er2 import _lazy

        sympy = _lazy.sympy()
        x, y = sympy.symbols("x y")
        a1, a2, a3, a4, a6 = (
            sympy.Rational(Fraction(a).numerator, Fraction(a).denominator)
            for a in self._a
        )
        return (
            y**2 + a1 * x * y + a3 * y,
            x**3 + a2 * x**2 + a4 * x + a6,
        )

    def __repr__(self) -> str:
        """Return the equation: ``y^2 = x^3 - x + 1``."""
        from er2.printing import er2_str

        left, right = self._sides()
        field = f" over F_{self._p}" if self._p else ""
        return f"{er2_str(left)} = {er2_str(right)}{field}"

    __str__ = __repr__

    def _latex(self, printer: Any) -> str:
        """Return the LaTeX of the equation."""
        left, right = self._sides()
        field = rf"\quad (\mathbb{{F}}_{{{self._p}}})" if self._p else ""
        return f"{printer._print(left)} = {printer._print(right)}{field}"

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto."""
        return latex(self)._repr_latex_()

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle as the a-invariants."""
        return (_curve, (list(self._a), self._p))


def _point_pari(p):
    """Return a coordinate pair (None at infinity) as a PARI point."""
    backend = _backend()
    if p is None:
        return backend.PARI([0])
    return backend.PARI([backend.to_pari(p[0]), backend.to_pari(p[1])])


def _modulus(p):
    """Return 0 (Q) or a prime ``p``; raise for anything else."""
    if isinstance(p, bool) or not isinstance(p, int) or p < 0:
        raise ValueError(f"the modulus must be 0 or a prime, not {p!r}")
    if p and not _backend().is_prime_number(p):
        raise ValueError(f"the modulus must be a prime, not {p}")
    return int(p)


def _curve(a, p):
    """Rebuild a pickled curve."""
    return EllipticCurve(a, modulus=p)


class EllipticCurvePoint:
    """A point of an ``EllipticCurve``: ``E(x, y)``, or ``E.zero``."""

    __slots__ = ("_coords", "_curve")

    def __init__(self, curve: EllipticCurve, coords: Any) -> None:
        """Make a point; use ``E(x, y)``, which checks it is on the curve."""
        self._curve, self._coords = curve, coords

    @property
    def curve(self) -> EllipticCurve:
        """The curve of the point."""
        return self._curve

    @property
    def x(self) -> Any:
        """The x-coordinate (``None`` at infinity)."""
        return None if self._coords is None else self._coords[0]

    @property
    def y(self) -> Any:
        """The y-coordinate (``None`` at infinity)."""
        return None if self._coords is None else self._coords[1]

    def is_zero(self) -> bool:
        """Whether this is the point at infinity."""
        return self._coords is None

    def _pari(self):
        """Return the point as PARI's ``[x, y]`` or ``[0]``."""
        return _point_pari(self._coords)

    def _same_curve(self, other):
        """Raise unless ``other`` is a point of the same curve."""
        if not isinstance(other, EllipticCurvePoint):
            return False
        if other._curve != self._curve:
            raise ValueError("points of different curves")
        return True

    def __add__(self, other: Any) -> Any:
        """Return ``self + other`` in the group of the curve."""
        if not self._same_curve(other):
            return NotImplemented
        coords = self._curve._add(self._coords, other._coords)
        return EllipticCurvePoint(self._curve, coords)

    def __neg__(self) -> EllipticCurvePoint:
        """Return ``-self``."""
        backend = _backend()
        gen = backend.PARI.ellneg(self._curve._ell(), self._pari())
        return EllipticCurvePoint(self._curve, self._curve._coordinates(gen))

    def __sub__(self, other: Any) -> Any:
        """Return ``self - other``."""
        if not self._same_curve(other):
            return NotImplemented
        return self + (-other)

    def __mul__(self, n: Any) -> Any:
        """Return ``n * self`` for an integer ``n``."""
        if isinstance(n, bool) or not isinstance(n, int):
            return NotImplemented
        backend = _backend()
        gen = backend.PARI.ellmul(self._curve._ell(), self._pari(), int(n))
        return EllipticCurvePoint(self._curve, self._curve._coordinates(gen))

    __rmul__ = __mul__

    def order(self) -> Any:
        """Return the order of the point, or ``oo`` if it is infinite."""
        backend = _backend()
        n = int(backend.PARI.ellorder(self._curve._ell(), self._pari()))
        if n == 0:
            from er2.runtime.infinity import oo

            return oo  # ER2's (D38)
        return n

    def height(self) -> Any:
        """Return the canonical height (PARI's ``ellheight``)."""
        self._curve._need(True, "height")
        backend = _backend()
        return backend.from_pari(
            backend.PARI.ellheight(self._curve._ell(), self._pari())
        )

    def __eq__(self, other: object) -> bool:
        """Equal when on the same curve with the same coordinates."""
        if not isinstance(other, EllipticCurvePoint):
            return NotImplemented
        return self._curve == other._curve and self._coords == other._coords

    def __hash__(self) -> int:
        """Hash the curve and the coordinates."""
        return hash((self._curve, self._coords))

    def __repr__(self) -> str:
        """Return ``(x, y)``, or ``O`` at infinity (as SymPy prints it)."""
        if self._coords is None:
            return "O"
        return f"({self._coords[0]}, {self._coords[1]})"

    __str__ = __repr__

    def _latex(self, printer: Any) -> str:
        r"""Return ``\left(x, y\right)`` or ``\mathcal{O}``."""
        if self._coords is None:
            return r"\mathcal{O}"
        x, y = (printer._print(_latex_number(c)) for c in self._coords)
        return rf"\left({x}, {y}\right)"

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto."""
        return latex(self)._repr_latex_()

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle as the curve and the coordinates."""
        return (EllipticCurvePoint, (self._curve, self._coords))


def _latex_number(c):
    """Return a rational coordinate as SymPy, for its LaTeX."""
    from er2 import _lazy

    c = Fraction(c)
    return _lazy.sympy().Rational(c.numerator, c.denominator)
