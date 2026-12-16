# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""SymPy is loaded only when a program needs it (``er2._lazy``)."""

import subprocess
import sys
import textwrap

import pytest

from er2 import config

ER2 = [sys.executable, "-m", "er2"]


def run(tmp_path, source, name="prog.er2"):
    program = tmp_path / name
    program.write_text(textwrap.dedent(source).lstrip(), encoding="utf-8")
    result = subprocess.run(
        [*ER2, str(program)], capture_output=True, text=True, timeout=120
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_importing_er2_does_not_import_sympy():
    code = "import sys, er2, er2.prelude, er2.session; er2.session.start(); "
    code += "print('sympy' in sys.modules)"
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True
    )
    assert result.stdout == "False\n", result.stderr


def test_number_theory_programs_never_load_sympy(tmp_path):
    out = run(
        tmp_path,
        """
        import sys
        print(phi(10^6), factor(360), 1/3, isprime(2^127 - 1))
        print(Mod(3, 7)^-1, factorial(20), divisors(12), latex(1/3))
        print(pari.sum(lambda n: 1/n^2, 1, 4), f"{2^3=}", 7r)
        a = GF(9).gen()
        print(a^4, a.order(), a.trace(), latex(a^2 + 1))
        print("sympy" in sys.modules)
        """,
    )
    assert out.splitlines()[-1] == "False"


def test_symbols_load_sympy_and_er2_printing(tmp_path):
    out = run(
        tmp_path,
        """
        import sys
        print("sympy" in sys.modules)
        sym t
        print(t^2, factor(t^2 - 1), factorial(t))
        """,
    )
    assert out == "False\nt^2 (t - 1)*(t + 1) factorial(t)\n"


@pytest.mark.skipif(
    not config.rational_core, reason="symbols are SymPy's (D26 switch off)"
)
def test_printing_a_rational_function_does_not_load_sympy(tmp_path):
    # D32: rational functions are printed from PARI
    out = run(
        tmp_path,
        """
        import sys
        sym x, y
        print((x + y)^2, 1 - x^2, x^3/3 - 2/5*x)
        print(latex((x^2 + 1)/2), (x^2 + 1)/(2*y), latex(1/(x - y)))
        print("sympy" in sys.modules)
        """,
    )
    assert out.splitlines() == [
        "x^2 + 2*x*y + y^2 1 - x^2 x^3/3 - 2*x/5",
        r"\frac{x^{2}}{2} + \frac{1}{2} (x^2 + 1)/(2*y) \frac{1}{x - y}",
        "False",
    ]


@pytest.mark.skipif(
    not (config.rational_core and config.elementary_core),
    reason="sin and exp are SymPy's (D26-D28 switches off)",
)
def test_sin_and_exp_do_not_load_sympy(tmp_path):
    # D32: ER2's sin, exp... need no SymPy to be built or printed
    out = run(
        tmp_path,
        """
        import sys
        sym x
        print(sin(x)^2, cosh(x), latex(tan(x)))
        print("sympy" in sys.modules)
        """,
    )
    assert out.splitlines() == [
        "1/2 - cos(2*x)/2 exp(x)/2 + exp(-x)/2 "
        r"\frac{\sin{\left(x \right)}}{\cos{\left(x \right)}}",
        "False",
    ]


def test_prelude_sympy_names_are_there_when_used(tmp_path):
    out = run(tmp_path, "print(pi.evalf(5), _x^2, sin(0))\n")
    assert out == "3.1416 x^2 0\n"


def test_dynamic_name_lookups_get_the_full_prelude(tmp_path):
    out = run(tmp_path, 'print(eval("pi"), globals()["oo"])\n')
    assert out == "pi oo\n"


def test_sympy_imported_by_user_code_prints_in_er2_notation(tmp_path):
    out = run(tmp_path, 'import sympy\nprint(sympy.Symbol("t") ** 2)\n')
    assert out == "t^2\n"


def test_er2_modules_get_the_names_they_use(tmp_path):
    (tmp_path / "helper.er2").write_text(
        "def area(r):\n    return pi * r^2\n", encoding="utf-8"
    )
    out = run(tmp_path, "import helper\nprint(helper.area(2))\n")
    assert out == "4*pi\n"


def test_programs_of_plain_numbers_never_load_pari(tmp_path):
    # The predefined symbols _x, _y... start PARI, so they are made only
    # for code that names them (D24: numbers alone load neither engine).
    out = run(
        tmp_path,
        """
        import sys
        print(2^100 + 1/3, 7 // 2, 10^-2)
        print("cypari2" in sys.modules, "sympy" in sys.modules)
        """,
    )
    assert out.splitlines()[-1] == "False False"


def test_running_a_program_does_not_load_pathlib(tmp_path):
    # pathlib costs 2.7 ms of startup; only error reports need it
    out = run(
        tmp_path,
        """
        import sys
        print(phi(10^6), factor(360))
        print("pathlib" in sys.modules)
        """,
    )
    assert out.splitlines()[-1] == "False"


def test_predefined_symbols_when_the_program_names_them(tmp_path):
    out = run(
        tmp_path,
        """
        print(_x^2 + _y)
        print(eval("_z") + 1)
        """,
    )
    assert out == "x^2 + y\nz + 1\n"
