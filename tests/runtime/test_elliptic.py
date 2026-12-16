# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""EllipticCurve over Q on PARI (D29, step 1).

Where SymPy's ``sympy.ntheory.elliptic_curve`` answers (discriminant,
j-invariant, torsion points) the answer must be SymPy's (D29d): random
curves are compared.  Elsewhere, values PARI and the LMFDB agree on.
"""

import copy
import pickle
import random
from fractions import Fraction

import pytest
import sympy
from sympy.ntheory.elliptic_curve import EllipticCurve as SympyCurve

from er2 import prelude
from er2.preparser import compile_er2, preparse
from er2.printing import latex
from er2.runtime.elliptic import EllipticCurve, EllipticCurvePoint


def random_curve(rnd):
    """Return a nonsingular curve and SymPy's, with small coefficients."""
    while True:
        a = [rnd.randint(-3, 3) for _ in range(3)] + [
            rnd.randint(-9, 9),
            rnd.randint(-9, 9),
        ]
        try:
            ours = EllipticCurve(a)
        except ValueError:  # singular
            continue
        a1, a2, a3, a4, a6 = a
        return ours, SympyCurve(a4, a6, a1=a1, a2=a2, a3=a3)


@pytest.mark.parametrize("seed", range(30))
def test_same_answer_as_sympy(seed):
    """Discriminant and j always; torsion points on short Weierstrass curves.

    SymPy's ``torsion_points`` is wrong for the general form (a1, a2 or a3
    nonzero): it lists points of infinite order and misses torsion points
    (decision of the user, 2026-11-29: ER2 gives the correct answer;
    ARCHITECTURE D29).  There, ``test_torsion_of_general_curves`` checks
    ER2 against PARI's orders instead.
    """
    rnd = random.Random(seed)
    ours, theirs = random_curve(rnd)
    assert ours.discriminant() == theirs.discriminant
    assert ours.j_invariant() == theirs.j_invariant
    while True:  # a short Weierstrass curve y^2 = x^3 + a x + b
        a, b = rnd.randint(-30, 30), rnd.randint(-30, 30)
        if 4 * a**3 + 27 * b**2:
            break
    assert [str(p) for p in EllipticCurve(a, b).torsion_points()] == [
        str(p) for p in SympyCurve(a, b).torsion_points()
    ]


@pytest.mark.parametrize("seed", range(30))
def test_torsion_of_general_curves(seed):
    """Every point has finite order and they are all of the torsion."""
    ours, _ = random_curve(random.Random(seed))
    points = ours.torsion_points()
    assert points[0] == ours.zero and len(set(points)) == len(points)
    n = len(points)
    for p in points:
        assert p.order() != sympy.oo and n % p.order() == 0
    for p in points:
        for q in points:
            assert p + q in points


def test_sympy_torsion_bug_is_pinned():
    """The premise of the decision: SymPy lists a point of infinite order.

    SymPy issues #31160 (orders) and #31417 (missing torsion points).
    """
    curve = SympyCurve(-5, -3, a1=-2, a2=-1, a3=0)
    listed = [str(p) for p in curve.torsion_points()]
    assert "(-1, 0)" in listed  # SymPy's answer
    e = EllipticCurve([-2, -1, 0, -5, -3])
    assert e(-1, 0).order() == sympy.oo  # it is not a torsion point
    assert [str(p) for p in e.torsion_points()] == ["O"]


def test_printing_and_latex():
    e = EllipticCurve(-1, 1)
    assert str(e) == "y^2 = x^3 - x + 1"
    assert latex(e) == "y^{2} = x^{3} - x + 1"
    g = EllipticCurve([0, 0, 1, -7, 6])
    assert str(g) == "y^2 + y = x^3 - 7*x + 6"
    p = EllipticCurve(0, 1)(2, 3)
    assert str(p) == "(2, 3)" and latex(p) == r"\left(2, 3\right)"
    assert str(p.curve.zero) == "O" and latex(p.curve.zero) == r"\mathcal{O}"
    assert e._repr_latex_() == f"${latex(e)}$"


def test_invariants_of_known_curves():
    """Values of the LMFDB: 11a3 is [0, -1, 1, 0, 0], 5077a1 has rank 3."""
    e = EllipticCurve([0, -1, 1, 0, 0])
    assert e.conductor() == 11 and e.discriminant() == -11
    assert e.rank() == 0 and len(e.torsion_points()) == 5
    big = EllipticCurve([0, 0, 1, -7, 6])
    assert big.conductor() == 5077 and big.rank() == 3
    assert big.rank_bounds() == (3, 3) and big.analytic_rank() == 3
    assert EllipticCurve(-1, 1).conductor() == 92
    m = EllipticCurve(0, 16 * 64).minimal_model()  # y^2 = x^3 + 1024
    assert m.discriminant() == EllipticCurve(0, 1).discriminant() or (
        abs(m.discriminant()) <= abs(EllipticCurve(0, 1024).discriminant())
    )


def test_group_law():
    e = EllipticCurve(0, 1)
    p, q = e(2, 3), e(0, 1)
    assert p + e.zero == p and p - p == e.zero
    assert p + q == q + p and (p + q) + p == p + (q + p)
    assert 6 * p == e.zero and p.order() == 6 and q.order() == 3
    assert -p == e(2, -3) and 2 * p == p + p and p * 3 == 3 * p
    g = EllipticCurve([0, 0, 1, -7, 6])
    r = g(0, 2)
    assert r.order() == sympy.oo and r.height() > 0
    assert 5 * r - 2 * r == 3 * r


def test_errors():
    with pytest.raises(ValueError):
        EllipticCurve(0, 0)  # singular
    with pytest.raises(ValueError):
        EllipticCurve(-1, 1)(1, 2)  # not on the curve
    with pytest.raises(TypeError):
        EllipticCurve(1.5, 1)
    with pytest.raises(ValueError):
        EllipticCurve(0, 1)(2, 3) + EllipticCurve(-1, 1)(1, 1)


def test_unproven_rank_raises_with_the_bounds(monkeypatch):
    e = EllipticCurve(-1, 1)
    monkeypatch.setattr(EllipticCurve, "rank_bounds", lambda self: (1, 3))
    with pytest.raises(ValueError, match="between 1 and 3"):
        e.rank()


def test_rational_coefficients_and_pickle():
    e = EllipticCurve(Fraction(-1, 4), Fraction(1, 8))
    assert e.a_invariants() == [0, 0, 0, Fraction(-1, 4), Fraction(1, 8)]
    assert pickle.loads(pickle.dumps(e)) == e
    p = EllipticCurve(0, 1)(2, 3)
    assert pickle.loads(pickle.dumps(p)) == p
    assert copy.deepcopy(p) == p and hash(p) == hash(copy.copy(p))


def test_in_a_program():
    ns = prelude.namespace()
    source = "E = EllipticCurve(0, 1)\nP = E(2, 3)\nn = P.order()\nQ = 2*P\n"
    exec(compile_er2(preparse(source), "<test>"), ns)
    assert ns["n"] == 6 and isinstance(ns["Q"], EllipticCurvePoint)
    assert str(ns["Q"]) == "(0, 1)"


# -- D29 step 2: over F_p, reduction, a_p, L-series -------------------------

PRIMES = [5, 7, 11, 13, 101]


@pytest.mark.parametrize("seed", range(20))
def test_over_fp_same_answer_as_sympy(seed):
    """Discriminant, j-invariant and points; SymPy's order is affine only."""
    rnd = random.Random(seed)
    p = rnd.choice(PRIMES)
    while True:
        a, b = rnd.randint(0, p - 1), rnd.randint(0, p - 1)
        if (4 * a**3 + 27 * b**2) % p:
            break
    ours, theirs = EllipticCurve(a, b, modulus=p), SympyCurve(a, b, modulus=p)
    assert ours.discriminant() == theirs.discriminant % p
    assert ours.j_invariant() == theirs.j_invariant % p
    affine = {(pt.x, pt.y) for pt in ours.points() if not pt.is_zero()}
    assert affine == {(int(x), int(y)) for x, y in theirs.points()}
    assert ours.order() == len(ours.points()) == theirs.order + 1
    d = ours.group_structure()
    assert __import__("math").prod(d) == ours.order()


def test_sympy_order_counts_affine_points_only():
    """The premise of the decision: #E(F_7) is 12, SymPy says 11."""
    assert SympyCurve(-1, 1, modulus=7).order == 11
    e = EllipticCurve(-1, 1, modulus=7)
    assert e.order() == 12 == 7 + 1 - EllipticCurve(-1, 1).ap(7)


def test_group_over_fp():
    e = EllipticCurve(-1, 1, modulus=7)
    p = e(0, 1)
    assert p.order() == 4 and 4 * p == e.zero and 5 * p == p
    assert e(-7, 8) == e(0, 1)  # coordinates reduced mod 7
    for q in e.points():
        assert e.order() % q.order() == 0
    assert str(e) == "y^2 = x^3 + 6*x + 1 over F_7"
    assert latex(e) == r"y^{2} = x^{3} + 6 x + 1\quad (\mathbb{F}_{7})"
    assert pickle.loads(pickle.dumps(e)) == e and e != EllipticCurve(-1, 1)


@pytest.mark.parametrize("seed", range(10))
def test_ap_and_reduction(seed):
    rnd = random.Random(seed)
    curve, _ = random_curve(rnd)
    disc = curve.discriminant()
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29):
        if Fraction(disc).numerator % p and Fraction(disc).denominator % p:
            assert curve.count_points(p) == p + 1 - curve.ap(p)
        else:
            with pytest.raises(ValueError):
                curve.reduce(p)


def test_lseries_and_errors():
    e = EllipticCurve([0, -1, 1, 0, 0])  # 11a3: L(E, 1) = 0.2538...
    assert abs(float(e.lseries(1)) - 0.25384186085591068) < 1e-12
    assert abs(float(EllipticCurve(-1, 1).lseries(1))) < 1e-30  # rank 1
    f = EllipticCurve(-1, 1, modulus=7)
    for method in (f.rank, f.conductor, f.torsion_points, f.analytic_rank):
        with pytest.raises(ValueError):
            method()
    with pytest.raises(ValueError):
        EllipticCurve(-1, 1).order()
    with pytest.raises(ValueError):
        EllipticCurve(-1, 1, modulus=8)  # not a prime
    with pytest.raises(ValueError):
        f(0, 1).height()
