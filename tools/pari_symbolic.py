# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""How far native PARI/GP goes in symbolic algebra, against SymPy.

Prints what PARI answers for one example per SymPy operation ER2 uses,
then times a few that both can do.  The findings are in
``docs/PARI_SYMBOLIC.md``; run ``uv run python tools/pari_symbolic.py``
to repeat them.
"""

import time

import cypari2
import sympy as sp

# Settings
SERIES_PRECISION = 10  # terms of PARI's power series
STACK = 2 * 10**8  # bytes of PARI stack
ROUNDS_PARI, ROUNDS_SYMPY = 20, 3

pari = cypari2.Pari()
pari.allocatemem(STACK, silent=True)
pari.set_series_precision(SERIES_PRECISION)


def gp(s):
    """Return PARI's answer to ``s`` (or its error), shortened."""
    try:
        return str(pari(s))[:110]
    except Exception as e:  # noqa: BLE001 (PARI errors are the result)
        return "ERROR: " + str(e).split("\n")[0][:90]


cases = [
    ("diff rational", "deriv((x^2+1)/(x-1), x)"),
    ("diff multivariate", "deriv(x^3*y^2 + y*x, y)"),
    ("diff transcendental", "deriv(sin(x)*exp(x^2), x)"),
    ("diffop", "diffop(t^2+u, [t,u], [1, 2*t])"),
    ("integrate polynomial", "intformal(x^3 + 2*x*y, x)"),
    ("integrate 1/x", "intformal(1/x, x)"),
    ("integrate rational", "intformal(1/(x^2+1), x)"),
    ("series sin(x)", "sin(x)"),
    ("taylor multivariate", "taylor(1/(1-x-y), y, 4)"),
    ("Laurent series", "1/sin(x)"),
    ("limit", "limitnum(n->(1+1/n)^n)"),
    ("solve polynomial exactly", "nfroots(, x^3 - 6*x^2 + 11*x - 6)"),
    ("numerical roots", "polroots(x^5 - x - 1)"),
    ("symbolic linear system", "matsolve([a,1;1,a], [1;0])"),
    ("factor multivariate", "factor(x^2*y - y^3)"),
    ("factor over Q(i)", "nffactor(nfinit(t^2+1), x^2+1)"),
    ("gcd multivariate", "gcd(x^2*y - y^3, x*y + y^2)"),
    ("lcm", "lcm(x^2 - 1, x^2 + 2*x + 1)"),
    ("together/cancel", "1/(x-1) - 1/(x+1)"),
    ("simplify rational", "(x^2 - 1)/(x - 1)"),
    ("simplify trigonometric", "sin(x)^2 + cos(x)^2"),
    ("expand", "(x + y)^3"),
    ("collect", "polcoef((x + y)^3, 2, y)"),
    ("fraction", "[numerator(1/(x-1) + 1/x), denominator(1/(x-1) + 1/x)]"),
    ("degree", "poldegree(x^3*y^2 + 1, y)"),
    ("resultant", "polresultant(x^2 + y^2 - 1, x - y, x)"),
    ("discriminant", "poldisc(a*x^2 + b*x + c, x)"),
    ("groebner", "groebner([x^2 - y, y^2 - x])"),
    ("minimal_polynomial", "minpoly(Mod(t, t^4 - 10*t^2 + 1))"),
    ("minimal_polynomial numeric", "algdep(sqrt(2) + sqrt(3), 4)"),
    ("subs", "subst(x^2 + y, x, y + 1)"),
    ("det symbolic", "matdet([a,b;c,d])"),
    ("inverse image symbolic", "matinverseimage([1,x;0,1], [1;0])"),
    ("exact factorial", "30!"),
]
for name, expr in cases:
    print(f"{name:30} | {expr:45} | {gp(expr)}")

x, y, a = sp.symbols("x y a")


def t(fn, n=ROUNDS_PARI):
    """Return the mean time of ``fn()`` in microseconds."""
    fn()
    s = time.perf_counter()
    for _ in range(n):
        fn()
    return (time.perf_counter() - s) / n * 1e6


print("\nTimes (µs): PARI / SymPy")
M8 = "matrix(8,8,i,j,x^((i*j)%5)+i-j)"
pm = pari(M8)
sm = sp.Matrix(8, 8, lambda i, j: x ** (((i + 1) * (j + 1)) % 5) + i - j)
pf = pari("(x^6 - y^6)*(x+y^2)^3")
sf = (x**6 - y**6) * (x + y**2) ** 3
pr1, pr2 = pari("x^5 + y*x + 1"), pari("x^3 - y^2*x + 2")
sr1, sr2 = x**5 + y * x + 1, x**3 - y**2 * x + 2
bench = [
    (
        "det 8x8 polynomial",
        lambda: pm.matdet(),
        lambda: sm.det(method="berkowitz"),
    ),
    ("factor multivariate", lambda: pf.factor(), lambda: sp.factor(sf)),
    (
        "resultant in x",
        lambda: pr1.polresultant(pr2, pari("x")),
        lambda: sp.resultant(sr1, sr2, x),
    ),
    (
        "derivative rational",
        lambda: pari("deriv((x^5+y)/(x^2-y), x)"),
        lambda: sp.diff((x**5 + y) / (x**2 - y), x),
    ),
    (
        "series of exp(sin x), order 10",
        lambda: pari("exp(sin(x))"),
        lambda: sp.series(sp.exp(sp.sin(x)), x, 0, 10),
    ),
    (
        "gcd multivariate",
        lambda: pari("gcd((x+y)^5*(x-1), (x+y)^3*(x+2))"),
        lambda: sp.gcd((x + y) ** 5 * (x - 1), (x + y) ** 3 * (x + 2)),
    ),
]
for name, p, s in bench:
    tp, ts = t(p), t(s, ROUNDS_SYMPY)
    print(f"{name:34} {tp:10.0f} {ts:12.0f}   ×{ts / tp:,.0f}")
