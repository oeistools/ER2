# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Measurements for the D28 proposal (docs/EXP_PROPOSAL.md).

Exponentials and hyperbolic functions through ``w = e^x``:
``exp(kx) = w^k``, ``sinh x = (w - 1/w)/2``, ``cosh x = (w + 1/w)/2``,
so a rational expression in them is a rational function in ``w`` over
Q, which PARI computes natively (as D27 does with ``z = e^(ix)``).  This
script times SymPy against PARI on the w form for a few jobs.

Run: ``uv run python tools/exp_costs.py``.  SymPy's cache is cleared
before each SymPy call.
"""

import timeit

import cypari2
import sympy

PARI = cypari2.Pari()
X = sympy.Symbol("x")
W, XV = PARI("w"), PARI("x")


def best(function, number):
    """Return the best seconds per call of ``function``."""
    return min(timeit.repeat(function, number=number, repeat=3)) / number


def uncached(function):
    """Return ``function`` with SymPy's cache cleared before each call."""

    def call():
        sympy.core.cache.clear_cache()
        return function()

    return call


def sinh(k=1):
    """Return ``sinh(kx)`` in the w form."""
    return (W**k - W ** (-k)) / 2


def cosh(k=1):
    """Return ``cosh(kx)`` in the w form."""
    return (W**k + W ** (-k)) / 2


def integrate_poly_exp(p, k):
    """Return ``∫ p(x) e^(kx) dx`` in closed form (parts), in the w form."""
    term, sign, power = PARI(0), 1, PARI(k)
    while p != 0:
        term = term + sign * p / power
        p, sign, power = PARI.deriv(p, XV), -sign, power * k
    return term * W**k


def main():
    """Print one Markdown table of the measurements."""
    sh, ch = sympy.sinh(X), sympy.cosh(X)
    jobs = [
        (
            "identity cosh^2 x - sinh^2 x = 1",
            uncached(lambda: sympy.simplify(ch**2 - sh**2)),
            "`simplify`",
            lambda: cosh() ** 2 - sinh() ** 2,
        ),
        (
            "identity tanh 2x = 2 tanh x / (1 + tanh^2 x)",
            uncached(
                lambda: sympy.simplify(
                    sympy.tanh(2 * X)
                    - 2 * sympy.tanh(X) / (1 + sympy.tanh(X) ** 2)
                )
            ),
            "`simplify`",
            lambda: (
                sinh(2) / cosh(2)
                - 2 * (sinh() / cosh()) / (1 + (sinh() / cosh()) ** 2)
            ),
        ),
        (
            "expand (e^x + sinh 2x)^6",
            uncached(
                lambda: sympy.expand(
                    (sympy.exp(X) + sympy.sinh(2 * X)).rewrite(sympy.exp) ** 6
                )
            ),
            "`expand(rewrite(exp))`",
            lambda: (W + sinh(2)) ** 6,
        ),
        (
            "integrate x^3 e^(2x) cosh x",
            uncached(lambda: sympy.integrate(X**3 * sympy.exp(2 * X) * ch, X)),
            "`integrate`",
            lambda: (
                integrate_poly_exp(XV**3 / 2, 3)
                + integrate_poly_exp(XV**3 / 2, 1)
            ),
        ),
    ]
    print("| Job | SymPy | SymPy time | PARI (w form) | × |")
    print("| --- | --- | ---: | ---: | ---: |")
    for label, reference, name, ours in jobs:
        a, b = best(reference, 1), best(ours, 200)
        times = f"{a * 1e3:.1f} ms | {b * 1e6:.0f} µs | {a / b:.0f}"
        print(f"| {label} | {name} | {times} |")
    print()
    print("zero tests:", cosh() ** 2 - sinh() ** 2 == 1)


if __name__ == "__main__":
    main()
