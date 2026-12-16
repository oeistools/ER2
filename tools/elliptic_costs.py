# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Measurements for the D29 proposal (docs/ELLIPTIC_PROPOSAL.md).

SymPy has a small ``EllipticCurve`` (``sympy.ntheory.elliptic_curve``):
discriminant, j-invariant, torsion points, the number of points over
F_p by enumeration, and ``rank`` (which raises NotImplementedError).
PARI has the whole theory (``ellinit`` and ~120 ``ell*`` functions).
This script times the jobs both can do and lists those only PARI can.
Run: ``uv run python tools/elliptic_costs.py``.
"""

import timeit

import cypari2
from sympy.ntheory.elliptic_curve import EllipticCurve

PARI = cypari2.Pari()


def best(function, number=1):
    """Return the best seconds per call of ``function``."""
    return min(timeit.repeat(function, number=number, repeat=3)) / number


def main():
    """Print one Markdown table."""
    rows = []
    # y^2 = x^3 - x + 1 over Q, and over F_p
    curve = [0, 0, 0, -1, 1]
    rows.append(
        (
            "torsion points over Q",
            lambda: EllipticCurve(-1, 1).torsion_points(),
            lambda: PARI.elltors(PARI.ellinit(curve)),
        )
    )
    p = 10007
    rows.append(
        (
            f"number of points over F_{p}",
            lambda: EllipticCurve(-1, 1, modulus=p).order,
            lambda: PARI.ellcard(PARI.ellinit(curve, p)),
        )
    )
    print("| Job | SymPy | PARI | × |")
    print("| --- | ---: | ---: | ---: |")
    for label, s, p_ in rows:
        a, b = best(s), best(p_, 20)
        print(
            f"| {label} | {a * 1e3:.1f} ms | {b * 1e3:.3f} ms | {a / b:.0f} |"
        )
    q = 1000003  # SymPy counts the points one by one: not measured
    t = best(lambda: PARI.ellcard(PARI.ellinit(curve, q)), 20)
    print(
        f"| number of points over F_{q} | (minutes) | {t * 1e3:.3f} ms | — |"
    )
    e = PARI.ellinit(curve)
    print()
    print("Only PARI (y^2 = x^3 - x + 1):")
    print("  conductor", PARI.ellglobalred(e)[0])
    print("  analytic rank", PARI.ellanalyticrank(e)[0])
    print("  rank bounds and points (ellrank)", PARI.ellrank(e)[:2])
    print("  L(E, 1)", PARI.lfun(e, 1))
    print(
        "  a_p, p < 20",
        [int(PARI.ellap(e, pr)) for pr in (2, 3, 5, 7, 11, 13, 17, 19)],
    )
    try:
        EllipticCurve(-1, 1).rank
    except Exception as err:  # SymPy has no rank
        print("  SymPy rank:", type(err).__name__)


if __name__ == "__main__":
    main()
