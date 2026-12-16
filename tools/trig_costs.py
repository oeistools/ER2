# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Measurements for the D27 proposal (docs/TRIG_PROPOSAL.md).

Trigonometric expressions through Euler's formula: with ``z = e^(ix)``,
``sin x = (z - 1/z)/(2i)`` and ``cos x = (z + 1/z)/2``, so a polynomial
in ``sin x`` and ``cos x`` is a Laurent polynomial in ``z`` over Q(i),
which PARI computes natively.  This script times, for a few jobs, SymPy
against PARI on the z form, and the conversion back to ``sin(kx)`` and
``cos(kx)`` that printing would need.

Run: ``uv run python tools/trig_costs.py``.  SymPy's cache is cleared
before each SymPy call, so its times are not answers from the cache.
"""

import timeit

import cypari2
import sympy

PARI = cypari2.Pari()
X = sympy.Symbol("x")
Z, IMAG = PARI("z"), PARI("I")


def best(function, number):
    """Return the best seconds per call of ``function``."""
    return min(timeit.repeat(function, number=number, repeat=3)) / number


def uncached(function):
    """Return ``function`` with SymPy's cache cleared before each call."""

    def call():
        sympy.core.cache.clear_cache()
        return function()

    return call


def sin(k=1):
    """Return ``sin(kx)`` in the z form."""
    return (Z**k - Z ** (-k)) / (2 * IMAG)


def cos(k=1):
    """Return ``cos(kx)`` in the z form."""
    return (Z**k + Z ** (-k)) / 2


def to_sympy(g):
    """Return a real Laurent polynomial in z as ``sum a cos(kx) + b sin(kx)``.

    ``c_k z^k + c_-k z^-k = (c_k + c_-k) cos(kx) + i (c_k - c_-k) sin(kx)``.
    """
    num, den = PARI.numerator(g), PARI.denominator(g)
    shift = int(PARI.poldegree(den, Z))  # den is z^shift (times a constant)
    scale = PARI.pollead(den, Z)
    coefficients = {}
    for k in range(int(PARI.poldegree(num, Z)) + 1):
        c = PARI.polcoef(num, k, Z) / scale
        if c != 0:
            coefficients[k - shift] = c
    terms = []
    for k in sorted({abs(k) for k in coefficients}):
        plus, minus = coefficients.get(k, 0), coefficients.get(-k, 0)
        if k == 0:
            terms.append(sympy.Rational(str(plus)))
            continue
        a, b = plus + minus, IMAG * (plus - minus)
        for value, head in ((a, sympy.cos), (b, sympy.sin)):
            if value != 0:
                terms.append(sympy.Rational(str(value)) * head(k * X))
    return sympy.Add(*terms)


def main():
    """Print one Markdown table of the measurements."""
    s, c = sympy.sin(X), sympy.cos(X)
    jobs = [
        (
            "identity (sin x + cos x)^8 - (1 + sin 2x)^4 = 0",
            uncached(
                lambda: sympy.trigsimp(
                    (s + c) ** 8 - (1 + sympy.sin(2 * X)) ** 4
                )
            ),
            "`trigsimp`",
            lambda: (sin() + cos()) ** 8 - (1 + sin(2)) ** 4,
        ),
        (
            "identity sin 3x - (3 sin x - 4 sin^3 x) = 0",
            uncached(
                lambda: sympy.simplify(sympy.sin(3 * X) - 3 * s + 4 * s**3)
            ),
            "`simplify`",
            lambda: sin(3) - 3 * sin() + 4 * sin() ** 3,
        ),
        (
            "linearize sin^5 x cos^4 x",
            uncached(lambda: sympy.fu(s**5 * c**4)),
            "`fu`",
            lambda: to_sympy(sin() ** 5 * cos() ** 4),
        ),
        (
            "expand (sin x + 2 cos 3x)^6 in sin(kx), cos(kx)",
            uncached(
                lambda: sympy.fu(sympy.expand((s + 2 * sympy.cos(3 * X)) ** 6))
            ),
            "`fu(expand)`",
            lambda: to_sympy((sin() + 2 * cos(3)) ** 6),
        ),
    ]
    print("| Job | SymPy | SymPy time | PARI (z form) | × |")
    print("| --- | --- | ---: | ---: | ---: |")
    for label, reference, name, ours in jobs:
        a, b = best(reference, 1), best(ours, 200)
        times = f"{a * 1e3:.1f} ms | {b * 1e6:.0f} µs | {a / b:.0f}"
        print(f"| {label} | {name} | {times} |")
    print()
    g = sin() ** 5 * cos() ** 4
    print("sin^5 cos^4 =", to_sympy(g))
    print("SymPy fu    =", sympy.fu(s**5 * c**4))
    print("zero test:", (sin() + cos()) ** 2 - 1 - sin(2) == 0)


if __name__ == "__main__":
    main()
