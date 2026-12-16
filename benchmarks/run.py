# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Benchmarks: ER2 against raw cypari2, SymPy and plain Python (M4).

Run ``uv run python benchmarks/run.py`` to print a Markdown report, or
``--write`` to save it as ``docs/BENCHMARKS.md``.  ``--quick`` runs every
benchmark once with small inputs (the test suite uses it).

To measure an improvement, save a baseline before it and compare after:
``--json benchmarks/baseline.json`` writes the times (with the machine
and versions), and ``--compare benchmarks/baseline.json`` measures again
and prints, for each benchmark, ``now / baseline`` (below 1: faster).
``--record`` keeps every run in ``benchmarks/history/`` (with the commit),
and ``benchmarks/history.py`` turns them into the graphs of
``docs/PERFORMANCE.md``.

Each row reports the median time per call and ER2's overhead, which is
``ER2 time / reference time``.
"""

import argparse
import fractions
import importlib.metadata
import itertools
import json
import platform
import random
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cypari2
import sympy
from history import format_ratio  # benchmarks/, the script's directory

from er2 import prelude
from er2.preparser import compile_er2, preparse
from er2.runtime.numbers import Integer

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "docs" / "BENCHMARKS.md"
HISTORY = ROOT / "benchmarks" / "history"


def measure(function, quick):
    """Return the median seconds per call of ``function``."""
    function()  # warm up (caches, lazy imports)
    if quick:
        return _timed(function, 1)
    # Calibrate the number of calls so each sample takes ~0.2 s.
    calls = 1
    while _timed(function, calls) * calls < 0.2 and calls < 10**6:
        calls *= 4
    return statistics.median(_timed(function, calls) for _ in range(5))


def _timed(function, calls):
    start = time.perf_counter()
    for _ in range(calls):
        function()
    return (time.perf_counter() - start) / calls


def er2_function(source, name):
    """Compile ER2 ``source`` and return the function ``name`` from it."""
    namespace = prelude.inject({"__name__": "bench"})
    exec(compile_er2(preparse(source), "<bench>", "exec"), namespace)
    return namespace[name]


LOOP = """
def loop(n):
    s = 0
    i = 0
    while i < n:
        s = s + i * i % 7
        i = i + 1
    return s
"""


def python_loop(n):
    """Run the same loop as ``LOOP`` with plain ints."""
    s = 0
    i = 0
    while i < n:
        s = s + i * i % 7
        i = i + 1
    return s


ADD = """
def add(a, b):
    return a + b
"""


def python_add(a, b):
    """Return ``a + b`` with plain Python, as ``ADD`` does in ER2."""
    return a + b


def integer_rows(quick):
    """Rows for integer arithmetic (the D2 risk; D22 since 2026-11-26).

    ``a + b`` is a call of a function written in ER2 against the same
    function in Python: a bare ``12345 + 678`` would be folded into a
    constant by Python's compiler and time nothing.  The ``Integer``
    row keeps the cost of the class, which ER2 code no longer creates.
    """
    n = 1000 if quick else 20000
    loop = er2_function(LOOP, "loop")
    add = er2_function(ADD, "add")
    a, b = Integer(12345), Integer(678)
    return [
        (
            f"numeric loop, {n} iterations (ER2 literals)",
            measure(lambda: loop(n), quick),
            "Python `int`",
            measure(lambda: python_loop(n), quick),
        ),
        (
            "`a + b` in an ER2 function",
            measure(lambda: add(12345, 678), quick),
            "the same Python function",
            measure(lambda: python_add(12345, 678), quick),
        ),
        (
            "`Integer(a) + Integer(b)`, the explicit class",
            measure(lambda: a + b, quick),
            "`int` `a + b`",
            measure(lambda: python_add(12345, 678), quick),
        ),
    ]


def number_theory_rows(quick):
    """Rows for number theory: ER2 prelude against cypari2 and SymPy.

    Each call gets a different argument, because SymPy caches results
    (``@cacheit``) and a repeated argument would measure the cache.
    """
    pari = cypari2.Pari()
    ns = prelude.namespace()
    count = 10 if quick else 5000
    # plain ints, as an ER2 program has them since D22 (the deprecated
    # ``Integer`` class takes a slower path: phi 8.2 against 2.7 us)
    near = [123456789 + i for i in range(count)]
    mersenne = [2**127 - 1] * count  # PARI and SymPy do not cache
    primes = [2**89 - 1, 2**107 - 1, *mersenne[:1]]
    semiprimes = [(1000000007 + 2 * i) * 998244353 for i in range(count)]
    cases = [
        ("phi(n), n ≈ 1.2e8", ns["phi"], near, pari.eulerphi, sympy.totient),
        (
            "sigma(n), n ≈ 1.2e8",
            ns["sigma"],
            near,
            pari.sigma,
            sympy.divisor_sigma,
        ),
        (
            "isprime(2^127 - 1), proven",
            ns["isprime"],
            mersenne,
            pari.isprime,
            None,
        ),
        (
            "ispseudoprime (BPSW), Mersenne primes",
            ns["ispseudoprime"],
            primes,
            pari.ispseudoprime,
            sympy.isprime,
        ),
        (
            "factor(n), n ≈ 1e18 semiprime",
            ns["factor"],
            semiprimes,
            pari.factor,
            sympy.factorint,
        ),
    ]
    rows = []
    for label, er2_call, args, pari_call, sympy_call in cases:
        er2_time = measure(_cycling(er2_call, args), quick)
        plain = [int(a) for a in args]
        references = [("cypari2", pari_call), ("SymPy", sympy_call)]
        for name, call in references:
            if call is not None:
                reference = measure(_cycling(call, plain), quick)
                rows.append((label, er2_time, name, reference))
    return rows


def _cycling(function, args):
    """Return a call of ``function`` on the next argument of ``args``."""
    arguments = itertools.cycle(args)
    return lambda: function(next(arguments))


def polynomial_rows(quick):
    """Rows for ``factor`` of univariate polynomials: PARI against SymPy."""
    x = sympy.Symbol("x")
    factor = prelude.namespace()["factor"]
    rows = []
    for k in (1, 2) if quick else (1, 2, 4, 8):
        p = sympy.expand(
            sympy.prod([x**j - j for j in range(1, k + 1)])
            * (x ** (3 * k) - 1)
        )
        degree = int(sympy.degree(p, x))
        rows.append(
            (
                f"factor, degree {degree}",
                measure(lambda: factor(p), quick),
                "SymPy `factor`",
                measure(lambda: sympy.factor(p), quick),
            )
        )
    return rows


def linear_algebra_rows(quick):
    """Rows for M5 linear algebra: ER2 against cypari2 and SymPy.

    The cypari2 reference is handed a PARI matrix, so it measures the
    backend alone; ER2's time includes converting a SymPy ``Matrix``
    both ways, which is the price of one language for both engines.
    The rows marked «ER2 Matrix» take ER2's own ``Matrix``, what an ER2
    program builds with ``Matrix(...)``: dispatch may send it to FLINT,
    which reads it without the PARI conversion.
    """
    from sympy.matrices.normalforms import (
        hermite_normal_form,
        smith_normal_form,
    )

    pari = cypari2.Pari()
    ns = prelude.namespace()
    rng = random.Random(20260920)
    sizes = (4,) if quick else (10, 20)
    count = 1 if quick else 3
    rows = []

    def grid(n, singular):
        rows_ = [[rng.randint(-9, 9) for _ in range(n)] for _ in range(n)]
        if singular:  # a random square matrix over Z has no kernel
            rows_[-1] = [sum(column) for column in zip(*rows_[:-1])]
        return rows_

    for n in sizes:
        square = [grid(n, False) for _ in range(count)]
        flat = [grid(n, True) for _ in range(count)]
        as_sympy = [sympy.Matrix(g) for g in square]
        as_pari = [
            pari.matrix(n, n, [v for row in g for v in row]) for g in square
        ]
        singular_sympy = [sympy.Matrix(g) for g in flat]
        singular_pari = [
            pari.matrix(n, n, [v for row in g for v in row]) for g in flat
        ]
        cases = [
            (
                "det",
                ns["det"],
                pari.matdet,
                lambda m: m.det(),
                as_sympy,
                as_pari,
            ),
            (
                "kernel",
                ns["kernel"],
                pari.matker,
                lambda m: m.nullspace(),
                singular_sympy,
                singular_pari,
            ),
            (
                "hermite_form",
                ns["hermite_form"],
                pari.mathnf,
                hermite_normal_form,
                as_sympy,
                as_pari,
            ),
            (
                "smith_form",
                ns["smith_form"],
                pari.matsnf,
                lambda m: smith_normal_form(m, domain=sympy.ZZ),
                as_sympy,
                as_pari,
            ),
        ]
        for name, er2_call, pari_call, sympy_call, mine, theirs in cases:
            label = f"{name}, {n}x{n} over Z"
            er2_time = measure(_cycling(er2_call, mine), quick)
            pari_time = measure(_cycling(pari_call, theirs), quick)
            rows.append((label, er2_time, "cypari2", pari_time))
            native = [
                ns["Matrix"]([[int(v) for v in row] for row in m.tolist()])
                for m in mine
            ]
            rows.append(
                (
                    f"{label}, ER2 Matrix",
                    measure(_cycling(er2_call, native), quick),
                    "cypari2",
                    pari_time,
                )
            )
            rows.append(
                (
                    label,
                    er2_time,
                    "SymPy",
                    measure(_cycling(sympy_call, mine), quick),
                )
            )
    return rows


def modular_polynomial_rows(quick):
    """Rows for ``factor(f, modulus=p)`` over ``F_p`` (M5)."""
    pari = cypari2.Pari()
    ns = prelude.namespace()
    x = sympy.Symbol("x")
    rng = random.Random(20260920)
    p = 7
    degrees = (6,) if quick else (12, 48)
    rows = []
    for degree in degrees:
        coefficients = [rng.randrange(p) for _ in range(degree)] + [1]
        f = sympy.Add(
            *(c * x**i for i, c in enumerate(coefficients)), evaluate=True
        )
        raw = pari(str(f).replace("**", "^"))
        label = f"factor mod {p}, degree {degree}"
        er2_time = measure(lambda f=f: ns["factor"](f, modulus=p), quick)
        rows.append(
            (
                label,
                er2_time,
                "cypari2",
                measure(lambda raw=raw: pari.factormod(raw, p), quick),
            )
        )
        rows.append(
            (
                label,
                er2_time,
                "SymPy",
                measure(lambda f=f: sympy.factor(f, modulus=p), quick),
            )
        )
    return rows


def dispatch_rows(quick):
    """Rows for what choosing a backend costs (ARCHITECTURE.md §2.1).

    ER2 promises that reaching PARI costs little beyond PARI itself, so
    this measures the choice on its own — ``dispatch.implementation``,
    which runs the predicates but not the backend — against the whole
    public call.  The ratio is the share of the call spent deciding; it
    is what the §2.1 budget is written against.
    """
    from er2 import dispatch

    ns = prelude.namespace()
    rng = random.Random(20260920)
    size = 4 if quick else 10
    grid = [[rng.randint(-9, 9) for _ in range(size)] for _ in range(size)]
    symbolic = sympy.Matrix(grid)
    symbolic[0, 0] = sympy.Symbol("t")
    x = sympy.Symbol("x")
    cases = [
        ("phi(n), an integer", "phi", (10**8 + 7,)),
        (f"det, {size}x{size} over Z", "det", (sympy.Matrix(grid),)),
        (f"det, {size}x{size} with a symbol", "det", (symbolic,)),
        ("factor, a polynomial over Q", "factor", (x**9 - 1,)),
    ]
    rows = []
    for label, name, args in cases:
        choose = measure(
            lambda name=name, args=args: dispatch.implementation(
                name, args, {}
            ),
            quick,
        )
        whole = measure(
            lambda name=name, args=args: ns[name](*args),
            quick,
        )
        rows.append(
            (f"choose a backend: {label}", choose, "the whole call", whole)
        )
    return rows


def startup_rows(quick):
    """Rows for the time to run a tiny program, against plain Python.

    SymPy is imported only by programs that use it (``er2._lazy``).
    """
    runs = 1 if quick else 7
    programs = {
        # exact arithmetic only: neither PARI nor SymPy is loaded (D24)
        "integers and rationals only": "print(2^100 + 1/3)\n",
        "number theory only": "print(phi(10^6), factor(360))\n",
        "with symbols (loads SymPy)": "sym x\nprint(factor(x^2 - 1))\n",
        # D32: a polynomial is printed from PARI, without SymPy
        "with symbols, printing a polynomial": "sym x\nprint((x + 1)^5)\n",
    }
    python = _process_time([sys.executable, "-c", "print(1)"], runs)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for label, source in programs.items():
            path = Path(tmp) / "program.er2"
            path.write_text(source, encoding="utf-8")
            command = [sys.executable, "-m", "er2", str(path)]
            er2_time = _process_time(command, runs)
            rows.append(
                (f"`er2` startup, {label}", er2_time, "Python", python)
            )
    return rows


def _process_time(command, runs):
    """Return the median wall time of running ``command``."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        subprocess.run(command, check=True, capture_output=True)
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def format_time(seconds):
    """Return ``seconds`` with a readable unit."""
    for unit, scale in (("s", 1), ("ms", 1e-3), ("µs", 1e-6)):
        if seconds >= scale:
            return f"{seconds / scale:.3g} {unit}"
    return f"{seconds / 1e-9:.3g} ns"


def table(title, rows):
    """Return a Markdown section with one row per comparison."""
    lines = [
        f"## {title}",
        "",
        "| Benchmark | ER2 | Reference | Reference time | ER2 / reference |",
        "|---|---|---|---|---|",
    ]
    for label, er2_time, reference, reference_time in rows:
        ratio = er2_time / reference_time
        lines.append(
            f"| {label} | {format_time(er2_time)} | {reference} "
            f"| {format_time(reference_time)} | {format_ratio(ratio)} |"
        )
    return "\n".join(lines)


def _uncached(function, args):
    """Like :func:`_cycling`, but clearing SymPy's cache before each call.

    Cycling the arguments is not enough for calculus: after one lap
    SymPy answers from its cache, and the benchmark would time that.
    Both sides pay the same clearing cost.
    """
    call = _cycling(function, args)

    def uncached():
        sympy.core.cache.clear_cache()
        return call()

    return uncached


def calculus_rows(quick):
    """Rows for calculus and series: ER2's prelude against SymPy.

    SymPy's cache is cleared before every call (:func:`_uncached`).
    """
    ns = prelude.namespace()
    x = sympy.Symbol("x")
    ks = range(1, 4) if quick else range(1, 41)
    expands = [(x + k) ** 20 for k in ks]
    derivatives = [x**k * sympy.exp(x) * sympy.sin(x) for k in ks]
    integrals = [x**k * sympy.exp(x) for k in ks]
    series = [sympy.sin(x) * sympy.exp(k * x) for k in ks]
    limits = [(sympy.sin(k * x) - k * x) / x**3 for k in ks]
    return [
        (
            "expand((x + k)^20)",
            measure(_uncached(ns["expand"], expands), quick),
            "SymPy `expand`",
            measure(_uncached(sympy.expand, expands), quick),
        ),
        (
            "diff, 5th derivative of x^k e^x sin(x)",
            measure(
                _uncached(lambda f: ns["diff"](f, x, 5), derivatives), quick
            ),
            "SymPy `diff`",
            measure(
                _uncached(lambda f: sympy.diff(f, x, 5), derivatives), quick
            ),
        ),
        (
            "integrate x^k e^x",
            measure(
                _uncached(lambda f: ns["integrate"](f, x), integrals), quick
            ),
            "SymPy `integrate`",
            measure(
                _uncached(lambda f: sympy.integrate(f, x), integrals), quick
            ),
        ),
        (
            "series of sin(x) e^(kx), order 10",
            measure(
                _uncached(lambda f: ns["series"](f, x, 0, 10), series), quick
            ),
            "SymPy `series`",
            measure(
                _uncached(lambda f: sympy.series(f, x, 0, 10), series), quick
            ),
        ),
        (
            "limit of (sin(kx) - kx) / x^3 at 0",
            measure(_uncached(lambda f: ns["limit"](f, x, 0), limits), quick),
            "SymPy `limit`",
            measure(_uncached(lambda f: sympy.limit(f, x, 0), limits), quick),
        ),
    ]


def rational_rows(quick):
    """Rows for D26: rational functions held by PARI against SymPy.

    ER2's side uses ``RationalFunction`` values, as ``sym x`` makes them
    with ``er2.config.rational_core`` on; SymPy's gets the same values as
    SymPy expressions, with its cache cleared before every call.  The
    arithmetic row compares ``f + g`` (always in lowest terms in ER2)
    with SymPy's ``cancel(f + g)``, which is what it takes to get there.
    """
    from er2 import config
    from er2.runtime.rational import symbol

    saved, config.rational_core = config.rational_core, True
    try:
        ns = prelude.namespace()
        x, y = symbol("x"), symbol("y")
        X, Y = sympy.symbols("x y")  # noqa: N806 (SymPy's side)
        ks = range(1, 3) if quick else range(1, 9)
        f = [(x + y + k) ** 4 / (x - k * y + 1) for k in ks]
        g = [(x - y) ** 3 / (x * y + k) for k in ks]
        polys = [(x + y + k) ** 5 * (x - y + 2 * k) ** 2 for k in ks]
        others = [(x + y + k) ** 3 * (x - y - k) for k in ks]
        uni = [(1 + k * x) / (1 - x - k * x**2 + x**5) for k in ks]
        equations = [
            (x - k) * (2 * x + 1) * (x**2 - k - 1) * (x**2 + x + k) for k in ks
        ]

        def s(values):
            return [v._sympy_() for v in values]

        n = 3 if quick else 4
        rnd = random.Random(1)
        matrices = [
            sympy.Matrix(
                n,
                n,
                lambda i, j: sum(
                    rnd.randint(-3, 3)
                    * X ** rnd.randint(0, 2)
                    * Y ** rnd.randint(0, 1)
                    for _ in range(3)
                ),
            )
            for _ in range(2)
        ]
        systems = [
            (
                m[: n - 1, : n - 1],
                sympy.Matrix(n - 1, 1, lambda i, j: X + i + 1),
            )
            for m in matrices
        ]
        pairs = list(zip(f, g, strict=True))
        sympy_pairs = list(zip(s(f), s(g), strict=True))
        poly_pairs = list(zip(polys, others, strict=True))
        sympy_poly_pairs = list(zip(s(polys), s(others), strict=True))
        return [
            (
                "f + g (rational functions in x, y)",
                measure(_cycling(lambda p: p[0] + p[1], pairs), quick),
                "SymPy `cancel(f + g)`",
                measure(
                    _uncached(
                        lambda p: sympy.cancel(p[0] + p[1]), sympy_pairs
                    ),
                    quick,
                ),
            ),
            (
                "gcd of polynomials in x, y",
                measure(_cycling(lambda p: ns["gcd"](*p), poly_pairs), quick),
                "SymPy `gcd`",
                measure(
                    _uncached(lambda p: sympy.gcd(*p), sympy_poly_pairs), quick
                ),
            ),
            (
                "factor of a polynomial in x, y",
                measure(_cycling(ns["factor"], polys), quick),
                "SymPy `factor`",
                measure(_uncached(sympy.factor, s(polys)), quick),
            ),
            (
                "resultant in x",
                measure(
                    _cycling(lambda p: ns["resultant"](*p, x), poly_pairs),
                    quick,
                ),
                "SymPy `resultant`",
                measure(
                    _uncached(
                        lambda p: sympy.resultant(*p, X), sympy_poly_pairs
                    ),
                    quick,
                ),
            ),
            (
                "diff of a rational function",
                measure(_cycling(lambda v: ns["diff"](v, x), f), quick),
                "SymPy `diff` + `cancel`",
                measure(
                    _uncached(lambda v: sympy.cancel(sympy.diff(v, X)), s(f)),
                    quick,
                ),
            ),
            (
                "series of a rational function, order 20",
                measure(
                    _cycling(lambda v: ns["series"](v, x, 0, 20), uni), quick
                ),
                "SymPy `series`",
                measure(
                    _uncached(lambda v: sympy.series(v, X, 0, 20), s(uni)),
                    quick,
                ),
            ),
            (
                "solve, roots of degree <= 2",
                measure(
                    _cycling(lambda v: ns["solve"](v, x), equations), quick
                ),
                "SymPy `solve`",
                measure(
                    _uncached(lambda v: sympy.solve(v, X), s(equations)), quick
                ),
            ),
            (
                "collect by x",
                measure(_cycling(lambda v: ns["collect"](v, x), polys), quick),
                "SymPy `collect`",
                measure(
                    _uncached(lambda v: sympy.collect(v, X), s(polys)), quick
                ),
            ),
            (
                f"solve(A, b), {n - 1}x{n - 1} polynomials in x, y",
                measure(_cycling(lambda s: ns["solve"](*s), systems), quick),
                "SymPy `Matrix.solve`",
                measure(_uncached(lambda s: s[0].solve(s[1]), systems), quick),
            ),
            (
                f"det, {n}x{n} polynomials in x, y",
                measure(_cycling(ns["det"], matrices), quick),
                "SymPy `det`",
                measure(_uncached(lambda m: m.det(), matrices), quick),
            ),
        ]
    finally:
        config.rational_core = saved


def trig_rows(quick):
    """Rows for D27: trigonometric values held by PARI against SymPy.

    ER2's side uses ``ElementaryFunction`` values (``sin``, ``cos``, ``tan`` of
    ER2 symbols with ``er2.config.elementary_core`` on); SymPy's gets the same
    expressions, with its cache cleared before every call.  "Decide an
    identity" is building the difference, which ER2 reduces to ``0``;
    SymPy needs ``trigsimp``.  "Linearize and print" includes the
    conversion to SymPy that printing needs (``str``).
    """
    from er2 import config
    from er2.runtime import elementary as trig
    from er2.runtime.rational import symbol

    saved = config.rational_core, config.elementary_core
    config.rational_core = config.elementary_core = True
    try:
        ns = prelude.namespace()
        x = symbol("x")
        X = sympy.Symbol("x")  # noqa: N806 (SymPy's side)
        s, c = sympy.sin(X), sympy.cos(X)
        ks = range(1, 3) if quick else range(1, 9)
        products = [trig.sin(x) ** (k + 2) * trig.cos(x) ** 2 for k in ks]
        polys = [x**k * trig.sin(x) ** 2 * trig.cos(x) for k in ks]
        damped = [x**k * trig.exp(-x) * trig.sin(x) for k in ks]

        def sy(values):
            return [v._sympy_() for v in values]

        return [
            (
                "decide (sin x + cos x)^8 - (1 + sin 2x)^4 = 0",
                measure(
                    lambda: (
                        (trig.sin(x) + trig.cos(x)) ** 8
                        - (1 + trig.sin(2 * x)) ** 4
                    ),
                    quick,
                ),
                "SymPy `trigsimp`",
                measure(
                    _uncached(
                        lambda e: sympy.trigsimp(e),
                        [(s + c) ** 8 - (1 + sympy.sin(2 * X)) ** 4],
                    ),
                    quick,
                ),
            ),
            (
                "linearize and print sin^(k+2) x cos^2 x",
                measure(
                    _cycling(
                        lambda k: str(
                            trig.sin(x) ** (k + 2) * trig.cos(x) ** 2
                        ),
                        ks,
                    ),
                    quick,
                ),
                "SymPy `fu` (does not linearize)",
                measure(
                    _uncached(
                        lambda k: str(sympy.fu(s ** (k + 2) * c**2)), ks
                    ),
                    quick,
                ),
            ),
            (
                "diff of sin^(k+2) x cos^2 x",
                measure(_cycling(lambda v: ns["diff"](v, x), products), quick),
                "SymPy `diff`",
                measure(
                    _uncached(lambda v: sympy.diff(v, X), sy(products)), quick
                ),
            ),
            (
                "integrate x^k sin^2 x cos x",
                measure(
                    _cycling(lambda v: ns["integrate"](v, x), polys), quick
                ),
                "SymPy `integrate`",
                measure(
                    _uncached(lambda v: sympy.integrate(v, X), sy(polys)),
                    quick,
                ),
            ),
            (
                "decide cosh^2 x - sinh^2 x = 1",
                measure(lambda: trig.cosh(x) ** 2 - trig.sinh(x) ** 2, quick),
                "SymPy `simplify`",
                measure(
                    _uncached(
                        lambda e: sympy.simplify(e),
                        [sympy.cosh(X) ** 2 - sympy.sinh(X) ** 2],
                    ),
                    quick,
                ),
            ),
            (
                "integrate x^k e^(-x) sin x",
                measure(
                    _cycling(lambda v: ns["integrate"](v, x), damped), quick
                ),
                "SymPy `integrate`",
                measure(
                    _uncached(lambda v: sympy.integrate(v, X), sy(damped)),
                    quick,
                ),
            ),
            (
                "series of tan x, order 12",
                measure(lambda: ns["series"](trig.tan(x), x, 0, 12), quick),
                "SymPy `series`",
                measure(
                    _uncached(
                        lambda e: sympy.series(e, X, 0, 12), [sympy.tan(X)]
                    ),
                    quick,
                ),
            ),
        ]
    finally:
        config.rational_core, config.elementary_core = saved


def elliptic_rows(quick):
    """Rows for D29: ``EllipticCurve`` on PARI against SymPy's.

    SymPy counts the points over F_p by enumeration, so the prime is
    kept small enough for SymPy to finish.
    """
    from sympy.ntheory.elliptic_curve import EllipticCurve as SympyCurve

    from er2.runtime.elliptic import EllipticCurve

    p = 101 if quick else 1009
    curves = [(a, b) for a in range(-3, 4) for b in range(1, 4)]
    curves = [c for c in curves if 4 * c[0] ** 3 + 27 * c[1] ** 2]
    return [
        (
            "torsion points of y^2 = x^3 + a x + b over Q",
            measure(
                _cycling(lambda c: EllipticCurve(*c).torsion_points(), curves),
                quick,
            ),
            "SymPy `torsion_points`",
            measure(
                _uncached(lambda c: SympyCurve(*c).torsion_points(), curves),
                quick,
            ),
        ),
        (
            f"number of points over F_{p}",
            measure(
                _cycling(
                    lambda c: EllipticCurve(*c, modulus=p).order(), curves
                ),
                quick,
            ),
            "SymPy `order` (enumeration)",
            measure(
                _uncached(lambda c: SympyCurve(*c, modulus=p).order, curves),
                quick,
            ),
        ),
    ]


def exact_rows(quick):
    """Rows for exact rationals and large integers against Python's."""
    rational = prelude.namespace()["Rational"]
    a, b = rational(355, 113), rational(-22, 7)
    fa, fb = fractions.Fraction(355, 113), fractions.Fraction(-22, 7)
    e = 2000 if quick else 20000
    big, ibig = Integer(3) ** e, 3**e
    return [
        (
            "`a + b`, rationals",
            measure(lambda: a + b, quick),
            "`fractions.Fraction`",
            measure(lambda: fa + fb, quick),
        ),
        (
            "`a * b / (a - b)`, rationals",
            measure(lambda: a * b / (a - b), quick),
            "`fractions.Fraction`",
            measure(lambda: fa * fb / (fa - fb), quick),
        ),
        (
            f"`3^{e} * 3^{e}`, large integers",
            measure(lambda: big * big, quick),
            "`int`",
            measure(lambda: ibig * ibig, quick),
        ),
    ]


def conversion_rows(quick):
    """Rows for the SymPy <-> PARI conversions alone (ARCHITECTURE §2.1).

    Each conversion is compared with the PARI computation it serves, so
    the ratio says how many times the calculation the conversion costs:
    above 1, converting is the larger part of an ER2 call.
    """
    from er2.backends.pari_backend import from_pari, to_pari

    pari = cypari2.Pari()
    rng = random.Random(20261126)
    x = sympy.Symbol("x")
    rows = []
    for n in (4,) if quick else (10, 20):
        grid = [[rng.randint(-9, 9) for _ in range(n)] for _ in range(n)]
        as_sympy = sympy.Matrix(grid)
        as_pari = pari.matrix(n, n, [v for row in grid for v in row])
        hnf = pari.mathnf(as_pari)
        rows += [
            (
                f"SymPy to PARI, {n}x{n} integer matrix",
                measure(lambda m=as_sympy: to_pari(m), quick),
                "PARI `matdet` on it",
                measure(lambda m=as_pari: pari.matdet(m), quick),
            ),
            (
                f"PARI to SymPy, {n}x{n} integer matrix",
                measure(lambda m=hnf: from_pari(m), quick),
                "PARI `mathnf` that made it",
                measure(lambda m=as_pari: pari.mathnf(m), quick),
            ),
        ]
    for degree in (6,) if quick else (12, 48):
        coefficients = [rng.randrange(7) for _ in range(degree)] + [1]
        f = sympy.Add(*(c * x**i for i, c in enumerate(coefficients)))
        raw = pari(str(f).replace("**", "^"))
        rows.append(
            (
                f"SymPy to PARI, polynomial of degree {degree}",
                measure(lambda f=f: to_pari(f), quick),
                "PARI `factormod` mod 7 on it",
                measure(lambda r=raw: pari.factormod(r, 7), quick),
            )
        )
    return rows


SECTIONS = [
    ("Startup", startup_rows),
    ("Dispatch overhead (§2.1)", dispatch_rows),
    ("Integer arithmetic (D2)", integer_rows),
    ("Exact rationals and large integers", exact_rows),
    ("Number theory", number_theory_rows),
    ("Polynomial factorization", polynomial_rows),
    ("Polynomials over F_p (M5)", modular_polynomial_rows),
    ("Linear algebra (M5)", linear_algebra_rows),
    ("Calculus and series", calculus_rows),
    ("Rational functions in PARI (D26, switch on)", rational_rows),
    ("Elementary functions in PARI (D27, D28, switch on)", trig_rows),
    ("Elliptic curves (D29)", elliptic_rows),
    ("Conversions SymPy <-> PARI (§2.1)", conversion_rows),
]


def measurements(quick=False):
    """Run every benchmark; return ``[(section title, rows), ...]``."""
    return [(title, rows(quick)) for title, rows in SECTIONS]


def environment():
    """Return the machine and versions the times were measured on."""
    return {
        "python": platform.python_version(),
        "sympy": sympy.__version__,
        "cypari2": importlib.metadata.version("cypari2"),
        "er2": importlib.metadata.version("er2"),
        "machine": platform.machine(),
        "platform": platform.platform(),
        "processor": platform.processor(),
    }


def git(*args):
    """Return the output of a git command in the repository, or ''."""
    try:
        return subprocess.run(
            ["git", "-C", str(ROOT), *args],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def to_json(results, note=""):
    """Return the results as a JSON document (a baseline or a run)."""
    data = {
        "date": time.strftime("%Y-%m-%d %H:%M"),
        "commit": git("rev-parse", "HEAD"),
        "branch": git("branch", "--show-current"),
        "dirty": bool(git("status", "--porcelain", "--", "er2")),
        "note": note,
        "environment": environment(),
        "benchmarks": [
            {
                "section": title,
                "label": label,
                "er2_s": er2_time,
                "reference": reference,
                "reference_s": reference_time,
            }
            for title, rows in results
            for label, er2_time, reference, reference_time in rows
        ],
    }
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def compare(results, baseline):
    """Return a Markdown table: each ER2 time against the baseline's.

    The change is ``now / baseline``: below 1 is faster.  Benchmarks
    that are not in the baseline (new ones) say so.
    """
    before = {(b["section"], b["label"]): b for b in baseline["benchmarks"]}
    env = baseline["environment"]
    lines = [
        "# ER2 benchmarks against the baseline",
        "",
        f"Baseline of {baseline['date']}: er2 {env['er2']}, Python "
        + f"{env['python']}, {env['machine']}.  Change = now / baseline "
        + "(below 1.00 is faster).  Differences under about 10 % are "
        + "usually noise.",
        "",
        "| Section | Benchmark | Baseline | Now | Change |",
        "|---|---|---|---|---|",
    ]
    changes = []
    for title, rows in results:
        for label, er2_time, _, _ in rows:
            old = before.get((title, label))
            if old is None:
                lines.append(
                    f"| {title} | {label} | — | {format_time(er2_time)} "
                    + "| new |"
                )
                continue
            change = er2_time / old["er2_s"]
            changes.append(change)
            lines.append(
                f"| {title} | {label} | {format_time(old['er2_s'])} "
                + f"| {format_time(er2_time)} | ×{change:.2f} |"
            )
    if changes:
        mean = statistics.geometric_mean(changes)
        lines += ["", f"Geometric mean of the changes: ×{mean:.2f}."]
    return "\n".join(lines) + "\n"


def report(quick=False, results=None):
    """Run every benchmark (or use ``results``); return the report."""
    if results is None:
        results = measurements(quick)
    sections = [table(title, rows) for title, rows in results]
    header = [
        "# ER2 benchmarks",
        "",
        # Each entry is one long line of the generated Markdown, built
        # with an explicit ``+`` because it does not fit in the 79 columns
        # PEP 8 allows in this source (§6.1).
        "Generated by `uv run python benchmarks/run.py --write`; do not "
        + "edit by hand.",
        "",
        f"Python {platform.python_version()}, SymPy {sympy.__version__}, "
        + f"cypari2 {importlib.metadata.version('cypari2')}, "
        + f"{_flint_note()}, "
        + f"{platform.machine()}.  Times are "
        + "medians per call; ×1.00 means ER2 is as fast as the reference.",
        "",
        "Notes: `isprime` proves primality (PARI's APRCL); `sympy.isprime` "
        + "and `ispseudoprime` run the BPSW probable-prime test, so they are "
        + "compared with each other.  Number theory calls get a different "
        + "argument each time, because SymPy caches results.",
    ]
    return "\n\n".join(["\n".join(header), *sections]) + "\n"


def _flint_note():
    """Say whether python-flint was installed: it changes some rows (D37b)."""
    try:
        version = importlib.metadata.version("python-flint")
    except importlib.metadata.PackageNotFoundError:
        return "without python-flint"
    return f"python-flint {version} (its routes are taken, D37b)"


def main(argv=None):
    """Print the report, write it, save a baseline or compare with one."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument(
        "--json", metavar="FILE", help="save the times as a baseline"
    )
    parser.add_argument(
        "--compare", metavar="FILE", help="compare with a saved baseline"
    )
    parser.add_argument(
        "--record",
        action="store_true",
        help="keep this run in benchmarks/history/",
    )
    parser.add_argument("--note", default="", help="what changed (--record)")
    args = parser.parse_args(argv)
    results = measurements(quick=args.quick)
    if args.json:
        Path(args.json).write_text(to_json(results), encoding="utf-8")
        print(f"wrote {args.json}")
    if args.record:
        HISTORY.mkdir(exist_ok=True)
        name = (
            time.strftime("%Y-%m-%d_%H%M")
            + "_"
            + git("rev-parse", "--short", "HEAD")
        )
        path = HISTORY / f"{name}.json"
        path.write_text(to_json(results, args.note), encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)}")
    if args.compare:
        baseline = json.loads(Path(args.compare).read_text("utf-8"))
        sys.stdout.write(compare(results, baseline))
        return
    if (args.json or args.record) and not args.write:
        return
    text = report(results=results)
    if args.write:
        REPORT.write_text(text, encoding="utf-8")
        print(f"wrote {REPORT.relative_to(ROOT)}")
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
