# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Arithmetic functions PARI lacks, and the user's own (D30).

``piltz_tau``, the generalized ``dedekind_psi``, ``liouville``,
``carmichael`` and ``unitary_sigma`` are checked against the OEIS and
against their definitions (``jordantot`` of the user's GP scripts);
``multiplicative`` and the convolutions against identities; the user's
GP directory with a temporary one.
"""

import itertools
import warnings

import pytest

from er2 import dispatch
from er2.backends import pari_backend
from er2.runtime.arithmetic import (
    dirichlet_convolution,
    moebius_transform,
    multiplicative,
)

N = range(1, 61)


def oeis(name, *values, k=None):
    """Return the first values of a function, for an OEIS comparison."""
    f = dispatch.FUNCTIONS[name]
    args = (lambda n: (n,)) if k is None else (lambda n: (n, k))
    return [f(*args(n)) for n in range(1, len(values) + 1)] == list(values)


def test_against_the_oeis():
    assert oeis("piltz_tau", 1, 3, 3, 6, 3, 9, 3, 10, 6, 9, k=3)  # A007425
    assert oeis("piltz_tau", 1, -2, -2, 1, -2, 4, -2, 0, 1, 4, k=-2)  # A007427
    assert oeis(
        "piltz_tau", 1, -3, -3, 3, -3, 9, -3, -1, 3, 9, k=-3
    )  # A007428
    assert oeis("dedekind_psi", 1, 3, 4, 6, 6, 12, 8, 12, 12, 18)  # A001615
    assert oeis("dedekind_psi", 1, 5, 10, 20, 26, 50, 50, 80, 90, 130, k=2)
    assert oeis("liouville", 1, -1, -1, 1, -1, 1, -1, -1, 1, 1)  # A008836
    assert oeis("carmichael", 1, 1, 2, 2, 4, 2, 6, 2, 6, 4, 10, 2)  # A002322
    assert oeis("unitary_sigma", 1, 3, 4, 5, 6, 12, 8, 9, 10, 18)  # A034448


def jordantot(n, k):
    """Return the user's GP jordantot, sumdiv(n, d, d^k*moebius(n/d))."""
    return sum(
        d**k * dispatch.FUNCTIONS["mu"](n // d)
        for d in range(1, n + 1)
        if n % d == 0
    )


@pytest.mark.parametrize("k", [1, 2, 3, 4])
def test_dedekind_psi_is_j2k_over_jk(k):
    for n in N:
        assert dispatch.dedekind_psi(n, k) == jordantot(n, 2 * k) // jordantot(
            n, k
        )
        assert dispatch.jordan_totient(n, k) == jordantot(n, k)


@pytest.mark.parametrize("k", [1, 2, 3])
def test_piltz_tau_counts_ordered_factorizations(k):
    for n in range(1, 31):
        count = sum(
            1
            for t in itertools.product(range(1, n + 1), repeat=k)
            if __import__("math").prod(t) == n
        )
        assert dispatch.piltz_tau(n, k) == count


def test_piltz_convolutions():
    def tau(k):
        return lambda n: dispatch.piltz_tau(n, k)

    for a, b in ((2, -1), (-2, 3), (1, 1), (-1, -1)):
        h = dirichlet_convolution(tau(a), tau(b))
        assert [h(n) for n in N] == [dispatch.piltz_tau(n, a + b) for n in N]
    assert [dispatch.piltz_tau(n, -1) for n in N] == [
        dispatch.FUNCTIONS["mu"](n) for n in N
    ]
    assert [dispatch.piltz_tau(n, 0) for n in N] == [int(n == 1) for n in N]


def test_multiplicative_and_moebius_transform():
    @multiplicative
    def psi2(p, e):
        return p ** (2 * e - 2) * (p**2 + 1)

    assert [psi2(n) for n in N] == [dispatch.dedekind_psi(n, 2) for n in N]
    assert psi2.__name__ == "psi2" and psi2(1) == 1
    j2 = moebius_transform(lambda n: n**2)
    assert [j2(n) for n in N] == [dispatch.jordan_totient(n, 2) for n in N]
    with pytest.raises(ValueError):
        psi2(0)


def test_errors():
    for bad in (0, -3, 2.5):
        with pytest.raises((ValueError, TypeError)):
            dispatch.piltz_tau(bad, 2)
    with pytest.raises(ValueError):
        dispatch.dedekind_psi(10, -1)


# -- the user's GP directory (D30) ---------------------------------------


@pytest.fixture
def user_gp(tmp_path, monkeypatch):
    """Make a config directory with one GP file, and an extra directory."""
    config = tmp_path / "config"
    (config / "er2" / "gp").mkdir(parents=True)
    (config / "er2" / "gp" / "jordan.gp").write_text(
        "\\\\ the user's functions\n"
        "jordantot(n,k)=sumdiv(n,d,d^k*moebius(n/d));\n"
        "A065958(n)=jordantot(n,4)/jordantot(n,2);\n"
    )
    extra = tmp_path / "project"
    extra.mkdir()
    (extra / "more.gp").write_text("twice(n) = 2*n;\n")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config))
    monkeypatch.setenv("ER2_GP_PATH", str(extra))
    return config, extra


def test_user_functions_are_pari_names(user_gp):
    pari_backend.start()
    found = pari_backend.load_user_gp()
    assert {"jordantot", "A065958", "twice"} <= set(found)
    pari = pari_backend.pari
    assert pari.jordantot(10, 2) == 72 and pari.A065958(6) == 50
    assert pari.twice(21) == 42 and "twice" in dir(pari)
    assert pari.A065958(6) == dispatch.dedekind_psi(6, 2)


def test_er2_no_user_gp_skips_the_files(user_gp, monkeypatch):
    """D37c: ``ER2_NO_USER_GP=1`` runs without the user's GP files."""
    _, extra = user_gp
    (extra / "skipped.gp").write_text("skippedfn(n) = n + 1;\n")
    monkeypatch.setenv("ER2_NO_USER_GP", "1")
    pari_backend.start()
    assert "skippedfn" not in pari_backend.load_user_gp()
    monkeypatch.setenv("ER2_NO_USER_GP", "0")  # 0 or empty: read them
    assert "skippedfn" in pari_backend.load_user_gp()


def test_a_broken_file_warns_and_the_rest_load(user_gp):
    _, extra = user_gp
    (extra / "a_broken.gp").write_text("broken(n = ;\n")
    pari_backend.start()
    with pytest.warns(RuntimeWarning, match="a_broken.gp"):
        found = pari_backend.load_user_gp()
    assert "twice" in found


def test_directories(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("ER2_GP_PATH", f"/a{__import__('os').pathsep}/b")
    assert pari_backend.user_gp_directories() == [
        str(tmp_path / "er2" / "gp"),
        "/a",
        "/b",
    ]
    monkeypatch.delenv("ER2_GP_PATH")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        pari_backend.load_user_gp()  # an empty directory: nothing, no warning
