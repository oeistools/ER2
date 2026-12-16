# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Does SymPy's ``nroots`` give correctly rounded values? (ARCHITECTURE §3.4).

For random polynomials, compares each real and imaginary part that
``sympy.Poly.nroots(n=15)`` returns with the exact root (PARI's
``polroots`` with 40 extra digits, as a rational) rounded to 15 digits.
Run: ``uv run python tools/rounding_check.py``.
"""

import random

import cypari2
import sympy

PARI = cypari2.Pari()
X = sympy.Symbol("x")
DIGITS = 15
POLYNOMIALS = 40


def exact_roots(f, digits):
    """Return PARI's roots with 40 extra digits, as exact rationals."""
    pol = PARI(0)
    xv = PARI("x")
    for k, c in enumerate(reversed(sympy.Poly(f, X).all_coeffs())):
        pol += int(c) * xv**k
    scale = 10 ** (digits + 30)
    out = []
    for r in PARI.polroots(pol, precision=int((digits + 40) * 3.33)):
        re = sympy.Rational(int(PARI.round(PARI.real(r) * scale)), scale)
        im = sympy.Rational(int(PARI.round(PARI.imag(r) * scale)), scale)
        out.append((re, im))
    return out


def main():
    """Print how many components differ from the correctly rounded value."""
    rnd = random.Random(3)
    differ = total = 0
    for _ in range(POLYNOMIALS):
        f = sum(rnd.randint(-9, 9) * X**k for k in range(8)) + X**8
        exact = exact_roots(f, DIGITS)
        for v in sympy.Poly(f, X).nroots(n=DIGITS):
            re, im = sympy.re(v), sympy.im(v)
            near = min(
                exact,
                key=lambda p: abs(float(p[0] - re)) + abs(float(p[1] - im)),
            )
            for got, true in ((re, near[0]), (im, near[1])):
                if true == 0:
                    continue
                total += 1
                correct = sympy.Float(true, DIGITS)  # rounded to nearest
                if str(sympy.Float(got, DIGITS)) != str(correct):
                    differ += 1
                    print("SymPy", got, "| correctly rounded", correct)
    print(
        f"{differ} of {total} components differ from the correctly "
        f"rounded value at n={DIGITS}"
    )


if __name__ == "__main__":
    main()
