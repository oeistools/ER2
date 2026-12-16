# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""The basic examples give the same output whatever is installed.

ER2 chooses the engine for each call by itself (LANGUAGE.md §7 R2, R7):
a program needs no configuration and prints the same with PARI alone,
with FLINT (``er2[flint]``), with SymPy (``er2[sympy]``) or with both.
Each program of ``examples/basics/`` runs four times, with the
optional engines made unimportable, against its golden output.
"""

import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PROGRAMS = sorted(ROOT.glob("examples/basics/*.er2"))
INSTALLS = {
    "everything": (),
    "without FLINT": ("flint",),
    "without SymPy": ("sympy",),
    "PARI alone": ("flint", "sympy"),
}
RUN = """
import sys
for name in sys.argv[2:]:
    sys.modules[name] = None  # import name raises ModuleNotFoundError
from er2.__main__ import main
sys.argv = ["er2", sys.argv[1]]
sys.exit(main())
"""


@pytest.mark.parametrize("install", INSTALLS, ids=str)
@pytest.mark.parametrize("program", PROGRAMS, ids=lambda p: p.name)
def test_same_output_whatever_is_installed(program, install):
    result = subprocess.run(
        [sys.executable, "-c", RUN, str(program), *INSTALLS[install]],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    golden = HERE / "basics" / f"{program.stem}.out"
    assert result.stdout == golden.read_text(encoding="utf-8")
