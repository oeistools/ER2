# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Random ``.er2`` programs print the same whatever is installed.

A seeded generator writes programs of random expressions (numbers,
``x``, ``sqrt``, ``I``, arithmetic and the functions users call most)
and runs each one with PARI alone, without FLINT, without SymPy and
with everything (LANGUAGE.md §7 R2, R6). Every statement is wrapped in
``try``: an expression may fail (a division by zero, a function that
needs SymPy), but then it must fail the same way on every install, or
with ER2's message that SymPy is needed. A crash of the interpreter,
or two different answers, is a bug.

``ER2_FUZZ=1`` runs 40 programs instead of 4 (``make fuzz``).
"""

import os
import random
import re
import subprocess
import sys

import pytest

from tests.examples.test_engines import INSTALLS, RUN

PROGRAMS = 40 if os.environ.get("ER2_FUZZ") else 4
STATEMENTS = 60

NUMBERS = ["0", "1", "2", "3", "-1", "7", "1/2", "-3/4", "10^6", "2^64 + 1"]
RADICALS = ["sqrt(2)", "sqrt(3)", "sqrt(-1)", "I", "sqrt(1/2)"]
POLYNOMIAL = ["x", "x + 1", "x - 1", "x^2 + 1", "2*x - 3", "x^2 - 2"]
INTEGERS = ["12", "360", "97", "10^6 + 3", "2^61 - 1", "2^64 + 13", "1", "0"]
MATRICES = [
    "Matrix([[1, 2], [3, 4]])",
    "Matrix([[2, 1, 0], [1, 2, 1], [0, 1, 2]])",
    "Matrix([[1, 2], [2, 4]])",
    "Matrix([[1/2, 1], [0, 3]])",
]


def _number(rng, depth):
    if depth == 0 or rng.random() < 0.3:
        return rng.choice(NUMBERS + RADICALS)
    a, b = _number(rng, depth - 1), _number(rng, depth - 1)
    op = rng.choice(["+", "-", "*", "/"])
    if rng.random() < 0.15:
        return f"({a})^{rng.randint(-3, 4)}"
    return f"({a}) {op} ({b})"


def _rational(rng, depth):
    if depth == 0 or rng.random() < 0.3:
        return rng.choice(POLYNOMIAL + NUMBERS[:8])
    a, b = _rational(rng, depth - 1), _rational(rng, depth - 1)
    if rng.random() < 0.15:
        return f"({a})^{rng.randint(0, 3)}"
    return f"({a}) {rng.choice(['+', '-', '*', '/'])} ({b})"


def _statement(rng):
    """Return one random expression of the program."""
    f = _rational(rng, 3)
    g = _rational(rng, 2)
    n = rng.choice(INTEGERS)
    m = rng.choice(MATRICES)
    choices = [
        lambda: _number(rng, 3),
        lambda: f"abs({_number(rng, 2)})",
        lambda: f,
        lambda: f"factor({f})",
        lambda: f"expand({f})",
        lambda: f"gcd({f}, {g})",
        lambda: f"apart({f}, x)",
        lambda: f"diff({f}, x)",
        lambda: f"integrate({f}, x)",
        lambda: f"series({f}, x, 0, 5)",
        lambda: (
            f"limit({f}, x, {rng.choice(['0', '1', '-1/2', 'oo', '-oo'])})"
        ),
        lambda: f"solve({f}, x)",
        lambda: f"factor({n})",
        lambda: f"isprime({n})",
        lambda: f"phi({n}), sigma({n}), mu({n}), numdiv({n})",
        lambda: f"divisors({n})" if len(n) < 6 else f"omega({n})",
        lambda: f"det({m}), rank({m})",
        lambda: f"{m}^-1",
        lambda: f"kernel({m})",
        lambda: f"{m}.rref()",
        lambda: f"charpoly({m}), minpoly({m})",
        lambda: f"{m} * {m}",
        lambda: f"solve({m}, Matrix([1, 2]))",
        lambda: f"float({_number(rng, 2)})",
    ]
    return rng.choice(choices)()


def program(seed):
    """Return the text of the random program ``seed``."""
    rng = random.Random(seed)
    lines = ["sym x", ""]
    for _ in range(STATEMENTS):
        lines += [
            'print("@@")',
            "try:",
            f"    print({_statement(rng)})",
            "except Exception as e:",
            '    print("error:", type(e).__name__)',
        ]
    return "\n".join(lines) + "\n"


def _run(path, install):
    result = subprocess.run(
        [sys.executable, "-c", RUN, str(path), *INSTALLS[install]],
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    return result.stdout.split("@@\n")[1:]


@pytest.mark.parametrize("seed", range(PROGRAMS))
def test_random_program_prints_the_same_everywhere(seed, tmp_path):
    path = tmp_path / f"fuzz{seed}.er2"
    path.write_text(program(seed), encoding="utf-8")
    statements = [
        s
        for s in re.findall(r"print\((.*)\)\n", program(seed))
        if not s.startswith('"')
    ]
    reference = _run(path, "everything")
    assert len(reference) == STATEMENTS
    for install in INSTALLS:
        if install == "everything":
            continue
        lines = _run(path, install)
        for statement, want, got in zip(
            statements, reference, lines, strict=True
        ):
            if got != want and "sympy" in INSTALLS[install]:
                # SymPy is optional: what needs it may raise, and say so
                assert got == "error: ModuleNotFoundError\n", (
                    statement,
                    want,
                    got,
                )
                continue
            assert got == want, (install, statement, want, got)


CONSTANTS = {
    "expand(1/2)": "1/2",
    "cancel(3)": "3",
    "simplify(-3/4)": "-3/4",
    "expand(2^64 + 1)": "18446744073709551617",
    "series(-3/4, x, 0, 5)": "-3/4",
    "series((x + 1)/(x + 1), x, 0, 3)": "1",
    "integrate(27/64, x)": "27*x/64",
    "integrate(0, x)": "0",
    "integrate((x + 1)/(x + 1), x)": "x",
    "collect(2, x)": "2",
    "apart(1/2, x)": "1/2",
    "solve(3, x)": "[]",
    "solve(x - x, x)": "[]",
    "solve(x^2 - 2, x)": "[-sqrt(2), sqrt(2)]",
    "limit((2*x^2 + 1)/(x^2 - 3), x, oo)": "2",
    'limit(1/x, x, 0, "-")': "-oo",
    "-2*oo, oo/3, 1/oo, oo > 10^100": "-oo oo 0 True",
    "solve((x - 1)*(x^2 + x + 1), x)": (
        "[1, -1/2 - sqrt(3)*I/2, -1/2 + sqrt(3)*I/2]"
    ),
    "solve((x^2 - 3)*(2*x^2 - 1), x)": (
        "[-sqrt(2)/2, sqrt(2)/2, -sqrt(3), sqrt(3)]"
    ),
}


@pytest.mark.parametrize("install", ["everything", "PARI alone"])
def test_a_constant_needs_no_engine(install, tmp_path):
    """Found by the fuzzer: an expression that cancels to a number."""
    path = tmp_path / "constants.er2"
    path.write_text(
        "sym x\n" + "".join(f"print({e})\n" for e in CONSTANTS),
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-c", RUN, str(path), *INSTALLS[install]],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert result.stdout.splitlines() == list(CONSTANTS.values())
