# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Audit the routes: does dispatch pick the faster engine (D34 step 6).

For every operation that has a PARI (or ER2) route and a SymPy route,
time the route ``er2.dispatch`` picks against SymPy's route on the same
ER2 value, conversions included (what a program would pay), at several
sizes.  Prints one line per case and flags those where SymPy's route is
faster by more than ``--margin`` (default 10 %).  Cases marked
``[ER2 proves]`` are not flagged: there ER2 proves primality and SymPy
only tests it (BPSW), a stronger answer the maintainer chose to keep
(2026-12-05).

    uv run python benchmarks/routes.py [--margin 0.1] [--markdown] [--write]

``--write`` rewrites docs/ROUTES.md (``make routes``).
"""

from __future__ import annotations

import argparse
import itertools
import random
import sys
import timeit
import warnings
from pathlib import Path

import sympy

from er2 import dispatch
from er2.backends import sympy_backend
from er2.runtime.matrix import Matrix
from er2.runtime.numbers import Rational
from er2.runtime.rational import symbol

warnings.simplefilter("ignore")
x, y = symbol("x"), symbol("y")
X = sympy.Symbol("x")
F = dispatch.FUNCTIONS  # every public function, the prelude's included
PROVEN = " [ER2 proves]"


def _time(call):
    """Return the best time per call in seconds (about 0.2 s of runs)."""
    n = 1
    while timeit.timeit(call, number=n) < 0.05:
        n *= 2
    return min(timeit.repeat(call, number=n, repeat=5)) / n


def _sympy(value):
    """Convert an ER2 value (matrix, polynomial, number) to SymPy."""
    return sympy_backend.to_sympy(
        value._sympy_() if hasattr(value, "_sympy_") else value
    )


def _back(value):
    """Convert SymPy's result back as ER2 does (``from_sympy``)."""
    return sympy_backend.from_sympy(value)


def _matrix(rng, n, kind):
    def entry(i, j):
        if kind == "ZZ":
            return rng.randint(-9, 9)
        if kind == "QQ":
            return Rational(rng.randint(-9, 9), rng.randint(1, 5))
        return x + rng.randint(-3, 3) if (i + j) % 2 else rng.randint(1, 4)

    return Matrix(n, n, entry)


def _polynomial(rng, degree):
    f = 0
    for k in range(degree + 1):
        f = f + rng.randint(-9, 9) * x**k
    return f + x ** (degree + 1)


def _sympy_phi(m):
    """Euler's phi from ``sympy.factorint`` (``totient`` caches)."""
    result = 1
    for p, e in sympy.factorint(m).items():
        result *= (p - 1) * p ** (e - 1)
    return result


def cases(small=False):
    """Yield ``(name, ours, sympy_route)``: two calls with the same answer.

    ``small`` keeps the small sizes only (the test runs each case once).
    """
    rng = random.Random(1)
    big = not small
    for kind, sizes in (
        ("ZZ", (2, 3, 5, 10, 20) if big else (2, 3)),
        ("QQ", (2, 3, 5, 10, 20) if big else (2, 3)),
        ("RF", (2, 3, 4) if big else (2,)),
    ):
        for n in sizes:
            a = _matrix(rng, n, kind)
            b = Matrix(n, 1, lambda i, j: rng.randint(-5, 5))
            s, sb = _sympy(a), _sympy(b)
            tag = f"{n}x{n} over {kind}"
            yield (
                f"det {tag}",
                lambda a=a: dispatch.det(a),
                lambda a=a: _back(sympy_backend.det(_sympy(a))),
            )
            yield (
                f"inverse {tag}",
                lambda a=a: dispatch.inverse(a),
                lambda a=a: _back(sympy_backend.inverse(_sympy(a))),
            )
            yield (
                f"rank {tag}",
                lambda a=a: dispatch.rank(a),
                lambda a=a: sympy_backend.rank(_sympy(a)),
            )
            yield (
                f"solve {tag}",
                lambda a=a, b=b: dispatch.solve(a, b),
                lambda a=a, b=b: _back(
                    sympy_backend.solve_linear(_sympy(a), _sympy(b))
                ),
            )
            if kind != "RF":
                yield (
                    f"charpoly {tag}",
                    lambda a=a: dispatch.charpoly(a),
                    lambda a=a: sympy_backend.charpoly(_sympy(a), X),
                )
            del s, sb
        k = Matrix(6, 6, lambda i, j: (i + 1) * (j + 1) % 5)
        yield (
            "kernel 6x6 rank 4",
            lambda: dispatch.kernel(k),
            lambda: _back(sympy_backend.kernel(_sympy(k))),
        )
    for degree in (2, 5, 12, 30) if big else (2, 5):
        f = _polynomial(rng, degree)
        g = _polynomial(rng, degree)
        tag = f"degree {degree}"
        yield (
            f"factor {tag}",
            lambda f=f: dispatch.factor(f * (f + 1)),
            lambda f=f: sympy.factor(_sympy(f * (f + 1))),
        )
        yield (
            f"gcd {tag}",
            lambda f=f, g=g: F["gcd"](f * g, f),
            lambda f=f, g=g: sympy.gcd(_sympy(f * g), _sympy(f)),
        )
        yield (
            f"resultant {tag}",
            lambda f=f, g=g: dispatch.resultant(f, g, x),
            lambda f=f, g=g: sympy.resultant(_sympy(f), _sympy(g), X),
        )
        yield (
            f"discriminant {tag}",
            lambda f=f: dispatch.discriminant(f, x),
            lambda f=f: sympy.discriminant(_sympy(f), X),
        )
        yield (
            f"factor mod 7, {tag}",
            lambda f=f: dispatch.factor(f, modulus=7),
            lambda f=f: sympy.factor(_sympy(f), modulus=7),
        )
        yield (
            f"isirreducible {tag}",
            lambda f=f: dispatch.isirreducible(f),
            lambda f=f: sympy.Poly(_sympy(f), X).is_irreducible,
        )
        yield (
            f"diff {tag}",
            lambda f=f: dispatch.diff(f, x),
            lambda f=f: sympy.diff(_sympy(f), X),
        )
        # a new input each call: SymPy caches expand, a program rarely
        # repeats one
        ks, kt = itertools.count(1), itertools.count(1)
        yield (
            f"expand (x+k)^{degree}",
            lambda d=degree, k=ks: dispatch.expand((x + next(k)) ** d),
            lambda d=degree, k=kt: sympy.expand((X + next(k)) ** d),
        )
        yield (
            f"series of 1/f, order 10, {tag}",
            lambda f=f: dispatch.series(1 / (1 + x * f), x, 0, 10),
            lambda f=f: sympy.series(1 / (1 + X * _sympy(f)), X, 0, 10),
        )
        yield (
            f"nroots {tag}",
            lambda f=f: dispatch.nroots(f, n=15),
            lambda f=f: sympy.nroots(_sympy(f), n=15),
        )
    for label, e in (
        ("log(1 + 3x + x^2)", sympy.log(1 + 3 * X + X**2)),
        ("atan(x + 2x^2)", sympy.atan(X + 2 * X**2)),
        ("exp(x) log(1 - x)", sympy.exp(X) * sympy.log(1 - X)),
        ("sin(x)/x", sympy.sin(X) / X),
    )[: 4 if big else 1]:
        yield (
            f"series of {label}, order 12",
            lambda e=e: F["series"](e, X, 0, 12),
            lambda e=e: sympy.series(e, X, 0, 12),
        )
    for n in (2, 4) if big else (3,):
        unknowns = [symbol(name) for name in "xyzw"[:n]]
        equations = [
            sum((i + 2) ** j * u for j, u in enumerate(unknowns)) - i - 1
            for i in range(n)
        ]
        yield (
            f"solve, {n} linear equations",
            lambda e=equations, u=unknowns: F["solve"](e, u),
            lambda e=equations, u=unknowns: sympy.solve(
                [_sympy(q) for q in e], [_sympy(v) for v in u]
            ),
        )
    for label, f in (
        ("1/(x^3 - 1)", 1 / (x**3 - 1)),
        (
            "(x + 3)/((x - 1)^2 (x^2 + 2x + 3))",
            (x + 3) / ((x - 1) ** 2 * (x**2 + 2 * x + 3)),
        ),
    )[: 2 if big else 1]:
        yield (
            f"integrate {label}",
            lambda f=f: F["integrate"](f, x),
            lambda f=f: sympy.integrate(_sympy(f), X),
        )
    for label, f in (
        ("1/((x - 1)(2x + 1))", 1 / ((x - 1) * (2 * x + 1))),
        (
            "(x + 3)/((x^2 + 2x + 3)(x^3 - 3x^2 - 3)^2)",
            (x + 3) / ((x**2 + 2 * x + 3) * (x**3 - 3 * x**2 - 3) ** 2),
        ),
    )[: 2 if big else 1]:
        yield (
            f"apart {label}",
            lambda f=f: F["apart"](f, x),
            lambda f=f: sympy.apart(_sympy(f), X),
        )
    for k in (2, 5) if big else (2,):
        f = (x**3 - k**3) / (x**2 - k**2)
        yield (
            f"limit (x^3 - {k}^3)/(x^2 - {k}^2) at {k}",
            lambda f=f, k=k: F["limit"](f, x, k),
            lambda f=f, k=k: _back(sympy.limit(_sympy(f), X, k)),
        )
        g = (k * x**3 + x) / (x**3 - 5)
        yield (
            f"limit ({k}x^3 + x)/(x^3 - 5) at oo",
            lambda g=g: F["limit"](g, x, sympy.oo),
            lambda g=g: _back(sympy.limit(_sympy(g), X, sympy.oo)),
        )
    for size in (10, 30, 100) if big else (10,):
        terms = [rng.randint(-99, 99) for _ in range(size)]
        yield (
            f"generating_function, {size} terms",
            lambda t=terms: F["generating_function"](t, x),
            lambda t=terms: sympy_backend.generating_function(
                [sympy.Integer(v) for v in t], X
            ),
        )
    for n in (10**6 + 3, 2**61 - 1, 10**30 + 57)[: 3 if big else 2]:
        # a new input each call (SymPy caches totient), the same on both
        # sides: primes from n and the odd number after each, half and
        # half (runs of consecutive integers are nearly all composite and
        # hide what a prime costs)
        values = []
        p = n
        for _ in range(100):
            p = sympy.nextprime(p)
            values += [int(p), int(p) + 2]

        def fresh(values=values):
            k = itertools.cycle(values)
            return lambda: next(k)

        for name, ours, theirs in (
            ("isprime", F["isprime"], sympy.isprime),
            ("phi", F["phi"], _sympy_phi),
            (
                "factor",
                lambda m: dispatch.factor(12 * m),
                lambda m: sympy.factorint(12 * m),
            ),
        ):
            a, b = fresh(), fresh()
            # above 2^64 ER2 proves primality (APRCL) and SymPy does not:
            # not the same answer, so not a route to take (2026-12-05)
            proven = PROVEN if n >= 2**64 else ""
            yield (
                f"{name}(m), m from {n}{proven}",
                lambda f=ours, a=a: f(a()),
                lambda f=theirs, b=b: f(b()),
            )


DOC = Path(__file__).resolve().parent.parent / "docs" / "ROUTES.md"

# The text above the table: Markdown, edited there (100 columns).
INTRO = Path(__file__).resolve().parent / "routes_intro.md"


def _format(seconds):
    """Return a time as ``12.3 µs`` or ``4.56 ms``."""
    if seconds >= 1:
        return f"{seconds:.2f} s"
    if seconds >= 1e-3:
        return f"{seconds * 1e3:.3g} ms"
    return f"{seconds * 1e6:.3g} µs"


def _section(name):
    if "(m)" in name:
        return "Number theory"
    if " over " in name or name.startswith("kernel"):
        return "Linear algebra"
    return "Polynomials and series"


def _write(rows, slower, margin):
    """Write docs/ROUTES.md: the text above and the measured table."""
    import platform
    from datetime import date
    from importlib.metadata import version

    lines = [INTRO.read_text(encoding="utf-8"), "## Results", ""]
    lines.append(
        f"{date.today().isoformat()}; Python {platform.python_version()}, "
        f"SymPy {sympy.__version__}, cypari2 {version('cypari2')}, "
        f"{platform.machine()}.  {len(rows)} cases; SymPy's route faster by "
        f"more than {margin:.0%} in **{len(slower)}**.  ×2.00 means the "
        "route ER2 takes is twice as fast as SymPy's."
    )
    section = None
    for name, a, b, flag in rows:
        if _section(name) != section:
            section = _section(name)
            lines += [
                "",
                f"### {section}",
                "",
                "| Case | ER2 route | SymPy route | SymPy / ER2 |",
                "|---|---|---|---|",
            ]
        note = " **SymPy faster**" if flag else ""
        lines.append(
            f"| {name} | {_format(a)} | {_format(b)} | ×{b / a:.2f}{note} |"
        )
    DOC.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {DOC}")


def main(argv=None):
    """Run the audit and print the table (``--write``: docs/ROUTES.md)."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--margin", type=float, default=0.10)
    parser.add_argument("--markdown", action="store_true")
    parser.add_argument(
        "--write", action="store_true", help="rewrite docs/ROUTES.md"
    )
    args = parser.parse_args(argv)
    slower = []
    rows = []
    for name, ours, theirs in cases():
        try:
            ours()
            theirs()
        except Exception as error:  # a case SymPy cannot do: skip it
            print(f"{name}: skipped ({type(error).__name__}: {error})")
            continue
        a, b = _time(ours), _time(theirs)
        flag = a > b * (1 + args.margin) and PROVEN not in name
        rows.append((name, a, b, flag))
        if flag:
            slower.append(name)
        if not args.markdown:
            mark = "  <-- SymPy faster" if flag else ""
            print(
                f"{name:42s} {a * 1e6:11.1f} us {b * 1e6:11.1f} us"
                f"  x{b / a:7.2f}{mark}",
                flush=True,
            )
    if args.markdown:
        print("| Case | ER2 route | SymPy route | SymPy / ER2 |")
        print("|---|---|---|---|")
        for name, a, b, flag in rows:
            note = " **SymPy faster**" if flag else ""
            times = f"{_format(a)} | {_format(b)}"
            print(f"| {name} | {times} | ×{b / a:.2f}{note} |")
    if args.write:
        _write(rows, slower, args.margin)
    print(
        f"\n{len(slower)} of {len(rows)} cases where SymPy's route is faster"
    )
    return 1 if slower else 0


if __name__ == "__main__":
    sys.exit(main())
