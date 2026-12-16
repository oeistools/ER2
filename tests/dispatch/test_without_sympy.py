# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""ER2 without SymPy installed (D34).

Each case runs in a fresh interpreter where ``import sympy`` fails, as
it does when SymPy is not installed.  What PARI and ER2 compute alone
must work; what needs SymPy must say so, naming the extra.
"""

import subprocess
import sys

import pytest

RUN = """
import sys
sys.modules["sympy"] = None  # import sympy raises ModuleNotFoundError
from er2.__main__ import main
sys.argv = ["er2", sys.argv[1]]
sys.exit(main())
"""
INSTALL = 'pip install "er2[sympy]"'


def run(tmp_path, program):
    path = tmp_path / "t.er2"
    path.write_text(program, encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-c", RUN, str(path)],
        capture_output=True,
        text=True,
        timeout=120,
    )


@pytest.mark.parametrize(
    ("program", "output"),
    [
        ("print(2^10, 1/3 + 1/6)", "1024 1/2"),
        ("print(phi(123456789), isprime(2^127 - 1))", "82260072 True"),
        ("print(factor(360))", "2^3 * 3^2 * 5"),
        ("print(eval('1 + 1'))", "2"),
        (
            "z = pari.zeta(2)\nprint(z, 6*z > 9, latex(1/z))",
            "1.6449340668482264364724151666460251892 True "
            "0.60792710185402662866327677925836583343",
        ),
        ("sym x\nprint(series(1/(1 - x), x, 0, 3))", "1 + x + x^2 + O(x^3)"),
        (
            "print(GF(8).modulus(), GF(8).gen()^3)\n"
            "sym x\nprint(factor(x^4 + 1, modulus=3))",
            "a^3 + a^2 + 1 a^2 + 1\n(x^2 - x - 1)*(x^2 + x - 1)",
        ),
        (
            "sym x\nK = NumberField(x^2 + 5)\n"
            "print(K, K.class_number(), K.factor(3))",
            "NumberField(x^2 + 5) 2 [((3, x - 1), 1), ((3, x + 1), 1)]",
        ),
        (
            "sym x\nA = Matrix([[2, 1], [1, 3]])\n"
            "print(A.det(), A^-1, rank(A), det(Matrix([[x, 1], [1, x]])))",
            "5 Matrix([[3/5, -1/5], [-1/5, 2/5]]) 2 x^2 - 1",
        ),
        (
            "sym x\nprint(limit((x^2 - 1)/(x - 1), x, 1), "
            "limit(sin(x)/x, x, 0), limit((1 - cos(x))/x^2, x, 0))",
            "2 1 1/2",
        ),
        (
            "print((1 + I)^10, sqrt(8), 1/(1 + sqrt(2)), abs(3 + 4*I))",
            "32*I 2*sqrt(2) -1 + sqrt(2) 5",
        ),
        (
            "sym x\nprint(integrate(1/x^2 + 3*x^2, x))",
            "(x^4 - 1)/x",
        ),
        (
            "sym x\nprint(apart(1/((x - 1)*(2*x + 1)), x))",
            "-2/(3*(2*x + 1)) + 1/(3*(x - 1))",
        ),
        (
            "sym x\nprint(generating_function([0, 1, 1, 2, 3], x))",
            "x + x^2 + 2*x^3 + 3*x^4 + O(x^5)",
        ),
        (
            "sym x\nprint(nroots(x^2 - 2), nroots(x^3 - x, n=5))",
            "[-1.41421356237310, 1.41421356237310] [-1.0000, 0, 1.0000]",
        ),
        (
            "sym x, y, a\nprint(solve(x^2 - 2, x), "
            "solve([x + y - 3, x - y - 1], [x, y]), "
            "solve([a*x + y - 3, x - y - 1], [x, y]))",
            "[-sqrt(2), sqrt(2)] {x: 2, y: 1} "
            "{x: 4/(a + 1), y: (3 - a)/(a + 1)}",
        ),
        (  # D40: lowest terms; SymPy would write (3*x + 5)/(2*(x^2 + 1))
            "sym x\nf = (3*x + 5)/(2*x^2 + 2)\n"
            "print(simplify(f), f.simplify(), simplify((x^2 - 1)/(x + 1)))",
            "(3*x + 5)/(2*x^2 + 2) (3*x + 5)/(2*x^2 + 2) x - 1",
        ),
        (
            "sym x\nF = integrate(1/(x^3 - 1), x)\n"
            "print(F)\nprint(diff(F, x), F.diff(x) == 1/(x^3 - 1))",
            "log(x - 1)/3 - log(x^2 + x + 1)/6 - "
            "sqrt(3)*atan(2*sqrt(3)*x/3 + sqrt(3)/3)/3\n"
            "1/(x^3 - 1) True",
        ),
        (
            "print(oo + 1, -2*oo, 1/oo)\nsym x\n"
            "print(limit(1/x, x, oo), limit(1/x^2, x, 0))",
            "oo -oo 0\n0 oo",
        ),
    ],
)
def test_runs_without_sympy(tmp_path, program, output):
    result = run(tmp_path, program)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == output


@pytest.mark.parametrize(
    ("program", "named"),
    [
        ("print(float(6/pi^2))", "`pi` needs SymPy"),
        ("print(pi, oo)", "`pi` needs SymPy"),  # oo is ER2's (D38)
        (
            "sym x\nprint(nroots(x^2 + 1))",
            "`nroots()` of a polynomial with complex roots needs SymPy",
        ),
        ("print(limit(1, 1, 0))", "`limit()` needs SymPy"),
    ],
)
def test_what_needs_sympy_says_so(tmp_path, program, named):
    result = run(tmp_path, program)
    assert result.returncode != 0
    last = result.stderr.strip().splitlines()[-1]
    assert last.startswith("ModuleNotFoundError: " + named), last
    assert last.endswith(INSTALL), last
