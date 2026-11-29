r"""Elliptic curves over Q, computed by PARI (D29).

``EllipticCurve([a1, a2, a3, a4, a6])`` (or ``EllipticCurve(a4, a6)``)
is the curve ``y^2 + a1 x y + a3 y = x^3 + a2 x^2 + a4 x + a6``.  It holds
plain data, its a-invariants (D29b, the M4 rule): every method redoes
PARI's ``ellinit``, which costs microseconds, so values pickle and
survive ``pari.set_stack``.  Points are ``E(x, y)``, with ``E.zero``
the point at infinity; ``+``, ``-`` and ``n * P`` are the group law.

Where SymPy's ``sympy.ntheory.elliptic_curve`` also answers
(discriminant, j-invariant, torsion points) the answer is SymPy's
(D29d).  ``rank()`` returns the rank only when PARI proves it (D29c).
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

    __slots__ = ("_a",)

    def __init__(self, *args: Any) -> None:
        """Build from ``[a1, a2, a3, a4, a6]``, ``[a4, a6]`` or ``a4, a6``."""
        if len(args) == 1 and isinstance(args[0], (list, tuple)):
            args = tuple(args[0])
        if len(args) == 2:
            args = (0, 0, 0, *args)
        if len(args) != 5:
            raise TypeError(
                "EllipticCurve([a1, a2, a3, a4, a6]) or EllipticCurve(a4, a6)"
            )
        self._a = tuple(_exact(a) for a in args)
        if len(self._ell()) == 0:  # PARI's ellinit of a singular curve
            raise ValueError(f"singular curve: {self} has discriminant 0")

    # -- PARI -----------------------------------------------------------

    def _ell(self):
        """Return PARI's ``ellinit`` of the curve (redone per call, D29b)."""
        backend = _backend()
        return backend.PARI.ellinit([backend.to_pari(a) for a in self._a])

    def _value(self, gen):
        """Return a PARI result as an ER2 value."""
        return _backend().from_pari(gen)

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
        return self._value(_backend().PARI.ellglobalred(self._ell())[0])

    def minimal_model(self) -> EllipticCurve:
        """Return a global minimal model (PARI's ``ellminimalmodel``)."""
        model = _backend().PARI.ellminimalmodel(self._ell())
        return EllipticCurve([self._value(model[i]) for i in range(5)])

    # -- the group --------------------------------------------------------

    @property
    def zero(self) -> EllipticCurvePoint:
        """The point at infinity, the identity of the group."""
        return EllipticCurvePoint(self, None)

    def __call__(self, x: Any, y: Any) -> EllipticCurvePoint:
        """Return the point ``(x, y)``, which must lie on the curve."""
        point = EllipticCurvePoint(self, (_exact(x), _exact(y)))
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
        backend = _backend()
        e = self._ell()
        order, _, generators = backend.PARI.elltors(e)
        points = {None}
        frontier = [None]
        gens = [tuple(self._value(c) for c in g) for g in generators]
        while frontier:  # close the subgroup the generators span
            new = []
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
        return _point_python(s)

    def rank(self) -> int:
        """Return the rank, when PARI proves it (D29c).

        ``ellrank`` gives lower and upper bounds; if they differ, the rank
        is not known and this raises ``ValueError`` with them
        (``rank_bounds()``; ``analytic_rank()`` is numerical).
        """
        low, high = self.rank_bounds()
        if low != high:
            raise ValueError(
                f"the rank of {self} is not proven: between {low} and "
                f"{high} (rank_bounds())"
            )
        return low

    def rank_bounds(self) -> tuple[int, int]:
        """Return ``(lower, upper)`` bounds for the rank (``ellrank``)."""
        result = _backend().PARI.ellrank(self._ell())
        return int(result[0]), int(result[1])

    def analytic_rank(self) -> int:
        """Return the analytic rank: numerical, from the L-function."""
        return int(_backend().PARI.ellanalyticrank(self._ell())[0])

    # -- equality, printing, pickling ------------------------------------

    def __eq__(self, other: object) -> bool:
        """Equal when the a-invariants are (the same equation)."""
        if not isinstance(other, EllipticCurve):
            return NotImplemented
        return self._a == other._a

    def __hash__(self) -> int:
        """Hash the a-invariants."""
        return hash(("EllipticCurve", self._a))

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
        return f"{er2_str(left)} = {er2_str(right)}"

    __str__ = __repr__

    def _latex(self, printer: Any) -> str:
        """Return the LaTeX of the equation."""
        left, right = self._sides()
        return f"{printer._print(left)} = {printer._print(right)}"

    def _repr_latex_(self) -> str:
        """Render as math in Jupyter and Quarto."""
        return latex(self)._repr_latex_()

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle as the a-invariants."""
        return (EllipticCurve, (list(self._a),))


def _point_pari(p):
    """Return a coordinate pair (None at infinity) as a PARI point."""
    backend = _backend()
    if p is None:
        return backend.PARI([0])
    return backend.PARI([backend.to_pari(p[0]), backend.to_pari(p[1])])


def _point_python(gen):
    """Return a PARI point as a coordinate pair, or None at infinity."""
    backend = _backend()
    if len(gen) == 1:
        return None
    return (backend.from_pari(gen[0]), backend.from_pari(gen[1]))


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
        return EllipticCurvePoint(self._curve, _point_python(gen))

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
        return EllipticCurvePoint(self._curve, _point_python(gen))

    __rmul__ = __mul__

    def order(self) -> Any:
        """Return the order of the point, or ``oo`` if it is infinite."""
        backend = _backend()
        n = int(backend.PARI.ellorder(self._curve._ell(), self._pari()))
        if n == 0:
            from er2 import _lazy

            return _lazy.sympy().oo
        return n

    def height(self) -> Any:
        """Return the canonical height (PARI's ``ellheight``)."""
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
