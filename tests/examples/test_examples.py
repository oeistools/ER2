# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Golden tests: ER2 programs and their expected output.

Every ``examples/*.er2`` and ``tests/examples/*.er2`` program has a
``tests/examples/<name>.out`` file with its exact expected output; the
programs of ``examples/ten/`` ("Ten programs in ER2") and
``examples/basics/`` have theirs in ``tests/examples/ten/`` and
``tests/examples/basics/``.

The outputs are those of ER2 as it ships, so the programs run without
``ER2_RATIONAL_CORE`` and ``ER2_ELEMENTARY_CORE`` even when the suite runs
with a switch off (``(t + u)^2`` prints expanded only with D26 on).
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PROGRAMS = sorted(
    [
        *ROOT.glob("examples/*.er2"),
        *ROOT.glob("examples/ten/*.er2"),
        *ROOT.glob("examples/basics/*.er2"),
        *HERE.glob("*.er2"),
    ]
)


def expected_output(program):
    """Return the path of the expected output of ``program``."""
    if program.parent.name in ("ten", "basics"):
        folder = HERE / program.parent.name
    else:
        folder = HERE
    return folder / f"{program.stem}.out"


def test_every_program_has_expected_output():
    missing = [p.name for p in PROGRAMS if not expected_output(p).exists()]
    assert not missing


@pytest.mark.parametrize("program", PROGRAMS, ids=lambda p: p.name)
def test_golden_output(program):
    result = subprocess.run(
        [sys.executable, "-m", "er2", str(program)],
        capture_output=True,
        text=True,
        timeout=120,
        env={
            k: v
            for k, v in os.environ.items()
            if k not in ("ER2_RATIONAL_CORE", "ER2_ELEMENTARY_CORE")
        },
    )
    assert result.returncode == 0, result.stderr
    expected = expected_output(program).read_text(encoding="utf-8")
    assert result.stdout == expected
