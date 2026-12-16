# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""What it costs to keep symbolic values in each representation.

Measures, for a few rational-function operations, SymPy alone, PARI
alone, and the conversions a representation would pay: SymPy <-> PARI
per call (option A of docs/EXPRESSIONS_PROPOSAL.md), plain Python data
<-> PARI (option B) and a live PARI object (option C, including whether
it survives ``set_stack``).  Run ``uv run python tools/expr_costs.py``.
"""

import gc
import time

import sympy as sp

from er2.backends import pari_backend as pb

# Settings
ROUNDS = 20  # calls per timing

pb.start()
P = pb.PARI
x, y = sp.symbols("x y")


def timed(fn, n=ROUNDS):
    """Return the mean time of ``fn()`` in microseconds."""
    fn()
    start = time.perf_counter()
    for _ in range(n):
        fn()
    return (time.perf_counter() - start) / n * 1e6


def per_call_conversion():
    """Print SymPy, PARI and the SymPy <-> PARI conversions (option A)."""
    cases = {
        "diff of a rational function": (
            [(x**5 + y) / (x**2 - y)],
            lambda e: sp.diff(e, x),
            lambda g: P.deriv(g, P("x")),
        ),
        "multivariate gcd": (
            [(x + y) ** 5 * (x - 1), (x + y) ** 3 * (x + 2)],
            lambda a, b: sp.gcd(a, b),
            lambda a, b: P.gcd(a, b),
        ),
        "expand (x + y + 1)^12": (
            [(x + y + 1) ** 12],
            lambda e: sp.expand(e),
            lambda g: g,
        ),
    }
    print(f"{'operation':30} {'SymPy':>8} {'PARI':>6} {'to':>7} {'back':>7}")
    for name, (args, on_sympy, on_pari) in cases.items():
        gens = [pb.to_pari(a) for a in args]
        result = on_pari(*gens)
        print(
            f"{name:30} {timed(lambda: on_sympy(*args), 5):8.0f}"
            f" {timed(lambda: on_pari(*gens)):6.0f}"
            f" {timed(lambda: [pb.to_pari(a) for a in args]):7.0f}"
            f" {timed(lambda: pb.from_pari(result)):7.0f}"
        )


def plain_data_and_live_objects():
    """Print the costs of options B and C."""
    g = P("(x+y+1)^12")
    pb.set_stack(10**8)
    gc.collect()
    assert int(P.poldegree(g)) == 12, "a live object did not survive"

    def to_dict(p):
        out = {}
        for i, c in enumerate(P.Vecrev(p)):
            inner = P.Vecrev(c) if str(P.type(c)) == "t_POL" else [c]
            for j, d in enumerate(inner):
                if d:
                    out[(j, i)] = int(d)
        return out

    data = to_dict(g)
    text = "+".join(f"{c}*x^{i}*y^{j}" for (i, j), c in data.items())
    print(f"\nlive PARI object survives set_stack: yes ({len(data)} terms)")
    print(
        f"PARI -> plain Python data: {timed(lambda: to_dict(g), 200):.0f} us"
    )
    print(
        f"plain data -> GP text -> PARI: {timed(lambda: P(text), 200):.0f} us"
    )
    print(f"deriv on the live object: {timed(lambda: P.deriv(g), 200):.0f} us")


if __name__ == "__main__":
    per_call_conversion()
    plain_data_and_live_objects()
