# (c) ER2 2026
"""The optional FLINT engine gives PARI's answers (D37b).

With python-flint installed, ``det`` of an ER2 matrix over Z and
``factor`` of an ER2 polynomial over Z go to FLINT; on random input they
return what PARI's routes return, in the same type and text.  Without
python-flint, nothing changes.
"""

import random
import subprocess
import sys

import pytest

from er2 import dispatch
from er2.backends import pari_backend, pari_rational
from er2.dispatch import _table
from er2.runtime.matrix import Matrix
from er2.runtime.rational import FactoredForm, symbol

pytest.importorskip("flint")
F = dispatch.FUNCTIONS
x = symbol("x")


@pytest.mark.parametrize("seed", range(40))
def test_det_matches_pari(seed):
    rng = random.Random(seed)
    n = rng.randint(1, 12)
    m = Matrix(n, n, lambda i, j: rng.randint(-50, 50))
    if seed % 4 == 0 and n > 1:
        for j in range(n):  # a singular one now and then
            m[0, j] = 3 * m[1, j]
    ours = F["det"](m)
    assert type(ours) is int
    assert ours == pari_backend.det(m)


@pytest.mark.parametrize("seed", range(40))
def test_factor_matches_pari(seed):
    rng = random.Random(1000 + seed)
    f = 1
    for _ in range(rng.randint(1, 3)):
        g = sum(rng.randint(-5, 5) * x**k for k in range(rng.randint(1, 4)))
        g = g + rng.randint(1, 3) * x ** rng.randint(1, 5)
        f = f * g ** rng.randint(1, 2)
    f = f * rng.choice([1, -1, 2, -6])
    ours = F["factor"](f)
    theirs = pari_rational.factor(f)
    assert str(ours) == str(theirs), f
    assert ours == f
    assert type(ours) is type(theirs)


@pytest.mark.parametrize("seed", range(40))
def test_rank_and_charpoly_match_pari(seed):
    rng = random.Random(2000 + seed)
    rows, cols = rng.randint(1, 8), rng.randint(1, 8)
    m = Matrix(rows, cols, lambda i, j: rng.randint(-9, 9))
    if seed % 3 == 0 and rows > 1:
        for j in range(cols):  # rank deficient now and then
            m[0, j] = 2 * m[rows - 1, j]
    assert F["rank"](m) == pari_backend.rank(m)
    n = rng.randint(1, 8)
    s = Matrix(n, n, lambda i, j: rng.randint(-9, 9))
    ours = F["charpoly"](s)
    assert ours == pari_backend.charpoly(s, x)
    assert str(ours) == str(pari_backend.charpoly(s, x))


@pytest.mark.parametrize("seed", range(40))
def test_gcd_and_rational_factor_match_pari(seed):
    from er2.runtime.numbers import Rational

    rng = random.Random(3000 + seed)

    def poly(rational=False):
        c = (
            (lambda: Rational(rng.randint(-6, 6), rng.randint(1, 4)))
            if rational
            else (lambda: rng.randint(-6, 6))
        )
        return sum(c() * x**k for k in range(rng.randint(1, 4))) + (
            rng.randint(1, 3) * x ** rng.randint(1, 4)
        )

    g, a, b = poly(), poly(), poly()
    ours = F["gcd"](g * a, g * b)
    assert ours == pari_rational.gcd(g * a, g * b)
    assert str(ours) == str(pari_rational.gcd(g * a, g * b))
    f = poly(rational=True) * poly(rational=True) ** rng.randint(1, 2)
    assert str(F["factor"](f)) == str(pari_rational.factor(f)), f
    assert F["factor"](f) == f


def test_routes_name_flint():
    m = Matrix([[2, 1], [1, 3]])
    for name, args in (("det", (m,)), ("rank", (m,)), ("charpoly", (m, x))):
        chosen = _table.implementation(name, args, {})
        assert chosen.__module__ == "er2.backends.flint_backend", name
    assert isinstance(F["factor"](2 * x**4 - 2), FactoredForm)
    # matrices over Q stay with PARI (FLINT is not faster there)
    q = Matrix([[1, 2], [3, 4]]) / 3
    assert _table.implementation("det", (q,), {}).__module__ != (
        "er2.backends.flint_backend"
    )


def test_without_flint_nothing_changes():
    program = (
        "import sys; sys.modules['flint'] = None\n"
        "from er2 import dispatch\n"
        "from er2.runtime.matrix import Matrix\n"
        "from er2.runtime.rational import symbol\n"
        "x = symbol('x'); F = dispatch.FUNCTIONS\n"
        "print(F['factor'](x**4 - 1), F['det'](Matrix([[2, 1], [1, 3]])))\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", program], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "(x - 1)*(x + 1)*(x^2 + 1) 5"


def test_a_program_called_flint_does_not_break_the_engine(tmp_path):
    """A ``flint.er2`` beside the program: ER2 runs on PARI, same answers.

    It shadows python-flint, as in Python (``import flint`` finds it).
    """
    (tmp_path / "flint.er2").write_text("print('the user file')\n")
    program = tmp_path / "main.er2"
    program.write_text(
        "sym x\nprint(factor(x^4 - 1), det(Matrix([[2, 1], [1, 3]])))\n"
    )
    result = subprocess.run(
        [sys.executable, "-m", "er2", str(program)],
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "(x - 1)*(x + 1)*(x^2 + 1) 5"
