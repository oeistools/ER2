# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""``er2 --check-backends`` (D33b, D33c): a second opinion per call.

The check runs every other implementation that accepts a call, and
the SymPy form for ER2 values, and reports where they disagree.  It
must find a planted wrong implementation, and stay quiet otherwise.
"""

import io
import subprocess
import sys
import textwrap

import pytest
import sympy

from er2 import _check, dispatch
from er2.dispatch import _predicates_matrix, _table


@pytest.fixture
def checking():
    """Check dispatched calls into a string for one test."""
    stream = io.StringIO()
    _check.enable(stream)
    try:
        yield stream
    finally:
        _check.disable()
    assert dispatch._route._trace is None


def _matrix():
    return sympy.Matrix(4, 4, lambda i, j: (i + 1) ** j + (i == j))


def test_agreeing_backends_are_quiet(checking):
    assert dispatch.det(_matrix()) == _matrix().det()
    assert checking.getvalue() == ""
    assert "2 agreed, 0 disagreed" in _check.summary()


def test_a_planted_wrong_implementation_is_reported(checking, monkeypatch):
    def wrong_det(matrix):
        return matrix.det() + 1

    rows = [*_table.TABLE["det"], (_predicates_matrix.matrix, wrong_det)]
    monkeypatch.setitem(_table.TABLE, "det", rows)
    dispatch.det(_matrix())
    report = checking.getvalue()
    assert report.startswith("er2 check: det(")
    assert "wrong_det" in report
    assert "1 disagreed" in _check.summary()


def test_a_failing_alternative_is_not_agreement(checking, monkeypatch):
    def broken_det(matrix):
        raise ValueError("no")

    rows = [*_table.TABLE["det"], (_predicates_matrix.matrix, broken_det)]
    monkeypatch.setitem(_table.TABLE, "det", rows)
    dispatch.det(_matrix())
    assert checking.getvalue() == ""
    assert "0 disagreed, 1 not compared" in _check.summary()


def test_kernels_are_compared_as_the_public_function_returns_them(checking):
    """Raw bases differ (PARI scales to integers); kernel() echelonizes."""
    q = sympy.Matrix(
        [
            [sympy.Rational(-1, 3), sympy.Rational(2, 10**20)],
            [sympy.Rational(-2, 3), sympy.Rational(4, 10**20)],
        ]
    )
    dispatch.kernel(q)
    assert checking.getvalue() == ""
    assert "0 disagreed" in _check.summary()


@pytest.mark.parametrize(
    ("a", "b", "same"),
    [
        ("(x + 1)**2", "x**2 + 2*x + 1", True),  # forms differ, values agree
        ("x + 1", "x + 2", False),
        ([1, 2], [2, 1], True),  # roots in another order
        ([1, 2], [1, 3], False),
    ],
)
def test_what_counts_as_agreement(a, b, same):
    if isinstance(a, str):
        a, b = sympy.sympify(a), sympy.sympify(b)
    assert _check._same(_check._comparable(a), _check._comparable(b), 15) is (
        same
    )


def test_floats_agree_to_the_precision_asked():
    a, b = sympy.Float("1.4142135623730951"), sympy.Float("1.41421356237310")
    assert _check._same(a, b, 15) is True
    assert _check._same(a, b + sympy.Float("1e-6"), 15) is False


def test_cli_checks_er2_values_and_keeps_the_output(tmp_path):
    program = tmp_path / "p.er2"
    program.write_text(
        textwrap.dedent(
            """
            sym x
            print(diff(1/(x + 1), x))
            print(factor(x^4 - 1))
            """
        ),
        encoding="utf-8",
    )

    def er2(*args):
        return subprocess.run(
            [sys.executable, "-m", "er2", *args],
            capture_output=True,
            text=True,
            check=False,
        )

    checked = er2("--check-backends", str(program))
    assert checked.returncode == 0, checked.stderr
    assert checked.stdout == er2(str(program)).stdout
    assert checked.stderr.splitlines()[-1] == (
        "er2 check: 2 agreed, 0 disagreed, 0 not compared"
    )
    assert er2("--check-backends").returncode == 2
