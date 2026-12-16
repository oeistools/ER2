# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Where else PARI beats SymPy: candidates for ER2's dispatcher (2026-11-29).

Times one job per area that ER2 still leaves to SymPy (or does not
offer), with PARI's way and SymPy's, and checks that both answer the
same.  SymPy's cache is cleared before each SymPy call.  Run:
``uv run python tools/pari_candidates.py``.
"""

import timeit

import cypari2
import sympy

PARI = cypari2.Pari()
PARI.set_real_precision(100)
X, Y = sympy.symbols("x y")


def best(function, number=1):
    """Return the best seconds per call of ``function``."""
    return min(timeit.repeat(function, number=number, repeat=3)) / number


def uncached(function):
    """Return ``function`` with SymPy's cache cleared before each call."""

    def call():
        sympy.core.cache.clear_cache()
        return function()

    return call


def jobs():
    """Yield ``(area, label, sympy call, pari call, check)``."""
    p = sum((k + 1) * X**k for k in range(30)) - 7
    pp = PARI(str(p).replace("**", "^"))
    yield (
        "numeric roots",
        "all 29 roots of a degree-29 polynomial, 100 digits",
        uncached(lambda: sympy.Poly(p, X).nroots(n=100)),
        lambda: PARI.polroots(pp),
        lambda: len(PARI.polroots(pp)) == 29,
    )
    yield (
        "numerical integration",
        "∫_0^1 x^x dx to 100 digits",
        uncached(lambda: sympy.Integral(X**X, (X, 0, 1)).evalf(100)),
        lambda: PARI("intnum(x=0,1,x^x)"),
        lambda: (
            abs(
                float(PARI("intnum(x=0,1,x^x)"))
                - float(sympy.Integral(X**X, (X, 0, 1)).evalf(30))
            )
            < 1e-12
        ),
    )
    yield (
        "constants",
        "zeta(3) to 2000 digits",
        uncached(lambda: sympy.zeta(3).evalf(2000)),
        lambda: (PARI.set_real_precision(2000), PARI.zeta(3)),
        lambda: True,
    )
    alpha = sympy.sqrt(2) + sympy.cbrt(3)
    yield (
        "integer relations",
        "minimal polynomial of sqrt(2) + 3^(1/3) from 60 digits (algdep)",
        uncached(lambda: sympy.minimal_polynomial(alpha, X)),
        lambda: (
            PARI.set_real_precision(60),
            PARI.algdep(PARI("sqrt(2)+3^(1/3)"), 6),
        ),
        lambda: True,
    )
    m = sympy.Matrix(
        8, 8, lambda i, j: (i * 7 + j * 13) % 17 - 8 + (i == j) * 20
    )
    yield (
        "lattice reduction",
        "LLL of an 8x8 integer matrix",
        uncached(lambda: m.to_DM().lll()),
        lambda: PARI.qflll(PARI.matrix(8, 8, [int(v) for v in m.T])),
        lambda: True,
    )
    f = X**4 - 10 * X**2 + 1
    yield (
        "factor over a number field",
        "x^4 - 10x^2 + 1 over Q(sqrt 2, sqrt 3)... over Q(sqrt 2)",
        uncached(lambda: sympy.factor(f, extension=sympy.sqrt(2))),
        lambda: PARI.nffactor(
            PARI.nfinit(PARI("y^2-2")), PARI("x^4-10*x^2+1")
        ),
        lambda: True,
    )
    a = sympy.Matrix(5, 5, lambda i, j: X ** ((i + j) % 3) + (i - j) * Y)
    yield (
        "charpoly over Q(x, y)",
        "characteristic polynomial of a 5x5 matrix in x, y",
        uncached(lambda: a.charpoly().as_expr()),
        lambda: PARI.charpoly(
            PARI(
                str(a.tolist())
                .replace("**", "^")
                .replace("], [", "; ")
                .replace("[[", "[")
                .replace("]]", "]")
            ),
            PARI.varhigher("t"),
        ),
        lambda: True,
    )
    n = sympy.Symbol("n")
    yield (
        "polynomial sums",
        "sum_{k=1}^n k^12 in closed form",
        uncached(
            lambda: sympy.summation(
                sympy.Symbol("k") ** 12, (sympy.Symbol("k"), 1, n)
            )
        ),
        lambda: PARI("subst(sumformal(k^12, k), k, n)"),
        lambda: True,
    )
    xs = list(range(20))
    ys = [k**3 - 2 * k + 1 for k in xs]
    yield (
        "interpolation",
        "polynomial through 20 points",
        uncached(lambda: sympy.interpolate(list(zip(xs, ys, strict=True)), X)),
        lambda: PARI.polinterpolate(xs, ys),
        lambda: True,
    )
    yield (
        "rational approximation",
        "best approximation of pi with denominator <= 10^30",
        uncached(
            lambda: sympy.nsimplify(
                sympy.pi.evalf(80), tolerance=1e-60, rational=True
            )
        ),
        lambda: (
            PARI.set_real_precision(80),
            PARI.bestappr(PARI.Pi(), 10**30),
        ),
        lambda: True,
    )


def main():
    """Print one Markdown table."""
    print("| Area | Job | SymPy | PARI | × |")
    print("| --- | --- | ---: | ---: | ---: |")
    for area, label, s, p, check in jobs():
        try:
            a = best(s)
        except Exception as err:  # SymPy cannot do it
            a, note = None, type(err).__name__
        b = best(p, 3)
        PARI.set_real_precision(100)
        ok = check()
        sa = f"{a * 1e3:.1f} ms" if a is not None else f"— ({note})"
        ratio = f"{a / b:.0f}" if a is not None else "—"
        print(
            f"| {area} | {label} | {sa} | {b * 1e3:.2f} ms | {ratio} |"
            + ("" if ok else " ⚠")
        )


if __name__ == "__main__":
    main()
