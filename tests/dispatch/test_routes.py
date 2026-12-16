# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""LANGUAGE.md §7 R7: the route audit runs (D34 step 6).

``benchmarks/routes.py`` times the route dispatch picks against SymPy's
for every operation that has both; timings do not belong in a test, so
this one runs each small case once, both routes, and checks the routing
it relies on.
"""

import importlib.util
from pathlib import Path

import pytest

from er2.dispatch import _table

pytest.importorskip("sympy")

_PATH = Path(__file__).parents[2] / "benchmarks" / "routes.py"


def _routes():
    spec = importlib.util.spec_from_file_location("routes", _PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_audited_case_runs_on_both_routes():
    names = []
    for name, ours, theirs in _routes().cases(small=True):
        ours()
        theirs()
        names.append(name)
    assert len(names) > 40


def test_isprime_stays_with_pari():
    """SymPy's isprime looks faster on runs of composites, not on primes.

    Measured 2026-12-05: on consecutive integers near 10^6 SymPy took
    4.5 us against PARI's 6.9 us, but on a prime near 2^61 141 us against
    6.8 us.  PARI is the faster engine overall (R7), even with SymPy loaded.
    """
    for n in (97, 2**61 - 1, 2**89 - 1):
        chosen = _table.implementation("isprime", (n,), {})
        assert not chosen.__module__.startswith("sympy")
